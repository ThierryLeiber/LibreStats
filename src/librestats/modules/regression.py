"""modules.regression — LibreStats."""
from librestats.core.regression import _quality, nonlinear_engine, ols_engine
from librestats.reports.common import _newreport, _plot_xy, _table_rows
from librestats.ui.common import _ask, _guard, _num, _raw, _role_dialog, _subset, _xy_roles


@_guard
def regression():
    q=_raw()
    if q is None:return
    ids,names,raw=q
    roles=_xy_roles(names,'Régression linéaire')
    if roles is None:return
    j,ix=roles
    y=_num([[r[j]] for r in raw]).ravel(); X=_num([[r[i] for i in ix] for r in raw]); _ols_report('Regression',ids,['Constante']+[names[i] for i in ix],y,ols_engine(X,y),X=X)


def _ols_report(base,ids,names,y,r,extra=(),X=None):
    import numpy as np
    from scipy import stats
    q=_quality(y,r['fitted'],len(names)); df=q['df']; m=len(names)-1; ss=q['tss']-q['rss']; mse=q['rss']/df
    F=(ss/m)/mse if m and mse>0 else np.nan
    sections=[('LibreStats — Régression linéaire (MCO)',[('Méthode','MCO avec constante'),('Hypothèses','Indépendance, spécification correcte, homoscédasticité ; normalité pour inférence exacte.'),('IC','95 %, erreurs-types classiques non robustes')]),('Coefficients',[('Terme','Coefficient','Erreur-type','t','p-value','IC 95 % bas','IC 95 % haut')]+[(name,*[r[key][i] for key in ('b','se','t','p','lo','hi')]) for i,name in enumerate(names)]),('Qualité de l’ajustement',_quality_rows(q)),('Analyse de variance',[('Source','Somme carrés','ddl','Carré moyen','F','p-value'),('Modèle',ss,m,ss/m if m else np.nan,F,stats.f.sf(F,m,df) if m else np.nan),('Résidus',q['rss'],df,mse),('Total',q['tss'],q['n']-1)])]
    if X is not None:
        X=np.asarray(X,float); rows=[('Variable','VIF')]
        for j,name in enumerate(names[1:]):
            v=X[:,j]; Z=np.delete(X,j,axis=1); Z=np.column_stack([np.ones(len(v)),Z]); ee=v-Z@np.linalg.lstsq(Z,v,rcond=None)[0]; den=float(ee@ee); num=float(((v-v.mean())**2).sum()); rows.append((name,num/den if den>0 else 'Inf'))
        sections.append(('Colinéarité',rows))
        from librestats.core.models import ols_influence
        inf=ols_influence(X,y,r['fitted']); hs=inf['leverage']; sr=inf['studentized']; cook=inf['cook']
        sections.append(('Influence des observations',[('ID','Levier','Résidu studentisé interne','Distance de Cook','Signalement indicatif')]+[(i,h,t,c, 'Levier / résidu / Cook' if h>2*len(names)/len(y) or abs(t)>2 or c>4/len(y) else '') for i,h,t,c in zip(ids,hs,sr,cook)]))
        se3=np.sqrt(np.diag(inf['hc3'])); tv=np.divide(r['b'],se3,out=np.full_like(se3,np.nan),where=se3>0); critical=stats.t.ppf(.975,df)
        sections.append(('Inférence robuste HC3 (approximation t)',[('Terme','Coefficient','ET HC3','t','p','IC 95 % bas','IC 95 % haut')]+[(v,r['b'][i],se3[i],tv[i],2*stats.t.sf(abs(tv[i]),df),r['b'][i]-critical*se3[i],r['b'][i]+critical*se3[i]) for i,v in enumerate(names)]))
        if m and mse>0:
            Z=np.column_stack([np.ones(len(y)),X]); e2=r['res']**2; ehat=Z@np.linalg.lstsq(Z,e2,rcond=None)[0]; total=((e2-e2.mean())**2).sum(); lm=len(y)*(1-((e2-ehat)**2).sum()/total) if total>0 else np.nan
            dw=np.diff(r['res'])@np.diff(r['res'])/q['rss']; sections.append(('Diagnostics complémentaires',[('Breusch-Pagan / Koenker LM',lm),('p-value',stats.chi2.sf(lm,m)),('Durbin-Watson (ordre des lignes)',dw),('Note','Durbin-Watson pertinent si les lignes ont un ordre significatif.')]))
        if m==1:
            order=np.argsort(X[:,0]); sections.append(('Ajustement sur X',_plot_xy('Observé / ajusté',X[order,0],[np.asarray(y)[order],r['fitted'][order]],['Observé','Ajusté'])))
    sections.extend(extra); sections.extend(_residual_sections(y,r['fitted'])); sections.append(('Observations',[('ID','Y observé','Y ajusté','Résidu')]+list(zip(ids,y,r['fitted'],r['res'])))); _newreport(base,sections)


