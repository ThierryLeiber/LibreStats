"""Exercise the complete adapter/report paths without requiring a GUI in CI."""
from types import SimpleNamespace
from xml.etree import ElementTree as ET
import numpy as np
import pytest
from librestats.core.data import Block,assemble
from librestats.modules import exploration, multivariate, cluster_extra, models, marketing, quality, factorial, regression, inference
from librestats.ui import data as data_ui


def table(X,names=None):
    n,p=np.shape(X); return [str(i+1) for i in range(n)],names or [f'V{i+1}' for i in range(p)],np.asarray(X,object).tolist()


def recorder(monkeypatch,mod):
    calls=[]
    def capture(name,sections):
        assert sections
        for title,rows in sections:
            assert title
            if isinstance(rows,str): ET.fromstring(rows)
            else: assert isinstance(rows,list) and rows
        calls.append((name,sections))
    monkeypatch.setattr(mod,'_newreport',capture)
    return calls


def run(monkeypatch,mod,fn,raw,roles=None,choices=None,ask=None):
    calls=recorder(monkeypatch,mod); monkeypatch.setattr(mod,'_raw',lambda:raw,raising=False)
    if roles is not None:monkeypatch.setattr(mod,'_role_dialog',lambda *a,**k:roles,raising=False)
    if choices is not None:monkeypatch.setattr(mod,'_choose_variables',lambda *a,**k:choices,raising=False)
    if ask is not None:monkeypatch.setattr(mod,'_ask',lambda *a,**k:ask,raising=False)
    # __wrapped__ lets errors fail tests, rather than a modal error handler.
    fn.__wrapped__()
    assert len(calls)==1
    return calls[0]


def test_data_quality_and_exploration_reports(monkeypatch):
    d=assemble([Block('Data',0,0,(('x','y','Category'),(1,2,'a'),(2,'','b'),(3,4,'a'),(4,5,'b'),(10,6,'b')))])
    monkeypatch.setattr(exploration,'_doc',lambda:None);monkeypatch.setattr(exploration,'read_dataset',lambda *a:d);calls=recorder(monkeypatch,exploration)
    monkeypatch.setattr(exploration,'_choose_variables',lambda *a,**k:{'cols':[0,1,2]});exploration.qualite_donnees.__wrapped__()
    monkeypatch.setattr(exploration,'_choose_variables',lambda *a,**k:{'cols':[0,1],'method':'Pearson','fence':'1.5'});exploration.exploration.__wrapped__()
    assert [a for a,_ in calls]==['Data_quality','Exploration']
    monkeypatch.setattr(exploration,'_role_dialog',lambda *a,**k:{'roles':[0,0,2]});exploration.correlations_partielles.__wrapped__(); assert calls[-1][0]=='Partial_correlations'


def test_famd_report(monkeypatch):
    raw=table([[0,'a'],[1,'a'],[2,'b'],[3,'c'],[4,'b'],[5,'c']])
    name,sections=run(monkeypatch,multivariate,multivariate.afdm,raw,roles={'roles':[0,1]});assert name=='AFDM' and any(t=='Association variable–axe' for t,_ in sections)


def test_mfa_report(monkeypatch):
    from librestats.ui import common
    rng=np.random.default_rng(42); raw=table(rng.normal(size=(20,4)));monkeypatch.setattr(common,'_ask',lambda *a,**k:{'sizes':'2;2','labels':'G1;G2'})
    name,sections=run(monkeypatch,multivariate,multivariate.afm,raw,choices={'cols':[0,1,2,3],'scale':'Normée'});assert name=='AFM'


def test_efa_report(monkeypatch):
    rng=np.random.default_rng(42);X=rng.normal(size=(200,2))@np.array([[.9,.8,.7,0,0,0],[0,0,0,.9,.8,.7]])+rng.normal(scale=.5,size=(200,6))
    name,_=run(monkeypatch,multivariate,multivariate.afe,table(X),choices={'cols':list(range(6)),'k':'2','rotation':'Varimax','kaiser':'Oui'});assert name=='AFE'


