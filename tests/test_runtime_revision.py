"""Regression and offline maintenance safety tests; no network or UNO required."""
from types import SimpleNamespace
from threading import Event

import pytest
from librestats import runtime, registry, install_worker, runtime_maintenance as maintenance


def test_runtime_readded_on_each_command_after_path_reset(monkeypatch, tmp_path):
    target = tmp_path / 'runtime'
    target.mkdir()
    fake_sys = SimpleNamespace(modules={}, path=['original'])
    calls = []
    monkeypatch.setattr(runtime, 'sys', fake_sys)
    monkeypatch.setattr(runtime, 'runtime_path', lambda: target)
    monkeypatch.setattr(runtime, '_configured_paths', set())
    monkeypatch.setattr(runtime.site, 'addsitedir', lambda p: calls.append(p))
    assert runtime.configure()
    assert fake_sys.path[0] == str(target)
    assert runtime.configure()
    assert len(calls) == 1
    fake_sys.path[:] = ['original']
    assert runtime.configure()
    assert fake_sys.path[0] == str(target)
    assert len(calls) == 2


def test_runtime_refuses_mixed_native_modules(monkeypatch, tmp_path):
    target = tmp_path / 'runtime'
    target.mkdir()
    foreign = SimpleNamespace(__file__=str(tmp_path / 'system' / 'numpy' / '__init__.py'))
    fake_sys = SimpleNamespace(modules={'numpy': foreign}, path=['original'])
    monkeypatch.setattr(runtime, 'sys', fake_sys)
    monkeypatch.setattr(runtime, 'runtime_path', lambda: target)
    assert runtime.configure() is False
    assert fake_sys.path == ['original']
    assert all(not x['available'] for x in runtime.dependency_status().values())


def test_dispatch_configures_before_module_import(monkeypatch):
    seen = []
    monkeypatch.setattr(registry, 'configure', lambda: seen.append('configure') or True)
    def fake_import(name):
        seen.append('import')
        return SimpleNamespace(diagnostic=lambda: seen.append('command'))
    monkeypatch.setattr(registry, 'import_module', fake_import)
    registry.dispatch(object(), 'diagnostic')
    assert seen == ['configure', 'import', 'command']


def test_activity_heartbeat_and_terminal_order(monkeypatch):
    activity = Event()
    monkeypatch.setattr(install_worker, 'HEARTBEAT_SECONDS', .01)
    def fake_install(program_dir, *, consent, progress):
        progress(30, 'Installing')
        assert activity.wait(3)
        return {'restart_required': True}
    def notify():
        with worker.events.mutex:
            if any(e[0] == 'activity' for e in worker.events.queue):
                activity.set()
    monkeypatch.setattr(install_worker, 'install_runtime', fake_install)
    worker = install_worker.InstallationWorker(on_event=notify)
    worker.start(consent=True)
    worker.thread.join(5)
    assert not worker.is_running()
    events = list(worker.events.queue)
    assert events[0][0] == 'progress'
    assert any(e[0] == 'activity' for e in events)
    assert events[-1][0] == 'success'


@pytest.fixture
def isolated_runtime(monkeypatch, tmp_path):
    target = tmp_path / 'LibreStats' / 'runtime' / 'cp313-64'
    target.mkdir(parents=True)
    (target / 'library.txt').write_text('dedicated')
    other = target.parent / 'cp312-64'
    other.mkdir()
    (other / 'keep.txt').write_text('other ABI')
    monkeypatch.setattr(maintenance, 'current_target', lambda: target)
    monkeypatch.setattr(maintenance, 'ensure_closed', lambda: None)
    return target, other


@pytest.mark.parametrize('action', ['repair', 'remove'])
def test_maintenance_only_touches_dedicated_runtime(isolated_runtime, action):
    target, other = isolated_runtime
    backup = maintenance.retire_runtime(target, action=action, consent=True)
    assert not target.exists()
    assert (other / 'keep.txt').read_text() == 'other ABI'
    assert not target.with_name(target.name + '.lock').exists()
    if action == 'repair':
        assert (backup / 'library.txt').read_text() == 'dedicated'
    else:
        assert backup is None
        assert not list(target.parent.glob('*-retired-*'))


def test_maintenance_refuses_without_consent_or_wrong_path(isolated_runtime):
    target, other = isolated_runtime
    with pytest.raises(RuntimeError, match='consent'):
        maintenance.retire_runtime(target, action='remove')
    with pytest.raises(RuntimeError, match='Unexpected'):
        maintenance.retire_runtime(other, action='remove', consent=True)
    assert (target / 'library.txt').exists()
    assert (other / 'keep.txt').exists()


def test_maintenance_refuses_active_lock_or_libreoffice(monkeypatch, isolated_runtime):
    target, _ = isolated_runtime
    lock = target.with_name(target.name + '.lock')
    lock.mkdir()
    with pytest.raises(RuntimeError, match='lock'):
        maintenance.retire_runtime(target, action='remove', consent=True)
    assert lock.is_dir()
    lock.rmdir()
    def busy():
        raise RuntimeError('LibreOffice busy')
    monkeypatch.setattr(maintenance, 'ensure_closed', busy)
    with pytest.raises(RuntimeError, match='busy'):
        maintenance.retire_runtime(target, action='remove', consent=True)
    assert (target / 'library.txt').exists()


def test_helper_preparation_is_nondestructive(isolated_runtime, tmp_path):
    target, _ = isolated_runtime
    folder = maintenance.prepare_helper(target, tmp_path / 'python.exe')
    assert (folder / 'runtime_maintenance.py').is_file()
    assert (folder / 'Maintenance-LibreStats.cmd').is_file()
    assert (target / 'library.txt').exists()


def test_maintenance_no_system_runtime(monkeypatch):
    monkeypatch.setattr(maintenance.sys, 'platform', 'linux')
    with pytest.raises(RuntimeError, match='Windows'):
        maintenance.current_target()
