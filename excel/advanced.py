"""Additional Excel reports backed by the Calc 6.9 numerical engine."""
import numpy as np
from librestats.core import cluster_extra as ce, exploration, marketing, models, quality, multivariate

menus = {
    'Explorer': {'Profile':'Qualité des données', 'Outliers':'Valeurs atypiques', 'Partial':'Corrélations partielles'},
    'Classification': {'PAM':'K-médoïdes (PAM)', 'DBSCAN':'DBSCAN', 'HCPC':'Classification sur ACP', 'Stability':'Stabilité des K-means'},
    'Facteurs': {'MDS':'MDS classique', 'FAMD':'Analyse mixte (AFDM)', 'MFA':'AFM quantitative'},
    'Regression': {'Ridge':'Ridge', 'Lasso':'Lasso', 'PLS':'PLS'},
    'Enquetes': {'Likert':'Échelles de Likert (1 à 5)', 'Shares':'Simulation de préférences'},
    'Qualite': {'IMR':'Carte I-MR', 'Pareto':'Pareto'}
}
methods = {key for group in menus.values() for key in group}
mixed = {'Profile','Pareto','FAMD','Likert'}
scaled = {'PAM','DBSCAN','HCPC','Stability','MDS','MFA','Ridge','Lasso','PLS'}
hints = {
    'Partial':'La dernière variable sert de contrôle. Sélectionnez au moins trois variables.',
    'HCPC':'Classification sur les deux premiers axes de l’ACP.',
    'MDS':'Distances euclidiennes entre les observations.',
    'FAMD':'Placez les variables numériques avant les qualitatives.',
    'MFA':'Deux groupes de variables numériques contiguës.',
    'Stability':'20 sous-échantillons de 80 % des observations.',
    'Likert':'Une colonne par question. Réponses entières de 1 à 5.',
    'Shares':'Une ligne par option, une colonne d’utilités par répondant.',
    'IMR':'Une seule variable, dans l’ordre chronologique.',
    'Pareto':'Une colonne de catégories et, si nécessaire, une colonne de poids.',
}

