"""GLM and predictive regression reports."""
from librestats.ui.common import _guard,_raw,_xy_roles,_ask,_num,_subset,_choose_variables
from librestats.reports.common import _newreport,_plot_xy
from librestats.core.models import glm,predictive_cv


def _xy_dialog(title):
    q=_raw()
    if q is None:return None
    ids,names,raw=q; roles=_xy_roles(names,title)
    if roles is None:return None
    j,ix=roles; y=_num(_subset(raw,[j])).ravel(); X=_num(_subset(raw,ix))
    return ids,[names[i] for i in ix],names[j],X,y


def _glm_dialog(family,title):
    import numpy as np
    q=_xy_dialog(title)
    if q is None:return
    ids,names,yname,X,y=q; params=_ask(title,[('alpha','Seuil alpha (IC 1-alpha)',.05)])
    if params is None:return
    r=glm(X,y,family,float(params['alpha'])); terms=['Constante']+names
    with np.errstate(over='ignore',under='ignore'):
        rr=np.exp(r['b']);lo=np.exp(r['lo']);hi=np.exp(r['hi'])
    label='Odds ratio' if family=='logit' else 'Rapport des moyennes (IRR si même exposition)'
    sections=[(title,[('Y',yname),('Famille','Binomiale (0/1), logit' if family=='logit' else 'Poisson, lien log, même exposition'),('Log-vraisemblance',r['loglik']),('Déviance',r['deviance']),('Déviance nulle',r['null_deviance']),('AIC',r['aic']),('ddl résiduels',r['df']),('Pearson / ddl',r['dispersion']),('Itérations',r['iterations']),('Note','Inférence de Wald asymptotique, variance du modèle. Indépendance et spécification à vérifier ; surdispersion possible pour Poisson.')]),('Coefficients',[('Terme','Coefficient','Erreur-type','z','p','IC bas','IC haut',label,'IC exp bas','IC exp haut')]+[(name,r['b'][i],r['se'][i],r['z'][i],r['p'][i],r['lo'][i],r['hi'][i],rr[i],lo[i],hi[i]) for i,name in enumerate(terms)]),('Observations',[('ID','Y','Moyenne / probabilité estimée','Résidu','Résidu Pearson','Résidu déviance')]+list(zip(ids,y,r['fitted'],r['res'],r['pearson'],r['dev_res']))),('Résidus de déviance',_plot_xy('Résidus de déviance / ajustés',r['fitted'],[r['dev_res']],scatter=True))]
    if family=='logit':
        from sklearn.metrics import roc_auc_score
        sections.insert(1,('Performance sur apprentissage (pas de validation externe)',[('AUC ROC',roc_auc_score(y,r['fitted'])),('Score de Brier',np.mean((y-r['fitted'])**2)),('Exactitude seuil 0,5',np.mean(y==(r['fitted']>=.5)))]))
    _newreport('Logit' if family=='logit' else 'Poisson',sections)


@_guard
def logistique():return _glm_dialog('logit','Régression logistique binaire')


@_guard
def poisson():return _glm_dialog('poisson','Régression de Poisson')


@_guard
def regression_predictive():
    import numpy as np
    q=_xy_dialog('Régression prédictive (Ridge / Lasso / PLS)')
    if q is None:return
    ids,names,yname,X,y=q
    opt=_choose_variables('Régression prédictive',names,[],[('method','Méthode',('Ridge','Lasso','PLS')),('grid','Grille (;) — vide = automatique',''),('folds','Plis de validation croisée',5),('seed','Graine',42),('scale','Standardiser X dans chaque pli',('Oui (n-1)','Non'))])
    if opt is None:return
    grid=[float(v.strip()) for v in opt['grid'].split(';') if v.strip()] or (list(range(1,min(5,X.shape[1])+1)) if opt['method']=='PLS' else [.001,.01,.1,1,10,100])
    r=predictive_cv(X,y,opt['method'].lower(),grid,int(opt['folds']),int(opt['seed']),opt['scale'].startswith('Oui'))
    objective={'Ridge':'SSE + alpha × somme beta²','Lasso':'SSE/(2n) + alpha × somme |beta|','PLS':'Nombre de composantes latentes'}[opt['method']]
    sections=[('Régression prédictive — '+opt['method'],[('Y',yname),('Convention',objective),('Paramètre retenu',r['parameter']),('Standardisation',opt['scale']),('Plis',r['folds']),('Graine',r['seed']),('RMSE apprentissage',r['train_rmse']),('RMSE hors pli (sélection)',r['rmse']),('Note','Standardisation ajustée dans chaque pli. Le score CV du paramètre choisi est optimiste pour évaluer la performance finale ; prévoir test externe ou CV imbriquée.')]),('Grille de validation croisée',[('Paramètre','RMSE hors pli','Moyenne RMSE plis','ET RMSE plis','Avertissement')]+r['cv']),('Coefficients unités originales',[('Terme','Coefficient')]+list(zip(['Constante']+names,r['b']))),('Prédictions',[('ID','Y','Ajustement complet','Prédiction hors pli')]+list(zip(ids,y,r['fitted'],r['oof']))),('Prédiction hors pli',_plot_xy('Observé / prédit hors pli',y,[r['oof']],scatter=True))]
    _newreport(opt['method'],sections)
