"""Quality charts, capability, Pareto, factorial designs and ANOVA."""
from librestats.core.quality import imr,xbar_r,pareto,factorial_design,factorial_anova
from librestats.ui.common import _guard,_raw,_choose_variables,_role_dialog,_ask,_num,_subset,_doc,_write,_message
from librestats.reports.common import _newreport,_plot_xy,_svg


def _spec(opt):
    return tuple(float(opt[k]) if opt[k].strip() else None for k in ('lsl','usl'))


def _capability_rows(r):
    rows=[('Moyenne',r['mean']),('Sigma intra estimé',r['within']),('Écart-type global (n-1)',r['overall'])]
    if 'cp' in r:
        rows.extend([('LSL',r['lsl']),('USL',r['usl']),('Cp',r['cp']),('Cpk',r['cpk']),('Cpl',r['cpl']),('Cpu',r['cpu']),('Pp',r['pp']),('Ppk',r['ppk']),('Mesures < LSL',r['below']),('Mesures > USL',r['above']),('Note','Interprétation conditionnelle à la stabilité, représentativité et distribution ; les limites de spécification sont distinctes des limites de contrôle.')])
    return rows


def _control_plot(title,x,limits):
    import numpy as np
    v=np.asarray(x,float); return _plot_xy(title,np.arange(1,len(v)+1),[v,*[np.full(len(v),q) for q in limits]],['Mesures','LCL','Centre','UCL'])


@_guard
def cartes_imr():
    q=_raw()
    if q is None:return
    ids,names,raw=q; opt=_choose_variables('Cartes I–MR et capabilité',names,[('col','Mesure dans l’ordre chronologique',False,[0])],[('lsl','Spécification basse (facultative)',''),('usl','Spécification haute (facultative)','')])
    if opt is None:return
    ix=opt['col']
    if len(ix)!=1:raise ValueError('Une mesure requise.')
    x=_num(_subset(raw,ix)).ravel();r=imr(x,*_spec(opt)); lo,c,hi=r['limits'];rl,rc,rh=r['rlimits']
    sections=[('Cartes I–MR',[('Mesure',names[ix[0]]),('Ordre','Ordre des lignes, sans regroupement ni tri automatique.'),('LCL I',lo),('Centre I',c),('UCL I',hi),('LCL MR',rl),('Centre MR',rc),('UCL MR',rh),('Points I hors limites',int(r['flags'].sum())),('MR hors limites',int(r['rflags'].sum())),('Note','MR de longueur 2, sigma=MR moyen/1,128 ; règle des points hors limites seulement. Vérifier stabilité et indépendance temporelle.')]),('Capabilité',_capability_rows(r['capability'])),('Observations',[('ID','Mesure','Signal I','Étendue mobile','Signal MR')]+[(i,v,'Hors limites' if r['flags'][j] else '',r['ranges'][j-1] if j else '', 'Hors limites' if j and r['rflags'][j-1] else '') for j,(i,v) in enumerate(zip(ids,x))]),('Carte I',_control_plot('Carte des valeurs individuelles',x,r['limits'])),('Carte MR',_control_plot('Carte des étendues mobiles',r['ranges'],r['rlimits']))]
    _newreport('IMR',sections)


