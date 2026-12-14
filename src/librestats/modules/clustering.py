"""modules.clustering — LibreStats."""
from librestats.core.clustering import calcul, _characterize, standardize
from librestats.reports.common import _newreport, _plot_xy, _svg, _svg_plot, _table_rows
from librestats.ui.common import _choose_variables, _doc, _guard, _make_dialog, _message, _raw, _subset, _write


def _fusion_rows(tree,ids,ward=False):
    """R hclust merge convention: negative leaves, positive merge steps."""
    n=len(ids)
    code=lambda node: -(int(node)+1) if node<n else int(node)-n+1
    label=lambda node: str(ids[int(node)]) if node<n else f'Fusion {code(node)}'
    for a,b,h,count in tree:
        row=(code(a),code(b),float(h),int(count))
        if ward:row+=(float(h)**2/2,)
        yield row+(label(a),label(b))


def _dendro(tree,ids,labels=None,orientation='vertical',inertia=False):
    from scipy.cluster.hierarchy import dendrogram
    from html import escape
    import numpy as np
    n=len(ids); tree=np.asarray(tree,float)
    palette=['#17465c','#b36a19','#25836f','#8b5a9e','#b74242','#5276ad','#687d32','#a45a78','#52666e','#a48133','#4350a0','#287c9d']
    neutral='#777777'; groups={}
    if labels is not None:
        groups={i:int(g) for i,g in enumerate(labels)}
        for i,(a,b,_,_) in enumerate(tree):
            ga,gb=groups[int(a)],groups[int(b)]
            groups[n+i]=ga if ga==gb else -1
    def color(node):
        g=groups.get(int(node),-1)
        return palette[g%len(palette)] if g>=0 else neutral
    d=dendrogram(tree,labels=list(map(str,ids)),no_plot=True,link_color_func=color)
    # Use the actual partition, not SciPy's default height threshold.
    # Large labels are retained in the table; diagram labels are bounded.
    shown=[str(v)[:80]+('…' if len(str(v))>80 else '') for v in d['ivl']]
    long=max(map(len,shown),default=1); margin=max(75,min(700,10*long+20))
    horizontal=orientation=='horizontal'
    width=max(900,600+margin) if horizontal else max(900,100+28*n)
    height=max(440,100+24*n) if horizontal else 390+margin
    # Do not silently drop leaves even in large diagrams. The report reserves
    # vertical space according to the actual SVG size.
    transform=lambda h: h*h/2 if inertia else h
    ymax=max(transform(float(v)) for v in tree[:,2]) or 1.0
    if horizontal:
        leaf=lambda v: 50+v/(10*n)*(height-110)
        level=lambda v: width-margin-20-transform(v)/ymax*(width-margin-95)
        point=lambda a,b:(level(b),leaf(a))
    else:
        leaf=lambda v: 75+v/(10*n)*(width-115)
        level=lambda v: 350-transform(v)/ymax*300
        point=lambda a,b:(leaf(a),level(b))
    lines=[]
    for xx,yy,c in zip(d['icoord'],d['dcoord'],d['color_list']):
        pts=' '.join(f'{a:.2f},{b:.2f}' for a,b in (point(x,y) for x,y in zip(xx,yy)))
        lines.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="2"/>')
    for t in range(6):
        v=ymax*t/5; h=(2*v)**.5 if inertia else v; pos=level(h)
        if horizontal:lines.append(f'<text x="{pos}" y="{height-38}" font-size="14" text-anchor="middle">{v:.3g}</text>')
        else:lines.append(f'<text x="8" y="{pos+4}" font-size="14">{v:.3g}</text>')
    for i,(label,node) in enumerate(zip(shown,d['leaves'])):
        a,b=point(5+10*i,0); c=color(node)
        if horizontal:lines.append(f'<text x="{a+7}" y="{b+5}" font-size="15" fill="{c}">{escape(label)}</text>')
        else:lines.append(f'<text x="{a}" y="{b+9}" transform="rotate(65 {a} {b+9})" font-size="15" fill="{c}">{escape(label)}</text>')
    note=''
    if labels is not None:
        k=len(set(labels)); m=n-k
        if 0<m<len(tree) and tree[m-1,2]<tree[m,2]:
            cut=(tree[m-1,2]+tree[m,2])/2; pos=level(cut)
            if horizontal:lines.append(f'<line x1="{pos}" x2="{pos}" y1="45" y2="{height-60}" stroke="#bd3434" stroke-width="2" stroke-dasharray="6 4"/>')
            else:lines.append(f'<line x1="65" x2="{width-25}" y1="{pos}" y2="{pos}" stroke="#bd3434" stroke-width="2" stroke-dasharray="6 4"/>')
            note=f'Coupure : k = {k}'
        else:note=f'k = {k} — hauteurs ex æquo : pas de seuil unique'
        lines.append(f'<text x="{width-20}" y="{height-12}" text-anchor="end" font-size="14" fill="#bd3434">{note}</text>')
    title='Dendrogramme — '+('accroissement inertie intra (Ward)' if inertia else 'hauteurs de fusion')
    return _svg(title,lines,width,height)


