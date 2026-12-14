"""Data quality and multivariate exploration in Calc."""
from librestats.core.exploration import profile, numeric_with_missing, correlations, iqr_outliers, partial_correlations
from librestats.ui.common import _doc, _guard, _choose_variables, _role_dialog, _subset
from librestats.ui.data import read_dataset
from librestats.reports.common import _newreport, _table_rows
from librestats.reports.exploration import heatmap, pair_matrix
from librestats.ui.i18n import tr


def _selection(title,fields=(),numeric_only=False):
    dataset=read_dataset(_doc())
    if dataset is None:return None
    ids,names,raw=dataset.legacy()
    defaults=list(range(len(names)))
    if numeric_only:
        defaults=[i for i,c in enumerate(profile(raw)['columns']) if c['kind']=='numeric']
    opt=_choose_variables(title,names,[('cols',tr('Variables (Ctrl+clic)','Variables (Ctrl+click)'),True,defaults)],fields)
    if opt is None:return None
    ix=opt['cols']
    if not ix:raise ValueError(tr('Sélectionner au moins une variable.','Select at least one variable.'))
    return ids,[names[i] for i in ix],_subset(raw,ix),[dataset.sources[i] for i in ix],opt


@_guard
def qualite_donnees():
    q=_selection(tr('Qualité des données','Data quality'))
    if q is None:return
    ids,names,raw,sources,opt=q; r=profile(raw); n=len(ids)
    summaries=[('Variable','Source','Type','n','Manquants','% manquants','Distincts','Numériques','Textes')]
    for name,source,c in zip(names,sources,r['columns']):
        summaries.append((name,source,c['kind'],c['n'],c['missing'],100*c['missing']/n,c['distinct'],c['numeric'],c['text']))
    patterns=[('Variables manquantes','Effectif')]+[(('; '.join(names[i] for i in p) or 'Aucune / None'),v) for p,v in r['patterns'].most_common()]
    details=[('ID','Valeurs manquantes','Profil répété')]+[(i,int(m),'Oui / Yes' if d else '') for i,m,d in zip(ids,r['missing_per_row'],r['duplicate_mask']) if m or d]
    _newreport('Data_quality',[('Qualité / Data quality',[('Observations',n),('Variables',len(names)),('Lignes complètes',sum(r['missing_per_row']==0)),('Répétitions au-delà de la première occurrence',r['duplicates']),('Note','Aucune correction ou suppression automatique.')]),('Variables',summaries),('Motifs de valeurs manquantes',patterns),('Lignes à examiner',details)])


@_guard
def exploration():
    q=_selection(tr('Exploration multidimensionnelle','Multivariate exploration'),[('method',tr('Corrélation','Correlation'),('Pearson','Spearman')),('fence',tr('Multiplicateur IQR','IQR multiplier'),1.5)],True)
    if q is None:return
    ids,names,raw,sources,opt=q; X=numeric_with_missing(raw)
    if len(names)>50:raise ValueError('Maximum 50 variables pour cette exploration.')
    C,N=correlations(X,opt['method'].lower()); fences,flags=iqr_outliers(X,float(opt['fence']))
    sections=[('Exploration',[('Méthode',opt['method']),('Observations',len(ids)),('Données manquantes','Corrélations par paires complètes ; effectifs fournis. Matrice pas nécessairement semi-définie positive.'),('Valeurs atypiques','Bornes de Tukey ; signalement uniquement, aucun retrait automatique.'),('Variables / sources','; '.join(f'{a}: {b}' for a,b in zip(names,sources)))]),('Corrélations',[('Variable',*names)]+_table_rows(names,C)),('Effectifs par paire',[('Variable',*names)]+_table_rows(names,N))]
    if len(names)<=12:sections.append(('Carte de corrélations',heatmap(C,names,opt['method']+' — corrélations')))
    else: sections.append(('Graphique non produit',[('Carte : sélectionner au plus 12 variables.',)]))
    if len(names)<=6:sections.append(('Matrice de nuages de points',pair_matrix(X,names,C,N,'Distributions / nuages / corrélations (400 points max. par panneau)')))
    else:sections.append(('Graphique non produit',[('Nuages : sélectionner au plus 6 variables.',)]))
    sections.extend([('Bornes de Tukey',[('Variable','n','Q1','Q3','Borne basse','Borne haute','Note','Signalements')]+[(name,*row,int(flags[:,j].sum())) for j,(name,row) in enumerate(zip(names,fences))]),('Observations atypiques',[('ID','Variable','Valeur')]+[(ids[i],names[j],X[i,j]) for i,j in zip(*flags.nonzero())])])
    _newreport('Exploration',sections)


@_guard
def correlations_partielles():
    dataset=read_dataset(_doc())
    if dataset is None:return
    ids,names,raw=dataset.legacy()
    opt=_role_dialog(tr('Corrélations partielles','Partial correlations'),names,(tr('Cible','Target'),tr('Contrôle','Control'),tr('Ignorée','Ignored')),[0 if i<2 else 1 for i in range(len(names))])
    if opt is None:return
    a=[i for i,r in enumerate(opt['roles']) if r==0]; b=[i for i,r in enumerate(opt['roles']) if r==1]
    if len(a)<2:raise ValueError('Au moins deux variables cibles requises.')
    X=numeric_with_missing(_subset(raw,a+b)); r=partial_correlations(X[:,:len(a)],X[:,len(a):]); labels=[names[i] for i in a]
    sections=[('Corrélations partielles — Pearson',[('Contrôles',', '.join(names[i] for i in b) or 'Aucun'),('Effectif complet',r['n']),('Lignes exclues',len(ids)-r['n']),('ddl',r['df']),('Inférence','Tests t bilatéraux classiques, p-values non ajustées ; hypothèses à vérifier.')]),('Corrélations',[('Variable',*labels)]+_table_rows(labels,r['correlation'])),('p-values',[('Variable',*labels)]+_table_rows(labels,r['pvalue']))]
    if len(labels)<=12:sections.append(('Carte des corrélations partielles',heatmap(r['correlation'],labels,'Corrélations partielles')))
    _newreport('Partial_correlations',sections)
