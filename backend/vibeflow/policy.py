"""Only trusted owner configuration can set the first four layers."""
from dataclasses import dataclass
from enum import StrEnum
import hashlib
import json
import re
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.engine import Connection

from .storage import Scope, Store


class Action(StrEnum):
    ADMIN = "admin"
    READ = "read"
    WRITE = "write"
    EXECUTE = "execute"
    INSTALL = "install"
    NETWORK = "network"
    SECRET = "secret"
    COMMIT = "commit"
    PUSH = "push"
    DELETE = "delete"
    DEPLOY = "deploy"


class Rule(StrEnum):
    REQUIRED = "REQUIRED"
    PREFERRED = "PREFERRED"
    FLEXIBLE = "FLEXIBLE"
    FORBIDDEN = "FORBIDDEN"
    APPROVAL_REQUIRED = "APPROVAL_REQUIRED"


class Decision(StrEnum):
    ALLOW = "ALLOW"
    DENY = "DENY"
    REQUIRE_APPROVAL = "REQUIRE_APPROVAL"


class PolicyValidator(BaseModel):
    model_config = ConfigDict(extra="forbid")
    company: dict[Action, Rule] = Field(default_factory=dict)
    user: dict[Action, Rule] = Field(default_factory=dict)
    project: dict[Action, Rule] = Field(default_factory=dict)
    agent: dict[Action, Rule] = Field(default_factory=dict)
    task: dict[Action, Rule] = Field(default_factory=dict)


SYSTEM = {
    Action.READ: Rule.FLEXIBLE,
    Action.WRITE: Rule.FLEXIBLE,
    Action.EXECUTE: Rule.FLEXIBLE,
    Action.COMMIT: Rule.FLEXIBLE,
    Action.SECRET: Rule.FORBIDDEN,
    **{a: Rule.APPROVAL_REQUIRED for a in (
        Action.NETWORK, Action.INSTALL, Action.PUSH, Action.DELETE, Action.DEPLOY
    )},
}


@dataclass(frozen=True)
class EffectivePolicy:
    rule: Rule
    sources: tuple[str, ...]
    conflict: bool


class ConflictDetector:
    @staticmethod
    def conflict(rules: set[Rule]) -> bool:
        return {Rule.FORBIDDEN, Rule.REQUIRED} <= rules


class PolicyResolver:
    @staticmethod
    def resolve(config: PolicyValidator, action: Action) -> EffectivePolicy:
        layers = {"system": SYSTEM, "company": config.company, "user": config.user,
                  "project": config.project, "agent": config.agent, "task": config.task}
        applied = {source: layer[action] for source, layer in layers.items() if action in layer}
        rules = set(applied.values())
        # No grant can originate from a worker or an unconfigured project.
        if action not in SYSTEM or action not in config.company:
            rules.add(Rule.FORBIDDEN)
        winner = next(r for r in (Rule.FORBIDDEN, Rule.APPROVAL_REQUIRED,
                                   Rule.REQUIRED, Rule.PREFERRED, Rule.FLEXIBLE) if r in rules)
        return EffectivePolicy(winner, tuple(applied), ConflictDetector.conflict(rules))


class PermissionEvaluator:
    @staticmethod
    def evaluate(config: PolicyValidator, name: str) -> Decision:
        try:
            rule = PolicyResolver.resolve(config, Action(name))
        except ValueError:
            return Decision.DENY
        if rule.conflict or rule.rule == Rule.FORBIDDEN:
            return Decision.DENY
        if rule.rule == Rule.APPROVAL_REQUIRED:
            return Decision.REQUIRE_APPROVAL
        return Decision.ALLOW


class PolicyVersioning:
    @staticmethod
    def current(c: Connection, scope: Scope) -> tuple[str, PolicyValidator]:
        row = c.exec_driver_sql(
            "SELECT id,rules FROM policies WHERE project_id=? ORDER BY rowid DESC LIMIT 1",
            (scope.key,),
        ).one()
        return row[0], PolicyValidator.model_validate_json(row[1])


class PolicyManager:
    def __init__(self, db: Store):
        self.db = db

    def publish(self, scope: Scope, config: PolicyValidator) -> UUID:
        version = uuid4()
        with self.db.scoped(scope) as c:
            c.exec_driver_sql("INSERT INTO policies(project_id,id,rules) VALUES (?,?,?)",
                              (scope.key, str(version), config.model_dump_json()))
        return version


@dataclass(frozen=True)
class Intent:
    actor: UUID
    action: Action
    target: UUID
    payload_hash: str
    agent: UUID | None = None

    def __post_init__(self) -> None:
        if (not isinstance(self.actor, UUID) or not isinstance(self.target, UUID)
                or not isinstance(self.action, Action)
                or (self.agent is not None and not isinstance(self.agent, UUID))):
            raise ValueError("invalid intent identity")
        if not re.fullmatch("[a-f0-9]{64}", self.payload_hash):
            raise ValueError("expected SHA-256 digest")

    @classmethod
    def from_bytes(cls, actor: UUID, action: Action, target: UUID, payload: bytes,
                   agent: UUID | None = None) -> "Intent":
        return cls(actor, action, target, hashlib.sha256(payload).hexdigest(), agent)

    def digest(self, scope: Scope, version: str) -> str:
        fields = [scope.key, version, str(self.actor), str(self.agent), self.action.value,
                  str(self.target), self.payload_hash]
        return hashlib.sha256(json.dumps(fields).encode()).hexdigest()
