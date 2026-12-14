"""Linux/X11 regression test for the installed OXT. Run only on a fresh Xvfb screen.

The coordinates assume generic VCL, 96 dpi, a 1280x900 screen with no window
manager and the default Calc metrics. See validation/README.md.
"""
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import time

import uno


OXT = Path(__file__).resolve().parents[1] / 'dist' / 'LibreStats.oxt'


def wait_until(check, timeout=10):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = check()
        if result:
            return result
        time.sleep(.1)
    raise TimeoutError('Calc did not reach the expected state')


def window(pattern):
    def find():
        result = subprocess.run(['xdotool', 'search', '--onlyvisible', '--name', pattern],
                                stdout=subprocess.PIPE, text=True)
        return result.stdout.splitlines()[-1] if result.stdout else None
    return wait_until(find, timeout=30)


def mouse(*args):
    subprocess.run(['xdotool', *map(str, args)], check=True)
    time.sleep(.25)


def click(x, y, title='LibreStats'):
    mouse('windowfocus', window(title), 'mousemove', x, y, 'sleep', .1,
          'mousedown', 1, 'sleep', .1, 'mouseup', 1)


def drag(x, y, ctrl=False):
    mouse('windowfocus', window('LibreOffice Calc'), 'mousemove', x, y, 'sleep', .1)
    if ctrl:
        mouse('keydown', 'ctrl')
    try:
        mouse('mousedown', 1, 'sleep', .1, 'mousemove', x, y+22, 'sleep', .1,
              'mousemove', x, 344, 'sleep', .15, 'mouseup', 1)
    finally:
        if ctrl:
            mouse('keyup', 'ctrl')


def exercise(doc):
    doc.CurrentController.Frame.ContainerWindow.setPosSize(0, 0, 1200, 850, 15)
    provider = doc.getScriptProvider()

    def macro(name):
        uri = ('vnd.sun.star.script:LibreStats.oxt|Scripts|python|LibreStats.py$'
               + name + '?language=Python&location=user:uno_packages')
        return provider.getScript(uri).invoke((), (), ())

    macro('exemple')
    source = doc.Sheets['LibreStats_Exemple'].getCellRangeByName('A1:D13')
    original = source.DataArray
    # Cancel once and reopen to verify cleanup of listeners and the reentry guard.
    for cancel in (True, False):
        task = threading.Thread(target=macro, args=('dialogue_cah',), daemon=True)
        task.start()
        click(745, 230)
        if cancel:
            mouse('key', '--delay', 100, 'Escape')
            task.join(3)
            assert not task.is_alive() and not doc.Sheets.hasByName('LibreStats_CAH')
            continue
        # The first drag starts *inside* the existing A1:D13 selection.
        # It must never move any data. Ctrl adds the non-adjacent D column.
        drag(108, 140)
        drag(286, 140, ctrl=True)
        click(890, 355)
        drag(43, 157)
        click(650, 450)   # Preview
        click(944, 450)   # Continue
        click(380, 550, 'Classification')
        click(594, 445, '^LibreStats$')
        task.join(5)
        assert not task.is_alive()

    assert source.DataArray == original
    report = doc.Sheets['LibreStats_CAH']
    rows = report.getCellRangeByName('A1:H150').DataArray
    assert [r[1] for r in rows[2:5]] == [12, 2, 3]
    assert rows[6][1] == 'Ancienneté, Formation h'
    assert [r[1] for r in rows[19:22]] == [4, 4, 4]
    first = next(i for i, row in enumerate(rows) if row[:2] == ('ID', 'Classe')) + 1
    assert [r[0] for r in rows[first:first+12]] == [r[0] for r in original[1:]]
    assert report.DrawPage.Count == 5
    print('Installed OXT: cancel, reopen, direct data and ID fields, Ctrl, Ward and source integrity OK')


def main():
    if os.environ.get('SAL_USE_VCLPLUGIN') != 'gen' or os.environ.get('LIBRESTATS_XVFB') != '1':
        raise RuntimeError('Run under isolated Xvfb as documented in validation/README.md')
    with tempfile.TemporaryDirectory() as tmp:
        profile = '-env:UserInstallation=' + (Path(tmp) / 'profile').as_uri()
        subprocess.run(['unopkg', 'add', profile, str(OXT)], check=True)
        name = f'librestats_direct_{os.getpid()}'
        endpoint = f'pipe,name={name};urp;StarOffice.ComponentContext'
        process = subprocess.Popen(['soffice', profile, '--nologo', '--nodefault', '--norestore',
                                    '--nofirststartwizard', '--language=fr', '--accept=' + endpoint])
        local = uno.getComponentContext()
        resolver = local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver', local)

        def connect():
            try:
                return resolver.resolve('uno:' + endpoint)
            except Exception:
                return None

        try:
            ctx = wait_until(connect)
            desk = ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop', ctx)
            doc = desk.loadComponentFromURL('private:factory/scalc', '_blank', 0, ())
            exercise(doc)
            doc.setModified(False)
            doc.close(True)
            desk.terminate()
        finally:
            try:
                process.wait(timeout=4)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait(timeout=5)


if __name__ == '__main__':
    main()
