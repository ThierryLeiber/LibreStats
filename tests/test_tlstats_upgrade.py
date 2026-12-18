from librestats import runtime


def test_legacy_windows(tmp_path, monkeypatch):
    target = tmp_path / "LibreStats/runtime/cp312-64"
    old = tmp_path / "TLStats/runtime/cp312-64"
    for package in runtime.DEPENDENCIES:
        (old / package).mkdir(parents=True)
        (old / package / "__init__.py").touch()
    monkeypatch.setattr(runtime.sys, "platform", "win32")
    assert runtime.legacy_runtime(target) is None
    marker = old / ".tlstats-managed"
    marker.write_text("cp311-64")
    assert runtime.legacy_runtime(target) is None
    marker.write_text(target.name)
    assert runtime.legacy_runtime(target) == old
    target.mkdir(parents=True)
    assert runtime.legacy_runtime(target) is None
    assert marker.read_text() == target.name
