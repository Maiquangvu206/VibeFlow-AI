"""Confine reads and exclusive writes to an application-owned directory."""
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
import os
from pathlib import Path, PureWindowsPath
import stat
import sys

MAX_BYTES = 16 * 1024 * 1024
_RESERVED = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$", *(
    f"{p}{n}" for p in ("COM", "LPT") for n in "123456789¹²³"
)}
_PRIVATE = {".npmrc", ".netrc", ".git", ".ssh", ".aws", "id_rsa", "id_ed25519"}


def components(name: str) -> list[str]:
    if not name or "\\" in name or ":" in name or PureWindowsPath(name).anchor:
        raise PermissionError("relative path required")
    parts = name.split("/")
    if len(parts) > 64:
        raise PermissionError("path too deep")
    for part in parts:
        if (not part or part.endswith((" ", ".")) or any(ord(c) < 32 for c in part)
                or part.upper().split(".")[0].rstrip() in _RESERVED
                or part.lower() in _PRIVATE or part.lower().startswith(".env")
                or part.lower().endswith((".pem", ".key", ".p12", ".pfx", ".jks"))):
            raise PermissionError("invalid or private component")
    return parts


def _check(path: Path, device: int) -> os.stat_result:
    info = path.lstat()
    if (stat.S_ISLNK(info.st_mode) or path.is_junction()
            or getattr(info, "st_file_attributes", 0) & 1024 or info.st_dev != device):
        raise PermissionError("redirect")
    return info


def checked(root: Path, name: str) -> Path:
    current = root
    device = root.lstat().st_dev
    _check(root, device)
    for part in components(name):
        current /= part
        _check(current, device)
    if not current.resolve(strict=True).is_relative_to(root):
        raise PermissionError("escape")
    return current


if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    def _pin_windows(path: Path, stack: ExitStack) -> None:
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        create = kernel.CreateFileW
        create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                           ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        create.restype = wintypes.HANDLE
        # READ_ATTRIBUTES, SHARE_READ only, OPEN_EXISTING, BACKUP_SEMANTICS |
        # OPEN_REPARSE_POINT. Hold each ancestor until the file has been closed.
        handle = create(str(path), 0x80, 1, None, 3, 0x02200000, None)
        if handle == ctypes.c_void_p(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        stack.callback(kernel.CloseHandle, handle)


@contextmanager
def _parent(root: Path, parts: list[str], create: bool) -> Iterator[int | None]:
    with ExitStack() as stack:
        device = root.lstat().st_dev
        path = root
        fd: int | None = None
        for part in ["", *parts[:-1]]:
            if part:
                path /= part
                if create:
                    try:
                        if sys.platform == "win32":
                            path.mkdir(mode=0o700)
                        else:
                            os.mkdir(part, mode=0o700, dir_fd=fd)
                    except FileExistsError:
                        pass
            expected = _check(path, device)
            if not stat.S_ISDIR(expected.st_mode):
                raise PermissionError("directory required")
            if sys.platform == "win32":
                _pin_windows(path, stack)
                actual = _check(path, device)
            else:
                fd = os.open(part or root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                             dir_fd=fd)
                stack.callback(os.close, fd)
                actual = os.fstat(fd)
            if not os.path.samestat(expected, actual):
                raise PermissionError("directory replaced")
        yield fd


def read_regular(root: Path, name: str) -> bytes:
    parts = components(name)
    path = checked(root, name)
    expected = path.lstat()
    if not stat.S_ISREG(expected.st_mode) or expected.st_nlink != 1:
        raise PermissionError("not a private regular file")
    with _parent(root, parts, False) as parent:
        if sys.platform == "win32":
            fd = os.open(path, os.O_RDONLY | os.O_BINARY)
        else:
            fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        with os.fdopen(fd, "rb") as f:
            actual = os.fstat(fd)
            if (not os.path.samestat(expected, actual) or actual.st_nlink != 1
                    or not os.path.samestat(checked(root, name).lstat(), actual)):
                raise PermissionError("file replaced")
            data = f.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise ValueError("checkpoint limit")
            end = os.fstat(fd)
            if (end.st_nlink != 1 or actual.st_mtime_ns != end.st_mtime_ns
                    or not os.path.samestat(checked(root, name).lstat(), end)
                    or len(data) != end.st_size):
                raise PermissionError("file changed")
            return data


@contextmanager
def staged_regular(root: Path, name: str, data: bytes) -> Iterator[None]:
    parts = components(name)
    with _parent(root, parts, True) as parent:
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        if sys.platform == "win32":
            fd = os.open(root / name, flags | os.O_BINARY, 0o600)
        else:
            fd = os.open(parts[-1], flags | os.O_NOFOLLOW, 0o600, dir_fd=parent)
        identity = os.fstat(fd)
        try:
            with os.fdopen(fd, "wb") as f:
                if not os.path.samestat(checked(root, name).lstat(), identity):
                    raise PermissionError("target replaced")
                f.write(data)
            yield
        except BaseException:
            # The transaction failed. Never remove an existing or substituted file.
            path = checked(root, name)
            current = path.lstat() if parent is None else os.stat(
                parts[-1], dir_fd=parent, follow_symlinks=False)
            if current.st_nlink == 1 and os.path.samestat(identity, current):
                if parent is None:
                    path.unlink()
                else:
                    os.unlink(parts[-1], dir_fd=parent)
            raise


def create_regular(root: Path, name: str, data: bytes) -> None:
    with staged_regular(root, name, data):
        pass
