"""Tests for the scientific setup interface."""

import pytest

from librestats import installer
from librestats.modules import setup



@pytest.mark.parametrize("failure", [False, True])
def test_installation_result(monkeypatch, failure):
    monkeypatch.setattr(setup, 'tr', lambda fr, en: fr)
    messages = []

    monkeypatch.setattr(
        setup,
        "_message",
        lambda text, error=False:
            messages.append((str(text), error))
    )

    if failure:
        setup._installation_result(
            "error",
            "Simulated installation failure"
        )
    else:
        setup._installation_result(
            "success",
            {
                "target": "LibreStats/runtime/cp313-64",
                "validation": "Scientific smoke test: OK",
                "log_file": "LibreStats/logs/installation.log",
                "restart_required": True,
            }
        )

    assert len(messages) == 1

    text, error = messages[0]

    assert error is failure

    if failure:
        assert "Simulated installation failure" in text
    else:
        assert "Scientific smoke test: OK" in text
        assert "installation.log" in text
        assert "redémarrez" in text


@pytest.mark.parametrize(
    "accepted, consent, expected_calls",
    [
        (False, False, 0),
        (True, False, 0),
        (True, True, 1),
    ],
)
def test_setup_consent(
    monkeypatch, tmp_path,
    accepted, consent, expected_calls
):
    calls = []

    class FakeDialog:
        def execute(self):
            return int(accepted)

        def dispose(self):
            pass

    monkeypatch.setattr(setup.sys, "platform", "win32")

    monkeypatch.setattr(
        setup, "_doc", lambda: object()
    )

    monkeypatch.setattr(
        setup, "runtime_path",
        lambda: tmp_path / "runtime"
    )

    monkeypatch.setattr(
        setup, "dependency_status",
        lambda: {
            name: {
                "available": False,
                "version": None,
                "error": "Not installed",
            }
            for name in ("numpy", "scipy", "sklearn")
        }
    )

    monkeypatch.setattr(
        setup, "_make_dialog",
        lambda *args: (
            lambda *args, **kwargs: None,
            lambda: FakeDialog(),
        )
    )

    monkeypatch.setattr(
        setup, "confirm_installation",
        lambda doc: consent
    )

    monkeypatch.setattr(
        setup, "run_installation",
        lambda: calls.append("install")
    )

    def unexpected_error(text, error=False):
        pytest.fail(str(text))

    monkeypatch.setattr(
        setup, "_message", unexpected_error
    )

    setup.scientific_setup()

    assert len(calls) == expected_calls
