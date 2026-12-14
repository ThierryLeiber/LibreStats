"""Cross-platform integration boundaries. All downloads here are simulated."""
import io
from pathlib import Path
import subprocess
import sys
import sysconfig
from types import SimpleNamespace
import urllib.request

import pytest

from librestats import installer, managed, runtime
from librestats.modules import setup
from librestats.scientific_check import validate


@pytest.mark.parametrize("system,arch,folder,suffix", [
    ("linux", "AMD64", "data", "-x86_64"),
    ("linux", "aarch64", "data", "-arm64"),
    ("darwin", "arm64", "Library/Application Support", "-arm64"),
    ("darwin", "x86_64", "Library/Application Support", "-x86_64"),
    ("win32", "AMD64", "Local", ""),
    ("win32", "ARM64", "Local", "-arm64"),
])
def test_native_user_directory(monkeypatch, tmp_path, system, arch, folder, suffix):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr(managed.platform, "machine", lambda: arch)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setattr(sys, "platform", system)
    root = tmp_path / folder / "LibreStats" / "runtime"
    assert runtime.runtime_path() == root / (managed.python_abi() + suffix)
    assert not root.exists()


@pytest.mark.parametrize("system,folder", [("darwin", "Resources"), ("darwin", "MacOS"),
                                           ("linux", "program")])
def test_find_office_interpreter(monkeypatch, tmp_path, system, folder):
    contents = tmp_path / "LibreOffice test.app" / "Contents"
    program = contents / ("MacOS" if system == "darwin" else "program")
    exe = contents / folder / "python"
    exe.parent.mkdir(parents=True)
    exe.touch(mode=0o755)
    monkeypatch.setattr(sys, "platform", system)
    assert installer.find_libreoffice_python(program) == exe


def test_mac_never_falls_back_to_unrelated_python(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "platform", "darwin")
    assert installer.find_libreoffice_python(tmp_path) is None
    assert installer.find_libreoffice_python(tmp_path / "Contents" / "MacOS") is None


def test_architecture_must_match_even_with_same_abi(monkeypatch):
    stdout = "\n".join([managed.python_abi(), sysconfig.get_platform(), "wrongcpu", "cpython"])
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: SimpleNamespace(stdout=stdout))
    with pytest.raises(RuntimeError, match="architecture"):
        installer.verify_python(sys.executable)


def test_corrupt_bootstrap_is_never_executed(monkeypatch, tmp_path):
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b"corrupt"))
    with pytest.raises(RuntimeError, match="checksum"):
        installer.download_pip(tmp_path)
    assert not list(tmp_path.iterdir())


def test_calculations_check_known_answers(monkeypatch):
    from sklearn.cluster import KMeans
    assert "Ward OK · K-means OK" in validate()
    monkeypatch.setattr(KMeans, "fit", lambda *a: SimpleNamespace(labels_=[0, 0, 1], inertia_=2))
    with pytest.raises(RuntimeError, match="Unexpected result"):
        validate()


@pytest.fixture
def owned(tmp_path, monkeypatch):
    target = tmp_path / "LibreStats/runtime/test-abi"
    target.mkdir(parents=True)
    (target / managed.MARKER).write_text(target.name)
    (target / "original").write_text("keep")
    for module in (managed, runtime, setup):
        monkeypatch.setattr(module, "runtime_path", lambda: target)
    return target


def new_process(monkeypatch):
    monkeypatch.setattr(managed, "_still_running", lambda pid: False)


def test_remove_after_restart_only(monkeypatch, owned):
    system = owned.parent.parent / "system"
    system.write_text("unchanged")
    with pytest.raises(RuntimeError, match="consent"):
        managed.request_removal(owned)
    managed.request_removal(owned, consent=True)
    assert not managed.apply_pending(owned)
    assert (owned / "original").exists()
    with pytest.raises(RuntimeError, match="pending"):
        managed.request_removal(owned, consent=True)
    new_process(monkeypatch)
    assert managed.apply_pending(owned)
    assert not owned.exists()
    assert not managed.pending(owned).exists()
    assert system.read_text() == "unchanged"


def test_reject_foreign_directory(owned):
    (owned / managed.MARKER).unlink()
    with pytest.raises(RuntimeError, match="managed"):
        managed.request_removal(owned, consent=True)
    assert (owned / "original").is_file()


def test_refuse_replaced_target(monkeypatch, owned):
    managed.request_removal(owned, consent=True)
    owned.rename(owned.with_name("old"))
    owned.mkdir()
    (owned / managed.MARKER).write_text(owned.name)
    new_process(monkeypatch)
    with pytest.raises(RuntimeError, match="changed"):
        managed.apply_pending(owned)
    assert owned.is_dir()


def test_refuse_redirected_directory(owned):
    original = owned.with_name("actual")
    owned.rename(original)
    try:
        owned.symlink_to(original, target_is_directory=True)
    except OSError:
        pytest.skip("This Windows account cannot create symbolic links.")
    with pytest.raises(RuntimeError, match="Redirected"):
        managed.request_removal(owned, consent=True)
    assert (original / "original").exists()


@pytest.mark.parametrize("success", [True, False])
def test_repair_validates_first_and_keeps_backup(monkeypatch, owned, success):
    monkeypatch.setattr(installer, "find_libreoffice_python", lambda *a: sys.executable)
    monkeypatch.setattr(installer, "download_pip", lambda path: path / "pip.whl")

    def install(exe, pip, dest):
        dest.mkdir()
        (dest / "new").write_text("new files")
        return "Installed"

    def verify(*a):
        if not success:
            raise RuntimeError("Bad calculation")
        return "ok"

    monkeypatch.setattr(installer, "install_packages", install)
    monkeypatch.setattr(installer, "smoke_test", verify)
    if not success:
        with pytest.raises(RuntimeError, match="Bad calculation"):
            installer.install_runtime(consent=True, repair=True)
        assert not managed.pending(owned).exists()
        assert (owned / "original").is_file()
        return
    installer.install_runtime(consent=True, repair=True)
    assert (owned / "original").is_file()
    assert not managed.apply_pending(owned)
    new_process(monkeypatch)
    assert managed.apply_pending(owned)
    assert (owned / "new").is_file()
    backup, = owned.parent.glob("*-retired-*")
    assert (backup / "original").read_text() == "keep"
    assert not managed.pending(owned).exists()


@pytest.mark.parametrize("system", ["linux", "darwin", "win32"])
def test_wizard_requires_confirmation_everywhere(monkeypatch, tmp_path, system):
    controls = {}
    calls = []
    monkeypatch.setattr(sys, "platform", system)
    monkeypatch.setattr(setup, "_doc", object)
    monkeypatch.setattr(setup, "runtime_path", lambda: tmp_path / "new")
    monkeypatch.setattr(setup, "dependency_status", lambda: {
        name: {"available": name != "sklearn", "version": "1"} for name in runtime.DEPENDENCIES})
    monkeypatch.setattr(setup, "configuration_error", lambda: None)
    monkeypatch.setattr(setup, "_message", lambda *a: pytest.fail(str(a)))

    def dialog(*args):
        def add(key, *args, **kwargs):
            controls[key] = kwargs
        return add, lambda: SimpleNamespace(execute=lambda: 1, dispose=lambda: None)

    monkeypatch.setattr(setup, "_make_dialog", dialog)
    monkeypatch.setattr(setup, "run_installation", lambda: calls.append("install"))
    for accepted in (False, True):
        monkeypatch.setattr(setup, "confirm_installation", lambda doc: accepted)
        setup.scientific_setup()
        assert controls["install"]["Enabled"]
        assert bool(calls) is accepted
