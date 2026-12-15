from sqlalchemy.engine import Connection

from .migration_001 import revision as previous

revision = "002_client_portal"
schema = {
    "client_projects": "CREATE TABLE client_projects (project_id TEXT NOT NULL REFERENCES projects(id), id TEXT PRIMARY KEY, name TEXT NOT NULL, UNIQUE(project_id,id))",
    "client_events": "CREATE TABLE client_events (project_id TEXT NOT NULL, client TEXT NOT NULL, id TEXT PRIMARY KEY, content TEXT NOT NULL, size INTEGER NOT NULL, FOREIGN KEY(project_id,client) REFERENCES client_projects(project_id,id))",
    **{f"immutable_{verb}": f"CREATE TRIGGER immutable_{verb} BEFORE {verb} ON client_events BEGIN SELECT RAISE(ABORT,'immutable'); END"
       for verb in ("UPDATE", "DELETE")},
}


def migrate(c: Connection) -> None:
    if c.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one() == previous:
        for sql in schema.values():
            c.exec_driver_sql(sql)
        c.exec_driver_sql("UPDATE alembic_version SET version_num=?", (revision,))
