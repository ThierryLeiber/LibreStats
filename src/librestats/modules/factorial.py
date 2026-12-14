"""modules.factorial — LibreStats."""
from librestats.core.factorial import ca_engine, pca_engine, rotation_engine
from librestats.reports.common import _factor_svg, _newreport, _plot_xy, _table_rows
from librestats.ui.common import _choose_variables, _guard, _num, _raw, _role_dialog, _subset


def _rotation_sections(X,eig,F,C,V,active,ids,method,k,kaiser,ij,supnames=(),cor=None,show_circle=True,show_ind=True,supp_scores=None,supp_ids=()):
    import numpy as np
    if not 2<=k<=len(eig):raise ValueError('Rotation : retenir entre 2 et '+str(len(eig))+' composantes non nulles.')
    L=V[:,:k]*np.sqrt(eig[:k]); LR,R,it,ok=rotation_engine(L,method,kaiser)
    S=F[:,:k]/np.sqrt(eig[:k]); SR=S@R; CR=C[:,:k]@R
    axes=[f'CP{i+1}' for i in range(k)]; ra=[f'R{i+1}' for i in range(k)]
    before=np.sum(L**2,axis=0); after=np.sum(LR**2,axis=0)
    sections=[('Rotation orthogonale — '+method,[('Paramètre','Valeur'),('Composantes retenues',k),('Normalisation Kaiser','Oui' if kaiser else 'Non'),('Convergence','Oui' if ok else 'Non — maximum atteint'),('Itérations',it),('Inertie retenue',before.sum()),('Inertie après rotation',after.sum()),('Convention scores','Scores ACP standardisés (variance n) puis rotation'),('Charges','Vecteurs propres × racine des valeurs propres')]),('Inerties avant et après rotation',[('Axe initial','Inertie initiale','Axe tourné','Inertie tournée','% inertie totale')]+[(axes[j],before[j],ra[j],after[j],100*after[j]/eig.sum()) for j in range(k)]),('Charges avant rotation',[('Variable',*axes)]+_table_rows(active,L)),('Charges après rotation',[('Variable',*ra)]+_table_rows(active,LR)),('Communalités — somme des charges au carré',[('Variable','Avant','Après')]+[(name,a,b) for name,a,b in zip(active,np.sum(L**2,axis=1),np.sum(LR**2,axis=1))]),('Matrice de rotation',[('Axe',*ra)]+_table_rows(axes,R)),('Corrélations variables / axes tournés',[('Variable',*ra)]+_table_rows(active,CR)),('Scores individuels tournés (variance unitaire)',[('ID',*ra)]+_table_rows(ids,SR))]
    sc=np.empty((0,k)) if cor is None else cor[:,:k]@R
    if len(supnames):sections.append(('Corrélations supplémentaires après rotation',[('Variable',*ra)]+_table_rows(supnames,sc)))
    if max(ij)>=k:ij=[0,1]
    ax=[f'{ra[j]} ({100*after[j]/eig.sum():.2f} %)' for j in ij]
    if show_circle:sections.append(('Cercle des corrélations après rotation',_factor_svg('Corrélations — '+method,[],[],np.vstack((CR,sc))[:,ij],list(active)+list(supnames),ax,True,range(len(active),len(active)+len(supnames)))))
    SRS=np.empty((0,k)) if supp_scores is None else supp_scores[:,:k]/np.sqrt(eig[:k])@R
    if len(supp_ids):sections.append(('Scores tournés — individus supplémentaires',[('ID',*ra)]+_table_rows(supp_ids,SRS)))
    if show_ind:sections.append(('Carte des scores tournés',_factor_svg('Scores standardisés tournés — '+method,np.vstack((SR,SRS))[:,ij],list(ids)+list(supp_ids),[],[],ax,point_supp=range(len(ids),len(ids)+len(supp_ids)))))
    return sections


