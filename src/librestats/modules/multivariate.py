"""Additional multivariate analyses and reporting."""
from librestats.core.multivariate import famd, mfa_quantitative, efa
from librestats.core.exploration import profile
from librestats.ui.common import _guard, _raw, _role_dialog, _choose_variables, _num, _subset
from librestats.reports.common import _newreport, _table_rows, _plot_xy, _factor_svg


def _eig_sections(r,ids):
    import numpy as np
    eig=r['eig']; F=r['scores']; axes=[f'F{i+1}' for i in range(len(eig))]
    sections=[('Inerties',[('Axe','Valeur propre','%','% cumulé')]+[(a,e,100*e/eig.sum(),100*eig[:i+1].sum()/eig.sum()) for i,(a,e) in enumerate(zip(axes,eig))]),('Éboulis',_plot_xy('Valeurs propres',np.arange(1,len(eig)+1),[eig])),('Coordonnées individus',[('ID',*axes)]+_table_rows(ids,F)),('Contributions individus (%)',[('ID',*axes)]+_table_rows(ids,r['contrib'])),('Cos² individus',[('ID',*axes)]+_table_rows(ids,r['cos2']))]
    if len(eig)>1:sections.append(('Plan des individus',_factor_svg('Plan F1/F2',F[:,:2],ids,[],[],[f'{axes[j]} ({100*eig[j]/eig.sum():.1f} %)' for j in range(2)])))
    return axes,sections


@_guard
def afdm():
    q=_raw()
    if q is None:return
    ids,names,raw=q; defaults=[0 if c['kind']=='numeric' else 1 for c in profile(raw)['columns']]
    opt=_role_dialog('AFDM / FAMD',names,('Quantitative','Qualitative','Ignorée'),defaults)
    if opt is None:return
    a=[i for i,r in enumerate(opt['roles']) if r==0]; b=[i for i,r in enumerate(opt['roles']) if r==1]
    if not a or not b:raise ValueError('Choisir au moins une variable quantitative et qualitative.')
    r=famd(_num(_subset(raw,a)),_subset(raw,b)); axes,sections=_eig_sections(r,ids); quant=[names[i] for i in a]; cat=[names[i] for i in b]; labels=quant+cat
    sections.insert(0,('AFDM / FAMD',[('Convention','Pondération uniforme 1/n ; quantitatives réduites, indicatrices centrées / racine de la fréquence.'),('Données','Complètes ; pas d’imputation.'),('Association variable–axe','r² (quantitative), eta² (qualitative).')]))
    sections.extend([('Association variable–axe',[('Variable',*axes)]+_table_rows(labels,r['association'])),('Contributions variables (%)',[('Variable',*axes)]+_table_rows(labels,r['variable_contrib'])),('Corrélations quantitatives',[('Variable',*axes)]+_table_rows(quant,r['correlation']))])
    for name,lev,F in zip(cat,r['levels'],r['modality']):sections.append(('Barycentres des modalités — '+name,[('Modalité',*axes)]+_table_rows(lev,F)))
    _newreport('AFDM',sections)