@_guard
def conjointe():
    import numpy as np
    q=_raw()
    if q is None:return
    ids,names,raw=q
    opt=_role_dialog('Analyse conjointe',names,('Attribut','Réponse','Ignorée'),[0]*(len(names)-1)+[1],[('rank','Préférences',('Notes : haut = préféré','Rangs : 1 = préféré')),('candidates','Profils candidats (IDs ;) — vide = tous',''),('sensitivity','Sensibilité logit',1.0)],outputs=[('simulate','Simuler les parts de préférence (scénario)',True)])
    if opt is None:return
    a=[i for i,r in enumerate(opt['roles']) if r==0]; b=[i for i,r in enumerate(opt['roles']) if r==1]
    if not a or not b:raise ValueError('Attributs et réponses requis.')
    raw=_subset(raw,a+b);names=[names[i] for i in a+b];p=len(a);m=len(b);opt['rank']='1' if opt['rank'].startswith('Rangs') else '0'
    A=np.array(raw,object); Y=_num(A[:,p:].tolist()); Y=-Y if opt['rank']=='1' else Y; cols=[]; terms=['Constante']; levels=[]
    for j in range(p):
        if any(v=='' for v in A[:,j]):raise ValueError('Modalité manquante.')
        lev=sorted(set(map(str,A[:,j]))); levels.append(lev)
        for v in lev[1:]: cols.append(np.array([str(w)==v for w in A[:,j]],float)); terms.append(names[j]+'='+v)
    if not cols:raise ValueError('Aucune variation des attributs.')
    X=np.column_stack(cols); fits=[ols_engine(X,Y[:,i]) for i in range(m)]; agg=ols_engine(X,Y.mean(1)); sections=[('Utilités individuelles — référence = 0',[('Terme',*names[p:])]+_table_rows(terms,np.column_stack([r['b'] for r in fits])))]
    utilities=[]; importance=[]
    for r in [agg,*fits]:
        pos=1; u=[]; spans=[]
        for lev in levels:
            v=np.r_[0,r['b'][pos:pos+len(lev)-1]]; pos+=len(lev)-1; spans.append(np.ptp(v)); u.extend(v-v.mean())
        utilities.append(u); importance.append(np.array(spans)*100/sum(spans) if sum(spans)>0 else np.full(p,np.nan))
    sections.extend([('Utilités centrées par attribut',[('Modalité','Agrégée',*names[p:])]+_table_rows([names[j]+'='+v for j,lev in enumerate(levels) for v in lev],np.array(utilities).T)),('Importance relative (%)',[('Attribut','Agrégée',*names[p:])]+_table_rows(names[:p],np.array(importance).T))]);
    modality_labels=[names[j]+'='+v for j,lev in enumerate(levels) for v in lev]
    if m>1:
        individual=np.array(utilities[1:]); imp=np.array(importance[1:]);
        sections.append(('Hétérogénéité des utilités centrées',[('Modalité','Moyenne','ET inter-répondants','Min','Max')]+[(name,x.mean(),x.std(ddof=1),x.min(),x.max()) for name,x in zip(modality_labels,individual.T)]))
        summaries=[('Attribut','n valide','Importance moyenne','ET inter-répondants','Min','Max')]
        for name,x in zip(names[:p],imp.T):
            x=x[np.isfinite(x)]; summaries.append((name,len(x),x.mean() if len(x) else np.nan,x.std(ddof=1) if len(x)>1 else np.nan,x.min() if len(x) else np.nan,x.max() if len(x) else np.nan))
        sections.append(('Hétérogénéité des importances (%)',summaries))
    if opt.get('simulate',False):
        from librestats.core.marketing import preference_shares
        requested=[v.strip() for v in opt['candidates'].split(';') if v.strip()]
        if requested and (len(set(requested))!=len(requested) or not set(requested)<=set(ids)):raise ValueError('IDs candidats inconnus ou en double.')
        selected=[]; seen=set()
        for j,id_ in enumerate(ids):
            if requested and id_ not in requested:continue
            key=tuple(map(str,A[j,:p]))
            if key in seen:
                if requested:raise ValueError('Profils candidats identiques : choisir un seul ID par profil.')
                continue
            seen.add(key);selected.append(j)
        if len(selected)<2:raise ValueError('Au moins deux profils candidats distincts.')
        U=np.column_stack([r['fitted'][selected] for r in fits]); shares=preference_shares(U,float(opt['sensitivity']))
        sections.extend([('Simulation conditionnelle des préférences',[('Candidats',len(selected)),('Répondants',m),('Sensibilité logit',float(opt['sensitivity'])),('Premier choix','Utilité maximale individuelle ; ex æquo répartis.'),('Logit','Softmax sur utilités individuelles ; dépend de l’échelle des notes/rangs et du paramètre de sensibilité.'),('Note','Profils distincts du plan ou sous-ensemble choisi. Ce ne sont pas des parts de marché prédites ni des probabilités calibrées.')]),('Parts de préférence simulées (%)',[('ID',*names[:p],'Utilité moyenne','Premier choix %','Logit %')]+[(ids[j],*A[j,:p],u,100*a,100*b) for j,u,a,b in zip(selected,shares['mean'],shares['first'],shares['logit'])])])
    _ols_report('Conjointe',ids,terms,Y.mean(1),agg,sections)


