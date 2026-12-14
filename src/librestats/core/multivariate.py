"""FAMD, quantitative MFA and exploratory factor analysis; no spreadsheet dependencies.

Uniform observation weights (1/n), as in FactoMineR. AFA is a latent factor
model, not PCA with a rotation. All methods require complete observations.
"""
from librestats.core.data import missing
from librestats.core.factorial import rotation_engine


def _matrix(X):
    import numpy as np
    X=np.asarray(X,float)
    if X.ndim!=2 or len(X)<2 or X.shape[1]<1 or not np.isfinite(X).all():
        raise ValueError('Finite complete matrix required / Matrice complète finie requise.')
    return X


def weighted_svd(Z):
    """PCA of already centered/weighted columns, with uniform row weights."""
    import numpy as np
    Z=_matrix(Z); n=len(Z)
    U,s,Vt=np.linalg.svd(Z,full_matrices=False)
    keep=s>np.finfo(float).eps*max(Z.shape)*s[0]
    if not keep.any():raise ValueError('Zero inertia / Inertie nulle.')
    U,s,Vt=U[:,keep],s[keep],Vt[keep]
    eig=s*s/n; F=U*s; V=Vt.T
    norm=(Z*Z).sum(1); cos2=np.divide(F*F,norm[:,None],out=np.zeros_like(F),where=norm[:,None]>0)
    return dict(eig=eig,scores=F,vectors=V,contrib=100*U*U,cos2=cos2,column_contrib=100*V*V)


def famd(numeric, categorical):
    """FAMD via SVD of centered quantitative and MCA-coded categorical blocks.

    Quantitative columns are divided by population SD. Each indicator column
    is (indicator-frequency)/sqrt(frequency). No imputation or ordinal coding.
    Qualitative variable association = eta squared; quantitative = r squared.
    """
    import numpy as np
    Q=_matrix(numeric); A=np.asarray(categorical,object); n=len(Q)
    if A.ndim!=2 or len(A)!=n or A.shape[1]==0 or any(missing(v) for v in A.flat):
        raise ValueError('Complete quantitative and categorical variables required / Variables quantitatives et qualitatives complètes requises.')
    sd=Q.std(0)
    if np.any(sd==0):raise ValueError('Constant quantitative variable / Variable quantitative constante.')
    Q=(Q-Q.mean(0))/sd; blocks=[Q]; levels=[]; slices=[]; pos=Q.shape[1]
    for col in A.T:
        strings=np.array(list(map(str,col))); lev=sorted(set(strings))
        if len(lev)<2:raise ValueError('Constant categorical variable / Variable qualitative constante.')
        if n*(pos+len(lev))>2_000_000:raise ValueError('Disjunctive table too large / Tableau disjonctif trop grand.')
        G=np.column_stack([strings==v for v in lev]).astype(float); p=G.mean(0)
        blocks.append((G-p)/np.sqrt(p)); levels.append(lev); slices.append(slice(pos,pos+len(lev)));pos+=len(lev)
    if n*pos>2_000_000:raise ValueError('Disjunctive table too large / Tableau disjonctif trop grand.')
    Z=np.column_stack(blocks); r=weighted_svd(Z); F=r['scores']; eig=r['eig']; V=r['vectors']; norm=np.sqrt(eig)
    correlation=Q.T@F/n/norm
    association=[x*x for x in correlation]; modality=[]; contribution=[v for v in r['column_contrib'][:Q.shape[1]]]
    for col,lev,sl in zip(A.T,levels,slices):
        strings=np.array(list(map(str,col)))
        coords=np.array([F[strings==v].mean(0) for v in lev]); frequencies=np.array([np.mean(strings==v) for v in lev])
        eta2=(frequencies[:,None]*coords**2).sum(0)/eig
        association.append(eta2); modality.append(coords); contribution.append(r['column_contrib'][sl].sum(0))
    r.update(Z=Z,levels=levels,correlation=correlation,association=np.asarray(association),modality=modality,variable_contrib=np.asarray(contribution))
    return r


