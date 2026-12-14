"""Regression tests for the alpha 2 packaging and setup boundaries."""
import importlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from types import ModuleType, SimpleNamespace
import zipfile

import pytest
from librestats import installer, runtime
from librestats.context import get_context, invoke
from librestats.modules import examples, setup

ROOT = Path(__file__).resolve().parents[1]


def test_callback_restores_macro_context(monkeypatch):
    # UNO is deliberately absent in the scientific CI environment.
    fake_helper = ModuleType("unohelper")
    fake_helper.Base = type("Base", (), {})
    fake_awt = ModuleType("com.sun.star.awt")
    fake_awt.XCallback = type("XCallback", (), {})
    for name, module in [("unohelper", fake_helper), ("com.sun.star.awt", fake_awt)]:
        monkeypatch.setitem(sys.modules, name, module)
    monkeypatch.delitem(sys.modules, "librestats.ui.async_bridge", raising=False)
    module = importlib.import_module("librestats.ui.async_bridge")
    calls = []
    service = SimpleNamespace(addCallback=lambda obj, data: calls.append((obj, data)))
    ctx = SimpleNamespace(getComponentContext=lambda: SimpleNamespace(
        ServiceManager=SimpleNamespace(createInstanceWithContext=lambda *a: service)))
    seen = []
    bridge = invoke(ctx, module.AsyncBridge, lambda: seen.append(get_context()))
    with pytest.raises(LookupError):
        get_context()
    bridge.schedule()
    assert calls == [(bridge, None)]
    bridge.notify(None)
    assert seen == [ctx]
    with pytest.raises(LookupError):
        get_context()
    bridge.close()
    bridge.notify(None)
    assert seen == [ctx]
    sys.modules.pop("librestats.ui.async_bridge", None)


@pytest.mark.parametrize("language", ["fr", "en"])
def test_setup_ready_never_installs_or_creates_sheets(monkeypatch, language):
    doc = object()  # deliberately no spreadsheet API
    controls = {}
    monkeypatch.setattr(setup, "_doc", lambda: doc)
    monkeypatch.setattr(setup, "tr", lambda fr, en: fr if language == "fr" else en)
    monkeypatch.setattr(setup, "runtime_path", lambda: None)
    monkeypatch.setattr(setup, "dependency_status", lambda: {
        n: {"available": True, "version": "test"} for n in runtime.DEPENDENCIES})
    def make_dialog(*args):
        def add(name, *args, **kwargs):
            controls[name] = kwargs
        return add, lambda: SimpleNamespace(execute=lambda: 1, dispose=lambda: None)
    monkeypatch.setattr(setup, "_make_dialog", make_dialog)
    monkeypatch.setattr(setup, "confirm_installation", lambda *_: pytest.fail("Unexpected consent"))
    monkeypatch.setattr(setup, "run_installation", lambda: pytest.fail("Unexpected install"))
    monkeypatch.setattr(setup, "_message", lambda *a: pytest.fail(str(a)))
    setup.scientific_setup()
    assert controls["install"]["Enabled"] is False
    assert controls["summary"]["Label"] == (
        "Aucune installation nécessaire." if language == "fr" else "No installation required.")


def test_example_only_creates_requested_sheet(monkeypatch):
    written = []
    sheet = SimpleNamespace(getCellRangeByName=lambda name: name)
    controller = SimpleNamespace(setActiveSheet=lambda s: None, select=lambda s: None)
    doc = SimpleNamespace(getSheets=lambda: SimpleNamespace(hasByName=lambda n: False),
                          getCurrentController=lambda: controller)
    monkeypatch.setattr(examples, "_doc", lambda: doc)
    monkeypatch.setattr(examples, "_write", lambda d, n, rows: written.append(n) or sheet)
    monkeypatch.setattr(examples, "_message", lambda *a: pytest.fail(str(a)))
    examples.exemple()
    assert written == ["LibreStats_Exemple"]


def test_explicit_interpreter_never_falls_back(monkeypatch, tmp_path):
    monkeypatch.setattr(installer.sys, "platform", "win32")
    candidate = tmp_path / "python.exe"
    assert installer.find_libreoffice_python(tmp_path) is None
    candidate.touch()
    assert installer.find_libreoffice_python(tmp_path) == candidate


def test_smoke_test_rejects_empty_staging(tmp_path):
    with pytest.raises(RuntimeError, match="Scientific smoke test failed"):
        installer.smoke_test(sys.executable, tmp_path)


def test_oxt_has_no_experimental_commands(tmp_path):
    spec = importlib.util.spec_from_file_location("librestats_build_test", ROOT / "tools/build.py")
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    oxt = build.build(tmp_path / "LibreStats.oxt")
    with zipfile.ZipFile(oxt) as archive:
        assert archive.testzip() is None
        menu = archive.read("Addons.xcu").decode()
        assert "demo_progress" not in menu
        assert "Simulation" not in menu
        assert "scientific_setup" in menu
        prefix = "Scripts/python/pythonpath/librestats/"
        registry = json.loads(archive.read(prefix + "registry.json"))
        assert not any(c["id"] == "parametres" for g in registry for c in g["commands"])
        for path in archive.namelist():
            if path.endswith(".py"):
                source = archive.read(path)
                compile(source, path, "exec")
                assert b"LibreStats_Parametres" not in source


def test_setup_imports_without_scientific_dependencies():
    # -S disables the normal site-packages search path; no pip/network.
    code = ("import sys; sys.path.insert(0, sys.argv[1]); "
            "from librestats.modules import setup, examples; "
            "from librestats.registry import GROUPS; "
            "assert 'numpy' not in sys.modules")
    subprocess.run([sys.executable, "-I", "-S", "-c", code, str(ROOT / "src")],
                   check=True, timeout=30)
