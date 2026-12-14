"""modules.examples — LibreStats."""
from librestats.ui.common import _doc, _message, _write


def exemple(*args):
    try:
        doc=_doc()
        name='LibreStats_Exemple'; i=2
        while doc.getSheets().hasByName(name): name=f'LibreStats_Exemple_{i}'; i+=1
        s=_write(doc,name,[('ID','Ancienneté','Salaire kEUR','Formation h'),('S01',1,27,10),('S02',2,30,12),('S03',3,29,9),('S04',4,33,14),('S05',6,44,26),('S06',7,47,30),('S07',8,45,28),('S08',9,51,32),('S09',12,59,45),('S10',13,63,48),('S11',14,65,51),('S12',16,68,54)])
        c=doc.getCurrentController(); c.setActiveSheet(s); c.select(s.getCellRangeByName('A1:D13'))
    except Exception as e: _message(e,True)


def diagnostic(*args):
    import importlib, platform, sys
    from librestats import __version__
    from librestats.runtime import runtime_path, python_abi, dependency_status, platform_label
    from librestats.scientific_check import validate
    from librestats.ui.i18n import tr
    target = runtime_path()
    lines = ["LibreStats " + __version__, platform_label(), platform.platform(), sys.version,
             "ABI: " + python_abi(),
             tr("Runtime dédié : ", "Dedicated runtime: ") + str(target or tr("non applicable", "not applicable"))]
    if target is not None:
        lines.append(tr("Répertoire présent : ", "Directory exists: ") + str(target.is_dir()))
    try:
        importlib.import_module("uno")
        lines.append("UNO: OK")
    except Exception as exc:
        lines.append("UNO: " + str(exc))
    status = dependency_status()
    for name, info in status.items():
        lines.append(name + ": " + str(info["version"] if info["available"] else info["error"]))
        if info.get("origin"):
            lines.append("  " + str(info["origin"]))
    if all(info["available"] for info in status.values()):
        try:
            lines.append(validate(target if target and target.is_dir() else None))
        except Exception as exc:
            lines.append(tr("Échec du calcul · ", "Calculation failed · ") + str(exc))
    result = "\n".join(lines)
    _message(result)
    return result
