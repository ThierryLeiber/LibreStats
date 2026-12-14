"""Safety tests for the scientific dependency installer."""

import pytest
from librestats import installer, runtime


@pytest.fixture(autouse=True)
def isolate_real_runtime(monkeypatch):
    """Never write logs into the actual Windows user profile in tests."""
    monkeypatch.setattr(runtime, "runtime_path", lambda: None)


def test_consent_required(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Installation started without consent.")

    monkeypatch.setattr(
        installer, "prepare_installation", forbidden
    )

    with pytest.raises(RuntimeError, match="consent"):
        installer.install_runtime()


def test_unsupported_platform(monkeypatch):
    monkeypatch.setattr(installer.sys, "platform", "unsupported")

    with pytest.raises(RuntimeError, match="Unsupported operating system"):
        installer.prepare_installation()


def test_existing_runtime_preserved(monkeypatch, tmp_path):
    target = tmp_path / "runtime"
    target.mkdir()

    marker = target / "existing.txt"
    marker.write_text("Preserve me")

    monkeypatch.setattr(installer.sys, "platform", "win32")
    monkeypatch.setattr(runtime, "runtime_path", lambda: target)

    with pytest.raises(RuntimeError, match="already exists"):
        installer.prepare_installation()

    assert marker.read_text() == "Preserve me"


def test_missing_interpreter():
    with pytest.raises(RuntimeError, match="not found"):
        installer.verify_python(None)


def test_current_python_abi():
    import sys

    assert (
        installer.verify_python(sys.executable)
        == runtime.python_abi()
    )


@pytest.mark.parametrize(
    "failure",
    [None, "download", "validation"]
)
def test_installation_transaction(
    monkeypatch, tmp_path, failure
):
    target = tmp_path / "runtime"

    monkeypatch.setattr(
        installer,
        "prepare_installation",
        lambda *args: ("python.exe", target)
    )

    def fake_download(directory):
        pip_file = directory / "pip.pyz"
        pip_file.write_text("Simulated download")

        if failure == "download":
            raise RuntimeError("Download failed")

        return pip_file

    def fake_install(executable, pip_file, packages):
        packages.mkdir()
        (packages / "marker.txt").write_text("Installed")
        return "Installation OK"

    def fake_validation(executable, packages):
        if failure == "validation":
            raise RuntimeError("Validation failed")

        return "Scientific smoke test: OK"

    monkeypatch.setattr(
        installer, "download_pip", fake_download
    )
    monkeypatch.setattr(
        installer, "install_packages", fake_install
    )
    monkeypatch.setattr(
        installer, "smoke_test", fake_validation
    )

    if failure is None:
        result = installer.install_runtime(consent=True)

        assert target.is_dir()
        assert (target / "marker.txt").is_file()
        assert result["restart_required"] is True

    else:
        with pytest.raises(RuntimeError, match="failed"):
            installer.install_runtime(consent=True)

        assert not target.exists()

    assert not list(tmp_path.glob("librestats-install-*"))


def test_concurrent_installation(monkeypatch, tmp_path):
    target = tmp_path / "runtime"
    lock = tmp_path / "runtime.lock"
    lock.mkdir()

    monkeypatch.setattr(
        installer,
        "prepare_installation",
        lambda *args: ("python.exe", target)
    )

    def forbidden(*args):
        pytest.fail("Concurrent installation started.")

    monkeypatch.setattr(
        installer, "download_pip", forbidden
    )

    with pytest.raises(RuntimeError, match="Another installation"):
        installer.install_runtime(consent=True)

    assert lock.is_dir()
    assert not target.exists()


def test_lock_removed_after_failure(monkeypatch, tmp_path):
    target = tmp_path / "runtime"
    lock = tmp_path / "runtime.lock"

    monkeypatch.setattr(
        installer,
        "prepare_installation",
        lambda *args: ("python.exe", target)
    )

    def fake_download(directory):
        assert lock.is_dir()
        raise RuntimeError("Simulated failure")

    monkeypatch.setattr(
        installer, "download_pip", fake_download
    )

    with pytest.raises(RuntimeError, match="Simulated failure"):
        installer.install_runtime(consent=True)

    assert not lock.exists()
    assert not target.exists()


@pytest.mark.parametrize("failure", [False, True])
def test_installation_logging(monkeypatch, tmp_path, failure):
    target = tmp_path / "LibreStats" / "runtime" / "cp313-64"

    monkeypatch.setattr(
        runtime, "runtime_path", lambda: target
    )

    def fake_install(*args, **kwargs):
        if failure:
            raise RuntimeError("Simulated installation failure")

        return {
            "target": str(target),
            "installation": "Packages installed",
            "validation": "Scientific smoke test: OK",
            "restart_required": True,
        }

    monkeypatch.setattr(
        installer, "_install_runtime", fake_install
    )

    if failure:
        with pytest.raises(RuntimeError, match="Simulated"):
            installer.install_runtime(consent=True)
    else:
        result = installer.install_runtime(consent=True)
        assert result["restart_required"] is True

    logs = list(
        (tmp_path / "LibreStats" / "logs").glob("*.log")
    )

    assert len(logs) == 1

    content = logs[0].read_text(encoding="utf-8")

    assert str(target) in content

    if failure:
        assert "Simulated installation failure" in content
    else:
        assert "Installation successful" in content
        assert "Scientific smoke test: OK" in content
        assert result["log_file"] == str(logs[0])


@pytest.mark.parametrize("failure", [False, True])
def test_installation_progress(monkeypatch, tmp_path, failure):
    target = tmp_path / "LibreStats" / "runtime" / "cp313-64"
    events = []

    monkeypatch.setattr(
        runtime, "runtime_path", lambda: target
    )

    monkeypatch.setattr(
        installer, "prepare_installation",
        lambda *args: ("python.exe", target)
    )

    def fake_download(directory):
        pip_file = directory / "pip.pyz"
        pip_file.write_text("Simulated download")
        return pip_file

    def fake_install(executable, pip_file, packages):
        packages.mkdir()
        return "Installation OK"

    def fake_validation(executable, packages):
        if failure:
            raise RuntimeError("Validation failed")
        return "Scientific smoke test: OK"

    monkeypatch.setattr(
        installer, "download_pip", fake_download
    )
    monkeypatch.setattr(
        installer, "install_packages", fake_install
    )
    monkeypatch.setattr(
        installer, "smoke_test", fake_validation
    )

    def progress(value, message):
        events.append((value, message))

    if failure:
        with pytest.raises(RuntimeError, match="Validation failed"):
            installer.install_runtime(
                consent=True, progress=progress
            )

        assert [v for v, m in events] == [5, 15, 30, 80]
        assert not target.exists()

    else:
        installer.install_runtime(
            consent=True, progress=progress
        )

        assert [v for v, m in events] == [
            5, 15, 30, 80, 95, 100
        ]
        assert target.is_dir()
