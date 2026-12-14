"""Scientific dependency installer for LibreStats."""
import os
import sys
from librestats import managed
from pathlib import Path


def find_libreoffice_python(program_dir=None):
    """Locate the Python interpreter bundled with LibreOffice."""
    if sys.platform == "darwin":
        if program_dir is None:
            return None
        here = Path(program_dir)
        contents = next((p for p in (here, *here.parents) if p.name == "Contents"), None)
        if contents is None:
            return None
        candidates = [contents / folder / name for folder in ("Resources", "MacOS")
                      for name in ("python", "python3")]
        candidates.append(contents / "Frameworks/LibreOfficePython.framework/Versions/Current/bin/python3")
        return next((p for p in candidates if p.is_file() and os.access(p, os.X_OK)), None)
    if sys.platform == "linux":
        names = ("python", "python3")
        candidates = [Path(program_dir) / name for name in names] if program_dir else []
        version = f"python{sys.version_info.major}.{sys.version_info.minor}"
        candidates.extend([Path(sys.base_prefix) / "bin" / version, Path("/usr/bin") / version])
        return next((p for p in candidates if p.is_file() and os.access(p, os.X_OK)), None)
    if sys.platform != "win32":
        return None

    candidates = []

    if program_dir is not None:
        # An explicit UNO-derived path is authoritative; never silently
        # select a different installation.
        candidate = Path(program_dir) / "python.exe"
        return candidate if candidate.is_file() else None

    if sys.executable:
        candidates.append(
            Path(sys.executable).parent / "python.exe"
        )

    for variable in ("ProgramFiles", "ProgramFiles(x86)"):
        root = os.environ.get(variable)
        if root:
            candidates.append(
                Path(root) / "LibreOffice" / "program" / "python.exe"
            )

    for candidate in candidates:
        if candidate.is_file():
            return candidate

    return None


def verify_python(executable):
    """Check that the external interpreter matches the current ABI."""
    import subprocess
    import sysconfig
    from librestats.runtime import python_abi

    if executable is None:
        raise RuntimeError("LibreOffice Python interpreter not found.")

    command = [
        str(executable), "-I", "-c",
        "import sys, struct, sysconfig, platform; "
        "print('cp%d%d%s-%d' % (*sys.version_info[:2], getattr(sys,'abiflags',''), struct.calcsize('P')*8)); "
        "print(sysconfig.get_platform()); print(platform.machine().lower()); print(sys.implementation.name)",
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=True,
        timeout=30,
    )

    detected, platform, machine, impl = result.stdout.strip().splitlines()
    arch = {"aarch64": "arm64", "amd64": "x86_64"}.get(machine, machine)
    if impl != "cpython" or arch != managed.machine():
        raise RuntimeError(f"Incompatible Python architecture: {machine}.")
    expected = python_abi()
    if platform != sysconfig.get_platform():
        raise RuntimeError(f"Incompatible Python platform: {platform}.")

    if detected != expected:
        raise RuntimeError(
            f"Incompatible Python: {detected}; expected {expected}."
        )

    return detected


def smoke_test(executable, target=None):
    """Validate scientific dependencies in a separate process."""
    import subprocess

    command = [str(executable), "-I", "-X", "utf8"]
    if target is not None:
        command.append("-S")
    command.append(str(Path(__file__).with_name("scientific_check.py")))
    if target is not None:
        command.append(str(target))

    result = subprocess.run(
        command,
        capture_output=True,
        text=True, encoding="utf-8",
        errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
        timeout=120,
    )

    if result.returncode:
        raise RuntimeError("Scientific smoke test failed:\n" + result.stdout + "\n" + result.stderr)
    return result.stdout.strip()


def prepare_installation(program_dir=None, *, repair=False):
    """Check installation prerequisites without modifying files."""
    from librestats.runtime import runtime_path

    if sys.platform not in ("win32", "linux", "darwin"):
        raise RuntimeError("Unsupported operating system.")
    if sys.version_info < (3, 10):
        raise RuntimeError("LibreOffice with Python 3.10 or later is required.")

    target = runtime_path()

    if target is None:
        raise RuntimeError("Runtime directory unavailable.")

    managed.check_path(target)
    if managed.pending(target).exists():
        raise RuntimeError("Maintenance pending. Restart LibreOffice.")
    if repair:
        managed.check_owned(target)
    elif target.exists():
        raise RuntimeError(
            f"Runtime already exists: {target}. "
            "No existing files will be replaced."
        )

    executable = find_libreoffice_python(program_dir)
    abi = verify_python(executable)

    if not abi.endswith("-64"):
        raise RuntimeError("A 64-bit Python is required.")

    return executable, target


# Verify the bootstrap wheel before running any code from it.
PIP_URL = ("https://files.pythonhosted.org/packages/44/3c/"
           "d717024885424591d5376220b5e836c2d5293ce2011523c9de23ff7bf068/"
           "pip-25.3-py3-none-any.whl")
PIP_SHA256 = "9655943313a94722b7774661c21049070f6bbb0a1516bf02f7c8d5d9201514cd"

REQUIREMENTS = (
    "numpy>=1.26",
    "scipy>=1.11",
    "scikit-learn>=1.3",
)


