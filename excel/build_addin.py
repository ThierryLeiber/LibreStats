"""Build on Linux with ms-ovba==0.0.1 and xlsxwriter, oletools."""
import subprocess
import sys
import tempfile
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile, ZIP_DEFLATED
import xlsxwriter

here = Path(__file__).resolve().parent
ui = """<customUI xmlns="http://schemas.microsoft.com/office/2006/01/customui">
<ribbon><tabs><tab id="LibreStatsTab" label="LibreStats">
<group id="Classification" label="Classification">
<button id="Ward" label="CAH de Ward" size="large" imageMso="ChartInsert"
onAction="WardClick" screentip="Classification de Ward"
supertip="Choisissez les données avec leurs titres et identifiants. Le rapport est ajouté au classeur."/>
</group></tab></tabs></ribbon></customUI>"""
with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    copyfile(here/'LibreStatsUI.bas', tmp/'LibreStatsUI.bas')
    # Literal-only MS-OVBA chunks avoid broken copy tokens in ms-ovba 0.0.1.
    subprocess.run([sys.executable, '-c', """
from ms_ovba_compression.ms_ovba import MsOvba
from ms_ovba.__main__ import main
def literal(self, data):
    payload = b''.join(bytes([0])+data[i:i+8] for i in range(0,len(data),8))
    if not 0 < len(payload) <= 4096:
        raise ValueError("VBA stream exceeds single chunk")
    return bytes([1]) + (0xb000 | (len(payload)-1)).to_bytes(2,'little') + payload
MsOvba.compress = literal
main()
""", '.'], cwd=d, check=True)
    with xlsxwriter.Workbook(str(tmp/'base.xlsm')) as wb:
        wb.add_worksheet()
        wb.add_vba_project(str(tmp/'vbaProject.bin'))
    with ZipFile(tmp/'base.xlsm') as src, ZipFile(here/'LibreStats.xlam','w',ZIP_DEFLATED) as out:
        for name in src.namelist():
            data = src.read(name)
            if name == '[Content_Types].xml':
                data = data.replace(b'excel.sheet.macroEnabled', b'excel.addin.macroEnabled')
            if name == '_rels/.rels':
                data = data.replace(b'</Relationships>', b'<Relationship Id="rIdUI" Type="http://schemas.microsoft.com/office/2006/relationships/ui/extensibility" Target="customUI/customUI.xml"/></Relationships>')
            out.writestr(name,data)
        out.writestr('customUI/customUI.xml',ui)

# Compare the actual embedded macro to the source before packaging.
from oletools.olevba import VBA_Parser
parser = VBA_Parser(str(here/'LibreStats.xlam'))
try:
    code = [v for _, _, name, v in parser.extract_macros() if name == 'LibreStatsUI.bas']
    if len(code) != 1 or code[0].splitlines() != (here/'LibreStatsUI.bas').read_text().splitlines():
        raise ValueError("Embedded VBA differs from source")
finally:
    parser.close()
