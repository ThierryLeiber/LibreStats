import numpy as np
import pytest
from librestats.core.multivariate import famd,mfa_quantitative,efa
from librestats.core.cluster_extra import gower,euclidean_distances,pam,dissimilarity_clustering,dbscan,hcpc,stability,classical_mds
from librestats.core.models import glm,ols_influence,predictive_cv
from librestats.core.regression import ols_engine
from librestats.core.marketing import likert,preference_shares
from librestats.core.quality import imr,xbar_r,pareto,factorial_design,factorial_anova


def test_famd_inertia_and_associations():
    Q=np.array([[0,1],[1,4],[2,2],[3,5],[4,3],[5,6]],float); A=np.array([['a','u'],['a','v'],['b','u'],['b','v'],['c','v'],['c','u']]);r=famd(Q,A)
    assert np.isclose(r['eig'].sum(),2+(3-1)+(2-1));np.testing.assert_allclose(r['variable_contrib'].sum(0),100)
    np.testing.assert_allclose(r['scores']@r['vectors'].T,r['Z'],atol=1e-10)
    np.testing.assert_allclose(r['association']/r['eig'],r['variable_contrib']/100,atol=1e-10)
    with pytest.raises(ValueError):famd(Q,np.repeat('a',len(Q))[:,None])


@pytest.mark.parametrize('scale',[True,False])
def test_mfa_balancing_and_partial_barycenter(scale):
    rng=np.random.default_rng(21);A=rng.normal(size=(30,3));B=10*rng.normal(size=(30,2));r=mfa_quantitative([A,B],scale)
    np.testing.assert_allclose(np.mean(r['partial_scores'],0),r['scores'],atol=1e-10)
    np.testing.assert_allclose(r['group_contrib'].sum(0),100)
    for Z in [r['Z'][:,:3],r['Z'][:,3:]]:assert np.isclose(np.linalg.svd(Z,compute_uv=False)[0]**2/len(Z),1)
    assert r['eig'][0]<=2+1e-10


def test_efa_rotation_preserves_covariance():
    rng=np.random.default_rng(42); X=rng.normal(size=(500,2))@np.array([[.9,.8,.7,0,0,0],[0,0,0,.9,.8,.7]])+rng.normal(scale=.5,size=(500,6));r=efa(X,2)
    assert r['converged'] and r['rotation_converged'];np.testing.assert_allclose(r['loadings']@r['loadings'].T,r['unrotated']@r['unrotated'].T,atol=1e-9)
    np.testing.assert_allclose(r['communalities']+r['uniqueness'],1,atol=.002);assert r['scores'].shape==(500,2)
    with pytest.raises(ValueError):efa(X[:,:3],2)


def test_gower_matches_hand_calculation_and_constant_denominator():
    D,active,constant=gower([[0,'a',5],[10,'a',5],[5,'b',5]],[True,False,True]);np.testing.assert_allclose(D,[[0,1/3,.5],[1/3,0,.5],[.5,.5,0]])
    assert active==[0,1] and constant==[2]
    with pytest.raises(ValueError):gower([[0,'a'],['','b']],[True,False])


def clusters():return np.array([[0,0],[.1,0],[0,.1],[4,4],[4.1,4],[4,4.1],[9,0],[9.1,0],[9,.1]])


@pytest.mark.parametrize('method',['pam','average','complete'])
def test_dissimilarity_partitions(method):
    from sklearn.metrics import adjusted_rand_score
    D=euclidean_distances(clusters());r=dissimilarity_clustering(D,3,method)
    assert adjusted_rand_score(np.repeat(np.arange(3),3),r['labels'])==1
    assert len(set(r['medoids']))==3 and r['silhouette'].mean()>.9
    if method=='pam':
        assert r['objective']<=r['initial']+1e-10
        for k,m in enumerate(r['medoids']):
            for i in set(range(len(D)))-set(r['medoids']):
                alt=r['medoids'].copy();alt[k]=i
                assert D[:,alt].min(1).sum()>=r['objective']-1e-10


def test_dbscan_noise_and_degenerate_silhouette():
    X=np.vstack([clusters(),[30,30]]);r=dbscan(X,.25,2,False)
    assert r['k']==3 and r['noise'][-1] and np.isnan(r['silhouette'][-1]);assert r['core'][:-1].all()
    r=dbscan(X,.001,2,False);assert r['k']==0 and np.isnan(r['silhouette']).all()


def test_hcpc_pca_geometry_and_stability():
    from sklearn.metrics import adjusted_rand_score
    X=clusters();r=hcpc(X,2,3)
    assert adjusted_rand_score(np.repeat(np.arange(3),3),r['labels'])==1
    assert r['W']<=r['initial']+1e-10;assert np.isclose(r['T'],len(X)*r['eig'][:2].sum())
    rng=np.random.default_rng(42); X=np.vstack([rng.normal(loc=[0,0],scale=.05,size=(15,2)),rng.normal(loc=[8,8],scale=.05,size=(15,2))]);a=stability(X,2,5,.8,42);b=stability(X,2,5,.8,42)
    assert a['scores']==b['scores'] and all(s==1 for _,s in a['scores'])


def test_classical_mds_reconstructs_euclidean_distances():
    D=euclidean_distances(clusters());r=classical_mds(D);np.testing.assert_allclose(euclidean_distances(r['coords']),D,atol=1e-9)
    r=classical_mds([[0,1,3],[1,0,1],[3,1,0]]);assert len(r['negative'])==1
    with pytest.raises(ValueError):classical_mds([[0,1],[2,0]])


