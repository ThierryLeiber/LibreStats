import numpy as np
import pytest
from xml.etree import ElementTree as ET
from scipy.cluster.hierarchy import linkage,cut_tree
from librestats.ui.data import native_descriptor
from librestats.modules.clustering import _dendro,_fusion_rows,_dendro_dimensions

@pytest.mark.parametrize('raw,expected', [('$Data.$B$1:$D$9','Data!$B$1:$D$9'),("$'Other sheet'.$A$1:$A$7",'Other sheet!$A$1:$A$7'),('A1:B5','Data!A1:B5'),("$'O''Brien'.$A$1:$A$5","O'Brien!$A$1:$A$5")])
def test_native_descriptor(raw,expected):
    assert native_descriptor(raw,'Data',['Data','Other sheet',"O'Brien"])==expected

@pytest.mark.parametrize('raw',['A1;B2','Unknown.A1:B2','A1:B2 C1:D2','A:A'])
def test_reject_descriptor(raw):
    with pytest.raises(ValueError):native_descriptor(raw,'Data',['Data'])

@pytest.mark.parametrize('orientation',['vertical','horizontal'])
@pytest.mark.parametrize('inertia',[False,True])
def test_dendrogram(orientation,inertia):
    ids=['a & b','<c>','D','E','F','G']; tree=linkage(np.array([0,1,2,10,12,30])[:,None],method='ward'); labels=cut_tree(tree,n_clusters=[3]).ravel()
    svg=_dendro(tree,ids,labels,orientation,inertia);root=ET.fromstring(svg);ns={'s':'http://www.w3.org/2000/svg'}
    txt=[t.text for t in root.findall('s:text',ns)]
    assert set(ids)<=set(txt);assert 'Coupure : k = 3' in txt
    assert len(root.findall('s:polyline',ns))==5
    assert len(root.findall('s:line',ns))==1
    assert all(v>0 for v in _dendro_dimensions(svg))
    rows=list(_fusion_rows(tree,ids,True)); n=len(ids)
    for i,(a,b,h,count,w,la,lb) in enumerate(rows):
        assert all(-n<=v<=i and v!=0 for v in (a,b));assert w==pytest.approx(h*h/2)
        assert la==(ids[-a-1] if a<0 else f'Fusion {a}')
        assert lb==(ids[-b-1] if b<0 else f'Fusion {b}')

def test_tied_cut():
    tree=linkage(np.array([0,1,2,3])[:,None],method='single');labels=cut_tree(tree,n_clusters=[2]).ravel()
    svg=_dendro(tree,list('abcd'),labels);assert 'pas de seuil unique' in svg;assert 'stroke-dasharray="6 4"' not in svg