@_guard
def cartes_xbar():
    q=_raw()
    if q is None:return
    ids,names,raw=q; opt=_role_dialog('Cartes Xbar–R',names,('Mesure','Sous-groupe','Ignorée'),[0 if i==0 else 1 if i==1 else 2 for i in range(len(names))],[('lsl','Spécification basse (facultative)',''),('usl','Spécification haute (facultative)','')])
    if opt is None:return
    a=[i for i,r in enumerate(opt['roles']) if r==0];b=[i for i,r in enumerate(opt['roles']) if r==1]
    if len(a)!=1 or len(b)!=1:raise ValueError('Une mesure et un identifiant de sous-groupe requis.')
    x=_num(_subset(raw,a)).ravel();r=xbar_r(x,[v[b[0]] for v in raw],*_spec(opt)); lo,c,hi=r['limits'];rl,rc,rh=r['rlimits']
    sections=[('Cartes Xbar–R',[('Mesure',names[a[0]]),('Sous-groupe',names[b[0]]),('Taille de sous-groupe',r['m']),('Nombre de sous-groupes',len(r['labels'])),('LCL Xbar',lo),('Centre Xbar',c),('UCL Xbar',hi),('LCL R',rl),('Centre R',rc),('UCL R',rh),('Xbar hors limites',int(r['flags'].sum())),('R hors limites',int(r['rflags'].sum())),('Note','Sous-groupes rationnels contigus, effectifs égaux ; constantes d2/D3/D4 arrondies. Règle des points hors limites seulement.')]),('Capabilité',_capability_rows(r['capability'])),('Sous-groupes',[('ID groupe','Moyenne','Étendue','Signal Xbar','Signal R')]+[(i,m,s,'Hors limites' if a else '','Hors limites' if b else '') for i,m,s,a,b in zip(r['labels'],r['means'],r['ranges'],r['flags'],r['rflags'])]),('Carte Xbar',_control_plot('Moyennes des sous-groupes',r['means'],r['limits'])),('Carte R',_control_plot('Étendues des sous-groupes',r['ranges'],r['rlimits']))]
    _newreport('Xbar_R',sections)


@_guard
def diagramme_pareto():
    from html import escape
    q=_raw()
    if q is None:return
    ids,names,raw=q; opt=_role_dialog('Diagramme de Pareto',names,('Catégorie','Poids','Ignorée'),[0 if i==0 else 2 for i in range(len(names))])
    if opt is None:return
    a=[i for i,r in enumerate(opt['roles']) if r==0];b=[i for i,r in enumerate(opt['roles']) if r==1]
    if len(a)!=1 or len(b)>1:raise ValueError('Une catégorie et au plus un poids.')
    r=pareto([row[a[0]] for row in raw],[row[b[0]] for row in raw] if b else None); rows=r['rows'][:20]; n=len(rows); width=740/n; ymax=max(v for _,v,_,_ in rows); lines=['<path d="M80 55 V285 H820 V55" fill="none" stroke="#555"/>']; pts=[]
    for i,(name,v,share,cum) in enumerate(rows):
        x=80+i*width; h=230*v/ymax; lines.append(f'<rect x="{x+2}" y="{285-h}" width="{width-4}" height="{h}" fill="#4388bb"/><text x="{x+width/2}" y="295" font-size="10" transform="rotate(50 {x+width/2} 295)">{escape(name[:18])}</text>');pts.append(f'{x+width/2},{285-230*cum}')
    lines.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="#b65329" stroke-width="2.5"/><path d="M80 {285-230*.8} H820" stroke="#999" stroke-dasharray="5 4"/>')
    for t in range(5):
        y=285-230*t/4;lines.append(f'<text x="74" y="{y+4}" font-size="11" text-anchor="end">{ymax*t/4:.3g}</text><text x="825" y="{y+4}" font-size="11">{25*t}%</text>')
    sections=[('Pareto',[('Catégorie',names[a[0]]),('Poids',names[b[0]] if b else 'Effectifs'),('Total',r['total']),('Catégories manquantes exclues',r['excluded']),('Graphique','20 premières catégories maximum ; cumul sur le total de toutes les catégories.')]),('Tableau Pareto',[('Catégorie','Total','%','% cumulé')]+[(a,b,100*c,100*d) for a,b,c,d in r['rows']]),('Diagramme',_svg('Pareto — total et pourcentage cumulé',lines))]
    _newreport('Pareto',sections)


