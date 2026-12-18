"""LibreStats Excel alpha 6.9. The numerical engine is shared with Calc."""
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
sys.path.insert(0,str(folder))
from analyses import tables, titles
from advanced import mixed, scaled


def analyse(rows, k=3, scale=True):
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
    result = calcul(np.asarray(values, dtype=float), int(k), scale, 10, 300, 42, int(k), 'ward')
    return ids, names[1:], result


def report(rows, k, destination, method="Ward", scale=True, alpha=.05, reference=0):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.drawing.image import Image
    from scipy.cluster.hierarchy import dendrogram
    from matplotlib.figure import Figure
    if method=="Ward":
        ids, names, r = analyse(rows, k, scale)
    else:
        def clean(v):
            if v is None or not str(v).strip():
                raise ValueError("Cellule vide dans la sélection.")
            return str(v).strip()
        names = [clean(x) for x in rows[0][1:]]
        ids = [clean(row[0]) for row in rows[1:]]
        if not names or len(set(names))!=len(names) or len(set(ids))!=len(ids):
            raise ValueError("Vérifiez les titres et identifiants uniques. Décochez les identifiants si nécessaire.")
        values = [[clean(v) if method=='ACM' else v for v in row[1:]] for row in rows[1:]]
        if method!='ACM' and method not in mixed and any(not isinstance(v,Real) or isinstance(v,bool) for row in values for v in row):
            raise ValueError("Sélectionnez des données numériques complètes.")
    book = Workbook()
    sheet = book.active
    sheet.title = 'LibreStats_'+method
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
                cell.number_format = '0.0000' if not value or abs(value)>=.0001 else '0.000E+00'
            cell.font = Font(name='Calibri', bold=header, color='FFFFFF' if header else '17465C')
            cell.fill = PatternFill('solid', fgColor='17465C' if header else ('E7F5F2' if i%2 else 'F4F8FA'))
            cell.alignment = Alignment(vertical='center')
        sheet.row_dimensions[i].height = 21

    for col in 'ABCD':
        sheet.column_dimensions[col].width = 22
    sheet.merge_cells('A1:L1')
    if method != 'Ward':
        from openpyxl.utils import get_column_letter
        line(1,['LibreStats    /    '+titles[method]+'    ·    Excel alpha 6.9'],True)
        line(2,['Observations',len(ids),'Variables',len(names)])
        sheet.merge_cells('A3:L3')
        line(3, [('Centrées réduites   ·   ' if scale and (method in scaled or method in ('ACP','Kmeans','Single','Average','Complete')) else '')+' / '.join(names)])
        sheet.freeze_panes='B4'
        pos = 5
        def table(head,data):
            nonlocal pos
            line(pos,head,True)
            pos+=1
            for row in data:
                row=[v.item() if hasattr(v,'item') else v for v in row]
                line(pos,['—' if isinstance(v,float) and not math.isfinite(v) else v for v in row])
                pos+=1
            pos+=1
        plot=tables(method,ids,names,values,k,scale,alpha,reference,table)
        for j in range(1,sheet.max_column+1):
            sheet.column_dimensions[get_column_letter(j)].width=22
        if method in ('IMR','Pareto'):
            fig=Figure(figsize=(7,4),layout='tight')
            if method=='Pareto':
                from librestats.core.quality import pareto
                categories=pareto([r[0] for r in values],[r[1] for r in values] if len(names)==2 else None)['rows']
                ax=fig.subplots()
                subset=categories[:15]
                ax.bar(range(len(subset)),[r[1] for r in subset],color='#16756d')
                ax.set_xticks(range(len(subset)),[r[0][:20] for r in subset],rotation=35,ha='right')
                ax.set_title('Pareto' if len(categories)<=15 else 'Pareto · 15 premières catégories')
                right=ax.twinx()
                right.plot([100*r[3] for r in subset],color='#b85c17',marker='o')
                right.set(ylim=(0,105),ylabel='Cumul (%)')
            else:
                from librestats.core.quality import imr
                result=imr([r[0] for r in values])
                for ax,key,limits,label,start in zip(fig.subplots(2,1),('values','ranges'),('limits','rlimits'),('Individus','Étendues mobiles'),(1,2)):
                    ax.plot(range(start,len(ids)+1),result[key],color='#16756d',marker='.' if len(ids)<80 else None)
                    for j,limit in enumerate(result[limits]):
                        ax.axhline(limit,color='#17465c' if j==1 else '#b85c17',ls='--')
                    ax.set_title(label)
            buf=io.BytesIO()
            fig.savefig(buf,format='png',dpi=100)
            buf.seek(0)
            sheet.add_image(Image(buf),'H5')
        if plot is not None:
            points,colors,x,y=plot
            fig=Figure(figsize=(7,4),layout='tight')
            ax=fig.subplots()
            if isinstance(colors,str):
                dendrogram(points,labels=ids,ax=ax,no_labels=len(ids)>50)
            else:
                ax.scatter(*points.T,c='#16756d' if colors is None else colors)
                ax.set(xlabel=x,ylabel=y)
                if len(ids)<=30:
                    for key,point in zip(ids,points):
                        ax.annotate(key,point,xytext=(3,3),textcoords='offset points',fontsize=8)
            ax.set_title(titles[method],color='#17465c')
            buf=io.BytesIO()
            fig.savefig(buf,format='png',dpi=95)
            sheet.add_image(Image(buf),get_column_letter(max(6,len(names)+4 if method not in ('OLS','Logit','Poisson') else 8))+'5')
        book.save(destination)
        return
    line(1, ['LibreStats    /    Classification de Ward    ·    Excel alpha 6.9'], True)
    sheet.row_dimensions[1].height = 30
    line(3, ['Individus', 'Variables', 'Classes', 'Silhouette moyenne'], True)
    line(4, [len(ids), len(names), int(k), float(r['sil'].mean())])
    sheet.merge_cells('A5:L5')
    line(5, [('Centrage et réduction (n − 1)    ·    ' if scale else 'Données brutes    ·    ') + '   /   '.join(names)])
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


