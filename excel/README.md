# LibreStats pour Excel 2019 64 bits · alpha 5

[Télécharger le ZIP pour Windows](https://raw.githubusercontent.com/ThierryLeiber/LibreStats/refs/tags/v0.2.0-alpha6.7/downloads/LibreStats-Excel-alpha5.zip)

## Mise à jour du pilote Ward

Fermez toutes les fenêtres Excel. Conservez une copie de vos classeurs personnels et de l’ancien dossier. Extrayez tout le nouveau ZIP dans un dossier temporaire, puis copiez le contenu du nouveau dossier `excel` dans le dossier du complément existant. Remplacez les fichiers du programme ensemble. Évitez d’écraser vos exemples modifiés. Gardez `moteur.zip` intact. Rouvrez Excel. Si le chemin du complément est inchangé, le ruban doit afficher cinq groupes. Python et les bibliothèques déjà installées sont réutilisés.

## Première installation

1. Extrayez tout le ZIP dans un dossier local permanent. Gardez les fichiers du dossier excel ensemble.
2. Installez Python 3.12 64 bits pour Windows avec le lanceur py et Tcl/Tk. Ouvrez Exemple.xlsx, sélectionnez A1:C13 et lancez LibreStats.cmd. Tapez O pour installer les bibliothèques depuis PyPI dans %LOCALAPPDATA%\LibreStats\Excel-alpha5. Annulez la boîte Ward pour passer au ruban.
3. Dans Excel, ouvrez Développeur → Compléments Excel → Parcourir. Sélectionnez LibreStats.xlam. Refusez la copie dans le dossier des compléments si Excel la propose. Cochez LibreStats et validez.
4. Le complément expérimental est non signé. Consultez LibreStatsUI.bas et les scripts avant de l’autoriser. Si Excel le bloque, gardez les protections globales. Le lanceur LibreStats.cmd reste disponible pour Ward.

## Essai

Ouvrez une copie de Exemple.xlsx. Sélectionnez A1:C13 puis LibreStats → CAH de Ward. Laissez les deux cases cochées, indiquez 3 classes et cliquez sur Calculer. Pour changer de plage, sélectionnez-la dans Excel puis cliquez sur « Utiliser la sélection actuelle dans Excel » dans le dialogue. Attendez la création du rapport avant de modifier le classeur.

Résultat attendu pour cet exemple avec Ward, trois groupes de quatre et une silhouette moyenne de 0,6787. Revenez sur Exemple et recommencez. Vérifiez la présence de LibreStats_Ward puis LibreStats_Ward_2 avec leurs dendrogrammes. Essayez ensuite ACP et K-means sur la même plage. Le classeur reste à enregistrer manuellement. Pour désactiver le ruban, décochez LibreStats dans les compléments Excel.

## Commandes et conventions

Incluez les titres. Décochez la case identifiants si la première colonne contient déjà des mesures. Limites de 2 000 observations et 100 variables, sur une plage rectangulaire complète. Identifiants et titres uniques. Calcul local. Le ruban lance pythonw sans console. Le dialogue de sélection nécessite Tcl/Tk.

- **Explorer** produit un résumé, les quartiles, les corrélations et les covariances.
- **Classification** propose Ward, K-means et les liens simple, complet ou moyen. K-means utilise 10 initialisations et une graine de 42. Son graphique montre les deux premières variables.
- **Analyses factorielles** propose ACP sur mesures, AFC sur tableau d’effectifs et ACM sur catégories (200 modalités au maximum). L’ACM applique l’AFC au tableau disjonctif complet. Les inerties sont brutes.
- **Régressions** propose les modèles linéaire, logistique (0/1) et Poisson (comptages). Placez Y en dernière colonne.
- **Tests** propose 18 tests. Une colonne par échantillon, une ligne par observation. Pour les tests appariés, alignez les individus. Pour Fisher, utilisez une table 2 × 2. Pour le khi-deux, utilisez des effectifs. Les tests ne vérifient pas toutes les hypothèses statistiques.

Cette édition ne reprend pas encore tous les modules de Calc. Les tests automatisés couvrent les rapports et les dialogues avec Excel simulé. La validation sous Windows de cette édition reste à faire.
