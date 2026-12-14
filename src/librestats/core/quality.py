"""Quality engineering and balanced factorial designs."""
from collections import Counter, defaultdict
from itertools import product,combinations
from librestats.core.data import missing

# Standard SPC constants for rational subgroups of size 2 to 10.
_D2={2:1.128,3:1.693,4:2.059,5:2.326,6:2.534,7:2.704,8:2.847,9:2.970,10:3.078}
_D3={2:0,3:0,4:0,5:0,6:0,7:.076,8:.136,9:.184,10:.223}
_D4={2:3.267,3:2.574,4:2.282,5:2.114,6:2.004,7:1.924,8:1.864,9:1.816,10:1.777}


def _vector(x,nmin=3):
    import numpy as np
    x=np.asarray(x,float)
    if x.ndim!=1 or len(x)<nmin or not np.isfinite(x).all():raise ValueError('Complete finite measurements required / Mesures numériques complètes requises.')
    return x


def capability(x,sigma_within,lsl=None,usl=None):
    """Cp/Cpk from within SD and Pp/Ppk from overall sample SD; both limits required."""
    import numpy as np
    x=_vector(x); mean=x.mean(); overall=x.std(ddof=1)
    if lsl is None and usl is None:return dict(mean=mean,within=sigma_within,overall=overall)
    if lsl is None or usl is None or not np.isfinite([lsl,usl]).all() or not lsl<usl:raise ValueError('Both finite specification limits required, LSL < USL.')
    def indices(s):
        if not np.isfinite(s) or s<=0:return np.nan,np.nan,np.nan,np.nan
        a=(mean-lsl)/(3*s); b=(usl-mean)/(3*s); return (usl-lsl)/(6*s),min(a,b),a,b
    cp,cpk,cpl,cpu=indices(sigma_within); pp,ppk,_,_=indices(overall)
    return dict(mean=mean,within=sigma_within,overall=overall,lsl=lsl,usl=usl,cp=cp,cpk=cpk,cpl=cpl,cpu=cpu,pp=pp,ppk=ppk,
                below=int((x<lsl).sum()),above=int((x>usl).sum()))


def imr(x,lsl=None,usl=None):
    """Individuals and moving-range charts, chronological order, MR of length 2."""
    import numpy as np
    x=_vector(x); mr=np.abs(np.diff(x)); center=x.mean(); mrbar=mr.mean(); sigma=mrbar/_D2[2]
    limits=(center-3*sigma,center,center+3*sigma); rlimits=(0.,mrbar,_D4[2]*mrbar)
    return dict(values=x,ranges=mr,limits=limits,rlimits=rlimits,flags=(x<limits[0])|(x>limits[2]),rflags=mr>rlimits[2],capability=capability(x,sigma,lsl,usl))


def xbar_r(x,groups,lsl=None,usl=None):
    """Xbar/R charts for contiguous, equal-size rational subgroups (2–10)."""
    import numpy as np
    x=_vector(x); groups=list(groups)
    if len(groups)!=len(x) or any(missing(v) for v in groups):raise ValueError('Subgroup IDs required for every measurement.')
    parts=[]; labels=[]
    for v,z in zip(groups,x):
        v=str(v)
        if not labels or v!=labels[-1]:
            if v in labels:raise ValueError('Subgroups must be contiguous in time order.')
            labels.append(v);parts.append([])
        parts[-1].append(z)
    sizes=set(map(len,parts))
    if len(parts)<3 or len(sizes)!=1 or not 2<=len(parts[0])<=10:raise ValueError('At least three equal-size subgroups of 2–10 measurements required.')
    m=len(parts[0]); A=np.asarray(parts); means=A.mean(1); ranges=np.ptp(A,axis=1); center=means.mean(); rbar=ranges.mean();sigma=rbar/_D2[m]
    delta=3*sigma/np.sqrt(m);limits=(center-delta,center,center+delta);rlimits=(_D3[m]*rbar,rbar,_D4[m]*rbar)
    return dict(labels=labels,means=means,ranges=ranges,m=m,limits=limits,rlimits=rlimits,flags=(means<limits[0])|(means>limits[2]),rflags=(ranges<rlimits[0])|(ranges>rlimits[2]),capability=capability(x,sigma,lsl,usl))