@_guard
def acp():
    import numpy as np
    q=_raw()
    if q is None:return
    ids,names,raw=q
    opt=_role_dialog('ACP',names,('Active','Supplémentaire','Ignorée'),[0]*len(names),[('scale','Type ACP',('Normée','Centrée')),('axes','Axes du plan (ex. 1,2)','1,2'),('alpha','Biplot',('Symétrique','Individus','Variables')),('rotation','Rotation (si option cochée)',('Varimax','Quartimax','Equamax')),('rk','Composantes à tourner',2),('kaiser','Normalisation Kaiser',('Oui','Non')),('supp_rows','Individus supp. (ID séparés par ;)','')], outputs=[('do_rotation','Rotation factorielle',False),('out_biplot','Biplot',True),('out_circle','Cercle des corrélations',True),('out_ind','Carte des individus',True),('out_cor','Matrice des corrélations',False),('out_z','Données transformées',False)])
    if opt is None:return
    ix=[i for i,r in enumerate(opt['roles']) if r==0]; sup=[i for i,r in enumerate(opt['roles']) if r==1]
    if not ix:raise ValueError('Au moins une variable active requise.')
    all_ids=list(ids); requested=[v.strip() for v in opt.get('supp_rows','').split(';') if v.strip()]
    if len(set(requested))!=len(requested) or not set(requested)<=set(all_ids):raise ValueError('Identifiants supplémentaires inconnus ou en double.')
    mask=np.array([v not in requested for v in all_ids]); Xall=_num(_subset(raw,ix)); X=Xall[mask]; scale=opt['scale']=='Normée'
    if len(X)<2:raise ValueError('Au moins deux individus actifs requis.')
    ids=[v for v,m in zip(all_ids,mask) if m]; sup_ids=[v for v,m in zip(all_ids,mask) if not m]; active_raw=[r for r,m in zip(raw,mask) if m]
    eig,F,C,ctr,vctr,cos,V=pca_engine(X,scale); axes=[f'CP{i+1}' for i in range(len(eig))]; active=[names[i] for i in ix]
    sections=[('ACP — convention n, axes non nuls',[('Axe','Valeur propre','%','% cumulé')]+[(a,e,100*e/eig.sum(),100*eig[:i+1].sum()/eig.sum()) for i,(a,e) in enumerate(zip(axes,eig))]),('Éboulis',_plot_xy('Valeurs propres',np.arange(1,len(eig)+1),[eig])),('Corrélations variables-axes',[('Variable',*axes)]+_table_rows(active,C)),('Contributions variables (%)',[('Variable',*axes)]+_table_rows(active,vctr)),('Cos² variables',[('Variable',*axes)]+_table_rows(active,C**2)),('Coordonnées individus',[('ID',*axes)]+_table_rows(ids,F)),('Contributions individus (%)',[('ID',*axes)]+_table_rows(ids,ctr)),('Cos² individus',[('ID',*axes)]+_table_rows(ids,cos))]
    ZS=Xall[~mask]-X.mean(0)
    if scale:ZS=ZS/X.std(0)
    FS=ZS@V; normS=(ZS**2).sum(1)
    if sup_ids:
        cosS=np.divide(FS**2,normS[:,None],out=np.zeros_like(FS),where=normS[:,None]>0)
        sections.extend([('Individus supplémentaires — projection passive (aucun poids dans les axes)',[('ID',*axes)]+_table_rows(sup_ids,FS)),('Cos² individus supplémentaires',[('ID',*axes)]+_table_rows(sup_ids,cosS))])
    cor=np.empty((0,len(eig)))
    if sup:
        A=_num(_subset(active_raw,sup)); A=A-A.mean(0); den=A.std(0)[:,None]*np.sqrt(eig); cor=np.divide(A.T@F/len(X),den,out=np.full((len(sup),len(eig)),np.nan),where=den>0); sections.append(('Variables supplémentaires — corrélations',[('Variable',*axes)]+_table_rows([names[i] for i in sup],cor)))
    if len(eig)>1:
        ij=[int(v.strip())-1 for v in opt['axes'].split(',')]
        if len(ij)!=2 or len(set(ij))!=2 or min(ij)<0 or max(ij)>=len(eig):raise ValueError('Plan factoriel invalide.')
        ax=[f'{axes[i]} ({100*eig[i]/eig.sum():.2f} %)' for i in ij]
        if opt['out_ind']:sections.append(('Carte des individus',_factor_svg('Carte des individus',np.vstack((F,FS))[:,ij],ids+sup_ids,[],[],ax,point_supp=range(len(ids),len(ids)+len(sup_ids)))))
        if opt['out_circle']:sections.append(('Cercle des corrélations',_factor_svg('Cercle des corrélations',[],[],np.vstack((C,cor))[:,ij],active+[names[i] for i in sup],ax,True,range(len(active),len(active)+len(sup)))))
        alpha={'Symétrique':.5,'Individus':1.,'Variables':0.}[opt['alpha']]; sv=np.sqrt(len(X)*eig); G=F*sv**(alpha-1); H=V*sv**(1-alpha)
        if opt['out_biplot']:sections.append(('Biplot — '+opt['alpha'],_factor_svg('Biplot SVD — '+opt['alpha'],np.vstack((G,FS*sv**(alpha-1)))[:,ij],ids+sup_ids,H[:,ij],active,ax,point_supp=range(len(ids),len(ids)+len(sup_ids)))))
    if opt['out_cor']:sections.append(('Matrice des corrélations des variables actives',[('Variable',*active)]+_table_rows(active,np.atleast_2d(np.corrcoef(X,rowvar=False)))))
    if opt['out_z']:
        Z=X-X.mean(0)
        if scale:Z=Z/X.std(0)
        sections.append(('Données centrées-réduites' if scale else 'Données centrées',[('ID',*active)]+_table_rows(ids,Z)))
    if opt['do_rotation']:
        sections.extend(_rotation_sections(X,eig,F,C,V,active,ids,opt['rotation'],int(opt['rk']),opt['kaiser']=='Oui',ij if len(eig)>1 else [0,1],[names[i] for i in sup],cor,opt['out_circle'],opt['out_ind'],FS,sup_ids))
    _newreport('ACP',sections)


