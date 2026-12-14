import numpy as np
import pytest
from librestats.core.regression import ols_engine, nonlinear_engine, _expression
from librestats.core.factorial import pca_engine, ca_engine, rotation_engine
from librestats.core.clustering import calcul
from librestats.registry import GROUPS
from importlib import import_module

def sample():
    rng=np.random.default_rng(42)
    return rng.normal(size=(30,4)) @ np.array([[1,.6,0,0],[0,1,.4,0],[0,0,1,.3],[0,0,0,1]])

def test_ols():
    X=sample(); y=2+X@np.array([3,-1,.5,2])+np.sin(np.arange(len(X)))
    r=ols_engine(X,y); A=np.column_stack([np.ones(len(X)),X]); b=np.linalg.lstsq(A,y,rcond=None)[0]
    np.testing.assert_allclose(r['b'],b); np.testing.assert_allclose(A.T@r['res'],0,atol=1e-10)
    np.testing.assert_allclose(r['se'],np.sqrt(np.diag(np.linalg.inv(A.T@A))*r['rss']/r['df']))

def test_nonlinear():
    x=np.linspace(0,20,80); y=100/(1+np.exp(-.6*(x-9)))
    r=nonlinear_engine(x[:,None],y,'a/(1+exp(-b*(x-c)))',['a','b','c'],[80,.3,8],[0,0,-np.inf],[np.inf,np.inf,np.inf])
    assert r['success']; np.testing.assert_allclose(r['b'],[100,.6,9],rtol=1e-6)

@pytest.mark.parametrize('bad',["__import__('os')", "x.__class__", "open('a')", "x[0]"])
def test_parser(bad):
    with pytest.raises(ValueError): _expression(bad,[],['x'])

@pytest.mark.parametrize('scale',[True,False])
def test_pca(scale):
    X=sample(); eig,F,C,ctr,vctr,cos,V=pca_engine(X,scale)
    Z=X-X.mean(0)
    if scale: Z/=Z.std(0)
    np.testing.assert_allclose(F@V.T,Z,atol=1e-10)
    np.testing.assert_allclose(eig,np.linalg.eigvalsh(Z.T@Z/len(Z))[::-1]); np.testing.assert_allclose(ctr.sum(0),100);np.testing.assert_allclose(vctr.sum(0),100)

@pytest.mark.parametrize('method',['Varimax','Quartimax','Equamax'])
@pytest.mark.parametrize('kaiser',[True,False])
def test_rotation(method,kaiser):
    L=pca_engine(sample())[2][:,:2]
    result=rotation_engine(L,method,kaiser)
    A,R=result[:2]
    np.testing.assert_allclose(R.T@R,np.eye(2),atol=1e-7)
    np.testing.assert_allclose(np.sum(A*A,axis=1),np.sum(L*L,axis=1),atol=1e-7)

def test_ca():
    X=np.array([[10,4,5],[2,9,7],[6,3,14]])
    eig,*_=ca_engine(X); E=X.sum(0)[None,:]*X.sum(1)[:,None]/X.sum()
    np.testing.assert_allclose(eig.sum(),((X-E)**2/E).sum()/X.sum())

@pytest.mark.parametrize('method',['kmeans','ward','single','complete','average'])
def test_clustering(method):
    X=np.array([[0,0],[1,1],[0,1],[10,10],[11,10],[10,11],[20,0],[21,0],[20,1]],float)
    r=calcul(X,3,True,5,100,42,5,method); assert sorted(np.bincount(r['labels']))==[3,3,3]; assert 0<r['W']<r['T']
    np.testing.assert_allclose(r['T']-r['W'],sum(np.sum(r['labels']==j)*np.sum((v-r['Z'].mean(0))**2) for j,v in enumerate(r['centers'])))

def test_registry():
    seen=set()
    for group in GROUPS:
        m=import_module('librestats.modules.'+group['module'])
        for cmd in group['commands']:
            assert cmd['id'] not in seen; seen.add(cmd['id']);assert callable(getattr(m,cmd['id']))

from librestats.core.descriptive import compute_descriptives
from librestats.core.inference import compute_test

def test_descriptive():
    X=sample(); r=compute_descriptives(X)
    np.testing.assert_allclose(r['mean'],X.mean(0));np.testing.assert_allclose(r['covariance'],np.cov(X,rowvar=False));np.testing.assert_allclose(r['correlation'],np.corrcoef(X,rowvar=False))

@pytest.mark.parametrize('method',['student1','welch','student2','paired','shapiro','levene','bartlett','mannwhitney','wilcoxon','kruskal','friedman','anova','pearson','spearman','kendall','chi2','fisher','binomial'])
def test_inference(method):
    from scipy import stats as s
    x=np.array([1.,4,5,8,10,12,15]); y=np.array([3.,2,7,9,11,13,16]); z=np.array([2.,6,3,7,9,11,20])
    cols=[x,y];mu=0.; table=None
    if method in ('student1','shapiro'):cols=[x];mu=5.
    if method in ('kruskal','friedman','anova'):cols=[x,y,z]
    if method in ('chi2','fisher'):table=np.array([[8,3],[2,9]]);cols=list(table.T)
    if method=='binomial':cols=[np.array([1.,0,1,1,0,1,0])];mu=.5
    r=compute_test(method,cols,.05,mu,table)
    calls={'student1':lambda:s.ttest_1samp(*cols,mu),'welch':lambda:s.ttest_ind(*cols,equal_var=False),'student2':lambda:s.ttest_ind(*cols),'paired':lambda:s.ttest_rel(*cols),'shapiro':lambda:s.shapiro(*cols),'levene':lambda:s.levene(*cols),'bartlett':lambda:s.bartlett(*cols),'mannwhitney':lambda:s.mannwhitneyu(*cols),'wilcoxon':lambda:s.wilcoxon(*cols),'kruskal':lambda:s.kruskal(*cols),'friedman':lambda:s.friedmanchisquare(*cols),'anova':lambda:s.f_oneway(*cols),'pearson':lambda:s.pearsonr(*cols),'spearman':lambda:s.spearmanr(*cols),'kendall':lambda:s.kendalltau(*cols),'chi2':lambda:s.chi2_contingency(table,correction=False),'fisher':lambda:s.fisher_exact(table),'binomial':lambda:s.binomtest(int(cols[0].sum()),len(cols[0]),mu)}
    expected=calls[method]();np.testing.assert_allclose(r['pvalue'],expected.pvalue);np.testing.assert_allclose(r['statistic'],expected.statistic)