def mfa_quantitative(groups, scale=True):
    """MFA for quantitative groups (all normalized or all centered).

    Each group's weighted PCA has first eigenvalue one. Global scores are the
    average of group-specific partial scores, whose barycenter is the global map.
    """
    import numpy as np
    if len(groups)<2:raise ValueError('At least two groups / Au moins deux groupes.')
    matrices=[]; first=[]; slices=[]; pos=0; original=[]
    for X in groups:
        X=_matrix(X)
        if matrices and len(X)!=len(matrices[0]):raise ValueError('Aligned observations required.')
        X=X-X.mean(0); sd=X.std(0)
        if np.any(sd==0):raise ValueError('Constant variable / Variable constante.')
        if scale:X=X/sd
        original.append(X)
        lam=np.linalg.svd(X,compute_uv=False)[0]**2/len(X)
        first.append(lam); matrices.append(X/np.sqrt(lam)); slices.append(slice(pos,pos+X.shape[1]));pos+=X.shape[1]
    Z=np.column_stack(matrices); r=weighted_svd(Z); k=len(groups); V=r['vectors']; F=r['scores']; eig=r['eig']; n=len(Z)
    partial=[k*Z[:,sl]@V[sl] for sl in slices]
    contrib=np.array([r['column_contrib'][sl].sum(0) for sl in slices])
    correlations=np.column_stack(original).T@F/n/(np.column_stack(original).std(0)[:,None]*np.sqrt(eig))
    r.update(first_eigen=np.array(first),weights=1/np.array(first),partial_scores=partial,group_contrib=contrib,correlation=correlations,Z=Z)
    return r


def efa(X,k,rotation='Varimax',kaiser=True):
    """Maximum-likelihood Gaussian factor analysis, regression scores.

    Orthogonal rotations operate on model loadings, not PCA loadings. Near-zero
    uniqueness and non-convergence are reported instead of hidden.
    """
    import numpy as np
    from sklearn.decomposition import FactorAnalysis
    from sklearn.exceptions import ConvergenceWarning
    import warnings
    X=_matrix(X); n,p=X.shape
    if not 1<=k<p or n<=p or (p-k)**2<p+k:
        raise ValueError('Factor model not identified by parameter count or insufficient n (n>p required).')
    sd=X.std(0)
    if np.any(sd==0):raise ValueError('Constant variable / Variable constante.')
    Z=(X-X.mean(0))/sd
    if np.linalg.matrix_rank(Z)<p:raise ValueError('Singular correlation matrix / Matrice de corrélations singulière.')
    if rotation!='None' and k<2:raise ValueError('Rotation needs at least two factors / Rotation : au moins deux facteurs.')
    fa=FactorAnalysis(n_components=k,svd_method='lapack',max_iter=2000,tol=1e-6)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always',ConvergenceWarning); fa.fit(Z)
    converged=not any(issubclass(w.category,ConvergenceWarning) for w in caught)
    L=fa.components_.T; S=fa.transform(Z); psi=fa.noise_variance_
    LR=L; R=np.eye(k); rotok=True; iterations=0
    if rotation!='None': LR,R,iterations,rotok=rotation_engine(L,rotation,kaiser)
    model=LR@LR.T+np.diag(psi); observed=Z.T@Z/n; residual=observed-model
    off=residual[~np.eye(p,dtype=bool)]
    return dict(loadings=LR,unrotated=L,scores=S@R,uniqueness=psi,communalities=(LR*LR).sum(1),covariance=model,residual=residual,loglik=fa.score(Z)*n,
                rmsr=float(np.sqrt(np.mean(off**2))),iterations=fa.n_iter_,converged=converged,rotation_converged=rotok,rotation_iterations=iterations,
                dof=((p-k)**2-p-k)//2,rotation=R)