def download_pip(directory):
    """Download standalone pip into a temporary directory."""
    from urllib.request import urlopen
    import hashlib
    import ssl

    destination = Path(directory) / "pip.whl"
    context = ssl.create_default_context()
    if sys.platform == "darwin" and Path("/etc/ssl/cert.pem").is_file():
        context.load_verify_locations("/etc/ssl/cert.pem")
    try:
        with urlopen(PIP_URL, timeout=60, context=context) as response:
            data = response.read(4 * 1024 * 1024)
        if hashlib.sha256(data).hexdigest() != PIP_SHA256:
            raise RuntimeError("Invalid pip SHA-256 checksum.")
        with destination.open("xb") as output:
            output.write(data)
    except Exception as exc:
        raise RuntimeError(f"Unable to download pip: {exc}") from exc

    return destination


def install_packages(executable, pip_file, target):
    """Install scientific packages into a staging directory."""
    import subprocess

    target = Path(target)

    if target.exists():
        raise RuntimeError(
            f"Installation target already exists: {target}"
        )

    command = [
        str(executable),
        "-I",
        "-c",
        "import sys,runpy; sys.path.insert(0,sys.argv.pop(1)); runpy.run_module('pip',run_name='__main__')",
        str(pip_file),
        "--isolated",
        "install",
        "--disable-pip-version-check",
        "--no-input",
        "--ignore-installed",
        "--no-compile",
        "--no-cache-dir",
        "--index-url",
        "https://pypi.org/simple",
        "--only-binary=:all:",
        "--target",
        str(target),
        *REQUIREMENTS,
    ]

    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith("PIP_")}
    env["PIP_CONFIG_FILE"] = os.devnull
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        env=env,
        timeout=1200,
    )

    if result.returncode != 0:
        raise RuntimeError(
            "Scientific dependency installation failed.\n"
            + result.stdout
            + "\n"
            + result.stderr
        )

    return result.stdout.strip()


def _install_runtime(program_dir=None, *, consent=False, progress=None, repair=False):
    """Install and validate an isolated scientific runtime."""
    import tempfile

    if consent is not True:
        raise RuntimeError("Explicit user consent is required.")

    notify = progress if progress is not None else lambda value, message: None

    notify(5, "Checking installation prerequisites")
    executable, target = (prepare_installation(program_dir, repair=True)
                          if repair else prepare_installation(program_dir))
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with managed.locked(target):
        if repair:
            managed.check_owned(target)
        elif target.exists():
            raise RuntimeError("Runtime already exists.")
        if managed.pending(target).exists():
            raise RuntimeError("Maintenance pending.")

        with tempfile.TemporaryDirectory(
            prefix="librestats-install-",
            dir=target.parent,
        ) as temporary:

            stage = Path(temporary)
            packages = stage / "packages"

            notify(15, "Downloading pip")
            pip_file = download_pip(stage)

            notify(30, "Installing scientific dependencies")
            installation_log = install_packages(
                executable, pip_file, packages
            )

            notify(80, "Validating scientific dependencies")
            validation_log = smoke_test(
                executable, packages
            )

            notify(95, "Activating scientific runtime")
            (packages / managed.MARKER).write_text(target.name, encoding="ascii")
            if repair:
                managed.queue_change(target, packages, "repair")
            elif target.exists() or target.is_symlink():
                raise RuntimeError("Runtime already exists. No existing files will be replaced.")
            else:
                packages.rename(target)

    return {
        "target": str(target),
        "installation": installation_log,
        "validation": validation_log,
        "restart_required": True,
    }


def install_runtime(program_dir=None, *, consent=False, progress=None, repair=False):
    """Run the installer and retain a diagnostic log."""
    from datetime import datetime, timezone
    from uuid import uuid4
    from librestats.runtime import runtime_path
    import traceback

    if consent is not True:
        raise RuntimeError("Explicit user consent is required.")

    target = runtime_path()

    if target is None:
        return _install_runtime(program_dir, consent=True, progress=progress, repair=repair)

    managed.check_path(target)
    logs = target.parent.parent / "logs"
    managed.check_path(logs)
    logs.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc)
    log_file = logs / (
        "installation-"
        + timestamp.strftime("%Y%m%d-%H%M%S")
        + "-"
        + uuid4().hex[:8]
        + ".log"
    )

    with log_file.open("x", encoding="utf-8") as log:
        log.write(f"LibreStats installation: {timestamp.isoformat()}\n")
        log.write(f"Runtime: {target}\n\n")
        log.flush()

        def notify(value, message):
            log.write(f"[{value}%] {message}\n")
            log.flush()
            if progress is not None:
                progress(value, message)

        try:
            result = _install_runtime(
                program_dir, consent=True, progress=notify, repair=repair
            )
        except Exception as exc:
            log.write(traceback.format_exc())
            raise RuntimeError(f"{exc}\nInstallation log: {log_file}") from exc

        log.write(result["installation"] + "\n\n")
        log.write(result["validation"] + "\n")
        log.write("\nInstallation successful.\n")

    result["log_file"] = str(log_file)
    if progress is not None:
        progress(100, "Installation complete")
    return result
