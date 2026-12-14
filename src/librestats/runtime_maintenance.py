"""Offline maintenance for the dedicated Windows runtime, without UNO."""
import os
import shutil
import struct
import stat
import csv
import tempfile
import subprocess
import sys
import uuid
from pathlib import Path


def current_target():
    if sys.platform != "win32" or not os.environ.get("LOCALAPPDATA"):
        raise RuntimeError("Windows user runtime only.")
    abi = f"cp{sys.version_info.major}{sys.version_info.minor}-{struct.calcsize('P') * 8}"
    root = Path(os.environ["LOCALAPPDATA"])
    if not root.is_absolute():
        raise RuntimeError("Invalid LOCALAPPDATA path.")
    return root / "LibreStats" / "runtime" / abi


def _reject_redirected(path):
    for item in (path, path.parent, path.parent.parent):
        try:
            attributes = getattr(item.lstat(), "st_file_attributes", 0)
        except FileNotFoundError:
            attributes = 0
        if (item.is_symlink() or getattr(item, "is_junction", lambda: False)()
                or attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)):
            raise RuntimeError(f"Redirected directory refused: {item}")


def prepare_helper(target, executable):
    """Copy the offline helper to a persistent user directory."""
    target = Path(target)
    if target != current_target():
        raise RuntimeError("Unexpected runtime path.")
    _reject_redirected(target)
    folder = target.parent.parent / "maintenance"
    if folder.is_symlink() or getattr(folder, "is_junction", lambda: False)():
        raise RuntimeError("Redirected maintenance directory refused.")
    folder.mkdir(exist_ok=True, parents=True)
    script = folder / "runtime_maintenance.py"
    launcher = folder / "Maintenance-LibreStats.cmd"
    for path in (script, launcher):
        if path.is_symlink():
            raise RuntimeError("Redirected maintenance file refused.")
    exe = str(executable).replace("%", "%%")
    with tempfile.TemporaryDirectory(prefix="helper-", dir=folder) as temp:
        stage = Path(temp)
        shutil.copyfile(__file__, stage / script.name)
        (stage / launcher.name).write_bytes((
            f'@echo off\r\nchcp 65001 >nul\r\nsetlocal DisableDelayedExpansion\r\n'
            f'"{exe}" -I "%~dp0runtime_maintenance.py"\r\npause\r\n'
        ).encode("utf-8"))
        (stage / script.name).replace(script)
        (stage / launcher.name).replace(launcher)
    return folder


def ensure_closed():
    tasklist = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "tasklist.exe"
    result = subprocess.run([str(tasklist), "/FO", "CSV", "/NH"],
                            capture_output=True, text=True, errors="replace", check=True, timeout=30)
    rows = list(csv.reader(result.stdout.splitlines()))
    processes = [row[0].lower() for row in rows if len(row) >= 2 and row[1].isdigit()]
    if not processes:
        raise RuntimeError("Unable to verify running Windows processes.")
    if {"soffice.exe", "soffice.bin"}.intersection(processes):
        raise RuntimeError("Fermez LibreOffice / Close LibreOffice completely first.")


def retire_runtime(target, *, action, consent=False):
    """Move the exact ABI runtime aside; optionally delete the retired copy."""
    if consent is not True or action not in ("repair", "remove"):
        raise RuntimeError("Explicit consent required.")
    target = Path(target)
    if target != current_target():
        raise RuntimeError("Unexpected runtime path.")
    ensure_closed()
    _reject_redirected(target)
    if not target.is_dir():
        raise RuntimeError("No dedicated runtime found.")
    lock = target.with_name(target.name + ".lock")
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise RuntimeError("Installation lock exists; no changes made.") from exc
    try:
        ensure_closed()
        _reject_redirected(target)
        backup = target.with_name(target.name + "-retired-" + uuid.uuid4().hex)
        target.rename(backup)
        if action == "remove":
            try:
                shutil.rmtree(backup)
            except OSError as exc:
                raise RuntimeError(f"Partial removal; remaining files: {backup}") from exc
            return None
        return backup
    finally:
        lock.rmdir()


def main():
    try:
        target = current_target()
        print("LibreStats — Maintenance / maintenance\n", target)
        ensure_closed()
        print("R : Reparer / Repair (backup, then reinstall from LibreStats)")
        print("S : Supprimer / Remove this ABI runtime permanently")
        print("L : Localiser / Locate runtime and backups")
        print("Other key: cancel")
        choice = input("> ").strip().upper()
        if choice == "L":
            os.startfile(str(target.parent))
            return
        if choice not in ("R", "S"):
            return
        print("Only this directory is affected. System libraries, logs and other backups are preserved.")
        if input("Type YES to confirm / Tapez YES pour confirmer: ") != "YES":
            return
        backup = retire_runtime(target, action="repair" if choice == "R" else "remove", consent=True)
        print("Backup / Sauvegarde:", backup) if backup else print("Runtime removed / Runtime supprime.")
        print("Repair: restart Calc, open LibreStats setup, install again.")
    except Exception as exc:
        print("ERROR:", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
