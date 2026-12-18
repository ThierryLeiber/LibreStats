"""Scientific runtime detection and configuration."""
import site
import subprocess
import sys
import importlib
from pathlib import Path
from librestats.managed import python_abi, runtime_path, check_path, pending, apply_pending, machine


DEPENDENCIES = ("numpy", "scipy", "sklearn")
_RUNTIME_MODULES = (*DEPENDENCIES, "joblib", "threadpoolctl")
_configured_paths = set()


_error = None


def platform_label():
    name = {"darwin": "macOS", "win32": "Windows", "linux": "Linux"}.get(sys.platform, sys.platform)
    arch = machine()
    if sys.platform == "darwin":
        arch = {"arm64": "Apple Silicon (arm64)", "x86_64": "Intel (x86_64)"}.get(arch, arch)
    return f"{name} · {arch} · Python {sys.version_info.major}.{sys.version_info.minor}"


def configuration_error():
    return _error


def legacy_runtime(target):
    """Reuse a compatible TLStats installation without taking ownership."""
    if getattr(sys, "platform", None) != "win32" or target is None or target.exists() or pending(target).exists():
        return None
    old = target.parents[2] / "TLStats" / "runtime" / target.name
    try:
        check_path(old)
        marker = old / ".tlstats-managed"
        if (not marker.is_file() or marker.is_symlink() or pending(old).exists()
                or old.with_suffix(".lock").exists()
                or marker.read_text(encoding="ascii") != target.name):
            return None
        if all((old / name / "__init__.py").is_file() for name in DEPENDENCIES):
            return old
    except (OSError, RuntimeError, UnicodeError):
        return None


def configure():
    """Make an existing scientific runtime available."""
    global _error
    _error = None
    target = runtime_path()
    if target is None:
        return True
    try:
        check_path(target)
        if pending(target).exists():
            loaded = (getattr(sys.modules.get(name), "__file__", None) for name in _RUNTIME_MODULES)
            if any(path and Path(path).resolve().is_relative_to(target.resolve()) for path in loaded) or not apply_pending(target):
                _error = "Maintenance pending. Close LibreOffice and restart."
                return False
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        _error = str(exc)
        return False
    legacy = legacy_runtime(target)
    target = legacy or target
    if not target.is_dir():
        return True
    target = target.resolve()
    # Never mix already-loaded native libraries with a newly installed runtime.
    for name, module in tuple(sys.modules.items()):
        if name.split(".", 1)[0] in _RUNTIME_MODULES:
            origin = getattr(module, "__file__", None)
            if origin and not Path(origin).resolve().is_relative_to(target):
                return False
    path = str(target)
    if path not in _configured_paths or path not in sys.path:
        if not legacy:
            site.addsitedir(path)
        _configured_paths.add(path)
    sys.path[:] = [p for p in sys.path if p != path]
    sys.path.insert(0, path)
    importlib.invalidate_caches()
    return True


def dependency_status():
    """Check scientific dependencies and their versions."""
    configured = configure()
    results = {}

    for name in DEPENDENCIES:
        try:
            if not configured:
                raise RuntimeError(_error or "Close all LibreOffice processes and restart; mixed runtime detected.")
            module = importlib.import_module(name)
            results[name] = {
                "available": True,
                "version": getattr(module, "__version__", "unknown"),
                "error": None,
                "origin": getattr(module, "__file__", None),
            }
        except Exception as exc:
            results[name] = {
                "available": False,
                "version": None,
                "error": str(exc),
                "origin": getattr(sys.modules.get(name), "__file__", None),
            }

    return results


def dependencies_ready():
    """Return True when all scientific dependencies import."""
    return all(
        item["available"]
        for item in dependency_status().values()
    )
