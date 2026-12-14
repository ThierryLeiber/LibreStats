"""modules.descriptive — LibreStats."""
from librestats.core.descriptive import compute_descriptives
from librestats.reports.common import _newreport, _table_rows
from librestats.ui.common import _choose_variables, _guard, _num, _raw, _subset


@_guard
def descriptives():
    q=_raw()
    if q is None:return
    ids,names,raw=q
    chosen=_choose_variables('Statistiques descriptives',names,[('cols','Variables à utiliser (Ctrl+clic)',True,list(range(len(names))))])
    if chosen is None:return
    ix=chosen['cols']
    if not ix:raise ValueError('Sélectionner au moins une variable.')
    raw=_subset(raw,ix); names=[names[i] for i in ix]
    X=_num(raw); result=compute_descriptives(X); n=result['n']
    rows=[('Variable','n','Moyenne','Écart-type corrigé','Min','Q1','Médiane','Q3','Max','Asymétrie')]
    for j,v in enumerate(names):
        rows.append((v,n,result['mean'][j],result['sd'][j],*result['quantiles'][:,j],result['skew'][j]))
    _newreport('Descriptives',[('Statistiques descriptives',rows),('Covariance (n-1)',[('Variable',*names)]+_table_rows(names,result['covariance'])),('Corrélations Pearson',[('Variable',*names)]+_table_rows(names,result['correlation']))])
