"""Local client records inside the authenticated installation's private workspace."""
from base64 import b64decode
from contextlib import ExitStack
from datetime import UTC, datetime
from io import BytesIO
import json
from typing import Literal
from uuid import UUID, uuid4
from zipfile import BadZipFile, ZipFile

from pydantic import BaseModel, ConfigDict, Field

from .secure_files import components, staged_regular
from .storage import Scope
from .workspace import WorkspaceManager, digest


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    op: Literal["list", "create", "read", "message", "upload", "proposal", "change",
                "approve", "reject"]
    project: UUID | None = None
    text: str = Field(default="", max_length=4000)
    impact: str = Field(default="", max_length=2000)
    target: str = Field(default="", max_length=64)
    data: str = Field(default="", max_length=1400000)


def document(name: str, encoded: str) -> bytes:
    if len(components(name)) != 1 or len(name) > 150 or "." not in name:
        raise ValueError("name")
    raw = b64decode(encoded, validate=True)
    if not 0 < len(raw) <= 1048576:
        raise ValueError("size")
    suffix = name.lower().split(".")[-1]
    if suffix in ("txt", "md"):
        if not raw.decode("utf-8").strip() or b"\0" in raw:
            raise ValueError("text")
    elif suffix == "pdf":
        if not raw.startswith(b"%PDF-") or not raw.rstrip().endswith(b"%%EOF"):
            raise ValueError("pdf")
    elif suffix == "docx":
        if raw.count(b"PK\x01\x02") > 500:
            raise ValueError("too many entries")
        with ZipFile(BytesIO(raw)) as z:
            if (not {"[Content_Types].xml", "word/document.xml"} <= set(z.namelist())
                    or len(z.filelist) > 500 or sum(i.file_size for i in z.filelist) > 8388608
                    or any(i.filename.lower().endswith(".bin") for i in z.filelist)
                    or z.testzip() is not None):
                raise ValueError("docx")
    else:
        raise ValueError("format")
    return raw


class Portal:
    def __init__(self, ws: WorkspaceManager, scope: Scope):
        self.ws, self.scope = ws, scope

    def apply(self, req: Input) -> dict[str, object]:
        scope = self.scope
        with self.ws.db.lock:
            root = self.ws.directory(scope)
            with ExitStack() as uploads, self.ws.db.scoped(scope) as c:
                names = {str(k): str(v) for k, v in c.exec_driver_sql(
                    "SELECT id,name FROM client_projects WHERE project_id=?", (scope.key,))}
                if req.op == "list":
                    return {"projects": names}
                pid = str(req.project)
                if req.op == "create":
                    if req.project or not req.text or len(req.text) > 100:
                        raise ValueError("name")
                    pid = str(uuid4())
                    names[pid] = req.text
                    c.exec_driver_sql("INSERT INTO client_projects VALUES (?,?,?)",
                                      (scope.key, pid, req.text))
                elif pid not in names:
                    raise PermissionError("project")
                history = [json.loads(str(row[0])) for row in c.exec_driver_sql(
                    "SELECT content FROM client_events WHERE project_id=? AND client=? ORDER BY rowid",
                    (scope.key, pid))]
                pending = None
                revision = 0
                for item in history:
                    if item["op"] in ("proposal", "change"):
                        pending = item
                    elif item["op"] in ("approve", "reject"):
                        pending = None
                        revision += int(item["op"] == "approve")
                if req.op != "read":
                    if len(history) >= 500 or (len(history) == 499 and req.op not in ("approve", "reject")):
                        raise ValueError("history limit")
                    eid = str(uuid4())
                    event: dict[str, object] = dict(id=eid, project=pid, op=req.op,
                        text=req.text, revision=revision, created=datetime.now(UTC).isoformat())
                    if req.op in ("proposal", "change"):
                        if (pending or not req.text or req.op != ("change" if revision else "proposal")
                                or (revision and not req.impact) or req.target != str(revision)):
                            raise ValueError("stale or incomplete")
                        event["impact"] = req.impact
                        event["hash"] = digest(json.dumps(event, sort_keys=True).encode())
                    elif req.op in ("approve", "reject"):
                        if not pending or req.target != pending["hash"]:
                            raise PermissionError("target")
                        event.update(target=req.target, text=pending["text"],
                                     revision=revision + int(req.op == "approve"))
                    elif req.op == "upload":
                        try:
                            raw = document(req.text, req.data)
                        except (BadZipFile, ValueError, RuntimeError, PermissionError):
                            return {"error": "document"}
                        used: int = c.exec_driver_sql("SELECT coalesce(sum(size),0) FROM client_events WHERE project_id=?", (scope.key,)).scalar_one()
                        if used + len(raw) > 12 * 1048576:
                            raise ValueError("quota")
                        uploads.enter_context(staged_regular(root, f"documents/{pid}/{eid}", raw))
                        event.update(size=len(raw), hash=digest(raw))
                    elif not req.text:
                        raise ValueError("empty")
                    c.exec_driver_sql("INSERT INTO client_events VALUES (?,?,?,?,?)",
                                      (scope.key, pid, eid, json.dumps(event), event.get("size", 0)))
                    history.append(event)
                return {"projects": names, "project": pid, "events": history}
