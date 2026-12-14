"""Calc dialogs for mixed clustering, HCPC, density clustering and stability."""
from librestats.ui.common import _guard,_raw,_choose_variables,_role_dialog,_subset,_num,_xy_roles
from librestats.core.exploration import profile
from librestats.core.cluster_extra import gower,euclidean_distances,dissimilarity_clustering,dbscan,hcpc,stability,classical_mds
from librestats.reports.common import _newreport,_table_rows,_factor_svg,_plot_xy
from librestats.modules.clustering import _dendro


def _numeric_selection(title,fields):
    q=_raw()
    if q is None:return None
    ids,names,raw=q; defaults=[i for i,c in enumerate(profile(raw)['columns']) if c['kind']=='numeric']
    opt=_choose_variables(title,names,[('cols','Variables quantitatives',True,defaults)],fields)
    if opt is None:return None
    ix=opt['cols']
    if not ix:raise ValueError('Choisir au moins une variable.')
    return ids,[names[i] for i in ix],_num(_subset(raw,ix)),opt


def _distance_selection(title,fields):
    q=_raw()
    if q is None:return None
    ids,names,raw=q
    defaults=[0 if c['kind']=='numeric' else 1 for c in profile(raw)['columns']]
    opt=_role_dialog(title,names,('Quantitative','Qualitative','Ignorée'),defaults,[('metric','Dissimilarité',('Gower','Euclidienne normée','Euclidienne brute')),*fields])
    if opt is None:return None
    ix=[i for i,r in enumerate(opt['roles']) if r in (0,1)]
    if not ix:raise ValueError('Choisir des variables.')
    mask=[opt['roles'][i]==0 for i in ix]; raw=_subset(raw,ix); labels=[names[i] for i in ix]
    if opt['metric']=='Gower':D,active,constant=gower(raw,mask)
    else:
        if not all(mask):raise ValueError('Distance euclidienne : variables quantitatives uniquement.')
        D=euclidean_distances(_num(raw),opt['metric']=='Euclidienne normée');active=list(range(len(ix)));constant=[]
    return ids,labels,D,opt,active,constant


@_guard
def classification_mixte():
    import numpy as np
    q=_distance_selection('Classification par dissimilarités',[('method','Méthode',('K-medoids (PAM)','CAH — lien moyen','CAH — saut maximal')),('k','Nombre de classes',3)])
    if q is None:return
    ids,names,D,opt,active,constant=q; k=int(opt['k']); method={'K-medoids (PAM)':'pam','CAH — lien moyen':'average','CAH — saut maximal':'complete'}[opt['method']]
    r=dissimilarity_clustering(D,k,method); lab=r['labels']; sil=r['silhouette']
    sections=[('Classification par dissimilarités',[('Méthode',opt['method']),('Dissimilarité',opt['metric']),('Variables non constantes',', '.join(names[i] for i in active)),('Constantes (contribution nulle, poids conservé)',', '.join(names[i] for i in constant)),('Somme des dissimilarités aux médoïdes',r['objective']),('Silhouette moyenne',sil.mean()),('Note','Gower : poids égaux, qualitatif nominal, données complètes. Pas de Ward sur Gower ; objectif différent de l’inertie.')]),('Classes',[('Classe','n','ID médoïde','Silhouette moyenne')]+[(g+1,int((lab==g).sum()),ids[r['medoids'][g]],sil[lab==g].mean()) for g in range(k)]),('Individus',[('ID','Classe','Dissimilarité au médoïde','Silhouette')]+[(i,int(g)+1,d,s) for i,g,d,s in zip(ids,lab,r['distances'],sil)])]
    if method=='pam':sections[0][1].extend([('Convergence',str(r['converged'])),('Échanges',r['swaps']),('Objectif BUILD',r['initial'])])
    else:sections.append(('Dendrogramme',_dendro(r['tree'],ids,lab)))
    _newreport('Dissimilarity_clustering',sections)


@_guard
def densite():
    import numpy as np
    q=_numeric_selection('DBSCAN',[('eps','Rayon epsilon',.5),('m','MinPts (inclut le point)',5),('scale','Standardisation',('Oui (n-1)','Non'))])
    if q is None:return
    ids,names,X,opt=q; r=dbscan(X,float(opt['eps']),int(opt['m']),opt['scale'].startswith('Oui')); lab=r['labels']; sil=r['silhouette']; good=np.isfinite(sil)
    sections=[('DBSCAN',[('epsilon',float(opt['eps'])),('MinPts',int(opt['m'])),('Standardisation',opt['scale']),('Classes hors bruit',r['k']),('Bruit',int(r['noise'].sum())),('Silhouette hors bruit',float(sil[good].mean()) if good.any() else 'NA'),('Note','Le bruit n’est pas une classe ; silhouette calculée sur les seuls points classés si possible.')]),('Classes',[('Classe','Effectif')]+[(g+1,int((lab==g).sum())) for g in range(r['k'])]),('Individus',[('ID','Classe','Statut','Silhouette')]+[(i,'Bruit' if g<0 else int(g)+1,'Bruit' if g<0 else 'Noyau' if c else 'Bord',s) for i,g,c,s in zip(ids,lab,r['core'],sil)])]
    _newreport('DBSCAN',sections)


