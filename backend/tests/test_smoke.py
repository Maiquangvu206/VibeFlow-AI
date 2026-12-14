import socket
from unittest.mock import patch

import pytest

import smoke


def test_windows_timeout_requires_exclusive_bind() -> None:
    with (
        patch("smoke.socket.create_connection", side_effect=TimeoutError),
        patch("smoke.socket.socket") as factory,
        patch("smoke.sys.platform", "win32"),
        patch("smoke.socket.SO_EXCLUSIVEADDRUSE", 123, create=True),
    ):
        probe = factory.return_value.__enter__.return_value
        smoke.require_free_port()
        probe.setsockopt.assert_called_once_with(socket.SOL_SOCKET, 123, 1)
        probe.bind.assert_called_once_with(smoke.ADDRESS)
        probe.bind.side_effect = OSError("address in use")
        with pytest.raises(OSError, match="address in use"):
            smoke.require_free_port()


def test_listener_blocks_smoke_before_spawn() -> None:
    with patch("smoke.socket.create_connection"), patch("smoke.subprocess.Popen") as spawn:
        with pytest.raises(RuntimeError, match="occupied"):
            smoke.smoke(False)
        spawn.assert_not_called()


def test_only_connection_failures_are_retryable() -> None:
    with patch("smoke.HTTPConnection") as factory:
        conn = factory.return_value
        conn.connect.side_effect = [TimeoutError, ConnectionRefusedError, None]
        assert not smoke.reachable()
        assert not smoke.reachable()
        conn.request.assert_not_called()
        conn.getresponse.side_effect = TimeoutError
        with pytest.raises(TimeoutError):
            smoke.reachable()
        assert conn.close.call_count == 3


def test_startup_timeout_is_bounded_and_child_stopped() -> None:
    with (
        patch("smoke.require_free_port"),
        patch("smoke.subprocess.check_output", return_value=b'{"status":"ok"}'),
        patch("smoke.subprocess.Popen") as spawn,
        patch("smoke.reachable", return_value=False),
        patch("smoke.time") as clock,
    ):
        child = spawn.return_value.__enter__.return_value
        child.poll.return_value = None
        clock.monotonic.side_effect = [0, 31]
        with pytest.raises(RuntimeError, match="did not start"):
            smoke.smoke(False)
        child.terminate.assert_called_once()
        child.wait.assert_called_once_with(timeout=10)
