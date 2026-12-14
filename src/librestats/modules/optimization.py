"""modules.optimization — LibreStats."""
from librestats.reports.common import _newreport
from librestats.ui.common import _ask, _doc, _guard


@_guard
def solveur():
    """Local bounded optimization on a temporary COPY of the active sheet."""
    import numpy as np, re
    from scipy.optimize import minimize
    d=_doc(); original=d.CurrentController.ActiveSheet
    opt=_ask('Solveur local — copie temporaire de la feuille',[('objective','Cellule objectif (ex. F2)','F2'),('variables','Cellules variables (ex. B2:C2)','B2:C2'),('direction','min ou max','min'),('lower','Bornes basses (séparées par ; ou unique)','0'),('upper','Bornes hautes (séparées par ; ou unique)','100'),('constraints','Contraintes locales (ex. G2<=100;H2=0)','')])
    if opt is None:return
    addr=r'\$?[A-Za-z]+\$?[1-9][0-9]*'
    if not re.fullmatch(addr,opt['objective']) or not re.fullmatch(addr+'(?::'+addr+')?',opt['variables']) or opt['direction'] not in ('min','max'):raise ValueError('Adresses locales ou sens invalides.')
    con=[]
    for expr in opt['constraints'].split(';'):
        if not expr.strip():continue
        m=re.fullmatch(r'\s*('+addr+r')\s*(<=|>=|=)\s*([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)\s*',expr)
        if not m:raise ValueError('Contraintes : cellule <=, >= ou = nombre (point décimal).')
        con.append((m.group(1),m.group(2),float(m.group(3))))
    name='LibreStats_TempSolveur'; i=2
    while d.Sheets.hasByName(name):name='LibreStats_TempSolveur_'+str(i); i+=1
    d.Sheets.copyByName(original.Name,name,d.Sheets.Count); sh=d.Sheets.getByName(name)
    try:
        vr=sh.getCellRangeByName(opt['variables']); ra=vr.RangeAddress; cells=[sh.getCellByPosition(j,i) for i in range(ra.StartRow,ra.EndRow+1) for j in range(ra.StartColumn,ra.EndColumn+1)]
        if len(cells)>50:raise ValueError('Maximum 50 cellules variables pour le prototype.')
        if any(c.Type.value!='VALUE' for c in cells):raise ValueError('Les cellules variables doivent contenir des constantes numériques.')
        obj=sh.getCellRangeByName(opt['objective']); oa=obj.CellAddress
        if ra.StartColumn<=oa.Column<=ra.EndColumn and ra.StartRow<=oa.Row<=ra.EndRow:raise ValueError('Objectif distinct des variables.')
        if obj.Type.value!='FORMULA':raise ValueError('L’objectif doit être une formule.')
        x0=np.array([c.Value for c in cells]); n=len(x0)
        def bounds(key):
            v=[float(x) for x in opt[key].split(';')]; return np.repeat(v[0],n) if len(v)==1 else np.asarray(v)
        lo,hi=bounds('lower'),bounds('upper')
        if len(lo)!=n or len(hi)!=n or not np.isfinite(lo).all() or not np.isfinite(hi).all() or np.any(lo>hi):raise ValueError('Bornes finies, une par cellule ou une commune.')
        def put(x):
            for cell,v in zip(cells,x):cell.Value=float(v)
            d.calculateAll()
        def val(cell):
            if cell.Error or not np.isfinite(cell.Value):raise ValueError('Erreur de calcul dans une cellule objectif/contrainte.')
            return cell.Value
        sign=1 if opt['direction']=='min' else -1
        def f(x):put(x); return sign*val(obj)
        constraints=[]
        for address,op,target in con:
            cell=sh.getCellRangeByName(address)
            def g(x,cell=cell,op=op,target=target):
                put(x); v=val(cell)-target; return -v if op=='<=' else v
            constraints.append(dict(type='eq' if op=='=' else 'ineq',fun=g))
        initial=val(obj); r=minimize(f,np.clip(x0,lo,hi),method='SLSQP',bounds=list(zip(lo,hi)),constraints=constraints,options={'maxiter':300,'ftol':1e-9}); put(r.x); final=val(obj)
        cr=[(address,op,target,val(sh.getCellRangeByName(address))) for address,op,target in con]
        rows=[('Cellule','Initiale','Candidate')]+[(c.AbsoluteName,float(a),float(b)) for c,a,b in zip(cells,x0,r.x)]
        sections=[('Solveur SLSQP — optimum local, aucune garantie globale',[('Objectif initial',initial),('Objectif candidat',final),('Convergence',str(r.success)),('Message',str(r.message)),('Itérations',r.nit),('Note','Copie temporaire : vérifier les références explicites à d’autres feuilles et les formules volatiles.')]),('Cellules variables (copie temporaire)',rows),('Contraintes',[('Cellule','Relation','Cible','Valeur candidate')]+cr)]
    finally:
        d.CurrentController.setActiveSheet(original); d.Sheets.removeByName(name)
    _newreport('Solveur',sections)
