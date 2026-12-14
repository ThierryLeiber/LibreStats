"""Write deterministic fixtures and LibreStats results for independent R checks."""
from pathlib import Path
import csv
import numpy as np
from librestats.core.models import glm, ols_influence
from librestats.core.regression import ols_engine
from librestats.core.multivariate import famd,mfa_quantitative
from librestats.core.exploration import partial_correlations
from librestats.core.cluster_extra import gower,euclidean_distances,classical_mds,pam
from librestats.core.quality import factorial_design,factorial_anova

OUT=Path(__file__).resolve().parent/'generated'/'advanced';OUT.mkdir(parents=True,exist_ok=True)
def write(name,A,header=''):
    np.savetxt(OUT/(name+'.csv'),np.asarray(A),delimiter=',',header=header,comments='',fmt='%.17g')
def mixed(name,header,rows):
    with (OUT/(name+'.csv')).open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(header);w.writerows(rows)

rng=np.random.default_rng(42);X=rng.normal(size=(80,3));a=rng.binomial(1,1/(1+np.exp(-(.3+X@np.array([.5,-.4,.2])))));b=rng.poisson(np.exp(.5+X@np.array([.3,-.2,.1])));y=2+X@np.array([.5,-.4,.2])+rng.normal(size=80)
write('models',np.column_stack([X,a,b,y]),'x1,x2,x3,bin,pois,y')
for family,response in [('logit',a),('poisson',b)]:
    r=glm(X,response,family);write(family,np.column_stack([r['b'],r['se']]),'beta,se');write(family+'_fit',[[r['deviance'],r['loglik']]],'deviance,loglik')
r=ols_engine(X,y);r=ols_influence(X,y,r['fitted']);write('hc3',r['hc3'])
r=partial_correlations(X[:,:2],X[:,2:]);write('partial',[[r['correlation'][0,1],r['pvalue'][0,1]]],'r,p')
Q=np.array([[0,1],[1,4],[2,2],[3,5],[4,3],[5,6]],float);cat=[['a','u'],['a','v'],['b','u'],['b','v'],['c','v'],['c','u']]
mixed('mixed',['x1','x2','c1','c2'],[(*q,*a) for q,a in zip(Q,cat)]);r=famd(Q,cat);write('famd_eig',r['eig'],'eig')
r=mfa_quantitative([X[:,:2],X[:,2:]],True);write('mfa_eig',r['eig'],'eig')
D,_,_=gower([[0,'a',5],[10,'a',5],[5,'b',5],[7,'c',5]],[True,False,True]);mixed('gower_data',['x','category','constant'],[[0,'a',5],[10,'a',5],[5,'b',5],[7,'c',5]]);write('gower',D)
clusters=np.array([[0,0],[.1,0],[0,.1],[4,4],[4.1,4],[4,4.1],[9,0],[9.1,0],[9,.1]]);write('clusters',clusters,'x,y');D=euclidean_distances(clusters);write('mds_eig',classical_mds(D)['positive'],'eig');write('pam_cost',[[pam(D,3)['objective']]],'cost')
r=factorial_design(3,3,42);C=r['codes'];y=10+2*C[:,0]+3*C[:,1]+C[:,0]*C[:,1]+(r['replicate']-2)*.5;write('factorial',np.column_stack([C,y]),'A,B,C,y');r=factorial_anova(y,C);write('anova',[[t['ss'],t['df']] for t in r['table']]+[[r['sse'],r['df_error']]],'ss,df')
print('Advanced reference fixtures:',OUT)
