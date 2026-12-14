"""core.factorial — LibreStats."""


def pca_engine(X,scale=True):
    import numpy as np
    X=np.asarray(X,float); n,p=X.shape
    if n<2 or np.any(X.std(0)==0): raise ValueError('Variables constantes ou effectif insuffisant.')
    Z=X-X.mean(0)
    if scale: Z/=X.std(0)
    U,s,V=np.linalg.svd(Z,full_matrices=False)
    keep=s>max(Z.shape)*np.finfo(float).eps*s[0]; s=s[keep]; V=V[keep]; U=U[:,keep]
    eig=s*s/n; F=U*s; corr=Z.T@F/n/Z.std(0)[:,None]/np.sqrt(eig)
    ctr=100*U**2; vctr=100*V.T**2
    norm=(Z**2).sum(1); cos=np.divide(F**2,norm[:,None],out=np.zeros_like(F),where=norm[:,None]>0)
    return eig,F,corr,ctr,vctr,cos,V.T


def ca_engine(X):
    import numpy as np
    X=np.asarray(X,float)
    if np.any(X<0) or X.sum()<=0 or np.any(X.sum(0)==0) or np.any(X.sum(1)==0): raise ValueError('Table non négative, marges strictement positives requises.')
    P=X/X.sum(); r=P.sum(1); c=P.sum(0)
    U,s,V=np.linalg.svd((P-r[:,None]*c)/np.sqrt(r[:,None]*c),full_matrices=False)
    keep=s>max(P.shape)*np.finfo(float).eps*max(1,s[0]); U=U[:,keep]; V=V[keep]; s=s[keep]
    if not len(s): raise ValueError('Inertie nulle.')
    return s*s,U*s/np.sqrt(r[:,None]),V.T*s/np.sqrt(c[:,None]),100*U**2,100*V.T**2


def rotation_engine(L, method='Varimax', kaiser=True, max_iter=1000, tol=1e-8):
    """Orthomax rotation; Equamax gamma=k/2, Varimax gamma=1."""
    import numpy as np
    L=np.asarray(L,float); p,k=L.shape
    if k<2 or k>p or not np.isfinite(L).all():raise ValueError('Matrice de charges ou nombre de composantes invalide.')
    gamma={'Varimax':1.,'Quartimax':0.,'Equamax':k/2.}[method]
    h=np.linalg.norm(L,axis=1); h=np.where(h>0,h,1.) if kaiser else np.ones(p)
    A=L/h[:,None]; R=np.eye(k); last=None; converged=False
    for it in range(1,max_iter+1):
        B=A@R
        u,d,v=np.linalg.svd(A.T@(B**3-(gamma/p)*B*np.sum(B**2,axis=0)))
        R=u@v; objective=d.sum()
        if last is not None and abs(objective-last)<=tol*max(abs(last),1e-15):
            converged=True; break
        last=objective
    if not converged:
        # Pairwise exact orthomax maximization: avoids fixed-point oscillation.
        B=A@R
        def criterion(P):
            return np.sum(P**4)-(gamma/p)*np.sum(np.sum(P**2,axis=0)**2)
        for sweep in range(1,max_iter+1):
            old=criterion(B)
            for i in range(k-1):
                for j in range(i+1,k):
                    P=B[:,[i,j]]
                    def rot(t):
                        c=np.cos(t); z=np.sin(t)
                        return np.array([[c,-z],[z,c]])
                    f0=criterion(P); f45=criterion(P@rot(np.pi/4)); mid=(f0+f45)/2
                    aa=(f0-f45)/2; bb=criterion(P@rot(np.pi/8))-mid
                    if np.hypot(aa,bb)<=1e-15:continue
                    T=rot(np.arctan2(bb,aa)/4)
                    B[:,[i,j]]=P@T; R[:,[i,j]]=R[:,[i,j]]@T
            if abs(criterion(B)-old)<=tol*max(abs(old),1e-15):
                converged=True; break
        it+=sweep
    return L@R,R,it,converged
