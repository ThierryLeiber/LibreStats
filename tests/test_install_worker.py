"""Tests for the asynchronous installation worker."""

import pytest

from librestats import install_worker
from librestats.install_worker import InstallationWorker


@pytest.mark.parametrize("failure", [False, True])
def test_worker(monkeypatch, failure):

    def fake_install(program_dir, *, consent, progress):
        assert consent is True

        progress(5, "Checking prerequisites")
        progress(30, "Installing dependencies")

        if failure:
            raise RuntimeError("Simulated failure")

        progress(100, "Installation complete")

        return {"restart_required": True}

    monkeypatch.setattr(
        install_worker, "install_runtime", fake_install
    )

    worker = InstallationWorker()
    worker.start(consent=True)
    worker.thread.join(timeout=5)

    assert not worker.is_running()

    events = []

    while not worker.events.empty():
        events.append(worker.events.get_nowait())

    assert events[0] == (
        "progress", (5, "Checking prerequisites")
    )

    if failure:
        assert events[-1] == (
            "error", "Simulated failure"
        )
    else:
        assert events[-2] == (
            "progress", (100, "Installation complete")
        )
        assert events[-1] == (
            "success", {"restart_required": True}
        )


def test_worker_requires_consent():
    worker = InstallationWorker()

    with pytest.raises(RuntimeError, match="consent"):
        worker.start()

    assert worker.thread is None
    assert not worker.is_running()


@pytest.mark.parametrize("failure", [False, True])
def test_worker_notifications(monkeypatch, failure):
    notifications = []

    def fake_install(program_dir, *, consent, progress):
        progress(5, "Checking prerequisites")
        progress(30, "Installing dependencies")

        if failure:
            raise RuntimeError("Simulated failure")

        progress(100, "Installation complete")
        return {"restart_required": True}

    monkeypatch.setattr(
        install_worker, "install_runtime", fake_install
    )

    worker = InstallationWorker(
        on_event=lambda: notifications.append("event")
    )

    worker.start(consent=True)
    worker.thread.join(timeout=5)

    assert not worker.is_running()

    events = []

    while not worker.events.empty():
        events.append(worker.events.get_nowait())

    assert len(notifications) == len(events)
    assert len(events) == (3 if failure else 4)
    assert events[-1][0] == (
        "error" if failure else "success"
    )


def test_notification_failure_does_not_abort_installation(monkeypatch):
    def fake_install(program_dir, *, consent, progress):
        progress(30, "Installing")
        return {"restart_required": True}

    def broken_notification():
        raise RuntimeError("GUI unavailable")

    monkeypatch.setattr(install_worker, "install_runtime", fake_install)
    worker = InstallationWorker(on_event=broken_notification)
    worker.start(consent=True)
    worker.thread.join(timeout=5)
    assert not worker.is_running()
    assert worker.events.get_nowait()[0] == "progress"
    assert worker.events.get_nowait()[0] == "success"