def model_data():
    rng=np.random.default_rng(42); X=rng.normal(size=(80,3)); logit=rng.binomial(1,1/(1+np.exp(-(.3+X@np.array([.5,-.4,.2])))));pois=rng.poisson(np.exp(.5+X@np.array([.3,-.2,.1])));y=2+X@np.array([.5,-.4,.2])+rng.normal(size=80);return X,logit,pois,y


@pytest.mark.parametrize('family',['logit','poisson'])
def test_glm_score_and_deviance(family):
    X,a,b,y=model_data(); y=a if family=='logit' else b;r=glm(X,y,family);A=np.column_stack([np.ones(len(X)),X]);np.testing.assert_allclose(A.T@r['res'],0,atol=1e-6)
    assert np.isclose(r['deviance'],r['dev_res']@r['dev_res']);assert r['deviance']<=r['null_deviance'];assert (r['se']>0).all()
    expected={'logit':94.28075691212948,'poisson':100.73758394435748} # independently checked with statsmodels 0.14.6
    assert np.isclose(r['deviance'],expected[family],atol=1e-7)


@pytest.mark.parametrize('family',['logit','poisson'])
def test_glm_refuses_nonfinite_mle(family):
    if family=='logit':X=np.arange(8)[:,None];y=np.array([0]*4+[1]*4)
    else:X=np.array([0,0,0,0,1,1,1,1])[:,None];y=np.array([1,2,2,1,0,0,0,0])
    with pytest.raises(ValueError,match='Separation'):glm(X,y,family)


def test_ols_influence_hc3():
    X,_,_,y=model_data();r=ols_engine(X,y);inf=ols_influence(X,y,r['fitted']);A=np.column_stack([np.ones(len(y)),X]);inv=np.linalg.inv(A.T@A);H=A@inv@A.T
    np.testing.assert_allclose(inf['leverage'],np.diag(H));np.testing.assert_allclose(inf['hc3'],inv@(A.T@np.diag((r['res']/(1-np.diag(H)))**2)@A)@inv)
    assert np.isclose(inf['leverage'].sum(),A.shape[1])


@pytest.mark.parametrize('method,grid',[('ridge',[.1,1,10]),('lasso',[.01,.1,1]),('pls',[1,2,3])])
def test_predictive_cv_original_coefficients_and_no_missing_predictions(method,grid):
    X,_,_,y=model_data();r=predictive_cv(X,y,method,grid,4,42)
    np.testing.assert_allclose(r['b'][0]+X@r['b'][1:],r['fitted'],atol=1e-9);assert np.isfinite(r['oof']).all();assert r['parameter'] in grid
    assert np.isclose(r['rmse'],np.sqrt(np.mean((y-r['oof'])**2)))
    if method=='ridge':
        from sklearn.model_selection import KFold
        from sklearn.linear_model import Ridge
        out=np.zeros(len(y))
        for a,b in KFold(4,shuffle=True,random_state=42).split(X):
            mu=X[a].mean(0);sd=X[a].std(0,ddof=1);out[b]=Ridge(alpha=r['parameter']).fit((X[a]-mu)/sd,y[a]).predict((X[b]-mu)/sd)
        np.testing.assert_allclose(out,r['oof'])


def test_preference_shares_ties_and_shift_invariance():
    U=np.array([[2,1],[2,3],[0,0]],float);r=preference_shares(U)
    np.testing.assert_allclose(r['first'],[.25,.75,0]);assert np.isclose(r['logit'].sum(),1)
    np.testing.assert_allclose(preference_shares(U+[100,-500])['logit'],r['logit'])


def test_likert_reversal_missing_and_alpha():
    X=[[1,5,1],[2,4,2],[3,3,3],[4,2,4],[5,1,5],['',2,4]];r=likert(X,1,5,[1],True)
    assert r['mask'].sum()==5 and np.isclose(r['alpha'],1);np.testing.assert_allclose(r['scores'],np.arange(1,6));assert r['counts'][0].sum()==5
    with pytest.raises(ValueError):likert([[1,7],[2,3]])


def test_imr_capability():
    x=np.array([9.,10,11,10,9,10,11,10]);r=imr(x,7,13);s=np.abs(np.diff(x)).mean()/1.128
    np.testing.assert_allclose(r['limits'],[10-3*s,10,10+3*s]);assert np.isclose(r['capability']['cp'],6/(6*s));assert np.isclose(r['capability']['cpk'],r['capability']['cp'])
    assert np.isclose(r['capability']['pp'],6/(6*x.std(ddof=1)))


def test_xbar_r_contiguity_and_pareto():
    r=xbar_r([1,3,2,4,3,5],['A','A','B','B','C','C']);assert np.isclose(r['capability']['within'],2/1.128)
    with pytest.raises(ValueError):xbar_r([1,3,2,4,3,5],['A','B','A','B','C','C'])
    r=pareto(['a','b','a','', 'c'],[2,1,3,100,2]);assert r['rows'][0][:2]==('a',5);assert r['excluded']==1;assert np.isclose(r['rows'][-1][-1],1)


def test_factorial_design_and_anova_partition():
    r=factorial_design(3,3,42);C=r['codes'];assert len(C)==24;assert np.all(C.sum(0)==0);assert np.unique(C,axis=0,return_counts=True)[1].tolist()==[3]*8
    y=10+2*C[:,0]+3*C[:,1]+C[:,0]*C[:,1]+(r['replicate']-2)*.5;a=factorial_anova(y,C)
    ss={t['term']:t['ss'] for t in a['table']};assert np.isclose(ss[(0,)],24*4);assert np.isclose(ss[(1,)],24*9);assert np.isclose(ss[(0,1)],24);assert np.isclose(sum(ss.values())+a['sse'],a['sst'])
    with pytest.raises(ValueError,match='Balanced'):factorial_anova(y[:-1],C[:-1])