@_guard
def afm():
    import numpy as np
    from librestats.ui.common import _ask
    q=_raw()
    if q is None:return
    ids,names,raw=q
    opt=_choose_variables('AFM quantitative',names,[('cols','Variables à utiliser (dans l’ordre source)',True,list(range(len(names))))],[('scale','Prétraitement',('Normée','Centrée'))])
    if opt is None:return
    ix=sorted(opt['cols'])
    if len(ix)<2:raise ValueError('Au moins deux variables.')
    names=[names[i] for i in ix]; X=_num(_subset(raw,ix))
    params=_ask('AFM — groupes contigus dans les variables choisies',[('sizes','Tailles des groupes (ex. 2;3)',';'.join(['1']*len(ix))),('labels','Noms des groupes (facultatif, séparés par ;)','')])
    if params is None:return
    sizes=[int(v.strip()) for v in params['sizes'].split(';') if v.strip()]
    if len(sizes)<2 or min(sizes)<1 or sum(sizes)!=len(ix):raise ValueError('Les tailles doivent couvrir toutes les variables sélectionnées.')
    labels=[v.strip() for v in params['labels'].split(';') if v.strip()] or [f'Groupe {i+1}' for i in range(len(sizes))]
    if len(labels)!=len(sizes) or len(set(labels))!=len(labels):raise ValueError('Noms uniques, un par groupe.')
    groups=np.split(X,np.cumsum(sizes)[:-1],axis=1); r=mfa_quantitative(groups,opt['scale']=='Normée'); axes,sections=_eig_sections(r,ids)
    sections.insert(0,('AFM quantitative',[('Convention','Chaque groupe pondéré par 1 / première valeur propre (métrique des variables).'),('Prétraitement',opt['scale']),('Groupes','Contigus dans l’ordre des colonnes sélectionnées ; données quantitatives complètes.')]))
    sections.extend([('Pondération des groupes',[('Groupe','Variables','Valeur propre 1','Poids')]+[(label,size,lam,w) for label,size,lam,w in zip(labels,sizes,r['first_eigen'],r['weights'])]),('Contributions groupes (%)',[('Groupe',*axes)]+_table_rows(labels,r['group_contrib'])),('Corrélations variables-axes',[('Variable',*axes)]+_table_rows(names,r['correlation']))])
    for label,F in zip(labels,r['partial_scores']):sections.append(('Coordonnées partielles — '+label,[('ID',*axes)]+_table_rows(ids,F)))
    _newreport('AFM',sections)


@_guard
def afe():
    import numpy as np
    q=_raw()
    if q is None:return
    ids,names,raw=q
    opt=_choose_variables('Analyse factorielle exploratoire (AFE)',names,[('cols','Variables quantitatives',True,list(range(len(names))))],[('k','Nombre de facteurs',2),('rotation','Rotation',('Varimax','Quartimax','Equamax','Aucune')),('kaiser','Normalisation Kaiser',('Oui','Non'))])
    if opt is None:return
    ix=opt['cols']; X=_num(_subset(raw,ix)); labels=[names[i] for i in ix]; k=int(opt['k'])
    r=efa(X,k,'None' if opt['rotation']=='Aucune' else opt['rotation'],opt['kaiser']=='Oui'); axes=[f'F{i+1}' for i in range(k)]
    sections=[('AFE — modèle factoriel gaussien, maximum de vraisemblance',[('Facteurs',k),('Rotation',opt['rotation']),('Normalisation Kaiser',opt['kaiser']),('Convergence modèle',str(r['converged'])),('Convergence rotation',str(r['rotation_converged'])),('Itérations',r['iterations']),('ddl du modèle',r['dof']),('Log-vraisemblance',r['loglik']),('RMSR hors diagonale',r['rmsr']),('Unicités proches de zéro (<0,005)',int((r['uniqueness']<.005).sum())),('Note','Scores estimés par régression ; facteurs orthogonaux. Non-convergence / faible unicité : interprétation prudente. AFE distincte de l’ACP.')]),('Charges non tournées',[('Variable',*axes)]+_table_rows(labels,r['unrotated'])),('Charges finales',[('Variable',*axes)]+_table_rows(labels,r['loadings'])),('Communalités et unicités',[('Variable','Communalité','Unicité')]+list(zip(labels,r['communalities'],r['uniqueness']))),('Corrélations résiduelles',[('Variable',*labels)]+_table_rows(labels,r['residual'])),('Scores estimés',[('ID',*axes)]+_table_rows(ids,r['scores']))]
    if k>=2:sections.append(('Carte des charges',_factor_svg('AFE — charges factorielles',[],[],r['loadings'][:,:2],labels,axes[:2],True)))
    _newreport('AFE',sections)
