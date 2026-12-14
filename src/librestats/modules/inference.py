"""modules.inference — LibreStats."""
from librestats.core.inference import compute_test
from librestats.reports.common import _newreport
from librestats.ui.common import _choose_variables, _guard, _num, _raw, _subset


@_guard
def tests():
    import numpy as np
    from librestats.ui.common import _doc
    from librestats.ui.data import read_dataset
    dataset=read_dataset(_doc(),allow_independent=True)
    if dataset is None:return
    ids,names,raw=dataset.legacy()
    testnames=('student1','welch','student2','paired','shapiro','levene','bartlett','mannwhitney','wilcoxon','kruskal','friedman','anova','pearson','spearman','kendall','chi2','fisher','binomial')
    titles=('Student — un échantillon','Welch — deux échantillons','Student — indépendants','Student — appariés','Shapiro-Wilk','Levene','Bartlett','Mann-Whitney','Wilcoxon','Kruskal-Wallis','Friedman','ANOVA','Pearson','Spearman','Kendall','Khi-deux','Fisher exact','Binomial exact')
    opt=_choose_variables('Tests statistiques',names,[('cols','Colonnes / groupes (Ctrl+clic)',True,list(range(len(names))))],[('method','Test',titles),('alpha','Seuil alpha',.05),('mu','Référence (Student / binomial)',0)])
    if opt is None:return
    ix=opt['cols']
    if not ix:raise ValueError('Sélectionner des variables.')
    raw=_subset(raw,ix);names=[names[i] for i in ix];opt['method']=testnames[titles.index(opt['method'])]
    method=opt['method'].lower(); alpha=float(opt['alpha']); mu=float(opt['mu'])
    independent={'welch','student2','mannwhitney','levene','bartlett','kruskal','anova'}
    paired={'paired','wilcoxon','pearson','spearman','kendall','friedman'}
    if dataset.mode=='independent' and method not in independent|{'student1','shapiro','binomial'}:
        raise ValueError('Ce test exige des lignes alignées : ne pas utiliser le mode groupes indépendants.')
    excluded=0
    if method in independent or method in {'student1','shapiro','binomial'}:
        cols=[_num([[r[j]] for r in raw if r[j]!='']).ravel() for j in range(len(names))]
        if any(len(x)<2 for x in cols):raise ValueError('Au moins deux observations valides par groupe.')
        X=np.column_stack(cols) if method=='binomial' and len(cols)==1 else None
        n=len(raw)
    elif method in paired:
        complete=[r for r in raw if all(v!='' for v in r)]
        excluded=len(raw)-len(complete)
        if len(complete)<2:raise ValueError('Au moins deux lignes complètes requises.')
        X=_num(complete); cols=list(X.T); n=len(X)
    else:
        X=_num(raw); cols=list(X.T); n=len(X)
    result=compute_test(method,cols,alpha,mu,X)
    null=result['null']; p=result['pvalue']; df=result['df']; effect=result['effect']; extra=result['extra']
    _newreport('Test',[('Test '+method+' — bilatéral lorsque pertinent',[('H0',null),('Alpha',alpha),('Organisation',dataset.mode),('Lignes incomplètes exclues (appariement)',excluded),('Statistique',result['statistic']),('ddl',df),('p-value',p),('Taille d’effet (d / coefficient / V / odds ratio selon test)',effect),('Décision','Rejet de H0' if p<alpha else 'Non-rejet de H0'),*extra,('Conditions','Vérifier indépendance / appariement, distribution, effectifs et plan expérimental selon le test.')]),('Descriptifs des colonnes',[('Variable','Plage source','n','Moyenne','Écart-type corrigé')]+[(name,dataset.sources[j],len(x),x.mean(),x.std(ddof=1)) for name,j,x in zip(names,ix,cols)])])
