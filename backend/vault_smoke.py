"""Only for disposable, authorized native CI accounts."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from pydantic import SecretStr

from vibeflow.identity import CredentialStore
from vibeflow.storage import Scope, Store


def smoke(root: Path) -> None:
    db = Store(root / "test.db")
    a, b = db.create(uuid4()), db.create(uuid4())
    vault = CredentialStore(db)
    if not vault.available():
        raise RuntimeError("BLOCKED native vault unavailable")
    key = uuid4()
    fake = SecretStr("synthetic-" + uuid4().hex)
    assert vault.load(a, key) is None
    try:
        vault.save(a, key, fake)
        assert vault.load(a, key) == fake
        assert vault.load(b, key) is None
        try:
            vault.load(Scope(a.project, b.owner), key)
        except PermissionError:
            pass
        else:
            raise AssertionError("foreign owner accepted")
    finally:
        vault.remove(a, key)
    assert vault.load(a, key) is None
    for file in root.iterdir():
        assert fake.get_secret_value().encode() not in file.read_bytes()
    print("PASS native vault save, read, isolation, wrong owner, delete")


if __name__ == "__main__":
    if os.getenv("GITHUB_ACTIONS") != "true" or os.getenv("RUNNER_ENVIRONMENT") != "github-hosted":
        raise SystemExit("BLOCKED disposable GitHub-hosted runner required")
    with TemporaryDirectory() as folder:
        smoke(Path(folder))
