"""Advisory only. No command, tool or approval fields."""
from graphlib import CycleError, TopologicalSorter
import json
import re
import sqlite3
from typing import Annotated, Any, Literal, Self

from pydantic import Field, model_validator

from .runtime import RuntimeFailure, Strict

Text = Annotated[str, Field(min_length=1, max_length=3000)]
Verdict = Literal["ACCEPT", "ACCEPT_WITH_CONDITIONS", "NEED_CLARIFICATION",
                  "PROPOSE_ALTERNATIVE", "DEFER", "REJECT"]


class Task(Strict):
    id: Text
    milestone: Text
    epic: Text
    task: Text
    dependencies: list[Text]
    acceptance: Text
    roles: list[Text] = Field(min_length=1)
    risks: list[Text]
    done: Text


class Report(Strict):
    verdict: Verdict
    rationale: Text
    assumptions: list[Text]
    risks: list[Text]
    dependencies: list[Text]
    resources: Text
    conditions: list[Text]
    confidence: float = Field(ge=0, le=1)
    evidence: list[Text]
    questions: list[Text]
    conflicts: list[Text]
    functional: list[Text]
    nonfunctional: list[Text]
    technology: list[Text]
    proposal: Text
    affected_features: list[Text]
    architecture_and_data: Text
    work_changes: list[Text]
    alternatives: list[Text]
    roadmap: list[Task] = Field(max_length=100)

    @model_validator(mode="after")
    def validate_graph(self) -> Self:
        graph = {t.id: t.dependencies for t in self.roadmap}
        if len(graph) != len(self.roadmap) or any(set(ds)-graph.keys() for ds in graph.values()):
            raise ValueError("invalid dependency")
        try:
            tuple(TopologicalSorter(graph).static_order())
        except CycleError as exc:
            raise ValueError("cycle") from exc
        return self

    def verify(self, sources: set[str]) -> None:
        if self.verdict.startswith("ACCEPT") and (
            self.questions or self.conflicts or not self.evidence or not set(self.evidence) <= sources
            or not self.functional or not self.roadmap or self.confidence < 0.7
            or (self.verdict == "ACCEPT_WITH_CONDITIONS" and not self.conditions)
        ):
            self.verdict = "NEED_CLARIFICATION"
            self.confidence = min(self.confidence, 0.49)
            self.questions.append("Evidence or clarification required.")


SECRET = re.compile(
    r"(?i)(?:api[ _-]?key|password|secret|authorization|bearer|access[ _-]?token|"
    r"private key|sk-[a-z0-9_-]{8,}|gh[pousr]_|github_pat_|AKIA[A-Z0-9]{16}|"
    r"[a-z0-9+/=_-]{48,}|://[^/\s]+:[^/\s]+@)"
)


def safe(text: str) -> str:
    if SECRET.search(text):
        raise RuntimeFailure("sensitive")
    return text


def search(events: list[dict[str, Any]], query: str) -> list[dict[str, Any]]:
    terms = re.findall(r"\w+", query)[:12]
    if not terms:
        return []
    db = sqlite3.connect(":memory:")
    try:
        try:
            db.execute("CREATE VIRTUAL TABLE idx USING fts5(body)")
            db.executemany("INSERT INTO idx(rowid,body) VALUES (?,?)",
                           [(i+1, e["text"]) for i, e in enumerate(events)])
            rows = db.execute("SELECT rowid FROM idx WHERE idx MATCH ? ORDER BY rank LIMIT 10",
                              (" OR ".join(f'"{t}"' for t in terms),))
            return [events[i-1] for i, in rows]
        except sqlite3.OperationalError:
            return [e for e in reversed(events) if any(
                t.casefold() in e["text"].casefold() for t in terms)][:10]
    finally:
        db.close()


def context(events: list[dict[str, Any]], project: str, question: str, profile: str,
            policy: str, budget: int) -> tuple[str, set[str]]:
    if not events or any(e["project"] != project for e in events):
        raise PermissionError("scope")
    relevant = [e for e in events if e["op"] not in ("upload", "settings")]
    approved = [e for e in relevant if e["op"] == "approve"]
    changes = [e for e in relevant if e["op"] in ("proposal","change","reject","approve")]
    summary = [{"type":k,"count":sum(e["op"] == k for e in relevant)}
               for k in sorted({e["op"] for e in relevant})]
    rows: dict[str, object] = {}
    def encode() -> str:
        return json.dumps(dict(project=project, name=events[0]["text"], profile=profile,
            policy=policy, revision=len(approved), question=question, summary=summary,
            sources=rows), ensure_ascii=False)
    def fits() -> bool:
        return len(encode().encode()) <= budget
    if not fits():
        raise RuntimeFailure("context")
    mandatory = approved[-1:] + changes[-1:]
    for item in mandatory + search(relevant, question) + list(reversed(relevant)):
        if item["id"] in rows:
            continue
        rows[item["id"]] = {k:item[k] for k in ("op","text","impact","revision") if k in item}
        if not fits():
            del rows[item["id"]]
            if item in mandatory:
                raise RuntimeFailure("context")
    return safe(encode()), {k for k in rows if any(e["id"] == k and e["op"] in
        ("message","approve","proposal","change","document") for e in relevant)}