def next_name(names, method="Ward"):
    used = {name.casefold() for name in names}
    base = "LibreStats_"+method
    name = base
    number = 1
    while name.casefold() in used:
        number += 1
        name = f"{base}_{number}"
    return name


def append_report(target, source, method="Ward"):
    sheets = target.api.Sheets
    count = sheets.Count
    name = next_name((sheets.Item(i).Name for i in range(1, count+1)),method)
    source.sheets[0].api.Copy(After=sheets.Item(count))
    result = sheets.Item(count+1)
    result.Name = name
    target.activate()
    result.Activate()


def excel(args):
    import xlwings as xw
    import tempfile
    method = "Ward"
    if args:
        pid, book, sheet, address, method = args
        app = xw.apps[int(pid)]
        selected = app.books[book].sheets[sheet].range(address)
    else:
        app = xw.apps.active
        if app is None or len(app.books) == 0:
            raise ValueError("Ouvrez Excel avec votre classeur de données, puis relancez LibreStats.")
        selected = app.selection
    if method=='LSInfo':
        import ctypes
        from librestats.scientific_check import validate
        ctypes.windll.user32.MessageBoxW(0,validate()+'\n'+sys.executable,'LibreStats Excel alpha 6.9',0x40040)
        return
    if method=='LSDemo':
        app.books.open(str(folder/'Exemple.xlsx')).sheets[0].range('A1:C13').select()
        return
    from dialogue import choose
    options = choose(app,selected,method)
    if not options:
        return
    selected,k,has_ids,scale,alpha,mu = options
    target = selected.sheet.book
    if target.api.ProtectStructure or target.api.ReadOnly:
        raise ValueError("Classeur protégé ou en lecture seule. Utilisez une copie modifiable.")
    if selected.api.Areas.Count != 1 or selected.rows.count < 3 or selected.columns.count <= int(has_ids) or selected.rows.count > 2001 or selected.columns.count > 100+int(has_ids):
        raise ValueError("Sélectionnez un seul rectangle de 2 000 lignes de données et 100 variables maximum.")
    rows = selected.options(ndim=2, err_to_str=True).value
    if not has_ids:
        rows = [[str(i) if i else 'ID',*row] for i,row in enumerate(rows)]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'LibreStats_Ward.xlsx'
        report(rows, k, path, method, scale, alpha, mu)
        # Avoid collisions with a workbook already open in this instance.
        path = path.rename(path.with_name(f"Ward_{path.parent.name}.xlsx"))
        source = app.books.open(str(path), update_links=False, read_only=True)
        try:
            append_report(target, source, method)
        finally:
            source.close()


if __name__ == '__main__':
    excel(sys.argv[1:])