def _quality_rows(q, nonlinear=False):
    rows=[('Indicateur','Valeur'),('Observations',q['n']),('Paramètres estimés',q['p']),('ddl résiduels',q['df']),('SSE / SCR',q['rss']),('SCT autour de la moyenne',q['tss']),('RMSE (n)',q['rmse']),('Écart-type résiduel (n-p)',q['rse']),('MAE',q['mae']),('R²'+(' descriptif' if nonlinear else ''),q['r2']),('R² ajusté'+(' indicatif' if nonlinear else ''),q['adj']),('AIC gaussien (variance incluse)',q['aic']),('BIC gaussien (variance incluse)',q['bic'])]
    return rows


def _residual_sections(y, fitted):
    import numpy as np
    from scipy import stats
    e=np.asarray(y)-fitted; n=len(e); sections=[]
    if n>=3 and n<=5000 and np.ptp(e)>0:
        sw=stats.shapiro(e); sections.append(('Diagnostic exploratoire des résidus',[('Shapiro-Wilk W',sw.statistic),('p-value indicative',sw.pvalue),('Note','Résidus estimés : le test ne suffit pas à valider les hypothèses du modèle.')]))
    sections.extend([('Observé / ajusté',_plot_xy('Y observé en fonction de Y ajusté',fitted,[y],scatter=True)),('Résidus vs ajustés',_plot_xy('Résidus en fonction de Y ajusté',fitted,[e],scatter=True))])
    osm,osr=stats.probplot(e,dist='norm',fit=False); sections.append(('Q-Q plot des résidus',_plot_xy('Quantiles normaux / résidus ordonnés',osm,[osr],scatter=True)))
    return sections


@_guard
def regression_non_lineaire():
    import numpy as np
    q=_raw()
    if q is None:return
    ids,names,raw=q
    roles=_xy_roles(names,'Régression non linéaire')
    if roles is None:return
    j,ix=roles
    opt=_ask('Régression non linéaire — expression libre',[('formula','Fonction (x ou x1,x2,...)','a/(1+exp(-b*(x-c)))'),('params','Noms des paramètres (séparés par ;)','a;b;c'),('start','Valeurs initiales (séparées par ;)','1;1;0'),('lo','Bornes basses (vide = -inf)',''),('hi','Bornes hautes (vide = inf)',''),('max','Évaluations max',3000)])
    if opt is None:return
    y=_num([[r[j]] for r in raw]).ravel(); X=_num([[r[i] for i in ix] for r in raw]); params=[v.strip() for v in opt['params'].split(';')]; p=len(params)
    def vals(key,default):return [float(v.strip()) for v in opt[key].split(';')] if opt[key] else [default]*p
    start=vals('start',np.nan); lo=vals('lo',-np.inf); hi=vals('hi',np.inf); maxeval=int(opt['max'])
    if not 1<=maxeval<=100000:raise ValueError('Nombre d’évaluations hors limites.')
    r=nonlinear_engine(X,y,opt['formula'],params,start,lo,hi,maxeval)
    sections=[('LibreStats — Moindres carrés non linéaires',[('Y',names[j]),('Fonction',opt['formula']),('Variables',', '.join('x'+str(i+1)+' = '+names[v] for i,v in enumerate(ix))),('Méthode','SciPy least_squares (TRF), optimum local'),('Convergence','Oui' if r['success'] else 'NON — solution candidate'),('Message',r['message']),('Évaluations',r['nfev']),('Optimalité',r['optimality']),('Rang du Jacobien',r['rank']),('Conditionnement du Jacobien',r['condition']),('Inférence','IC de Wald à 95 % approximatifs ; non calculés si borne active, rang insuffisant ou non-convergence.'),('Note','R² descriptif ; pas de test F global automatique pour un modèle non linéaire arbitraire.')]),('Paramètres',[('Paramètre','Initial','Borne basse','Borne haute','Estimé','Erreur-type','t approx.','p approx.','IC bas','IC haut','Borne active')]+[(v,start[i],lo[i] if np.isfinite(lo[i]) else '-inf',hi[i] if np.isfinite(hi[i]) else 'inf',*[r[key][i] for key in ('b','se','t','p','lo','hi')],int(r['active'][i])) for i,v in enumerate(params)]),('Qualité de l’ajustement',_quality_rows(r['quality'],True)),('Covariance approximative des paramètres',[('Paramètre',*params)]+_table_rows(params,r['cov']))]
    if len(ix)==1:
        order=np.argsort(X[:,0]); sections.append(('Courbe ajustée',_plot_xy('Observé / ajusté',X[order,0],[y[order],r['fitted'][order]],['Observé','Ajusté'])))
    sections.extend(_residual_sections(y,r['fitted'])); sections.append(('Observations',[('ID','Observé','Ajusté','Résidu')]+list(zip(ids,y,r['fitted'],r['res'])))); _newreport('Regression_NL',sections)
