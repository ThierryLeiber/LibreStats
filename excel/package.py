"""Build the portable source kit. Run from the repository root."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

files = [Path('excel') / name for name in (
    'LibreStats.xlam', 'LibreStatsUI.bas', 'README.md', 'LibreStats.cmd', 'requirements.txt', 'ward.py','start.py','dialogue.py','analyses.py',
    'test_dialogue.py','test_tabs.py','test_methods.py', 'demo.py', 'test_ward.py', 'Exemple.xlsx', 'Rapport-Ward.xlsx')]
engine = [Path('src/librestats/__init__.py'), *sorted(Path('src/librestats/core').glob('*.py'))]
files.append(Path('LICENSE-PROPOSED.txt'))
with ZipFile('downloads/LibreStats-Excel-alpha5.zip', 'w', ZIP_DEFLATED) as out:
    from io import BytesIO
    payload = BytesIO()
    with ZipFile(payload, 'w', ZIP_DEFLATED) as inner:
        for path in engine:
            inner.write(path, path.relative_to('src').as_posix())
    out.writestr('LibreStats-Excel-alpha5/excel/moteur.zip', payload.getvalue())
    for path in files:
        out.write(path, 'LibreStats-Excel-alpha5/' + path.as_posix())
