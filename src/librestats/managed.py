"""Per-user runtime locations and deferred maintenance. No UNO or network."""
from contextlib import contextmanager
import os
from pathlib import Path
import platform
import shutil
import stat
import struct
import sys
import uuid


def machine():
    name = platform.machine().lower()
    return {"aarch64": "arm64", "amd64": "x86_64"}.get(name, name)


def python_abi():
    return f"{sys.implementation.cache_tag.replace('cpython-', 'cp')}{getattr(sys, 'abiflags', '')}-{struct.calcsize('P') * 8}"


def runtime_path():
    """Use the architecture of the running interpreter, including under Rosetta."""
    abi = python_abi()
    arch = machine()
    if sys.platform == "win32":
        root = Path(os.environ.get("LOCALAPPDATA", ""))
        if arch == "x86_64":  # Preserve earlier Windows installations.
            arch = ""
    elif sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support"
    elif sys.platform == "linux":
        root = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    else:
        return None
    if not root.is_absolute():
        return None
    return root / "LibreStats" / "runtime" / (abi + ("-" + arch if arch else ""))


def check_path(path):
    for item in (path, path.parent, path.parent.parent):
        try:
            meta = item.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(meta.st_mode) or getattr(meta, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise RuntimeError(f"Redirected directory refused: {item}")
        if not stat.S_ISDIR(meta.st_mode):
            raise RuntimeError(f"Not a directory: {item}")


@contextmanager
def locked(target):
    check_path(target)
    lock = target.with_name(target.name + ".lock")
    try:
        lock.mkdir(mode=0o700)
    except FileExistsError as exc:
        raise RuntimeError("Another installation is running or a previous operation was interrupted.") from exc
    try:
        yield
    finally:
        lock.rmdir()


MARKER = ".librestats-managed"
REQUEST = ".librestats-request"


def pending(target):
    return target.with_name(target.name + ".pending")


def check_owned(target):
    check_path(target)
    if target != runtime_path() or not target.is_dir():
        raise RuntimeError("Unexpected runtime path.")
    marker = target / MARKER
    if marker.is_file() and not marker.is_symlink() and marker.read_text() == target.name:
        return
    # The alpha 2/3 Windows installer predates markers.
    if sys.platform == "win32" and target.name == python_abi() and all(
            (target / name / "__init__.py").is_file() for name in ("numpy", "scipy", "sklearn")):
        return
    raise RuntimeError("Not a LibreStats-managed installation.")


def queue_change(target, stage, action):
    """Caller holds the runtime lock. Publish a complete request atomically."""
    check_owned(target)
    if pending(target).exists() or pending(target).is_symlink():
        raise RuntimeError("Maintenance already pending.")
    meta = target.stat()
    (stage / REQUEST).write_text(f"{action} {os.getpid()} {meta.st_dev} {meta.st_ino}", encoding="ascii")
    stage.rename(pending(target))


def request_removal(target, *, consent=False):
    import tempfile
    if consent is not True:
        raise RuntimeError("Explicit consent required.")
    check_owned(target)
    with locked(target), tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / "remove"
        stage.mkdir()
        queue_change(target, stage, "remove")


def _still_running(pid):
    """The requester may still be using an extension in another profile."""
    if pid <= 0 or pid > 0x7fffffff:
        raise RuntimeError("Invalid process ID.")
    if pid == os.getpid():
        return True
    if os.name == "nt":
        import csv
        import subprocess
        cmd = Path(os.environ["SystemRoot"]) / "System32" / "tasklist.exe"
        result = subprocess.run([str(cmd), "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
                                text=True, errors="replace", capture_output=True,
                                check=True, timeout=15, creationflags=subprocess.CREATE_NO_WINDOW)
        return any(len(row) > 1 and row[1] == str(pid) for row in csv.reader(result.stdout.splitlines()))
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def apply_pending(target):
    """Never move libraries already in use by the requesting Calc process."""
    request = pending(target)
    if not request.exists():
        return True
    with locked(target):
        check_owned(target)
        check_path(request)
        action, owner, device, inode = (request / REQUEST).read_text(encoding="ascii").split()
        if _still_running(int(owner)):
            return False
        meta = target.stat()
        if (str(meta.st_dev), str(meta.st_ino)) != (device, inode):
            raise RuntimeError("The runtime has changed since confirmation.")
        if action not in ("repair", "remove"):
            raise RuntimeError("Unknown maintenance request.")
        if action == "repair" and (request / MARKER).read_text() != target.name:
            raise RuntimeError("Invalid replacement runtime.")
        retired = target.with_name(target.name + "-retired-" + uuid.uuid4().hex)
        target.rename(retired)
        try:
            if action == "repair":
                request.rename(target)
            else:
                (request / REQUEST).unlink()
                request.rmdir()
        except Exception:
            retired.rename(target)
            raise
        if action == "remove":
            shutil.rmtree(retired)
        else:
            (target / REQUEST).unlink()
    return True