@_guard
def plan_factoriel():
    opt=_ask('Plan d’expériences factoriel complet 2^k',[('factors','Noms facteurs (;)','A;B;C'),('low','Niveaux bas (;)','-1;-1;-1'),('high','Niveaux hauts (;)','1;1;1'),('rep','Répétitions',2),('seed','Graine de randomisation',42),('random','Randomiser (oui/non)','oui')])
    if opt is None:return
    names=[s.strip() for s in opt['factors'].split(';')]; low=[s.strip() for s in opt['low'].split(';')];high=[s.strip() for s in opt['high'].split(';')]
    if not all(names) or len(set(names))!=len(names) or len(low)!=len(names) or len(high)!=len(names) or any(not a or not b or a==b for a,b in zip(low,high)):raise ValueError('Noms uniques et deux niveaux distincts par facteur.')
    if opt['random'].lower() not in ('oui','non','yes','no'):raise ValueError('Randomiser : oui/non.')
    randomized=opt['random'].lower() in ('oui','yes'); seed=int(opt['seed']);r=factorial_design(len(names),int(opt['rep']),seed,randomized)
    def value(s):
        import math
        try:
            v=float(s);return v if math.isfinite(v) else s
        except ValueError:return s
    low=list(map(value,low));high=list(map(value,high))
    if any(a==b for a,b in zip(low,high)):raise ValueError('Niveaux bas et hauts numériquement identiques.')
    header=('Run','Ordre standard','Répétition',*[n+' [code]' for n in names],*[n+' [niveau]' for n in names],'Réponse','Graine','Randomisé')
    if len(set(header))!=len(header):raise ValueError('Noms de colonnes ambigus.')
    rows=[header]
    for i,(order,rep,codes) in enumerate(zip(r['standard_order'],r['replicate'],r['codes'])):rows.append((i+1,int(order),int(rep),*map(int,codes),*[high[j] if c==1 else low[j] for j,c in enumerate(codes)],'',seed,'Oui' if randomized else 'Non'))
    d=_doc();name='LibreStats_DOE';j=2
    while d.Sheets.hasByName(name):name=f'LibreStats_DOE_{j}';j+=1
    sh=_write(d,name,rows);d.CurrentController.setActiveSheet(sh);_message(f'Plan factoriel complet : {len(rows)-1} essais — {name}.')


@_guard
def anova_factorielle():
    q=_raw()
    if q is None:return
    ids,names,raw=q;opt=_role_dialog('ANOVA factorielle équilibrée (2–3 facteurs)',names,('Réponse Y','Facteur','Ignorée'),[0 if i==0 else 1 for i in range(len(names))])
    if opt is None:return
    a=[i for i,r in enumerate(opt['roles']) if r==0];b=[i for i,r in enumerate(opt['roles']) if r==1]
    if len(a)!=1 or not 2<=len(b)<=3:raise ValueError('Une réponse quantitative et 2–3 facteurs.')
    labels=[names[i] for i in b];r=factorial_anova(_num(_subset(raw,a)).ravel(),_subset(raw,b)); rows=[('Source','SC','ddl','CM','F','p','Eta² partiel')]
    for t in r['table']:rows.append((' × '.join(labels[j] for j in t['term']),t['ss'],t['df'],t['ms'],t['f'],t['p'],t['eta2']))
    rows.extend([('Résidu',r['sse'],r['df_error'],r['mse']),('Total',r['sst'],len(ids)-1)])
    sections=[('ANOVA factorielle',[('Réponse',names[a[0]]),('Facteurs',', '.join(labels)),('Répétitions par cellule',r['replicates']),('Convention','Plan complet équilibré, effets fixes, toutes interactions ; SC orthogonales.'),('Conditions','Observations indépendantes, variance commune, résidus approximativement normaux pour tests F ; pas de mesures répétées.'),('Limite','Plans déséquilibrés refusés ; pas de post-hoc automatique.')]),('Table ANOVA',rows),('Cellules factorielles',[(*labels,'n','Moyenne','Écart-type')]+r['cells'])]
    _newreport('ANOVA_factorielle',sections)
