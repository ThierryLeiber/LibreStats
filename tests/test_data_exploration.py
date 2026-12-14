import numpy as np
import pytest
from xml.etree import ElementTree as ET
from types import SimpleNamespace
from librestats.core.data import Block,assemble,parse_ranges,column_name
from librestats.core.exploration import profile,numeric_with_missing,correlations,iqr_outliers,partial_correlations
from librestats.reports.exploration import heatmap,pair_matrix


def block(sheet,row,col,data):return Block(sheet,row,col,tuple(map(tuple,data)))


def test_parse_and_column_names():
    assert parse_ranges(' B1:B3; Sheet two!$D$1:$E$9\nF1:F2 ','S')==[('S','B1:B3'),('Sheet two','$D$1:$E$9'),('S','F1:F2')]
    assert [column_name(i) for i in [0,25,26,701,702]]==['A','Z','AA','ZZ','AAA']
    for s in ['','A:A','A0:A3','Sheet!B2:3','A1:B3+1','https://foo!A1:A3;bad']:
        with pytest.raises(ValueError):parse_ranges(s,'S')


def test_disjoint_aligned_auto_and_separate_ids():
    b=[block('S',4,1,[['x'],[1],[2],[3]]),block('S',4,4,[['y','category'],[10,'A'],[20,'B'],[30,'C']])]
    d=assemble(b);assert d.ids==('1','2','3');assert d.names==('x','y','category');assert d.rows[1]==(2,20,'B')
    assert assemble(b,id_mode='rows').ids==('6','7','8')
    assert d.sources==('S!B5:B8','S!E5:E8','S!F5:F8')
    ids=block('S',4,0,[['ID'],['a'],['b'],['c']]);d=assemble(b,id_mode='separate',id_block=ids);assert d.ids==('a','b','c')
    old=assemble([ids,*b],id_mode='first');assert old==d
    bare=block('S',5,0,[['a'],['b'],['c']]);assert assemble(b,id_mode='separate',id_block=bare)==d


def test_independent_unequal_across_sheets_and_no_implicit_pairing():
    b=[block('S',0,0,[['A'],[1],[2],[3],[4]]),block('T',9,1,[['B'],[10],[20]])]
    with pytest.raises(ValueError,match='Aligned'):assemble(b)
    d=assemble(b,'independent');assert d.lengths==(4,2);assert d.rows==((1,10),(2,20),(3,''),(4,''))
    with pytest.raises(ValueError):assemble(b,'independent','first')


@pytest.mark.parametrize('bad', ['duplicate_id','overlap','duplicate_header','shifted_rows','missing_id','id_only'])
def test_data_rejects_ambiguous_input(bad):
    good=block('S',0,1,[['x'],[1],[2]])
    if bad=='duplicate_id':args=([good],);kw=dict(id_mode='separate',id_block=block('S',0,0,[['id'],['a'],['a']]))
    elif bad=='overlap':args=([good,good],);kw={}
    elif bad=='duplicate_header':args=([good,block('S',0,3,[['x'],[3],[4]])],);kw={}
    elif bad=='shifted_rows':args=([good,block('S',1,3,[['y'],[3],[4]])],);kw={}
    elif bad=='missing_id':args=([good],);kw=dict(id_mode='separate',id_block=block('S',0,0,[['id'],['a'],[' ']]))
    else:args=([good],);kw=dict(id_mode='first')
    with pytest.raises(ValueError):assemble(*args,**kw)


def test_quality_mixed_and_missing():
    r=profile([[1,'a',''],[2,'b',3],[1,'a',' '],[None,'a','text']])
    assert [x['kind'] for x in r['columns']]==['numeric','categorical','mixed/invalid']
    assert [x['missing'] for x in r['columns']]==[1,0,2]
    assert r['duplicates']==1 and r['duplicate_mask']==[True,False,True,False]
    assert r['patterns'][(2,)]==2
    with pytest.raises(ValueError):numeric_with_missing([[1,'2']])


@pytest.mark.parametrize('method',['pearson','spearman'])
def test_pairwise_correlations_with_counts(method):
    from scipy.stats import pearsonr,spearmanr
    X=numeric_with_missing([[1,4,0],[2,'',0],[3,2,0],[4,2,0],[5,1,0]])
    C,N=correlations(X,method); mask=np.isfinite(X[:,1]); fn=pearsonr if method=='pearson' else spearmanr
    assert N[0,1]==4;np.testing.assert_allclose(C[0,1],fn(X[mask,0],X[mask,1]).statistic)
    assert np.isnan(C[2,2]); assert np.isnan(C[0,2]);np.testing.assert_allclose(C,C.T,equal_nan=True)
    ET.fromstring(heatmap(C,['A & B','<B>','C'],'Test'));ET.fromstring(pair_matrix(X,['A & B','<B>','C'],C,N,'Test'))


def test_outliers_tukey():
    X=numeric_with_missing([[1,0],[1,''],[2,''],[2,0],[100,'']]); fences,flags=iqr_outliers(X)
    assert flags[:,0].tolist()==[False,False,False,False,True];assert fences[1][-1]=='n<4'


def test_partial_correlation_residualization_and_df():
    rng=np.random.default_rng(42); z=rng.normal(size=40); x=z+rng.normal(size=40); y=z+rng.normal(size=40)
    A=np.column_stack([x,y]);B=z[:,None]; A[1,0]=np.nan; r=partial_correlations(A,B); mask=np.isfinite(A).all(1)
    C=np.corrcoef(np.column_stack([A[mask],B[mask]]),rowvar=False); expected=(C[0,1]-C[0,2]*C[1,2])/np.sqrt((1-C[0,2]**2)*(1-C[1,2]**2))
    np.testing.assert_allclose(r['correlation'][0,1],expected);assert r['n']==39 and r['df']==36
    with pytest.raises(ValueError,match='Collinear'):partial_correlations(A,np.column_stack([z,z]))
    with pytest.raises(ValueError,match='exactly'):partial_correlations(np.column_stack([z,y]),B)
