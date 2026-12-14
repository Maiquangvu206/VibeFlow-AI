from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import pytest
from pydantic import SecretStr

from vibeflow.identity import CredentialStore, Session, Unavailable
from vibeflow.storage import Store


def test_session() -> None:
    session = Session()
    token = session.issue()
    session.require(token)
    assert token not in repr(vars(session))
    with pytest.raises(PermissionError):
        session.require(token + "x")
    with patch("time.monotonic", return_value=float("inf")), pytest.raises(PermissionError):
        session.require(token)
    session.revoke()
    with pytest.raises(PermissionError):
        session.require(token)


def test_no_plaintext_fallback(tmp_path: Path) -> None:
    db = Store(tmp_path / "db")
    store = CredentialStore(db)
    scope, ref = db.create(uuid4()), uuid4()
    secret = SecretStr("private-test-value")
    with patch.object(store, "_native", side_effect=RuntimeError(secret.get_secret_value())):
        assert not store.available()
        with pytest.raises(Unavailable) as err:
            store.save(scope, ref, secret)
        assert secret.get_secret_value() not in str(err.value)
        for operation in (store.load, store.remove):
            with pytest.raises(Unavailable) as failure:
                operation(scope, ref)
            assert secret.get_secret_value() not in str(failure.value)
    with patch.object(store, "_native") as fake:
        store.save(scope, ref, secret)
        fake.return_value.get_password.return_value = secret.get_secret_value()
        assert store.load(scope, ref) == secret
        store.remove(scope, ref)
    assert secret.get_secret_value().encode() not in db.path.read_bytes()
