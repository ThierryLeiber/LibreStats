"""Excel analysis registry and report tables."""
import numpy as np
from librestats.core import factorial, inference, regression, models, descriptive, clustering

groups = {
    'Explorer': {'Stats':'Statistiques et corrélations'},
    'Classification': {'Ward':'CAH de Ward','Kmeans':'K-means','Single':'Lien simple','Complete':'Lien complet','Average':'Lien moyen'},
    'Facteurs': {'ACP':'ACP','AFC':'AFC','ACM':'ACM'},
    'Regression': {'OLS':'Linéaire','Logit':'Logistique','Poisson':'Poisson'},
    'Tests': dict(student1='Student à un échantillon', student2='Student indépendant',
                  welch='Welch', paired='Student apparié', shapiro='Shapiro-Wilk',
                  levene='Levene', bartlett='Bartlett', mannwhitney='Mann-Whitney',
                  wilcoxon='Wilcoxon', kruskal='Kruskal-Wallis', friedman='Friedman',
                  anova='ANOVA', pearson='Pearson', spearman='Spearman', kendall='Kendall',
                  chi2='Khi-deux', fisher='Fisher exact', binomial='Binomial')
}
import advanced
for section, items in advanced.menus.items():
    groups.setdefault(section, {}).update(items)
titles = {key:title for group in groups.values() for key,title in group.items()}


def tables(method, ids, names, values, k, scale, alpha, reference, table):
    """Emit labelled tables. Return optional two-dimensional plot data."""
    if method in advanced.methods:
        return advanced.extra(method,ids,names,values,k,scale,reference,table)
    if method == 'ACM':
        columns = []
        labels = []
        for name, col in zip(names,zip(*values)):
            levels = list(dict.fromkeys(col))
            for level in levels:
                labels.append(f'{name} = {level}')
                columns.append([float(x == level) for x in col])
        if len(labels)>200:
            raise ValueError("Limite de 200 modalités.")
        names, X = labels, np.array(columns).T
    else:
        X = np.asarray(values,float)
    if not np.isfinite(X).all():
        raise ValueError("Les données doivent être finies.")
    if method == 'Stats':
        d = descriptive.compute_descriptives(X)
        table(['Variable','Moyenne','Écart-type','Min','Q1','Médiane','Q3','Max'],
              zip(names,d['mean'],d['sd'],*d['quantiles']))
        for label,key in [('Corrélations','correlation'),('Covariances','covariance')]:
            table([label,*names],[[name,*row] for name,row in zip(names,d[key])])
    elif method in groups['Facteurs']:
        eig, scores, load, ctr, vctr, *_ = (factorial.pca_engine(X,scale) if method=='ACP'
                                            else factorial.ca_engine(X))
        axes = [f'F{i+1}' for i in range(len(eig))]
        pct = 100*eig/eig.sum()
        table(['Axe','Valeur propre','Inertie (%)','Cumul (%)'],zip(axes,eig,pct,pct.cumsum()))
        for label,keys,matrix in [('Individus',ids,scores),('Corrélations' if method=='ACP' else 'Colonnes',names,load),
                                  ('Contributions (%)',ids,ctr),('Contrib. col. (%)',names,vctr)]:
            table([label,*axes],[[key,*row] for key,row in zip(keys,matrix)])
        if len(eig)>1:
            return scores[:,:2],None,'F1','F2'
    elif method in groups['Regression']:
        y = X[:,-1]
        if X.shape[1]<2 or np.ptp(y)==0:
            raise ValueError("Choisissez au moins un prédicteur et une réponse non constante en dernier.")
        r = regression.ols_engine(X[:,:-1],y) if method=='OLS' else models.glm(X[:,:-1],y,method.lower())
        if method=='OLS':
            table(['Réponse','R²','R² ajusté','ddl'],[[names[-1],r['r2'],r['adj'],r['df']]])
        table(['Terme','Coefficient','Erreur type','p','IC 95 % bas','IC 95 % haut'],
              zip(['Constante',*names[:-1]],*(r[key] for key in ('b','se','p','lo','hi'))))
        table(['Identifiant',names[-1],'Ajusté','Résidu'],zip(ids,y,r['fitted'],r['res']))
        return np.column_stack((r['fitted'],r['res'])),None,'Ajusté','Résidu'
    elif method in groups['Tests']:
        r = inference.compute_test(method,X.T,alpha,reference)
        table(['Variable','Effectif','Moyenne'],[(key,len(col),col.mean()) for key,col in zip(names,X.T)])
        table(['Statistique','p','Seuil','ddl','Effet'],[[r[key] for key in ('statistic','pvalue','alpha','df','effect')]])
        table(['Décision','Hypothèse nulle'],[['Rejet de H0' if r['reject_h0'] else 'H0 non rejetée',r['null']]])
        if r['extra']:
            table(['Compléments'],r['extra'])
    else:
        r = clustering.calcul(X,k,scale,10,300,42,min(k,10),method.lower())
        table(['Classes','Silhouette moyenne'],[[k,r['sil'].mean()]])
        table(['Identifiant','Classe','Silhouette'],zip(ids,r['labels']+1,r['sil']))
        table(['Classe','Effectif',*names],[[j+1,int((r['labels']==j).sum()),*row] for j,row in enumerate(r['original'])])
        if r['tree'] is not None:
            return r['tree'],'tree',None,None
        if X.shape[1]>1:
            return X[:,:2],r['labels'],names[0],names[1]
