# LibreStats pour Excel 2019 64 bits · alpha 6.9

Windows 10 · Version d’essai · 47 analyses

## Mise à jour depuis l’alpha 5

1. Fermez Excel. Copiez votre ancien dossier du complément dans un dossier de sauvegarde.
2. Extrayez tout le ZIP. Copiez **le contenu du nouveau dossier excel** dans le dossier contenant l’ancien LibreStats.xlam, en remplaçant les fichiers du programme. Gardez vos classeurs personnels à part et laissez moteur.zip intact.
3. Relancez Excel et ouvrez Exemple.xlsx. Si le complément était déjà activé au même emplacement, le ruban LibreStats doit afficher **Configuration → Diagnostic Python**. Ce diagnostic vérifie les calculs Ward et K-means. Le chemin Excel-alpha5 est normal, il permet de réutiliser les bibliothèques.

Si le ruban manque, vérifiez le chemin du complément à l’étape 3 ci-dessous. En cas de blocage du fichier téléchargé, consultez ses propriétés Windows et vérifiez sa provenance avant de le débloquer. Le complément est non signé.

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

## Analyses supplémentaires

Les menus « Autres analyses » regroupent les commandes complémentaires.

- **Explorer** ajoute le profil des colonnes, les valeurs atypiques selon Tukey et les corrélations partielles avec une colonne de contrôle à droite.
- **Classification** ajoute PAM avec distances euclidiennes, DBSCAN, la classification sur les deux premiers axes de l’ACP et la stabilité des K-means sur 20 sous-échantillons.
- **Analyses factorielles** ajoute le MDS euclidien, l’AFDM avec les variables numériques en premier et l’AFM à deux groupes quantitatifs.
- **Régressions** ajoute Ridge, Lasso et PLS avec validation croisée à cinq plis. La RMSE sert à sélectionner le paramètre et peut sous-estimer l’erreur sur de nouvelles données.
- **Questionnaires** propose Likert de 1 à 5 et la simulation de préférences à partir d’utilités. Les indices simulés dépendent des options proposées.
- **Qualité** propose Pareto avec poids facultatifs et les cartes I-MR pour une série chronologique.
- **Configuration** ouvre les données de démonstration et le diagnostic Python.

Le solveur et la sélection de plages disjointes restent disponibles uniquement dans Calc. Le classeur de démonstration contient des données fictives. Utilisez une copie pour conserver les résultats.
