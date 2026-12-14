"""LibreStats Excel alpha 5. The numerical engine is shared with Calc."""
from pathlib import Path
from numbers import Real
import math
import sys
import io

folder = Path(__file__).resolve().parent
engine = folder / 'moteur.zip'
if not engine.is_file():
    engine = folder.parent / 'src'
    if not (engine / 'librestats/core/clustering.py').is_file():
        raise SystemExit("Moteur LibreStats absent. Utilisez Extraire tout et gardez moteur.zip a cote de ward.py.")
sys.path.insert(0, str(engine))
from librestats.core.clustering import calcul


def analyse(rows, k=3):
    import numpy as np
    if not rows or len(rows) < 4 or len(rows[0]) < 3:
        raise ValueError("Inclure les titres, les ID et au moins deux variables sur trois individus.")
    names = [str(x).strip() if x is not None else "" for x in rows[0]]
    if not all(names) or len(set(names)) != len(names):
        raise ValueError("Les titres doivent être renseignés et distincts.")
    if isinstance(k, bool) or not isinstance(k, Real) or not 2 <= k < len(rows)-1 or int(k) != k:
        raise ValueError("Choisir un nombre entier de classes entre 2 et le nombre d'individus moins un.")
    ids, values = [], []
    seen = set()
    for i, row in enumerate(rows[1:], 2):
        label = str(row[0]).strip() if row and row[0] is not None else ""
        if not label or label in seen:
            raise ValueError(f"ID absent ou répété à la ligne {i} de la sélection.")
        if len(row) != len(names):
            raise ValueError(f"Ligne incomplète à la ligne {i}.")
        for j, v in enumerate(row[1:], 1):
            if isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(v):
                raise ValueError(f"Valeur non numérique ou manquante, ligne {i}, variable {names[j]}.")
        ids.append(label)
        seen.add(label)
        values.append(row[1:])
    result = calcul(np.asarray(values, dtype=float), int(k), True, 10, 300, 42, int(k), 'ward')
    return ids, names[1:], result


def report(rows, k, destination):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.drawing.image import Image
    from scipy.cluster.hierarchy import dendrogram
    from matplotlib.figure import Figure
    ids, names, r = analyse(rows, k)
    book = Workbook()
    sheet = book.active
    sheet.title = 'LibreStats_Ward'
    sheet.sheet_view.showGridLines = False
    sheet.freeze_panes = 'B8'
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.page_setup.orientation = 'landscape'
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0

    def line(i, values, header=False):
        for j, value in enumerate(values, 1):
            cell = sheet.cell(i, j, value)
            if isinstance(value, str):
                cell.data_type = 's'
            if isinstance(value, float):
                cell.number_format = '0.0000'
            cell.font = Font(name='Calibri', bold=header, color='FFFFFF' if header else '17465C')
            cell.fill = PatternFill('solid', fgColor='17465C' if header else ('E7F5F2' if i%2 else 'F4F8FA'))
            cell.alignment = Alignment(vertical='center')
        sheet.row_dimensions[i].height = 21

    for col in 'ABCD':
        sheet.column_dimensions[col].width = 22
    sheet.merge_cells('A1:L1')
    line(1, ['LibreStats    /    Classification de Ward    ·    Excel alpha 5'], True)
    sheet.row_dimensions[1].height = 30
    line(3, ['Individus', 'Variables', 'Classes', 'Silhouette moyenne'], True)
    line(4, [len(ids), len(names), int(k), float(r['sil'].mean())])
    sheet.merge_cells('A5:L5')
    line(5, ['Centrage et réduction (n − 1)    ·    ' + '   /   '.join(names)])
    line(7, ['Identifiant', 'Classe', 'Silhouette'], True)
    for i, key in enumerate(ids):
        line(8+i, [key, int(r['labels'][i])+1, float(r['sil'][i])])
    n = 9+len(ids)
    line(n, ['Classe', 'Effectif', *names], True)
    for i, center in enumerate(r['original']):
        line(n+1+i, [i+1, int((r['labels']==i).sum()), *map(float,center)])
    n += 2+int(k)
    line(n, ['Fusion', 'Hauteur', 'Gain d’inertie', 'Effectif'], True)
    for i, (_, _, h, count) in enumerate(r['tree']):
        line(n+1+i, [i+1, float(h), float(h*h/2), int(count)])
    fig = Figure(figsize=(7, 4), layout='tight')
    ax = fig.subplots()
    dendrogram(r['tree'], labels=ids, ax=ax, no_labels=len(ids)>50,
               color_threshold=0, above_threshold_color='#16756d')
    ax.set_ylabel('Hauteur')
    ax.set_title('Dendrogramme de Ward', color='#17465c')
    picture = io.BytesIO()
    fig.savefig(picture, format='png', dpi=95)
    image = Image(picture)
    # Reserve separate columns so the diagram never covers large tables.
    image.width, image.height = 600, 343
    from openpyxl.utils import get_column_letter
    sheet.add_image(image, get_column_letter(max(6, len(names)+4))+'7')
    book.save(destination)


def next_name(names):
    used = {name.casefold() for name in names}
    base = "LibreStats_Ward"
    name = base
    number = 1
    while name.casefold() in used:
        number += 1
        name = f"{base}_{number}"
    return name


def append_report(target, source):
    sheets = target.api.Sheets
    count = sheets.Count
    name = next_name(sheets.Item(i).Name for i in range(1, count+1))
    source.sheets[0].api.Copy(After=sheets.Item(count))
    result = sheets.Item(count+1)
    result.Name = name
    target.activate()
    result.Activate()


def excel(args):
    import xlwings as xw
    import tempfile
    if args:
        pid, book, sheet, address = args
        app = xw.apps[int(pid)]
        selected = app.books[book].sheets[sheet].range(address)
    else:
        app = xw.apps.active
        if app is None or len(app.books) == 0:
            raise ValueError("Ouvrez Excel avec votre classeur de données, puis relancez LibreStats.")
        selected = app.selection
    target = selected.sheet.book
    if target.api.ProtectStructure or target.api.ReadOnly:
        raise ValueError("Classeur protégé ou en lecture seule. Utilisez une copie modifiable.")
    if selected.api.Areas.Count != 1 or selected.rows.count < 4 or selected.columns.count < 3 or selected.rows.count > 2001 or selected.columns.count > 101:
        raise ValueError("Sélectionnez un seul rectangle de 2 000 lignes de données et 100 variables maximum.")
    rows = selected.options(ndim=2, err_to_str=True).value
    k = app.api.InputBox("Nombre de classes", "LibreStats | Ward", 3, Type=1)
    if k is False:
        return
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'LibreStats_Ward.xlsx'
        report(rows, k, path)
        # Avoid collisions with a workbook already open in this instance.
        path = path.rename(path.with_name(f"Ward_{path.parent.name}.xlsx"))
        source = app.books.open(str(path), update_links=False, read_only=True)
        try:
            append_report(target, source)
        finally:
            source.close()


if __name__ == '__main__':
    try:
        excel(sys.argv[1:])
    except Exception as exc:
        print("LibreStats :", exc)
        if sys.argv[1:]:
            input("Entrée pour fermer...")
        sys.exit(1)
