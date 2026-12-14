"""Preference simulation and ordinal questionnaire summaries."""
from librestats.core.data import missing


def preference_shares(utilities,sensitivity=1.):
    """Conditional shares for specified alternatives, respondents equally weighted.

    Equal first-choice ties split; softmax on respondent-level utilities. These
    are scenario indices, not calibrated market shares or choice probabilities.
    """
    import numpy as np
    from scipy.special import softmax
    U=np.asarray(utilities,float)
    if U.ndim!=2 or U.shape[0]<2 or U.shape[1]<1 or not np.isfinite(U).all() or not np.isfinite(sensitivity) or sensitivity<=0:
        raise ValueError('At least two alternatives, finite utilities and positive sensitivity required.')
    centered=U-U.max(0)
    ties=np.isclose(centered,0,rtol=0,atol=1e-10)
    first=(ties/ties.sum(0)).mean(1)
    with np.errstate(over='ignore'):
        logits=centered*sensitivity
    if np.isnan(logits).any():raise ValueError('Invalid logit sensitivity.')
    share=softmax(logits,axis=0).mean(1)
    return dict(first=first,logit=share,mean=U.mean(1))


def likert(rows,low=1,high=5,reverse=(),scale_score=False):
    """Discrete ordinal summaries; optional complete-case scale score and alpha."""
    import numpy as np
    from librestats.core.exploration import numeric
    A=np.asarray(rows,object)
    if A.ndim!=2 or A.shape[0]<2 or A.shape[1]<1 or high<=low or high-low>19:
        raise ValueError('Likert: 2–20 integer levels and at least two observations.')
    levels=np.arange(low,high+1); X=np.full(A.shape,np.nan)
    for i,j in np.ndindex(A.shape):
        v=A[i,j]
        if missing(v):continue
        if not numeric(v) or v!=int(v) or not low<=v<=high:raise ValueError(f'Value outside Likert scale: row {i+1}, item {j+1}.')
        X[i,j]=low+high-v if j in reverse else v
    counts=np.array([[(X[:,j]==l).sum() for l in levels] for j in range(X.shape[1])]); valid=counts.sum(1)
    proportions=np.divide(counts,valid[:,None],out=np.full(counts.shape,np.nan),where=valid[:,None]>0)
    summaries=[]
    for j in range(X.shape[1]):
        x=X[np.isfinite(X[:,j]),j]
        quant=np.quantile(x,[.25,.5,.75],method='inverted_cdf') if len(x) else [np.nan]*3
        summaries.append((len(x),len(X)-len(x),*quant))
    mask=np.isfinite(X).all(1); result=dict(levels=levels,X=X,counts=counts,proportions=proportions,summaries=summaries,mask=mask)
    if scale_score:
        Z=X[mask]; n,p=Z.shape
        if n<2 or p<2:raise ValueError('Scale score: at least two items and two complete rows required.')
        total=Z.sum(1); var=total.var(ddof=1)
        alpha=p/(p-1)*(1-Z.var(0,ddof=1).sum()/var) if var>0 else np.nan
        itemtotal=[]
        for j in range(p):
            v=Z[:,j]; other=total-v
            itemtotal.append(float(np.corrcoef(v,other)[0,1]) if np.ptp(v)>0 and np.ptp(other)>0 else np.nan)
        result.update(alpha=alpha,scores=total/p,itemtotal=np.array(itemtotal))
    return result
