"""Additional clustering methods, dissimilarities and classical MDS."""
from librestats.core.clustering import standardize
from librestats.core.data import missing
from librestats.core.factorial import pca_engine


def finite_matrix(X):
    import numpy as np
    X=np.asarray(X,float)
    if X.ndim!=2 or len(X)<2 or X.shape[1]<1 or not np.isfinite(X).all():
        raise ValueError('Complete finite numeric matrix required / Matrice numérique complète requise.')
    return X


def check_distance(D):
    import numpy as np
    D=np.asarray(D,float)
    if D.ndim!=2 or D.shape[0]!=D.shape[1] or len(D)<2 or not np.isfinite(D).all() or np.any(D<0) or not np.allclose(D,D.T,rtol=1e-10,atol=1e-12) or not np.allclose(np.diag(D),0,rtol=0,atol=1e-12):
        raise ValueError('Symmetric nonnegative dissimilarities with zero diagonal required.')
    D=(D+D.T)/2; np.fill_diagonal(D,0)
    return D


def gower(rows, numeric_mask):
    """Equal variable weights, continuous range normalization, nominal matches.

    Complete observations only. Constant variables contribute zero but remain in the
    denominator (R daisy convention for complete data); this is reported. No asymmetric binary or ordinal coding.
    """
    import numpy as np
    from librestats.core.exploration import numeric
    X=np.asarray(rows,object); n,p=X.shape if X.ndim==2 else (0,0)
    if not 2<=n<=1000 or p<1 or len(numeric_mask)!=p or any(missing(v) for v in X.flat):
        raise ValueError('Gower: complete data, 2–1000 observations, explicit variable types.')
    D=np.zeros((n,n)); active=[]; constants=[]
    for j,quant in enumerate(numeric_mask):
        if quant:
            if not all(numeric(v) for v in X[:,j]):raise ValueError('Non-numeric quantitative variable.')
            v=X[:,j].astype(float); span=np.ptp(v)
            if span==0:constants.append(j);continue
            v=(v-v.min())/span
            D+=np.abs(v[:,None]-v[None,:])
        else:
            v=np.array(list(map(str,X[:,j])))
            if len(set(v))==1:constants.append(j);continue
            D+=(v[:,None]!=v[None,:])
        active.append(j)
    if not active:raise ValueError('No nonconstant variable / Aucune variable non constante.')
    return D/p,active,constants


def euclidean_distances(X,scale=False):
    from scipy.spatial.distance import pdist, squareform
    X=finite_matrix(X)
    if len(X)>1000:raise ValueError('Maximum 1000 observations for a distance matrix.')
    return squareform(pdist(standardize(X) if scale else X))


def pam(D,k,max_iter=100):
    """Deterministic PAM BUILD + best SWAP; local optimum, not global guarantee."""
    import numpy as np
    D=check_distance(D); n=len(D)
    if not 2<=k<n or n>500 or k>30 or not 1<=max_iter<=200:
        raise ValueError('PAM: 2 <= k < n, n<=500, k<=30, iterations 1–200.')
    med=[int(np.argmin(D.sum(0)))]; nearest=D[:,med[0]].copy()
    tolerance=1e-12*max(float(D.max())*n,np.finfo(float).tiny)
    for _ in range(k-1):
        costs=np.minimum(nearest[:,None],D).sum(0); costs[med]=np.inf; j=int(costs.argmin())
        if nearest.sum()-costs[j]<=tolerance:raise ValueError('k exceeds number of distinct profiles.')
        med.append(j); nearest=np.minimum(nearest,D[:,j])
    initial=float(nearest.sum()); converged=False; swaps=0
    for _ in range(max_iter):
        distances=D[:,med]; labels=distances.argmin(1); nearest=distances.min(1); second=np.partition(distances,1,axis=1)[:,1]; old=float(nearest.sum())
        cand=np.array([i for i in range(n) if i not in med],int); best=old; move=None
        for j in range(k):
            base=np.where(labels==j,second,nearest)
            costs=np.minimum(base[:,None],D[:,cand]).sum(0); q=int(costs.argmin())
            if costs[q]<best-tolerance:best=float(costs[q]);move=(j,int(cand[q]))
        if move is None:converged=True;break
        med[move[0]]=move[1];swaps+=1
    dist=D[:,med]; labels=dist.argmin(1)
    if len(set(labels))!=k:raise ValueError('Empty medoid cluster / Classe vide.')
    return dict(labels=labels,medoids=np.array(med),distances=dist.min(1),objective=float(dist.min(1).sum()),initial=initial,swaps=swaps,converged=converged)


def dissimilarity_clustering(D,k,method='pam'):
    import numpy as np
    from sklearn.metrics import silhouette_samples
    from scipy.cluster.hierarchy import linkage,cut_tree
    from scipy.spatial.distance import squareform
    D=check_distance(D)
    if not 2<=k<len(D) or D.max()==0:raise ValueError('2 <= k < n and nonzero dissimilarities required.')
    if method=='pam':r=pam(D,k)
    elif method in ('average','complete'):
        tree=linkage(squareform(D),method=method); labels=cut_tree(tree,n_clusters=[k]).ravel()
        med=[]
        for g in range(k):
            idx=np.flatnonzero(labels==g)
            if not len(idx):raise ValueError('Empty cluster.')
            med.append(idx[np.argmin(D[np.ix_(idx,idx)].sum(0))])
        distance=D[np.arange(len(D)),np.array(med)[labels]]
        r=dict(labels=labels,medoids=np.array(med),distances=distance,objective=float(distance.sum()),tree=tree)
    else:raise ValueError('Use PAM, average or complete; Ward requires Euclidean geometry.')
    r['silhouette']=silhouette_samples(D,r['labels'],metric='precomputed')
    return r


