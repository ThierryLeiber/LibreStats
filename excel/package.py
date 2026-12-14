"""Build the portable source kit. Run from the repository root."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

files = [Path('excel') / name for name in (
    'README.md', 'LibreStats.cmd', 'requirements.txt', 'ward.py',
    'demo.py', 'test_ward.py', 'Exemple.xlsx', 'Rapport-Ward.xlsx')]
files.extend(Path('src/librestats') / name for name in (
    '__init__.py', 'core/__init__.py', 'core/clustering.py'))
files.append(Path('LICENSE-PROPOSED.txt'))
with ZipFile('downloads/LibreStats-Excel-alpha5.zip', 'w', ZIP_DEFLATED) as out:
    for path in files:
        out.write(path, 'LibreStats-Excel-alpha5/' + path.as_posix())
