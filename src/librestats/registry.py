import json
from pathlib import Path
from importlib import import_module
from librestats.context import invoke
from librestats.runtime import configure
GROUPS = json.loads(Path(__file__).with_name("registry.json").read_text(encoding="utf-8"))
def dispatch(context, command):
    for group in GROUPS:
        if command in [item["id"] for item in group["commands"]]:
            if not configure() and group["module"] not in ("setup", "examples"):
                from librestats.ui.common import _message
                from librestats.ui.i18n import tr
                def restart_message():
                    _message(tr("Fermez complètement LibreOffice puis redémarrez-le.", "Close LibreOffice completely and restart it."), True)
                return invoke(context, restart_message)
            fn = getattr(import_module("librestats.modules." + group["module"]), command)
            return invoke(context, fn)
    raise ValueError("Unknown LibreStats command: " + command)