def pareto(categories,weights=None):
    """Descending category totals and cumulative share; missing categories counted separately."""
    import numpy as np
    from librestats.core.exploration import numeric
    categories=list(categories); weights=[1.]*len(categories) if weights is None else list(weights)
    if len(categories)!=len(weights):raise ValueError('Categories and weights must align.')
    counts=defaultdict(float); excluded=0
    for category,w in zip(categories,weights):
        if missing(category):excluded+=1;continue
        if not numeric(w) or w<0:raise ValueError('Finite nonnegative weights required.')
        counts[str(category)]+=float(w)
    if not counts or sum(counts.values())<=0:raise ValueError('Positive total required.')
    rows=sorted(counts.items(),key=lambda z:(-z[1],z[0])); total=sum(counts.values()); cumulative=0.; out=[]
    for name,val in rows:
        cumulative+=val;out.append((name,val,val/total,cumulative/total))
    return dict(rows=out,total=total,excluded=excluded)


def factorial_design(factors,replicates=1,seed=42,randomize=True):
    """Full 2^k factorial, standard order first factor fastest; random run order."""
    import numpy as np
    if not 1<=factors<=8 or not 1<=replicates<=20 or (2**factors)*replicates>5000 or not 0<=seed<2**32:
        raise ValueError('2^k design: k 1–8, repetitions 1–20, maximum 5000 runs.')
    base=np.array([tuple(reversed(r)) for r in product((-1,1),repeat=factors)],int)
    codes=np.tile(base,(replicates,1)); order=np.tile(np.arange(1,len(base)+1),replicates); rep=np.repeat(np.arange(1,replicates+1),len(base))
    idx=np.random.default_rng(seed).permutation(len(codes)) if randomize else np.arange(len(codes))
    return dict(codes=codes[idx],standard_order=order[idx],replicate=rep[idx])


def factorial_anova(y,factors):
    """Balanced complete fixed-effects factorial ANOVA, full interactions, 2–3 factors.

    Orthogonal effect sums of squares; no claim of Type II/III for unbalanced data.
    Requires independent replicated observations in every factorial cell.
    """
    import numpy as np
    from scipy.stats import f
    y=_vector(y); A=np.asarray(factors,object)
    if A.ndim!=2 or len(A)!=len(y) or not 2<=A.shape[1]<=3 or any(missing(v) for v in A.flat):raise ValueError('Two or three complete categorical factors required.')
    A=np.array([[str(v) for v in row] for row in A]); levels=[sorted(set(c)) for c in A.T]; shape=tuple(map(len,levels)); q=len(shape); cells=int(np.prod(shape))
    if min(shape)<2 or cells>200:raise ValueError('At least two levels per factor; maximum 200 cells.')
    data=defaultdict(list)
    for v,row in zip(y,A):data[tuple(row)].append(v)
    sizes={len(v) for v in data.values()}
    if len(data)!=cells or len(sizes)!=1 or min(sizes)<2:raise ValueError('Balanced complete factorial design with >=2 observations in each cell required; unbalanced designs not supported.')
    r=sizes.pop(); M=np.empty(shape); rows=[]; SSE=0.
    for idx in np.ndindex(shape):
        key=tuple(levels[j][i] for j,i in enumerate(idx)); x=np.array(data[key]); M[idx]=x.mean(); SSE+=float(((x-x.mean())**2).sum()); rows.append((*key,r,x.mean(),x.std(ddof=1)))
    grand=float(M.mean()); effects={():np.full(shape,grand)}; df_error=len(y)-cells; mse=SSE/df_error; table=[]
    for order in range(1,q+1):
        for term in combinations(range(q),order):
            other=tuple(j for j in range(q) if j not in term)
            margin=M.mean(axis=other,keepdims=True) if other else M.copy(); eff=np.broadcast_to(margin,shape).copy()
            for previous,values in effects.items():
                if set(previous)<set(term):eff-=values
            effects[term]=eff; ss=r*float((eff**2).sum()); df=int(np.prod([shape[j]-1 for j in term])); ms=ss/df; stat=ms/mse if mse>0 else np.nan
            table.append(dict(term=term,ss=ss,df=df,ms=ms,f=stat,p=float(f.sf(stat,df,df_error)) if np.isfinite(stat) else np.nan,eta2=ss/(ss+SSE) if ss+SSE>0 else np.nan))
    return dict(table=table,levels=levels,cells=rows,replicates=r,sse=SSE,df_error=df_error,mse=mse,sst=float(((y-y.mean())**2).sum()),grand=grand)
