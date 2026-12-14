"""Generalized linear models, penalized prediction and OLS influence diagnostics."""


def _xy(X,y):
    import numpy as np
    X=np.asarray(X,float); y=np.asarray(y,float)
    if X.ndim!=2 or y.ndim!=1 or len(X)!=len(y) or len(y)<3 or not X.shape[1] or not np.isfinite(X).all() or not np.isfinite(y).all():
        raise ValueError('Finite numeric predictors and response required / X et Y numériques complets requis.')
    return X,y


def glm(X,y,family='logit',alpha=.05):
    """Unpenalized canonical GLM, intercept included, complete observations.

    Binomial logit (individual 0/1) or Poisson log link (counts, equal exposure).
    Newton with backtracking and score convergence; classical model-based SE.
    Internal predictor scaling is undone for coefficients and covariance.
    """
    import numpy as np
    from scipy.special import expit,gammaln
    from scipy.optimize import linprog
    from scipy.stats import norm
    X,y=_xy(X,y); n,p=X.shape; q=p+1
    if n<=q or q>100 or not 0<alpha<1:raise ValueError('GLM: n>p+1, at most 100 coefficients, alpha in (0,1).')
    if family=='logit':
        if not np.all(np.isin(y,[0,1])) or len(np.unique(y))!=2:raise ValueError('Logit requires both response values 0 and 1.')
    elif family=='poisson':
        if np.any(y<0) or np.any(y!=np.floor(y)) or y.sum()==0:raise ValueError('Poisson requires nonnegative integer counts, at least one positive.')
    else:raise ValueError('Unknown GLM family.')
    mean=X.mean(0); sd=X.std(0)
    if np.any(sd==0):raise ValueError('Constant predictor.')
    A=np.column_stack([np.ones(n),(X-mean)/sd])
    if np.linalg.matrix_rank(A)<q:raise ValueError('Rank deficient design / Modèle non identifiable.')
    # Detect complete or quasi-complete separation, or a Poisson recession direction.
    if family=='logit':
        M=A*(2*y[:,None]-1)
        lp=linprog(-M.sum(0),A_ub=-M,b_ub=np.zeros(n),bounds=[(-1,1)]*q,method='highs')
    elif (y==0).any():
        Z=A[y==0]; P=A[y>0]
        lp=linprog(Z.sum(0),A_ub=Z,b_ub=np.zeros(len(Z)),A_eq=P,b_eq=np.zeros(len(P)),bounds=[(-1,1)]*q,method='highs')
    else:lp=None
    if lp is not None:
        if not lp.success:raise ValueError('Unable to verify finite maximum likelihood estimate.')
        if lp.fun < -1e-7:raise ValueError('Separation / non-finite maximum likelihood estimate; use another model.')
    b=np.zeros(q); avg=y.mean(); b[0]=np.log(avg/(1-avg)) if family=='logit' else np.log(avg)
    def evaluate(beta):
        eta=A@beta
        if family=='logit':
            mu=expit(eta); w=expit(eta)*expit(-eta)
            loss=np.logaddexp(0,eta)-y*eta
        else:
            with np.errstate(over='ignore',invalid='ignore'):
                mu=np.exp(eta);loss=mu-y*eta+gammaln(y+1)
            w=mu
        return float(loss.sum()),mu,w,eta
    loss,mu,w,eta=evaluate(b); null_ll=-loss
    converged=False
    for it in range(1,151):
        g=A.T@(mu-y); H=A.T@(w[:,None]*A)
        if np.linalg.norm(g,np.inf)<=1e-9*max(n,1,y.sum()):converged=True;break
        try: step=np.linalg.solve(H,g)
        except np.linalg.LinAlgError:raise ValueError('Singular information matrix.') from None
        descent=float(g@step); rate=1.
        for _ in range(45):
            candidate=b-rate*step; L,mu2,w2,eta2=evaluate(candidate)
            if np.isfinite(L) and L<=loss-1e-4*rate*descent+1e-12*max(1,abs(loss)):
                b=candidate;loss,mu,w,eta=L,mu2,w2,eta2;break
            rate*=.5
        else:raise ValueError('GLM line search failed; no reliable inference.')
    if not converged:raise ValueError('GLM did not converge; no inference reported.')
    H=A.T@(w[:,None]*A)
    if np.linalg.matrix_rank(H)<q or np.any(w<=0):raise ValueError('Degenerate information matrix / Information dégénérée.')
    T=np.zeros((q,q));T[0,0]=1;T[0,1:]=-mean/sd;T[1:,1:]=np.diag(1/sd)
    beta=T@b; cov=T@np.linalg.solve(H,np.eye(q))@T.T; se=np.sqrt(np.diag(cov)); z=beta/se; pv=2*norm.sf(abs(z)); crit=norm.ppf(1-alpha/2)
    if family=='logit': dev_contrib=2*(np.logaddexp(0,eta)-y*eta); null_dev=-2*null_ll
    else:
        saturated=np.zeros(n); positive=y>0; saturated[positive]=y[positive]*np.log(y[positive]); saturated-=y+gammaln(y+1)
        dev_contrib=2*(saturated+mu-y*eta+gammaln(y+1)); null_dev=2*(saturated.sum()-null_ll)
    dev_contrib=np.maximum(0,dev_contrib); dev=float(dev_contrib.sum()); pearson=(y-mu)/np.sqrt(w)
    return dict(b=beta,cov=cov,se=se,z=z,p=pv,lo=beta-crit*se,hi=beta+crit*se,fitted=mu,res=y-mu,pearson=pearson,
                dev_res=np.sign(y-mu)*np.sqrt(dev_contrib),deviance=dev,null_deviance=null_dev,loglik=-loss,aic=2*(q+loss),
                df=n-q,dispersion=float(pearson@pearson/(n-q)),iterations=it,alpha=alpha)


