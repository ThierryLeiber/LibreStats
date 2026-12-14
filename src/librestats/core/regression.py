"""core.regression — LibreStats."""


def ols_engine(X,y):
    import numpy as np
    from scipy import stats
    X=np.column_stack((np.ones(len(y)),X)); y=np.asarray(y,float); n,p=X.shape
    if n<=p or np.linalg.matrix_rank(X)<p: raise ValueError('Modèle non identifiable ou degrés de liberté insuffisants.')
    b=np.linalg.lstsq(X,y,rcond=None)[0]; fitted=X@b; e=y-fitted; rss=e@e; tss=((y-y.mean())**2).sum(); df=n-p
    pinv=np.linalg.pinv(X); cov=rss/df*(pinv@pinv.T); se=np.sqrt(np.diag(cov)); t=np.divide(b,se,out=np.full_like(b,np.nan),where=se>0); pv=2*stats.t.sf(abs(t),df); crit=stats.t.ppf(.975,df)
    return dict(b=b,se=se,t=t,p=pv,lo=b-crit*se,hi=b+crit*se,fitted=fitted,res=e,rss=rss,r2=1-rss/tss if tss else np.nan,adj=1-rss/df/(tss/(n-1)) if tss else np.nan,df=df,F=((tss-rss)/(p-1))/(rss/df) if p>1 and rss>0 else np.nan)


def _quality(y, fitted, p):
    import numpy as np
    y=np.asarray(y,float); e=y-fitted; n=len(y); rss=float(e@e); tss=float(((y-y.mean())**2).sum()); df=n-p
    return dict(n=n,p=p,df=df,rss=rss,tss=tss,r2=1-rss/tss if tss>0 else np.nan,
                adj=1-(rss/df)/(tss/(n-1)) if tss>0 and df>0 else np.nan,
                rmse=np.sqrt(rss/n),rse=np.sqrt(rss/df) if df>0 else np.nan,mae=np.abs(e).mean(),
                aic=n*np.log(rss/n)+n*(1+np.log(2*np.pi))+2*(p+1) if rss>0 else np.nan,
                bic=n*np.log(rss/n)+n*(1+np.log(2*np.pi))+np.log(n)*(p+1) if rss>0 else np.nan)


def _expression(formula, parameters, predictors):
    import ast, math, operator, numpy as np
    from scipy.special import expit
    if len(formula)>500:raise ValueError('Expression trop longue (500 caractères max).')
    funcs={'exp':np.exp,'log':np.log,'log10':np.log10,'sqrt':np.sqrt,'sin':np.sin,'cos':np.cos,'tan':np.tan,'tanh':np.tanh,'abs':np.abs,'sigmoid':expit,'logistic':expit,'log1p':np.log1p,'expm1':np.expm1}
    constants={'pi':math.pi,'e':math.e}; ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Pow:np.power}; unary={ast.UAdd:operator.pos,ast.USub:operator.neg}
    allowed=set(parameters)|set(predictors)
    if len(set(parameters))!=len(parameters) or set(parameters)&(set(predictors)|set(funcs)|set(constants)) or any(not v.isidentifier() or v.startswith('_') for v in parameters):raise ValueError('Noms de paramètres invalides ou réservés.')
    root=ast.parse(formula.replace('^','**'),mode='eval').body
    if sum(1 for _ in ast.walk(root))>150:raise ValueError('Expression trop complexe.')
    used=set()
    def build(node):
        if isinstance(node,ast.Constant) and type(node.value) in (int,float) and math.isfinite(float(node.value)):
            v=float(node.value); return lambda env:v
        if isinstance(node,ast.Name):
            if node.id in constants:return lambda env:constants[node.id]
            if node.id in allowed:used.add(node.id); return lambda env:env[node.id]
        if isinstance(node,ast.BinOp) and type(node.op) in ops:
            f=ops[type(node.op)]; a,b=build(node.left),build(node.right); return lambda env:f(a(env),b(env))
        if isinstance(node,ast.UnaryOp) and type(node.op) in unary:
            f=unary[type(node.op)]; a=build(node.operand); return lambda env:f(a(env))
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in funcs and len(node.args)==1 and not node.keywords:
            f=funcs[node.func.id]; a=build(node.args[0]); return lambda env:f(a(env))
        raise ValueError('Expression non autorisée : nombres, variables, + - * / ^ et fonctions mathématiques simples uniquement.')
    f=build(root)
    if not set(parameters)<=used:raise ValueError('Tous les paramètres déclarés doivent figurer dans la fonction.')
    return f


def nonlinear_engine(X,y,formula,parameters,start,lower,upper,maxeval=3000):
    import numpy as np
    from scipy.optimize import least_squares
    from scipy import stats
    X=np.asarray(X,float); y=np.asarray(y,float); start=np.asarray(start,float); lower=np.asarray(lower,float); upper=np.asarray(upper,float); n=len(y); p=len(parameters)
    if X.ndim!=2 or len(X)!=n or n<=p or p<1 or p>30 or not np.isfinite(X).all() or not np.isfinite(y).all():raise ValueError('Données finies et plus d’observations que de paramètres requises (30 paramètres max).')
    if any(len(v)!=p for v in (start,lower,upper)) or not np.isfinite(start).all() or np.isnan(lower).any() or np.isnan(upper).any() or np.any(lower>=upper) or np.any(start<lower) or np.any(start>upper):raise ValueError('Valeurs initiales et bornes incohérentes.')
    predictors=['x'+str(i+1) for i in range(X.shape[1])]; predictors+=['x'] if X.shape[1]==1 else []
    fun=_expression(formula,parameters,predictors)
    env={v:X[:,i] for i,v in enumerate(predictors[:X.shape[1]])}
    if X.shape[1]==1:env['x']=X[:,0]
    def predict(beta):
        with np.errstate(all='ignore'):
            return np.broadcast_to(np.asarray(fun(dict(env,**dict(zip(parameters,beta)))),float),(n,)).copy()
    if not np.isfinite(predict(start)).all():raise ValueError('La fonction est non définie aux valeurs initiales pour certaines observations.')
    def residual(beta):
        z=predict(beta)-y
        # Domain violations must not become artificial minima.
        if not np.isfinite(z).all():return np.full(n,1e15*max(1,np.max(np.abs(y))))
        return z
    fit=least_squares(residual,start,bounds=(lower,upper),x_scale='jac',max_nfev=maxeval); yh=predict(fit.x)
    if not np.isfinite(yh).all():raise ValueError('Solution finale non finie.')
    q=_quality(y,yh,p); J=fit.jac; rank=np.linalg.matrix_rank(J); se=np.full(p,np.nan); cov=np.full((p,p),np.nan)
    # Wald inference is only approximate and not reported with active bounds or deficient Jacobian.
    if fit.success and rank==p and not np.any(fit.active_mask) and q['rss']>0:
        ji=np.linalg.pinv(J); cov=q['rse']**2*(ji@ji.T); se=np.sqrt(np.diag(cov))
    t=np.divide(fit.x,se,out=np.full(p,np.nan),where=se>0); pv=2*stats.t.sf(abs(t),q['df']); crit=stats.t.ppf(.975,q['df'])
    return dict(b=fit.x,se=se,t=t,p=pv,lo=fit.x-crit*se,hi=fit.x+crit*se,cov=cov,fitted=yh,res=y-yh,quality=q,success=fit.success,message=fit.message,rank=rank,active=fit.active_mask,nfev=fit.nfev,optimality=fit.optimality,condition=np.linalg.cond(J))
