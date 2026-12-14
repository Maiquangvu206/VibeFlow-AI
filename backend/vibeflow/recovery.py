"""Offline recovery of a single installation into a fresh private directory."""
import json
from pathlib import Path
from uuid import UUID

from .ledger import Audit
from .secure_files import checked, components, create_regular, read_regular
from .storage import Scope, Store
from .workspace import WorkspaceManager, digest


def _copy(db: Store, scope: Scope, source: Path, destination: Path,
          live: Path | None = None) -> None:
    if not Audit(db).verify(scope):
        raise PermissionError("audit integrity")
    with db.scoped(scope) as c:
        if c.exec_driver_sql("SELECT 1 FROM projects WHERE id<>?", (scope.key,)).first():
            raise PermissionError("single project required")
        if c.exec_driver_sql(
            "SELECT 1 FROM leases WHERE project_id=? AND state IN ('running','oci')", (scope.key,)
        ).first():
            raise PermissionError("active lease")
        rows = c.exec_driver_sql(
            "SELECT id,manifest,digest FROM checkpoints WHERE project_id=? ORDER BY rowid DESC",
            (scope.key,),
        ).all()
    if not rows:
        raise ValueError("missing snapshot")
    for index, (cid, manifest, checksum) in enumerate(rows):
        if not isinstance(cid, str) or not isinstance(manifest, str):
            raise ValueError("invalid checkpoint")
        if digest(manifest.encode()) != checksum:
            raise ValueError("invalid manifest")
        folder = str(UUID(cid))
        archive = checked(source, folder)
        target = destination / folder
        target.mkdir(mode=0o700)
        seen: set[str] = set()
        for name, key in json.loads(manifest).items():
            components(name)
            if len(key) != 64 or any(x not in "0123456789abcdef" for x in key):
                raise ValueError("invalid blob name")
            data = read_regular(archive, key)
            if digest(data) != key:
                raise ValueError("invalid blob")
            if key not in seen:
                create_regular(target, key, data)
                seen.add(key)
            if index == 0 and live is not None:
                create_regular(live, name, data)


def backup(ws: WorkspaceManager, scope: Scope, bundle: Path) -> str:
    with ws.db.lock:
        bundle.mkdir(mode=0o700)
        cid = ws.checkpoint(scope)
        _copy(ws.db, scope, ws.root, bundle)
        ws.db.backup(bundle / "state.db")
        with ws.db.scoped(scope) as c:
            manifest: str = c.exec_driver_sql(
                "SELECT manifest FROM checkpoints WHERE project_id=? AND id=?",
                (scope.key, str(cid)),
            ).scalar_one()
        ws.verify_live(scope, json.loads(manifest))
        receipt = digest(read_regular(bundle, "state.db"))
        create_regular(bundle, "receipt", receipt.encode("ascii"))
        return receipt


def recover(bundle: Path, target: Path, scope: Scope, trusted_receipt: str) -> None:
    """Caller retains the original receipt separately. Never trust a bundled copy."""
    data = read_regular(bundle, "state.db")
    if digest(data) != trusted_receipt:
        raise ValueError("database checksum")
    target.mkdir(mode=0o700)
    create_regular(target, "state.db", data)
    db = Store(target / "state.db")
    ws = WorkspaceManager(db, target / "storage")
    _copy(db, scope, bundle, ws.root, ws.directory(scope))
    with db.scoped(scope) as c:
        c.exec_driver_sql("UPDATE control SET stopped=1 WHERE id=1")
        c.exec_driver_sql("UPDATE projects SET paused=1 WHERE id=?", (scope.key,))
        c.exec_driver_sql("UPDATE approvals SET used=1 WHERE project_id=?", (scope.key,))
    create_regular(target, "active", f"{scope.key}\n{scope.owner}".encode("ascii"))
