"""Exploratory statistics with explicit missing-data conventions."""
from collections import Counter
from numbers import Real
from librestats.core.data import missing


def numeric(value):
    import numpy as np
    return isinstance(value, Real) and np.isfinite(value)


def numeric_with_missing(rows):
    """Blanks -> NaN; never coerce a numeric-looking string into a number."""
    import numpy as np
    out=[]
    for i,row in enumerate(rows):
        line=[]
        for j,v in enumerate(row):
            if missing(v): line.append(np.nan)
            elif numeric(v): line.append(float(v))
            else: raise ValueError(f'Non-numeric value / Valeur non numérique : row {i+1}, column {j+1}')
        out.append(line)
    return np.asarray(out,float)


def profile(rows):
    """Column types, missing values, distinct counts, duplicate rows and patterns."""
    import numpy as np
    rows=[tuple('' if missing(v) else v for v in r) for r in rows]
    if not rows or not rows[0] or any(len(r)!=len(rows[0]) for r in rows):
        raise ValueError('Invalid data table / Tableau invalide.')
    summaries=[]
    for col in zip(*rows):
        observed=[v for v in col if not missing(v)]
        nnum=sum(numeric(v) for v in observed)
        ntext=sum(isinstance(v,str) for v in observed)
        kind='empty' if not observed else 'numeric' if nnum==len(observed) else 'categorical' if ntext==len(observed) else 'mixed/invalid'
        summaries.append(dict(n=len(observed),missing=len(col)-len(observed),numeric=nnum,text=ntext,distinct=len(set(observed)),kind=kind))
    patterns=Counter(tuple(j for j,v in enumerate(r) if missing(v)) for r in rows)
    counts=Counter(rows)
    duplicate_mask=[counts[r]>1 for r in rows]
    return dict(columns=summaries,patterns=patterns,duplicates=sum(v-1 for v in counts.values()),duplicate_mask=duplicate_mask,
                missing_per_row=np.array([sum(missing(v) for v in r) for r in rows],int))


def correlations(X, method='pearson'):
    """Pairwise complete cases, with pairwise counts; undefined r = NaN."""
    import numpy as np
    from scipy.stats import rankdata
    X=np.asarray(X,float)
    if X.ndim!=2 or X.shape[0]<2 or X.shape[1]<1 or np.isinf(X).any():
        raise ValueError('Invalid numeric matrix / Matrice numérique invalide.')
    if method not in ('pearson','spearman'):
        raise ValueError('Unknown correlation.')
    p=X.shape[1]; C=np.full((p,p),np.nan); N=np.zeros((p,p),int)
    for i in range(p):
        for j in range(i,p):
            mask=np.isfinite(X[:,i])&np.isfinite(X[:,j]); x,y=X[mask,i],X[mask,j]
            N[i,j]=N[j,i]=len(x)
            if len(x)<2 or np.ptp(x)==0 or np.ptp(y)==0: continue
            if method=='spearman': x,y=rankdata(x),rankdata(y)
            x=x-x.mean(); y=y-y.mean(); r=float(x@y/(np.linalg.norm(x)*np.linalg.norm(y)))
            C[i,j]=C[j,i]=np.clip(r,-1,1)
    return C,N


def iqr_outliers(X, factor=1.5):
    """Tukey fences (R type-7 quantiles). Constant IQR is explicitly flagged."""
    import numpy as np
    X=np.asarray(X,float)
    if X.ndim!=2 or np.isinf(X).any() or not np.isfinite(factor) or factor<=0:
        raise ValueError('Invalid data or fence multiplier.')
    flags=np.zeros(X.shape,bool); fences=[]
    for j in range(X.shape[1]):
        x=X[np.isfinite(X[:,j]),j]
        if len(x)<4:
            fences.append((len(x),np.nan,np.nan,np.nan,np.nan,'n<4')); continue
        q1,q3=np.quantile(x,[.25,.75]); iqr=q3-q1; lo=q1-factor*iqr; hi=q3+factor*iqr
        flags[:,j]=np.isfinite(X[:,j])&((X[:,j]<lo)|(X[:,j]>hi))
        fences.append((len(x),q1,q3,lo,hi,'IQR=0' if iqr==0 else ''))
    return fences,flags


def partial_correlations(targets, controls):
    """Pearson residual correlations on common complete cases; classical t tests."""
    import numpy as np
    from scipy.stats import t
    A=np.asarray(targets,float); B=np.asarray(controls,float)
    if A.ndim!=2 or B.ndim!=2 or len(A)!=len(B) or A.shape[1]<2 or np.isinf(A).any() or np.isinf(B).any():
        raise ValueError('At least two targets and a conformable control matrix required.')
    mask=np.isfinite(A).all(1)&np.isfinite(B).all(1)
    A=A[mask]; B=B[mask]; n=len(A); q=B.shape[1]; df=n-q-2
    if df<=0:
        raise ValueError('Insufficient complete cases / Effectif complet insuffisant.')
    if q:
        B=B-B.mean(0); sd=B.std(0)
        if np.any(sd==0): raise ValueError('Constant control / Contrôle constant.')
        B=B/sd
    design=np.column_stack([np.ones(n),B]); rank=np.linalg.matrix_rank(design)
    if rank!=q+1: raise ValueError('Collinear controls / Contrôles colinéaires.')
    A=A-A.mean(0)
    if np.any(A.std(0)==0): raise ValueError('Constant target / Variable cible constante.')
    A=A/A.std(0)
    E=A-design@np.linalg.lstsq(design,A,rcond=None)[0]
    if np.any(np.linalg.norm(E,axis=0)<=1e-10*np.sqrt(n)):
        raise ValueError('Target explained exactly by controls / Cible entièrement expliquée par les contrôles.')
    C,_=correlations(E); P=np.full(C.shape,np.nan)
    for i in range(len(C)):
        for j in range(i+1,len(C)):
            r=C[i,j]; p=0.0 if abs(r)==1 else float(2*t.sf(abs(r)*np.sqrt(df/(1-r*r)),df))
            P[i,j]=P[j,i]=p
    return dict(correlation=C,pvalue=P,n=n,df=df,mask=mask)