def separated():return np.array([[0,0],[.1,0],[0,.1],[4,4],[4.1,4],[4,4.1],[9,0],[9.1,0],[9,.1]])


@pytest.mark.parametrize('method',['K-medoids (PAM)','CAH — lien moyen'])
def test_mixed_classification_report(monkeypatch,method):
    X=separated();raw=table(X);name,_=run(monkeypatch,cluster_extra,cluster_extra.classification_mixte,raw,roles={'roles':[0,0],'metric':'Gower','method':method,'k':'3'});assert name=='Dissimilarity_clustering'


def test_dbscan_hcpc_stability_reports(monkeypatch):
    X=separated(); raw=table(X)
    name,_=run(monkeypatch,cluster_extra,cluster_extra.densite,raw,choices={'cols':[0,1],'eps':'.25','m':'2','scale':'Non'});assert name=='DBSCAN'
    name,_=run(monkeypatch,cluster_extra,cluster_extra.classification_acp,raw,choices={'cols':[0,1],'dim':'2','k':'3','scale':'Normée','consolidate':'Oui'});assert name=='HCPC'
    name,_=run(monkeypatch,cluster_extra,cluster_extra.stabilite,raw,choices={'cols':[0,1],'method':'Ward','k':'3','repeat':'5','fraction':'.8','seed':'42','scale':'Oui (n-1)'});assert name=='Stability'


def test_mds_reports(monkeypatch):
    from scipy.spatial.distance import squareform,pdist
    X=separated();name,_=run(monkeypatch,cluster_extra,cluster_extra.mds,table(X),roles={'roles':[0,0],'metric':'Euclidienne brute'});assert name=='MDS'
    D=squareform(pdist(X));ids=[str(i+1) for i in range(len(X))];name,_=run(monkeypatch,cluster_extra,cluster_extra.mds_matrice,(ids,ids,D.tolist()));assert name=='MDS'


@pytest.mark.parametrize('family',['logit','poisson'])
def test_glm_report(monkeypatch,family):
    rng=np.random.default_rng(42);X=rng.normal(size=(50,2));y=rng.binomial(1,.5,size=len(X)) if family=='logit' else rng.poisson(2,size=len(X))
    fn=models.logistique if family=='logit' else models.poisson;monkeypatch.setattr(models,'_xy_roles',lambda *a:(2,[0,1]));name,_=run(monkeypatch,models,fn,table(np.column_stack([X,y])),ask={'alpha':'.05'});assert name==('Logit' if family=='logit' else 'Poisson')


def test_predictive_report(monkeypatch):
    rng=np.random.default_rng(42);X=rng.normal(size=(40,3));y=X[:,0]+rng.normal(size=40);monkeypatch.setattr(models,'_xy_roles',lambda *a:(3,[0,1,2]));name,_=run(monkeypatch,models,models.regression_predictive,table(np.column_stack([X,y])),choices={'method':'PLS','grid':'','folds':'4','seed':'42','scale':'Oui (n-1)'});assert name=='PLS'


def test_pca_supplementary_individuals_and_rotation(monkeypatch):
    rng=np.random.default_rng(42);X=rng.normal(size=(20,3));raw=table(X);opt={'roles':[0,0,0],'scale':'Normée','axes':'1,2','alpha':'Symétrique','rotation':'Varimax','rk':'2','kaiser':'Oui','supp_rows':'19;20','do_rotation':True,'out_biplot':True,'out_circle':True,'out_ind':True,'out_cor':True,'out_z':True}
    name,sections=run(monkeypatch,factorial,factorial.acp,raw,roles=opt);assert name=='ACP';s=dict(sections)
    assert len(s['Coordonnées individus'])==19
    eig,F,C,ctr,vctr,cos,V=factorial.pca_engine(X[:18],True);S=((X[18:]-X[:18].mean(0))/X[:18].std(0))@V
    got=np.asarray([r[1:] for r in s['Individus supplémentaires — projection passive (aucun poids dans les axes)'][1:]],float);np.testing.assert_allclose(got,S)
    assert 'Scores tournés — individus supplémentaires' in s