def _dendro_dimensions(svg):
    from xml.etree import ElementTree as ET
    root=ET.fromstring(svg)
    return int(root.attrib['width'])*20,int(root.attrib['height'])*20


def _coude(curve):
    ymax=max(v[1] for v in curve) or 1; n=len(curve)
    x=lambda i: 65+i*790/max(1,n-1)
    y=lambda v: 330-v/ymax*270
    lines=['<path d="M65 50 V330 H855" fill="none" stroke="#333"/>']
    for i,(k,w,_) in enumerate(curve):
        lines.append(f'<circle cx="{x(i)}" cy="{y(w)}" r="4" fill="#17465c"/><text x="{x(i)}" y="350" text-anchor="middle" font-size="12">{k}</text>')
    for i in range(6):
        v=ymax*i/5; lines.append(f'<text x="5" y="{y(v)+4}" font-size="12">{v:.3g}</text>')
    lines.append('<polyline points="'+' '.join(f'{x(i)},{y(v[1])}' for i,v in enumerate(curve))+'" fill="none" stroke="#17465c" stroke-width="2"/>')
    return _svg('Méthode du coude — inertie intra-classe',lines)


def _profiles(X,labels,names,k):
    import numpy as np
    from html import escape
    Z=standardize(X)
    means=np.array([Z[labels==g].mean(axis=0) for g in range(k)])
    # Limit display only, not the report or calculations.
    p=min(len(names),20); q=min(k,12); means=means[:q,:p]
    bound=max(1.,float(np.max(np.abs(means))))
    colors=['#17465c','#b36a19','#25836f','#8b5a9e','#b74242','#5276ad','#687d32','#a45a78','#52666e','#a48133','#4350a0','#287c9d']
    x=lambda j: 90+750*j/max(1,p-1)
    y=lambda v: 190-125*v/bound
    lines=[f'<path d="M75 {y(0)} H855" stroke="#888" stroke-dasharray="5 4"/>']
    for t in [-bound,0,bound]: lines.append(f'<text x="10" y="{y(t)+4}" font-size="12">{t:.2f}</text>')
    for j in range(p):
        xx=x(j); lines.append(f'<text x="{xx}" y="325" font-size="11" transform="rotate(50 {xx} 325)">{escape(str(names[j])[:23])}</text>')
    for g in range(q):
        color=colors[g]; pts=' '.join(f'{x(j)},{y(means[g,j])}' for j in range(p))
        lines.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2"/>')
        for j in range(p): lines.append(f'<circle cx="{x(j)}" cy="{y(means[g,j])}" r="3" fill="{color}"/>')
        lx=80+(g%6)*130; ly=425+(g//6)*20
        lines.append(f'<text x="{lx}" y="{ly}" font-size="13" fill="{color}">Classe {g+1}</text>')
    title='Profils des classes — moyennes centrées-réduites'
    if p<len(names) or q<k: title+=' (affichage partiel)'
    return _svg(title,lines,900,460)


def _report04(doc,ids,names,X,cfg,r,method, supnames=(), sup=None, orientation="vertical", inertia=False):
    import numpy as np
    k,scale,starts,it,seed,kmax=cfg; lab=r['labels']; Z=r['Z']; sil=r['sil']; xy=r['coords']; centers=r['centers']
    name='LibreStats_KMeans' if method=='kmeans' else 'LibreStats_CAH'
    # Nouveau rapport à chaque analyse : ne jamais écraser une feuille existante.
    base=name; i=2
    while doc.getSheets().hasByName(name): name=f'{base}_{i}'; i+=1
    rows=[]; heads=[]; plots=[]
    def section(title, table):
        if rows: rows.append(('',))
        heads.append(len(rows)); rows.append((title,)); rows.extend(table)
    section('LibreStats 0.2.0 alpha 6 — '+('K-means' if method=='kmeans' else 'CAH / '+method), [('Paramètre','Valeur'),('n',len(ids)),('p',len(names)),('k',k),('Standardisation','Oui — écart-type corrigé (n-1), convention R' if scale else 'Non — unités originales'),('Variables actives',', '.join(names)),('Variables illustratives',', '.join(supnames))])
    if method=='kmeans': rows.extend([('Démarrages',starts),('Itérations max',it),('Graine',seed),('Itérations du meilleur départ',r['iterations'])])
    section('Décomposition de l’inertie',[('Indicateur','Valeur'),('Totale',r['T']),('Intra',r['W']),('Inter',r['T']-r['W']),('Part inter / totale',1-r['W']/r['T']),('Silhouette moyenne',float(sil.mean()))])
    section('Centres — unités originales',[('Classe','Effectif','Inertie intra','Silhouette moyenne',*names)]+[(g+1,int(sum(lab==g)),float(np.sum((Z[lab==g]-centers[g])**2)),float(sil[lab==g].mean()),*map(float,r['original'][g])) for g in range(k)])
    if supnames:
        for title, table in _characterize(supnames,sup,lab,k): section(title,table)
    if scale: section('Centres standardisés',[('Classe',*names)]+[(g+1,*map(float,centers[g])) for g in range(k)])
    section('Profils graphiques des variables de classification (standardisés pour la lecture, n-1)',[])
    plots.append((len(rows),_profiles(X,lab,names,k))); rows.extend([('',)]*22)
    if method=='kmeans':
        section('Méthode du coude',[('k','Inertie intra','Part inter / totale')]+r['curve']); svg=_coude(r['curve'])
    else:
        section('Dendrogramme',[]); svg=_dendro(r['tree'],ids,lab,orientation,inertia and method=='ward')
    plots.append((len(rows),svg))
    rows.extend([('',)]*(22 if method=='kmeans' else (_dendro_dimensions(svg)[1]+499)//500+2))
    if method!='kmeans':
        header=('Noeud gauche','Noeud droit','Hauteur de fusion','Effectif')
        fusion_rows=list(_fusion_rows(r['tree'],ids,method=='ward'))
        if method=='ward':
            header+=('Accroissement inertie intra (h²/2)',)
            rows.append(('Ward.D2 — h = racine(2 × accroissement inertie intra)',))
        section('Matrice des fusions — convention R (−individu, +fusion)',[header+('ID / fusion gauche','ID / fusion droite')]+fusion_rows)
    section('Résultats individuels',[('ID','Classe','Distance au centre','Silhouette','CP1','CP2',*names,*supnames)]+[(id_,int(lab[i])+1,float(np.linalg.norm(Z[i]-centers[lab[i]])),float(sil[i]),float(xy[i,0]),float(xy[i,1]) if xy.shape[1]>1 else '',*map(float,X[i]),*(tuple(sup[i]) if supnames else ())) for i,id_ in enumerate(ids)])
    sheet=_write(doc,name,rows); width=max(map(len,rows)); sheet.getCellRangeByPosition(0,0,width-1,len(rows)-1).getRows().Height=500
    for h in heads:
        rng=sheet.getCellRangeByPosition(0,h,width-1,h); rng.CellBackColor=0x17465C; rng.CharColor=0xFFFFFF; rng.CharWeight=150
    # Eviter que les titres de section élargissent excessivement la colonne A.
    sheet.getColumns().getByIndex(0).Width=6500
    warnings=[]
    for row,svg in plots:
        try:
            if 'Dendrogramme —' in svg:
                w,h=_dendro_dimensions(svg);_svg_plot(sheet,svg,row*500,h,w)
            else:_svg_plot(sheet,svg,row*500,10000)
        except Exception as e: warnings.append(str(e))
    doc.getCurrentController().setActiveSheet(sheet)
    return name,warnings


def _report(doc,ids,names,X,cfg,r,method,supnames=(),sup=None,orientation="vertical",inertia=False):
    import numpy as np
    name,warnings=_report04(doc,ids,names,X,cfg,r,method,supnames,sup,orientation,inertia); sh=doc.Sheets.getByName(name); cursor=sh.createCursor(); cursor.gotoEndOfUsedArea(False); row=cursor.getRangeAddress().EndRow+3
    lab=r['labels']; sil=r['sil']; plots=[]; colors=['#17465c','#b36a19','#25836f','#8b5a9e','#b74242','#5276ad']
    lines=[]; n=len(lab); order=np.concatenate([np.where(lab==g)[0][np.argsort(sil[lab==g])] for g in sorted(set(lab))]); hh=290/n
    for i,j in enumerate(order):
        v=sil[j]; lines.append(f'<rect x="{450+min(v,0)*385}" y="{45+i*hh}" width="{abs(v)*385}" height="{hh}" fill="{colors[lab[j]%len(colors)]}"/>')
    for v in (-1,-.5,0,.5,1):lines.append(f'<text x="{450+385*v}" y="355" text-anchor="middle">{v}</text>')
    lines.append(f'<line x1="{450+385*sil.mean()}" x2="{450+385*sil.mean()}" y1="40" y2="335" stroke="#d22" stroke-dasharray="5 4"/>'); plots.append(_svg('Silhouettes par classe — moyenne en rouge',lines))
    xy=r['coords'];
    if xy.shape[1]>1:
        x,y=xy[:,0],xy[:,1]; xx=lambda z:70+770*(z-x.min())/(np.ptp(x) or 1); yy=lambda z:330-270*(z-y.min())/(np.ptp(y) or 1); lines=['<path d="M70 55 V330 H840" fill="none" stroke="#333"/>']
        for i in range(n):lines.append(f'<circle cx="{xx(x[i])}" cy="{yy(y[i])}" r="4" fill="{colors[lab[i]%len(colors)]}"/>')
        for g in sorted(set(lab)): lines.append(f'<text x="{75+(g%8)*100}" y="{350+(g//8)*15}" fill="{colors[g%len(colors)]}">Classe {g+1}</text>')
        plots.append(_svg('Projection ACP — CP1 / CP2 (couleurs des classes)',lines))
    if r['tree'] is not None:plots.append(_plot_xy('Hauteurs de fusion',np.arange(1,n),[r['tree'][:,2]]))
    for svg in plots:
        try: sh.getCellRangeByPosition(0,row,0,row+22).getRows().Height=500; _svg_plot(sh,svg,row*500,8000)
        except Exception as e:warnings.append(str(e))
        row+=23
    return name,warnings



def _run(method):
    """Redirect legacy commands to the interactive dialog."""
    _open(method)


def lancer(*args): _run('kmeans')


def cah_ward(*args): _run('ward')


def cah_single(*args): _run('single')


def cah_complete(*args): _run('complete')


def cah_average(*args): _run('average')


def _dialog(method=None):
    import uno, unohelper, math
    from com.sun.star.awt import XActionListener
    d=_doc()
    from librestats.ui.data import read_dataset
    from librestats.ui.common import _num
    dataset=read_dataset(d)
    if dataset is None: return
    ids,names,raw=dataset.legacy()
    numeric=[all(isinstance(r[j],(int,float)) and math.isfinite(r[j]) for r in raw) for j in range(len(names))]
    roles=['Classification' if x else 'Caractérisation' for x in numeric]
    add,peer=_make_dialog(d,'LibreStats 0.2.0 alpha 6 — Classification',320,310)
    add('intro','FixedText',8,5,304,12,Label=f'{len(ids)} individus — identifiants sélectionnés ou automatiques')
    methods=('kmeans','ward','single','complete','average')
    add('ml','FixedText',8,22,55,12,Label='Méthode')
    add('method','ListBox',67,20,245,14,Dropdown=True,StringItemList=('K-means','CAH — Ward','CAH — saut minimal','CAH — saut maximal','CAH — lien moyen'),SelectedItems=(methods.index(method) if method in methods else 0,))
    add('al','FixedText',8,40,304,12,Label='Variables et statut — sélection multiple avec Ctrl+clic')
    def items(): return tuple(f'{roles[j]}  |  {name}' for j,name in enumerate(names))
    add('vars','ListBox',8,54,304,85,MultiSelection=True,StringItemList=items())
    for i,(key,label) in enumerate((('class','Classification'),('profile','Caractérisation'),('ignore','Ignorée'))):
        add(key,'Button',8+i*102,143,98,16,Label=label)
    add('help','FixedText',8,162,304,12,Label='Sélectionner les variables, puis cliquer sur un statut.')
    for i,(key,label,val) in enumerate((('k','Nombre de classes',3),('starts','Démarrages (k-means)',20),('iterations','Itérations max.',300),('seed','Graine',42),('kmax','k max. (coude)',8))):
        y=177+(i//2)*19; x=8+(i%2)*155
        add(key+'l','FixedText',x,y,103,12,Label=label); add(key,'Edit',x+105,y-2,39,14,Text=str(val))
    add('scale','CheckBox',163,215,145,14,Label='Centrer-réduire',State=1)
    add('orientl','FixedText',8,237,130,12,Label='Dendrogramme')
    add('orient','ListBox',145,235,167,15,Dropdown=True,StringItemList=('Vertical','Horizontal'),SelectedItems=(0,))
    add('inertia','CheckBox',8,256,304,14,Label='Ward : axe en accroissement d’inertie (h²/2)',State=0)
    add('ok','Button',180,287,63,16,Label='Analyser',PushButtonType=1,DefaultButton=True)
    add('cancel','Button',249,287,63,16,Label='Annuler',PushButtonType=2)
    dlg=peer()
    class RoleListener(unohelper.Base,XActionListener):
        def __init__(self,role): self.role=role
        def disposing(self,event): pass
        def actionPerformed(self,event):
            box=dlg.getControl('vars'); selected=tuple(box.getSelectedItemsPos())
            if self.role=='Classification' and any(not numeric[j] for j in selected):
                _message('La classification requiert des variables numériques complètes.',True); return
            for j in selected: roles[j]=self.role
            box.removeItems(0,box.getItemCount()); box.addItems(items(),0)
            if selected: box.selectItemsPos(selected,True)
    listeners=[]
    try:
        for key,role in [('class','Classification'),('profile','Caractérisation'),('ignore','Ignorée')]:
            listener=RoleListener(role); listeners.append(listener); dlg.getControl(key).addActionListener(listener)
        if dlg.execute()!=1: return
        a=[i for i,v in enumerate(roles) if v=='Classification']; b=[i for i,v in enumerate(roles) if v=='Caractérisation']
        m=methods[dlg.getControl('method').getSelectedItemPos()]
        k=int(dlg.getControl('k').getText()); scale=int(dlg.getControl('scale').getState())
        starts,it,seed,kmax=(int(dlg.getControl(key).getText()) for key in ('starts','iterations','seed','kmax')) if m=='kmeans' else (20,300,42,8)
        if k<2 or starts<1 or it<1 or not 0<=seed<2**32 or kmax<1: raise ValueError('Paramètres invalides.')
        cfg=(k,scale,starts,it,seed,kmax)
        orientation='horizontal' if dlg.getControl('orient').getSelectedItemPos()==1 else 'vertical'
        inertia=bool(dlg.getControl('inertia').getState())
    finally: dlg.dispose()
    import numpy as np
    X=_num(_subset(raw,a))
    sn=[names[j] for j in b]
    sx=np.asarray(_subset(raw,b),dtype=object).reshape(len(ids),len(b))
    names=[names[j] for j in a]
    r=calcul(X,*cfg,method=m); name,warnings=_report(d,ids,names,X,cfg,r,m,sn,sx,orientation,inertia)
    _message('Analyse terminée : '+name+ ('\nGraphique non créé : '+ '; '.join(warnings) if warnings else ''))


def _open(method=None):
    try: _dialog(method)
    except Exception as e: _message(str(e),True)


def analyser(*args): _open()


def dialogue_kmeans(*args): _open('kmeans')


def dialogue_cah(*args): _open('ward')


@_guard
def comparer():
    import numpy as np
    from sklearn.metrics import adjusted_rand_score,normalized_mutual_info_score
    q=_raw()
    if q is None:return
    ids,names,raw=q
    chosen=_choose_variables('Comparaison des partitions',names,[('cols','Variables à utiliser (Ctrl+clic)',True,list(range(len(names))))])
    if chosen is None:return
    ix=chosen['cols']
    if not ix:raise ValueError('Sélectionner au moins une variable.')
    raw=_subset(raw,ix); names=[names[i] for i in ix]
    if len(names)!=2 or any(v=='' for r in raw for v in r):raise ValueError('Deux colonnes de classes, mêmes individus et sans valeurs manquantes.')
    a,b=np.array(raw,dtype=str).T; A=sorted(set(a)); B=sorted(set(b)); tab=[[int(sum((a==x)&(b==y))) for y in B] for x in A]
    _newreport('Partitions',[('Concordance',[('ARI',adjusted_rand_score(a,b)),('NMI',normalized_mutual_info_score(a,b))]),('Tableau croisé',[('Classe',*B)]+_table_rows(A,tab))])
