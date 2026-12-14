"""core.clustering — LibreStats."""


def standardize(X):
    """Center and scale columns using R scale() sample SD (n - 1)."""
    import numpy as np
    X = np.asarray(X, dtype=float)
    if X.ndim != 2 or X.shape[0] < 2 or X.shape[1] == 0:
        raise ValueError('Effectif ou nombre de variables insuffisant.')
    if not np.isfinite(X).all():
        raise ValueError('Valeurs non finies.')
    sd = X.std(axis=0, ddof=1)
    if np.any(sd == 0) or not np.isfinite(sd).all():
        raise ValueError('Retirer les variables constantes ou non valides.')
    return (X - X.mean(axis=0)) / sd


def calcul(X,k,scale,starts,iterations,seed,kmax,method='kmeans'):
    import numpy as np
    from sklearn.cluster import KMeans
    from sklearn.metrics import silhouette_samples
    from sklearn.decomposition import PCA
    from scipy.cluster.hierarchy import linkage, cut_tree
    n,p=X.shape
    if not 2 <= k < n: raise ValueError('2 <= k < n requis.')
    if np.any(np.ptp(X,axis=0)==0): raise ValueError('Retirer les variables constantes.')
    Z=standardize(X) if scale else X.copy()
    T=float(np.sum((Z-Z.mean(axis=0))**2))
    curve=[]; tree=None; nit=None
    if method=='kmeans':
        distinct=len(np.unique(Z,axis=0))
        if k>distinct: raise ValueError('k dépasse le nombre de profils distincts.')
        def fit(q):
            return KMeans(n_clusters=q,n_init=starts,max_iter=iterations,random_state=seed,init='k-means++').fit(Z)
        km=fit(k); labels=km.labels_; nit=int(km.n_iter_)
        for q in range(1,min(kmax,distinct,n)+1):
            m=km if q==k else fit(q)
            curve.append((q,float(m.inertia_),1-float(m.inertia_)/T))
    elif method in ('ward','single','complete','average'):
        tree=linkage(Z,method=method); labels=cut_tree(tree,n_clusters=[k]).ravel()
    else: raise ValueError('Méthode inconnue.')
    if len(np.unique(labels))!=k: raise ValueError('Partition incomplète.')
    centers=np.array([Z[labels==g].mean(axis=0) for g in range(k)])
    original=np.array([X[labels==g].mean(axis=0) for g in range(k)])
    W=float(np.sum((Z-centers[labels])**2))
    sil=silhouette_samples(Z,labels)
    pca=PCA(n_components=min(2,p)); coords=pca.fit_transform(Z)
    return dict(Z=Z,labels=labels,centers=centers,original=original,T=T,W=W,sil=sil,curve=curve,coords=coords,pca=pca,tree=tree,iterations=nit)


def _characterize(names,values,labels,k):
    import numpy as np
    from scipy.stats import chi2_contingency, f_oneway
    out=[]; tests=[]; n=len(labels)
    for j,name in enumerate(names):
        raw=values[:,j]; valid=np.array([v!='' and (not isinstance(v,(int,float)) or np.isfinite(v)) for v in raw])
        v=raw[valid]; l=labels[valid]; N=len(v)
        if not N: continue
        if all(isinstance(x,(int,float)) for x in v):
            v=v.astype(float); mu=v.mean(); sd=v.std(); rows=[('Classe','n valide','Moyenne','Écart-type (n-1)','v-test descriptif')]
            groups=[]
            for g in range(k):
                x=v[l==g]; m=len(x); groups.append(x)
                se=sd*np.sqrt((N-m)/(m*(N-1))) if N>1 and 0<m<N else 0
                rows.append((g+1,m,float(x.mean()) if m else '',float(x.std(ddof=1)) if m>1 else '',float((x.mean()-mu)/se) if se else ''))
            if all(len(x)>0 for x in groups) and N>k and sd>0:
                import warnings
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore'); f,p=f_oneway(*groups)
                if np.isfinite(p): tests.append((name,'ANOVA',float(f) if np.isfinite(f) else 'Inf',float(p),''))
            out.append(('Caractérisation quantitative — '+name,rows))
        else:
            v=np.array([str(x) for x in v]); cats=sorted(set(v)); tab=np.array([[sum((l==g)&(v==c)) for c in cats] for g in range(k)])
            rows=[('Modalité','% global',*[f'Classe {g+1} (%)' for g in range(k)])]
            for i,c in enumerate(cats): rows.append((str(c),float(100*tab[:,i].sum()/N),*[float(100*tab[g,i]/tab[g].sum()) if tab[g].sum() else '' for g in range(k)]))
            deviations=[('Modalité',*[f'Classe {g+1} (points de %)' for g in range(k)])]
            for i,c in enumerate(cats): deviations.append((str(c),*[float(100*(tab[g,i]/tab[g].sum()-tab[:,i].sum()/N)) if tab[g].sum() else '' for g in range(k)]))
            out.append(('Sur/sous-représentation — '+name+' (écarts au profil global)',deviations))
            t=tab[tab.sum(axis=1)>0]
            if min(t.shape)>1:
                chi,p,df,expected=chi2_contingency(t,correction=False); cr=float(np.sqrt(chi/(N*min(t.shape[0]-1,t.shape[1]-1))))
                tests.append((name,'Khi-deux',float(chi),float(p),f'V de Cramér={cr:.4f}; effectifs attendus <5 : {int((expected<5).sum())}/{expected.size}'))
            out.append(('Caractérisation qualitative — '+name,rows))
    if tests:
        order=sorted(range(len(tests)),key=lambda i:tests[i][3]); adj=[0.]*len(tests); prev=0.
        for rank,i in enumerate(order): prev=max(prev,min(1.,(len(tests)-rank)*tests[i][3])); adj[i]=prev
        out.append(('Tests exploratoires — correction de Holm',[('Variable','Test','Statistique','p brute','p Holm','Note')]+[(a,b,c,p,adj[i],note) for i,(a,b,c,p,note) in enumerate(tests)]+[('Prudence : partition estimée, hypothèses des tests à vérifier.',)]))
    return out
