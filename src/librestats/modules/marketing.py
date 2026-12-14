"""Likert item summaries and optional composite scores."""
from librestats.core.marketing import likert
from librestats.ui.common import _guard,_raw,_role_dialog,_subset
from librestats.reports.common import _newreport,_table_rows


@_guard
def echelles_likert():
    q=_raw()
    if q is None:return
    ids,names,raw=q
    opt=_role_dialog('Échelles de Likert',names,('Direct','Inversé','Ignoré'),[0]*len(names),[('low','Modalité minimale',1),('high','Modalité maximale',5)],outputs=[('score','Calculer un score commun et alpha (même construit)',False)])
    if opt is None:return
    ix=[i for i,r in enumerate(opt['roles']) if r in (0,1)]; rev=[j for j,i in enumerate(ix) if opt['roles'][i]==1]
    if not ix:raise ValueError('Sélectionner des items.')
    labels=[names[i] for i in ix]; r=likert(_subset(raw,ix),int(opt['low']),int(opt['high']),rev,opt['score']); levels=r['levels']
    sections=[('Likert — distributions ordinales',[('N initial',len(ids)),('Items inversés',', '.join(labels[i] for i in rev) or 'Aucun'),('Recodage','min + max − valeur pour les items inversés'),('Quartiles','Quantiles discrets (R type 1).'),('Manquants','Pourcentages calculés sur réponses valides par item ; aucun remplacement.')]),('Effectifs par niveau',[('Item',*map(str,levels))]+_table_rows(labels,r['counts'])),('Pourcentages valides',[('Item',*map(str,levels))]+_table_rows(labels,100*r['proportions'])),('Résumé ordinal',[('Item','n valide','Manquants','Q1','Médiane','Q3')]+[(name,*row) for name,row in zip(labels,r['summaries'])])]
    if opt['score']:
        validids=[i for i,m in zip(ids,r['mask']) if m]; sections.extend([('Score moyen et fiabilité interne (cas complets)',[('N complet',len(validids)),('N exclu',len(ids)-len(validids)),('Alpha de Cronbach',r['alpha']),('Note','À utiliser seulement pour des items d’un même construit ; alpha ne prouve pas l’unidimensionnalité, ni la validité.')]),('Corrélation item-total corrigée',[('Item','r')]+list(zip(labels,r['itemtotal']))),('Scores moyens individuels',[('ID','Score')]+list(zip(validids,r['scores'])) )])
    _newreport('Likert',sections)