@_guard
def afc():
    q=_raw()
    if q is None:return
    ids,names,raw=q
    chosen=_choose_variables('AFC',names,[('cols','Variables à utiliser (Ctrl+clic)',True,list(range(len(names))))])
    if chosen is None:return
    ix=chosen['cols']
    if not ix:raise ValueError('Sélectionner au moins une variable.')
    raw=_subset(raw,ix); names=[names[i] for i in ix]
    X=_num(raw); eig,F,G,C,D=ca_engine(X); _ca_report('AFC',ids,names,eig,F,G,C,D)


def _ca_report(base,ids,names,eig,F,G,C,D):
    import numpy as np
    axes=[f'F{i+1}' for i in range(len(eig))]; sections=[('Inerties — '+base,[('Axe','Valeur propre','%')]+[(a,e,100*e/eig.sum()) for a,e in zip(axes,eig)]),('Coordonnées lignes',[('ID',*axes)]+_table_rows(ids,F)),('Coordonnées colonnes',[('Modalité',*axes)]+_table_rows(names,G)),('Contributions lignes (%)',[('ID',*axes)]+_table_rows(ids,C)),('Contributions colonnes (%)',[('Modalité',*axes)]+_table_rows(names,D))]
    if len(eig)>1: sections.append(('Plan lignes',_plot_xy('F1 / F2',F[:,0],[F[:,1]],scatter=True)))
    _newreport(base,sections)


@_guard
def acm():
    import numpy as np
    q=_raw()
    if q is None:return
    ids,names,raw=q
    chosen=_choose_variables('ACM',names,[('cols','Variables à utiliser (Ctrl+clic)',True,list(range(len(names))))])
    if chosen is None:return
    ix=chosen['cols']
    if not ix:raise ValueError('Sélectionner au moins une variable.')
    raw=_subset(raw,ix); names=[names[i] for i in ix]
    X=np.array(raw,object); cols=[]; labels=[]
    for j,name in enumerate(names):
        if any(v=='' for v in X[:,j]):raise ValueError('Modalités manquantes non prises en charge.')
        for v in sorted(set(map(str,X[:,j]))): cols.append(np.array([str(w)==v for w in X[:,j]],float)); labels.append(name+'='+v)
    eig,F,G,C,D=ca_engine(np.column_stack(cols)); _ca_report('ACM',ids,labels,eig,F,G,C,D)


@_guard
def varimax():
    q=_raw()
    if q is None:return
    ids,names,raw=q
    chosen=_choose_variables('Rotation orthogonale',names,[('cols','Variables à utiliser (Ctrl+clic)',True,list(range(len(names))))], [('method','Rotation',('Varimax','Quartimax','Equamax')),('k','Nombre de composantes',2),('kaiser','Normalisation Kaiser',('Oui','Non'))])
    if chosen is None:return
    ix=chosen['cols']
    if not ix:raise ValueError('Sélectionner au moins une variable.')
    X=_num(_subset(raw,ix)); eig,F,C,ctr,vctr,cos,V=pca_engine(X,True)
    sections=_rotation_sections(X,eig,F,C,V,[names[i] for i in ix],ids,chosen['method'],int(chosen['k']),chosen['kaiser']=='Oui',[0,1])
    _newreport('Rotation',sections)
