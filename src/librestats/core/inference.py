"""Statistical inference; independent of LibreOffice and report rendering."""


def compute_test(method, columns, alpha=0.05, reference=0.0, table=None):
    """Compute the selected statistical test. Columns are 1-D numeric samples.

    For contingency tests, pass the actual table in addition to its columns.
    Returned inference is bilateral where applicable. Conditions remain the
    user's responsibility; this is not an automatic test selector.
    """
    import numpy as np
    from scipy import stats as s
    cols=[np.asarray(x,float) for x in columns]; mu=float(reference); alpha=float(alpha)
    if not cols or any(x.ndim!=1 or len(x)==0 or not np.isfinite(x).all() for x in cols):
        raise ValueError('Échantillons numériques finis non vides requis.')
    X=None if table is None else np.asarray(table,float)
    if method in ('chi2','fisher','binomial') and X is None:
        X=np.column_stack(cols)
    n=len(cols[0])
    if method in ('welch','student2','mannwhitney','levene','bartlett','kruskal','anova') and any(len(x)<2 for x in cols):
        raise ValueError('Au moins deux observations valides par groupe.')
    if method in ('paired','wilcoxon','pearson','spearman','kendall','friedman') and len(set(map(len,cols)))!=1:
        raise ValueError('Échantillons appariés de même taille requis.')
    if not 0<alpha<1:raise ValueError('Alpha doit être entre 0 et 1.')
    extra=[]; df=''; effect=''; null='';
    if method in ('student1','shapiro','binomial') and len(cols)!=1:raise ValueError('Sélectionner une seule variable.')
    if method in ('welch','student2','paired','mannwhitney','wilcoxon','pearson','spearman','kendall') and len(cols)!=2:raise ValueError('Sélectionner deux variables.')
    if method=='student1':
        r=s.ttest_1samp(cols[0],mu); df=n-1; null=f'Moyenne = {mu}'; effect=(cols[0].mean()-mu)/cols[0].std(ddof=1); extra=[('IC moyenne',*s.t.interval(1-alpha,df,loc=cols[0].mean(),scale=s.sem(cols[0])))]
    elif method in ('welch','student2','paired'):
        r=s.ttest_rel(*cols) if method=='paired' else s.ttest_ind(*cols,equal_var=method=='student2'); df=r.df; null='Différence des moyennes = 0'; ci=r.confidence_interval(1-alpha); extra=[('IC différence',ci.low,ci.high)]
        effect=(cols[0]-cols[1]).mean()/(cols[0]-cols[1]).std(ddof=1) if method=='paired' else (cols[0].mean()-cols[1].mean())/np.sqrt(((len(cols[0])-1)*cols[0].var(ddof=1)+(len(cols[1])-1)*cols[1].var(ddof=1))/(len(cols[0])+len(cols[1])-2))
    elif method=='shapiro': r=s.shapiro(cols[0]); null='Distribution normale'
    elif method=='levene': r=s.levene(*cols); null='Variances égales'
    elif method=='bartlett': r=s.bartlett(*cols); null='Variances égales'
    elif method=='mannwhitney': r=s.mannwhitneyu(*cols,alternative='two-sided'); null='Distributions identiques'
    elif method=='wilcoxon': r=s.wilcoxon(*cols); null='Différences symétriques autour de zéro'
    elif method=='kruskal': r=s.kruskal(*cols); null='Distributions identiques'
    elif method=='friedman': r=s.friedmanchisquare(*cols); null='Pas d’effet de traitement (rangs)'
    elif method=='anova': r=s.f_oneway(*cols); null='Moyennes égales'; df=f'{len(cols)-1}, {sum(map(len,cols))-len(cols)}'
    elif method in ('pearson','spearman','kendall'): r={'pearson':s.pearsonr,'spearman':s.spearmanr,'kendall':s.kendalltau}[method](*cols); null='Coefficient de liaison = 0'; effect=r.statistic
    elif method=='chi2':
        r=s.chi2_contingency(X,correction=False); null='Indépendance'; df=r.dof; effect=np.sqrt(r.statistic/(X.sum()*min(X.shape[0]-1,X.shape[1]-1))); extra=[('Effectifs attendus <5',int((r.expected_freq<5).sum()))]
    elif method=='fisher':
        if X.shape!=(2,2) or np.any(X<0) or np.any(X!=np.floor(X)):raise ValueError('Table 2 x 2 d’effectifs entiers requise.')
        r=s.fisher_exact(X); null='Odds ratio = 1'; effect=r.statistic
    elif method=='binomial':
        if not np.all(np.isin(X,[0,1])) or not 0<=mu<=1:raise ValueError('Données 0/1 et proportion de référence entre 0 et 1.')
        r=s.binomtest(int(X.sum()),n,mu); null=f'Proportion = {mu}'; ci=r.proportion_ci(1-alpha); extra=[('IC exact',ci.low,ci.high)]
    else: raise ValueError('Test inconnu : '+method)
    p=float(r.pvalue)
    if not np.isfinite(p):raise ValueError('Test non défini pour ces données.')
    return dict(method=method, alpha=alpha, statistic=float(r.statistic), pvalue=p, df=df,
                effect=effect, null=null, extra=extra, reject_h0=bool(p<alpha))