def test_conjoint_heterogeneity_and_simulation_report(monkeypatch):
    raw=table([['A','x',1,5],['A','y',2,3],['B','x',4,2],['B','y',6,1]],['F1','F2','R1','R2']);captured=[]
    monkeypatch.setattr(regression,'_raw',lambda:raw);monkeypatch.setattr(regression,'_role_dialog',lambda *a,**k:{'roles':[0,0,1,1],'rank':'Notes : haut = préféré','candidates':'','sensitivity':'1','simulate':True});monkeypatch.setattr(regression,'_ols_report',lambda *a,**k:captured.append(a[5]))
    # _ols_report(base, ids, terms, y, result, sections)
    regression.conjointe.__wrapped__();s=dict(captured[0]);rows=s['Parts de préférence simulées (%)'];assert len(rows)==5
    assert np.isclose(sum(row[-1] for row in rows[1:]),100);assert 'Hétérogénéité des utilités centrées' in s


def test_likert_report(monkeypatch):
    raw=table([[1,5],[2,4],[3,3],[4,2],[5,1],['',2]])
    name,_=run(monkeypatch,marketing,marketing.echelles_likert,raw,roles={'roles':[0,1],'low':'1','high':'5','score':True});assert name=='Likert'


def test_quality_reports(monkeypatch):
    name,_=run(monkeypatch,quality,quality.cartes_imr,table([[1],[2],[3],[2],[1]]),choices={'col':[0],'lsl':'0','usl':'4'});assert name=='IMR'
    name,_=run(monkeypatch,quality,quality.cartes_xbar,table([[1,'a'],[3,'a'],[2,'b'],[4,'b'],[3,'c'],[5,'c']]),roles={'roles':[0,1],'lsl':'','usl':''});assert name=='Xbar_R'
    name,_=run(monkeypatch,quality,quality.diagramme_pareto,table([['a',2],['b',1],['a',4],['c',3]]),roles={'roles':[0,1]});assert name=='Pareto'
    rows=[[10+a+b+d,a,b] for a in [-1,1] for b in [-1,1] for d in [-.5,.5]]
    name,_=run(monkeypatch,quality,quality.anova_factorielle,table(rows),roles={'roles':[0,1,1]});assert name=='ANOVA_factorielle'


def test_inference_unequal_and_paired_complete_cases(monkeypatch):
    from librestats.ui import common
    a=Block('A',0,0,(('G1',),(1,),(2,),(3,),(4,)));b=Block('B',0,0,(('G2',),(3,),(4,),(6,)))
    monkeypatch.setattr(common,'_doc',lambda:None);d=assemble([a,b],'independent');monkeypatch.setattr(data_ui,'read_dataset',lambda *a,**k:d);calls=recorder(monkeypatch,inference)
    def options(title):return {'cols':[0,1],'method':title,'alpha':'.05','mu':'0'}
    monkeypatch.setattr(inference,'_choose_variables',lambda *a,**k:options('Welch — deux échantillons'));inference.tests.__wrapped__();rows=calls[-1][1][-1][1];assert [row[2] for row in rows[1:]]==[4,3]
    monkeypatch.setattr(inference,'_choose_variables',lambda *a,**k:options('Student — appariés'))
    with pytest.raises(ValueError,match='alignées'):inference.tests.__wrapped__()
    d=assemble([Block('A',0,0,(('X','Y'),(1,1),(2,''),(3,4),(5,7)))])
    monkeypatch.setattr(data_ui,'read_dataset',lambda *a,**k:d);inference.tests.__wrapped__();rows=calls[-1][1][-1][1];assert [row[2] for row in rows[1:]]==[3,3]