def dbscan(X,eps,min_samples=5,scale=True):
    import numpy as np
    from sklearn.cluster import DBSCAN
    from sklearn.metrics import silhouette_samples
    X=finite_matrix(X)
    if len(X)>5000 or not np.isfinite(eps) or eps<=0 or not 2<=min_samples<=len(X):raise ValueError('DBSCAN: eps>0, 2<=min_samples<=n<=5000.')
    Z=standardize(X) if scale else X
    model=DBSCAN(eps=eps,min_samples=min_samples).fit(Z); labels=model.labels_; noise=labels==-1; core=np.zeros(len(X),bool);core[model.core_sample_indices_]=True
    sil=np.full(len(X),np.nan); k=len(set(labels[~noise]))
    if 2<=k<(~noise).sum():sil[~noise]=silhouette_samples(Z[~noise],labels[~noise])
    return dict(labels=labels,noise=noise,core=core,silhouette=sil,k=k,Z=Z)


def hcpc(X,components,k,scale=True,consolidate=True,seed=42):
    import numpy as np
    from scipy.cluster.hierarchy import linkage,cut_tree
    from sklearn.cluster import KMeans
    from sklearn.metrics import silhouette_samples
    X=finite_matrix(X); n=len(X)
    if n>3000 or not 2<=k<n:raise ValueError('HCPC: 2<=k<n<=3000.')
    eig,F,*_=pca_engine(X,scale)
    if not 1<=components<=len(eig):raise ValueError('Requested components exceed nonzero PCA rank.')
    Z=F[:,:components]; tree=linkage(Z,method='ward'); original=cut_tree(tree,n_clusters=[k]).ravel()
    def centroids(lab):return np.array([Z[lab==g].mean(0) for g in range(k)])
    centers=centroids(original); initial=float(np.sum((Z-centers[original])**2)); labels=original.copy()
    if consolidate:
        model=KMeans(n_clusters=k,init=centers,n_init=1,random_state=seed,max_iter=300).fit(Z); labels=model.labels_
        if len(set(labels))!=k:raise ValueError('Consolidation produced fewer than k classes.')
    centers=centroids(labels); W=float(np.sum((Z-centers[labels])**2)); T=float(np.sum((Z-Z.mean(0))**2))
    return dict(labels=labels,ward_labels=original,tree=tree,scores=Z,eig=eig,initial=initial,W=W,T=T,silhouette=silhouette_samples(Z,labels),centers=centers)


def stability(X,k,repeats=20,fraction=.8,seed=42,method='kmeans',scale=True):
    import numpy as np
    from sklearn.cluster import KMeans
    from sklearn.metrics import adjusted_rand_score
    from scipy.cluster.hierarchy import linkage,cut_tree
    X=finite_matrix(X); n=len(X); m=int(np.floor(n*fraction))
    if n>2000 or not 2<=k<m<n or not 5<=repeats<=100 or not 0<fraction<1 or not 0<=seed<2**32:
        raise ValueError('Stability: 2<=k<subsample<n<=2000, repeats 5–100, fraction (0,1).')
    if method not in ('kmeans','ward'):raise ValueError('K-means or Ward required.')
    rng=np.random.default_rng(seed)
    def fit(A,s):
        Z=standardize(A) if scale else A
        if len(np.unique(Z,axis=0))<k:raise ValueError('Too few distinct profiles.')
        if method=='kmeans':return KMeans(n_clusters=k,n_init=10,random_state=s).fit_predict(Z)
        return cut_tree(linkage(Z,method='ward'),n_clusters=[k]).ravel()
    reference=fit(X,seed); scores=[]; failures=[]
    for i in range(repeats):
        idx=np.sort(rng.choice(n,m,replace=False)); s=int(rng.integers(0,2**32-1))
        try:lab=fit(X[idx],s)
        except ValueError as exc: failures.append((i+1,str(exc)));continue
        scores.append((i+1,float(adjusted_rand_score(reference[idx],lab))))
    if not scores:raise ValueError('All subsample fits failed.')
    return dict(reference=reference,scores=scores,failures=failures,m=m)


def classical_mds(D):
    """Classical scaling (Torgerson / R cmdscale), retaining positive eigenvalues."""
    import numpy as np
    D=check_distance(D); n=len(D)
    if n>1000:raise ValueError('MDS maximum 1000 observations.')
    A=D**2; B=-.5*(A-A.mean(0)[None,:]-A.mean(1)[:,None]+A.mean())
    eig,V=np.linalg.eigh(B); order=np.argsort(eig)[::-1]; eig=eig[order]; V=V[:,order]
    tol=np.finfo(float).eps*n*max(abs(eig).max(),np.finfo(float).tiny); keep=eig>tol
    if not keep.any():raise ValueError('Zero positive inertia / Inertie positive nulle.')
    return dict(eig=eig,coords=V[:,keep]*np.sqrt(eig[keep]),positive=eig[keep],negative=eig[eig < -tol])