def extra(method, ids, names, values, k, scale, reference, table):
    p = len(names)
    if method == 'Profile':
        r = exploration.profile(values)
        table(['Variable','Présents','Manquants','Numériques','Textes','Distincts'],
              [[n,*[c[t] for t in ('n','missing','numeric','text','distinct')]] for n,c in zip(names,r['columns'])])
        table(['Doublons hors ID'],[[r['duplicates']]])
        return
    if method == 'Pareto':
        if p > 2:
            raise ValueError(hints[method])
        r = quality.pareto([x[0] for x in values], [x[1] for x in values] if p==2 else None)
        table(['Catégorie','Poids','Part','Cumul'], r['rows'])
        table(['Total','Exclus'],[[r['total'],r['excluded']]])
        return
    if method == 'Likert':
        r = marketing.likert(values)
        table(['Question','Validés','Manquants','Q1','Médiane','Q3'],[[n,*a] for n,a in zip(names,r['summaries'])])
        table(['Effectifs','1','2','3','4','5'],[[n,*a] for n,a in zip(names,r['counts'])])
        return
    if method in ('FAMD','MFA'):
        if not 1<=k<p or any(x is None or str(x).strip()=='' for row in values for x in row):
            raise ValueError(hints[method]+' Vérifiez la séparation et les cellules vides.')
        left = np.array([row[:k] for row in values],float)
        right = [row[k:] for row in values]
        r = multivariate.famd(left,right) if method=='FAMD' else multivariate.mfa_quantitative([left,np.array(right,float)],scale)
        table(['Axe','Valeur propre','Part'],[(i+1,v,v/sum(r['eig'])) for i,v in enumerate(r['eig'])])
        return coordinates(ids,r['scores'],table)
    X = np.array(values,float)
    if not np.isfinite(X).all():
        raise ValueError('Valeurs numériques finies requises.')
    if method=='Outliers':
        fences, flags = exploration.iqr_outliers(X)
        table(['Variable','N','Q1','Q3','Borne basse','Borne haute','Note','Atypiques'],
              [[n,*f,int(c.sum())] for n,f,c in zip(names,fences,flags.T)])
        table(['ID','Variable','Valeur'],[(ids[i],names[j],X[i,j]) for i,j in zip(*np.where(flags))])
    elif method=='Partial':
        if p<3:
            raise ValueError(hints[method])
        r=exploration.partial_correlations(X[:,:-1],X[:, -1:])
        table(['Contrôle','N','ddl'],[[names[-1],r['n'],r['df']]])
        for label,key in [('Corrélation','correlation'),('p','pvalue')]:
            table([label,*names[:-1]],[[n,*row] for n,row in zip(names,r[key])])
    elif method=='Shares':
        r=marketing.preference_shares(X)
        table(['Option','Utilité moyenne','Premier choix','Indice logit'],zip(ids,r['mean'],r['first'],r['logit']))
    elif method=='IMR':
        if p!=1:
            raise ValueError(hints[method])
        r=quality.imr(X[:,0])
        table(['Carte','Limite inf.','Centre','Limite sup.'],[['I',*r['limits']],['MR',*r['rlimits']]])
        table(['ID',names[0],'Hors limites','Étendue mobile','Alerte MR'],zip(ids,X[:,0],r['flags'],[None,*r['ranges']],[None,*r['rflags']]))
    elif method in ('Ridge','Lasso','PLS'):
        grid = range(1,min(10,p-1)+1) if method=='PLS' else [.001,.01,.1,1,10,100]
        r=models.predictive_cv(X[:,:-1],X[:,-1],method.lower(),list(grid),scale=scale)
        table(['Réponse','Paramètre','RMSE validation','RMSE ajustement','Plis'],[[names[-1],r['parameter'],r['rmse'],r['train_rmse'],r['folds']]])
        table(['Terme','Coefficient'],zip(['Constante',*names[:-1]],r['b']))
        table(['ID','Observé','Prédit hors pli','Ajusté'],zip(ids,X[:,-1],r['oof'],r['fitted']))
        table(['Paramètre','RMSE','Moyenne','Écart-type','Note'],r['cv'])
        return np.column_stack((X[:,-1],r['oof'])),None,'Observé','Prédit hors pli'
    elif method=='MDS':
        r=ce.classical_mds(ce.euclidean_distances(X,scale))
        return coordinates(ids,r['coords'],table)
    elif method=='Stability':
        r=ce.stability(X,k,scale=scale)
        table(['Classes','Taille','Échecs'],[[k,r['m'],len(r['failures'])]])
        table(['Répétition','Rand ajusté'],r['scores'])
    else:
        points=X
        if method=='PAM':
            r=ce.dissimilarity_clustering(ce.euclidean_distances(X,scale),k)
            table(['Classe','Médoïde'],[[j+1,ids[i]] for j,i in enumerate(r['medoids'])])
        elif method=='DBSCAN':
            r=ce.dbscan(X,reference,k,scale)
            table(['Classes','Bruit','Epsilon','Min. points'],[[r['k'],sum(r['noise']),reference,k]])
        elif method=='HCPC':
            r=ce.hcpc(X,2,k,scale)
            points=r['scores']
            names=['Axe 1','Axe 2']
        else:
            raise ValueError(method)
        table(['ID','Classe','Silhouette'],[(i,'Bruit' if g<0 else g+1,s) for i,g,s in zip(ids,r['labels'],r['silhouette'])])
        if points.shape[1]>=2:
            return points[:,:2],r['labels'],names[0],names[1]

def coordinates(ids,points,table):
    table(['ID',*[f'Axe {j+1}' for j in range(points.shape[1])]],[[i,*r] for i,r in zip(ids,points)])
    if points.shape[1]>=2:
        return points[:,:2],None,'Axe 1','Axe 2'
