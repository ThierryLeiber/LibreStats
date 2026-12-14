"""Install the OXT in a new profile and run its own macros in a headless Calc document.

Use LibreOffice's Python. Pass its program directory as the first argument.
--install downloads the actual wheels into an isolated temporary user directory.
"""
from pathlib import Path
import hashlib
import os
import subprocess
import sys
import tempfile
import time

import uno

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = Path(sys.argv[1]).resolve()
OXT = ROOT / "dist/LibreStats.oxt"
sys.path.insert(0, str(ROOT / "src"))
from librestats.installer import install_runtime
from librestats.runtime import runtime_path, platform_label


def verify(profile):
    print("OXT SHA-256", hashlib.sha256(OXT.read_bytes()).hexdigest(), flush=True)
    option = "-env:UserInstallation=" + profile.as_uri()
    suffix = ".com" if sys.platform == "win32" else ""
    # Do not let the CI setup-python environment override LibreOffice's own Python.
    office_env = os.environ.copy()
    for key in ("PYTHONHOME", "PYTHONPATH", "PYTHONEXECUTABLE", "VIRTUAL_ENV",
                "LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH"):
        office_env.pop(key, None)
    if sys.platform.startswith("linux"):
        office_env["PATH"] = "/usr/bin:/bin:" + str(PROGRAM)
    subprocess.run([str(PROGRAM / ("unopkg" + suffix)), "add", option, str(OXT)],
                   env=office_env, check=True, timeout=90)
    name = "librestats_calc_" + str(os.getpid())
    office = subprocess.Popen([str(PROGRAM / ("soffice" + suffix)), option, "--headless", "--nologo",
                               "--nodefault", "--norestore", "--nofirststartwizard",
                               "--accept=pipe,name=" + name + ";urp;StarOffice.ComponentContext"], env=office_env)
    doc = desktop = None
    try:
        local = uno.getComponentContext()
        resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
        for _ in range(150):
            try:
                ctx = resolver.resolve("uno:pipe,name=" + name + ";urp;StarOffice.ComponentContext")
                break
            except Exception:
                time.sleep(.2)
        else:
            raise RuntimeError("Calc did not start.")
        desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
        doc = desktop.loadComponentFromURL("private:factory/scalc", "_blank", 0, ())
        if doc is None or not doc.supportsService("com.sun.star.sheet.SpreadsheetDocument"):
            raise RuntimeError("Calc document failed to load")
        controller = doc.getCurrentController()
        if controller is None:
            raise RuntimeError("Calc document has no controller")
        desktop.setActiveFrame(controller.getFrame())
        for _ in range(50):
            if desktop.getCurrentComponent() == doc:
                break
            time.sleep(.1)
        else:
            raise RuntimeError("Calc document did not become the current component")

        def macro(command):
            uri = ("vnd.sun.star.script:LibreStats.oxt|Scripts|python|LibreStats.py$" +
                   command + "?language=Python&location=user:uno_packages")
            return doc.getScriptProvider().getScript(uri).invoke((), (), ())[0]

        macro("exemple")
        assert doc.Sheets["LibreStats_Exemple"].getCellRangeByName("A13").String == "S12"
        report = macro("diagnostic")
        print(report, flush=True)
        for expected in ("UNO: OK", "Ward OK", "K-means OK", platform_label()):
            if expected not in report:
                raise RuntimeError("Missing check in Calc: " + expected)
        if "--install" in sys.argv and str(runtime_path().resolve()) not in report:
            raise RuntimeError("Dedicated runtime not found in Calc")
        print("Installed OXT, example data and scientific calculations inside Calc verified.")
    finally:
        if doc is not None:
            doc.setModified(False)
            doc.close(True)
        if desktop is not None:
            desktop.terminate()
        try:
            office.wait(timeout=15)
        except subprocess.TimeoutExpired:
            office.terminate()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="librestats-ci-") as tmp:
        base = Path(tmp).resolve()
        if "--install" in sys.argv:
            os.environ["HOME"] = str(base)
            os.environ["LOCALAPPDATA"] = str(base / "Local")
            os.environ["XDG_DATA_HOME"] = str(base / "data")
            if not runtime_path().is_relative_to(base):
                raise RuntimeError("Refusing to install outside the test directory.")
            print(platform_label(), sys.executable, flush=True)
            print(install_runtime(PROGRAM, consent=True, progress=print)["validation"], flush=True)
        verify(base / "profile")