@_guard
def classification_acp():
    import numpy as np
    from librestats.core.clustering import _characterize
    q=_numeric_selection('HCPC — classification sur ACP',[('dim','Composantes principales retenues',2),('k','Nombre de classes',3),('scale','ACP',('Normée','Centrée')),('consolidate','Consolidation K-means',('Oui','Non'))])
    if q is None:return
    ids,names,X,opt=q; dim=int(opt['dim']); k=int(opt['k']); r=hcpc(X,dim,k,opt['scale']=='Normée',opt['consolidate']=='Oui'); lab=r['labels']; eig=r['eig']; F=r['scores']; axes=[f'CP{i+1}' for i in range(dim)]
    sections=[('HCPC',[('ACP',opt['scale']),('Convention','ACP FactoMineR (n) ; Ward sur coordonnées non réduites des axes retenus.'),('Composantes',dim),('% inertie ACP retenue',100*eig[:dim].sum()/eig.sum()),('Consolidation',opt['consolidate']),('Inertie intra Ward',r['initial']),('Inertie intra finale',r['W']),('Inertie totale sur axes retenus',r['T']),('Silhouette',r['silhouette'].mean()),('Dendrogramme','Partition Ward avant consolidation.')]),('Classes',[('Classe','Effectif','Silhouette',*names)]+[(g+1,int((lab==g).sum()),r['silhouette'][lab==g].mean(),*X[lab==g].mean(0)) for g in range(k)]),('Dendrogramme Ward',_dendro(r['tree'],ids,r['ward_labels'])),('Individus',[('ID','Classe Ward','Classe finale','Silhouette',*axes)]+[(i,int(a)+1,int(b)+1,s,*x) for i,a,b,s,x in zip(ids,r['ward_labels'],lab,r['silhouette'],F)])]
    sections.extend(_characterize(names,X.astype(object),lab,k))
    _newreport('HCPC',sections)


@_guard
def stabilite():
    import numpy as np
    q=_numeric_selection('Stabilité des partitions',[('method','Méthode',('K-means','Ward')),('k','Classes',3),('repeat','Répétitions',20),('fraction','Fraction du sous-échantillon',.8),('seed','Graine',42),('scale','Standardisation',('Oui (n-1)','Non'))])
    if q is None:return
    ids,names,X,opt=q; r=stability(X,int(opt['k']),int(opt['repeat']),float(opt['fraction']),int(opt['seed']),'kmeans' if opt['method']=='K-means' else 'ward',opt['scale'].startswith('Oui')); a=np.array([v for _,v in r['scores']]); sections=[('Stabilité par sous-échantillonnage',[('Méthode',opt['method']),('Standardisation',opt['scale']),('Taille sous-échantillon',r['m']),('Répétitions réussies',len(a)),('Échecs',len(r['failures'])),('ARI moyen',a.mean()),('ARI médian',np.median(a)),('ARI minimum',a.min()),('ARI maximum',a.max()),('Note','ARI entre partition de référence restreinte et partition réestimée ; pas une validation externe ni un intervalle de confiance.')]),('Répétitions',[('Itération','ARI')]+r['scores']),('Échecs',[('Itération','Raison')]+r['failures']),('Partition de référence',[('ID','Classe')]+[(i,int(g)+1) for i,g in zip(ids,r['reference'])])]
    _newreport('Stability',sections)


@_guard
def mds():
    import numpy as np
    q=_distance_selection('MDS classique — positionnement perceptuel',[])
    if q is None:return
    ids,names,D,opt,active,constant=q; _mds_report(ids,D,opt['metric'])


@_guard
def mds_matrice():
    q=_raw()
    if q is None:return
    ids,names,raw=q
    if ids!=names:raise ValueError('Matrice de dissimilarités : identifiants lignes = noms colonnes, même ordre.')
    _mds_report(ids,_num(raw),'Matrice fournie')


def _mds_report(ids,D,metric):
    import numpy as np
    from scipy.spatial.distance import pdist
    r=classical_mds(D); F=r['coords']; pos=r['positive']; eig=r['eig']; k=min(2,F.shape[1]); axes=[f'Dim{i+1}' for i in range(F.shape[1])]
    # Stress-1 descriptive of the selected 1/2-D map (not optimized by classical scaling).
    from scipy.spatial.distance import squareform
    from librestats.core.cluster_extra import check_distance
    original=squareform(check_distance(D)); fit=pdist(F[:,:k]); stress=np.linalg.norm(original-fit)/np.linalg.norm(original)
    sections=[('MDS classique',[('Dissimilarité',metric),('Dimensions positives',len(pos)),('Valeurs propres négatives',len(r['negative'])),('Part positive retenue (plan)',pos[:k].sum()/pos.sum()),('Part absolue retenue (plan)',pos[:k].sum()/np.abs(eig).sum()),('Écart relatif des distances (plan)',stress),('Note','MDS classique : pas d’optimisation directe du stress ; valeurs propres négatives = non-euclidianité.')]),('Valeurs propres',[('Axe','Valeur propre')]+[(i+1,v) for i,v in enumerate(eig)]),('Coordonnées',[('ID',*axes)]+_table_rows(ids,F))]
    if k==2:sections.append(('Carte perceptuelle',_factor_svg('MDS classique',F[:,:2],ids,[],[],axes[:2])))
    _newreport('MDS',sections)
