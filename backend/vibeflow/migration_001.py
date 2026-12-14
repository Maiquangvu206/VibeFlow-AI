"""M1 bootstrap revision. Run inside the caller's BEGIN IMMEDIATE."""

from alembic.operations import Operations
from alembic.migration import MigrationContext
from sqlalchemy.engine import Connection

revision = "001_secure_foundation"
down_revision = None

TABLES = {
    "control": "id INTEGER PRIMARY KEY CHECK(id=1), stopped INTEGER NOT NULL DEFAULT 0",
    "projects": "id TEXT PRIMARY KEY, owner TEXT NOT NULL, paused INTEGER NOT NULL DEFAULT 0",
    "workspaces": "id TEXT PRIMARY KEY, project_id TEXT NOT NULL UNIQUE REFERENCES projects(id)",
    "profiles": "project_id TEXT PRIMARY KEY REFERENCES projects(id), settings TEXT NOT NULL",
    "memory": "id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id), content TEXT NOT NULL",
    "policies": """project_id TEXT NOT NULL REFERENCES projects(id), id TEXT NOT NULL,
        rules TEXT NOT NULL, PRIMARY KEY(project_id,id)""",
    "approvals": """project_id TEXT NOT NULL, id TEXT NOT NULL, policy TEXT NOT NULL,
        actor TEXT NOT NULL, action TEXT NOT NULL, digest TEXT NOT NULL,
        expires REAL NOT NULL, approver TEXT, used INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY(project_id,id), FOREIGN KEY(project_id,policy) REFERENCES policies(project_id,id)""",
    "audit": """seq INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT NOT NULL,
        id TEXT NOT NULL UNIQUE, policy TEXT NOT NULL, approval TEXT,
        actor TEXT NOT NULL, agent TEXT, action TEXT NOT NULL, decision TEXT NOT NULL,
        result TEXT NOT NULL, error TEXT, digest TEXT NOT NULL,
        FOREIGN KEY(project_id,policy) REFERENCES policies(project_id,id),
        FOREIGN KEY(project_id,approval) REFERENCES approvals(project_id,id)""",
    "checkpoints": """id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
        manifest TEXT NOT NULL, digest TEXT NOT NULL""",
    "leases": """id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
        policy TEXT NOT NULL, state TEXT NOT NULL, expires REAL NOT NULL,
        FOREIGN KEY(project_id,policy) REFERENCES policies(project_id,id)""",
}


def upgrade(conn: Connection) -> None:
    op = Operations(MigrationContext.configure(conn))
    op.execute("CREATE TABLE alembic_version(version_num VARCHAR(32) PRIMARY KEY)")
    for name, columns in TABLES.items():
        # Timestamp must precede table constraints.
        definition = "created TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')), " + columns
        op.execute(f"CREATE TABLE {name} ({definition})")
    op.execute("CREATE INDEX audit_lookup ON audit(project_id,seq)")
    op.execute("INSERT INTO control(id) VALUES (1)")
    conn.exec_driver_sql("INSERT INTO alembic_version VALUES (?)", (revision,))
