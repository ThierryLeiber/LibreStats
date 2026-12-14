"""Descriptive statistics without spreadsheet access."""


def compute_descriptives(X):
    import numpy as np
    from scipy import stats
    X=np.asarray(X,float)
    if X.ndim!=2 or len(X)<2 or X.shape[1]<1 or not np.isfinite(X).all():
        raise ValueError('Deux observations numériques finies au minimum.')
    return dict(n=len(X),mean=X.mean(0),sd=X.std(0,ddof=1),
                quantiles=np.quantile(X,[0,.25,.5,.75,1],axis=0),
                skew=stats.skew(X,axis=0,bias=False),
                covariance=np.atleast_2d(np.cov(X,rowvar=False)),
                correlation=np.atleast_2d(np.corrcoef(X,rowvar=False)))
