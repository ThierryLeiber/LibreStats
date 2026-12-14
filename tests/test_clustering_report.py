import numpy as np
import pytest
from unittest.mock import MagicMock
from librestats.modules import clustering as m

@pytest.mark.parametrize('method',['kmeans','ward','single','complete','average'])
@pytest.mark.parametrize('supplementary',[False,True])
def test_full_report(method,supplementary,monkeypatch):
    X=np.array([[0,1],[1,0],[2,1],[10,10],[11,12],[12,11],[22,20],[23,21],[24,22]],float)
    ids=list(map(str,range(len(X))))
    cfg=(3,1,3,100,42,5)
    r=m.calcul(X,*cfg,method=method)
    doc=MagicMock(); sh=MagicMock(); doc.getSheets().hasByName.return_value=False
    doc.Sheets.getByName.return_value=sh; sh.createCursor().getRangeAddress().EndRow=100
    write=MagicMock(return_value=sh); plot=MagicMock(); monkeypatch.setattr(m,'_write',write); monkeypatch.setattr(m,'_svg_plot',plot)
    sup=np.array([[i,'abc'[i%3]] for i in range(len(X))],dtype=object) if supplementary else None
    name,warnings=m._report(doc,ids,['X','Y'],X,cfg,r,method,['Age','Category'] if supplementary else [],sup)
    assert not warnings
    rows=write.call_args.args[2]; titles=[row[0] for row in rows if row]
    assert 'Résultats individuels' in titles
    assert ('Dendrogramme' in titles)==(method!='kmeans')
    assert ('Méthode du coude' in titles)==(method=='kmeans')
    assert plot.call_count >= 4
    if supplementary: assert any('Caractérisation quantitative' in str(t) for t in titles)

    assert any(row[0]=='Standardisation' and 'n-1' in row[1] for row in rows if row)
    if method!='kmeans':
        header=next(row for row in rows if row and row[0]=='Noeud gauche')
        assert header[2]=='Hauteur de fusion'
        assert (len(header)==7)==(method=='ward')
        if method=='ward':
            first=rows[rows.index(header)+1]
            np.testing.assert_allclose(first[4],first[2]**2/2)