def ols_influence(X,y,fitted):
    """Leverages, internally studentized residuals, Cook D, HC3 covariance."""
    import numpy as np
    X,y=_xy(X,y); fitted=np.asarray(fitted,float); A=np.column_stack([np.ones(len(y)),X]); n,p=A.shape
    if fitted.shape!=y.shape or n<=p or np.linalg.matrix_rank(A)!=p:raise ValueError('Invalid OLS fit.')
    Q,_=np.linalg.qr(A,mode='reduced'); h=np.sum(Q*Q,axis=1); e=y-fitted; mse=e@e/(n-p)
    good=(1-h)>1e-10
    r=np.full(n,np.nan); d=np.full(n,np.nan); cov=np.full((p,p),np.nan)
    if mse>0:
        r[good]=e[good]/np.sqrt(mse*(1-h[good]));d[good]=e[good]**2*h[good]/(p*mse*(1-h[good])**2)
    if good.all():
        B=np.linalg.pinv(A)*(e/(1-h))[None,:]; cov=B@B.T
    return dict(leverage=h,studentized=r,cook=d,hc3=cov,mse=mse)


def predictive_cv(X,y,method,grid,folds=5,seed=42,scale=True):
    """Tune Ridge/Lasso/PLS using K-fold OOF RMSE. Scaling is fitted per fold.

    The chosen CV error is a tuning estimate, not independent test performance.
    All methods retain an intercept. Prediction is returned in original units.
    """
    import numpy as np
    import warnings
    from sklearn.linear_model import Ridge,Lasso
    from sklearn.cross_decomposition import PLSRegression
    from sklearn.model_selection import KFold
    from sklearn.exceptions import ConvergenceWarning
    X,y=_xy(X,y); n,p=X.shape
    if n>20000 or p>200:raise ValueError('Predictive models: maximum 20000 observations and 200 predictors.')
    if not 2<=folds<=min(n,20) or n-int(np.ceil(n/folds))<3 or not 0<=seed<2**32:raise ValueError('Invalid CV folds or seed (at least 3 training rows).')
    grid=sorted(set(float(a) for a in grid))
    if not 1<=len(grid)<=30 or not np.isfinite(grid).all() or any(v<=0 for v in grid):raise ValueError('Grid: 1–30 positive finite values.')
    if method not in ('ridge','lasso','pls'):raise ValueError('Unknown predictive method.')
    if method=='pls' and any(v!=int(v) for v in grid):raise ValueError('PLS components must be positive integers.')
    if np.ptp(y)==0:raise ValueError('Constant response.')
    def fit(A,b,param):
        center=A.mean(0); s=A.std(0,ddof=1) if scale else np.ones(A.shape[1]);s=np.where(s>0,s,1.)
        Z=(A-center)/s
        if method=='ridge':model=Ridge(alpha=param,solver='svd')
        elif method=='lasso':model=Lasso(alpha=param,max_iter=20000,tol=1e-7)
        else:
            if int(param)>np.linalg.matrix_rank(Z) or int(param)>min(len(A)-1,A.shape[1]):raise ValueError('PLS components exceed training rank.')
            if np.ptp(b)==0:raise ValueError('Constant training response.')
            model=PLSRegression(n_components=int(param),scale=False,max_iter=1000,tol=1e-7)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always');model.fit(Z,b)
        if any(issubclass(w.category,ConvergenceWarning) or 'residual is constant' in str(w.message).lower() for w in caught):raise ValueError('Model did not converge or PLS components exhausted.')
        def predict(v):return np.asarray(model.predict((v-center)/s)).reshape(-1)
        return predict,center,s,model
    splits=list(KFold(n_splits=folds,shuffle=True,random_state=seed).split(X)); records=[]; valid=[]
    for param in grid:
        oof=np.full(n,np.nan); rms=[]
        try:
            for train,test in splits:
                pred,*_=fit(X[train],y[train],param);oof[test]=pred(X[test]);rms.append(float(np.sqrt(np.mean((y[test]-oof[test])**2))))
            if not np.isfinite(oof).all():raise ValueError('Nonfinite predictions.')
        except (ValueError,FloatingPointError) as exc:
            records.append((param,np.nan,np.nan,np.nan,str(exc)));continue
        rmse=float(np.sqrt(np.mean((y-oof)**2)));records.append((param,rmse,float(np.mean(rms)),float(np.std(rms,ddof=1)),''));valid.append((param,rmse,oof))
    if not valid:raise ValueError('No valid CV candidate: '+str(records[0][-1]))
    best=min(valid,key=lambda v:(v[1],v[0] if method=='pls' else -v[0]));param,rmse,oof=best
    pred,center,s,model=fit(X,y,param); yh=pred(X)
    # Linear predictions recover original-unit slopes without relying on sklearn's
    # version-dependent PLS coef_ orientation / intercept conventions.
    intercept=float(pred(center[None,:])[0]); slopes=(pred(center+np.eye(p)*s)-intercept)/s
    intercept-=center@slopes
    return dict(parameter=param,cv=records,oof=oof,fitted=yh,b=np.r_[intercept,slopes],rmse=rmse,train_rmse=float(np.sqrt(np.mean((y-yh)**2))),folds=folds,seed=seed)
