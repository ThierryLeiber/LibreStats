# LibreStats · Excel 2019 64 bits · alpha 5

Ce pilote Windows ajoute une classification de Ward dans le classeur contenant les données. Le moteur Python est commun avec Calc.

## Installer le ruban

1. Extrayez tout le ZIP dans un dossier local permanent. Gardez moteur.zip intact avec ward.py et LibreStats.xlam dans le dossier excel.
2. Si le pilote Excel fonctionne déjà avec LibreStats.cmd, passez à l’étape 3. Sinon installez Python 3.12 64 bits avec le lanceur py. Ouvrez Exemple.xlsx, sélectionnez A1:C13 et lancez LibreStats.cmd. Tapez O pour installer les bibliothèques depuis PyPI dans %LOCALAPPDATA%\LibreStats\Excel-alpha5. Annulez la demande du nombre de classes pour passer au ruban.
3. Dans Excel, ouvrez Fichier → Options → Compléments → Gérer les compléments Excel → Atteindre → Parcourir. Sélectionnez LibreStats.xlam. Refusez la copie dans le dossier des compléments si Excel la propose. Cochez LibreStats et validez.
4. Le complément expérimental est non signé. Consultez le code LibreStatsUI.bas avant de l’autoriser. Si Excel le bloque, gardez les protections globales et utilisez LibreStats.cmd avec votre sélection active.

## Essai

Ouvrez une copie de Exemple.xlsx. Sélectionnez A1:C13 puis LibreStats → CAH de Ward. Confirmez ou choisissez la plage à la souris. Indiquez 3 classes. Le rapport doit afficher trois groupes de quatre et une silhouette moyenne de 0,6787. Revenez sur Exemple et recommencez. Vérifiez la présence de LibreStats_Ward puis LibreStats_Ward_2 avec leurs dendrogrammes. Le classeur reste à enregistrer manuellement. Pour désactiver le ruban, décochez LibreStats dans les compléments Excel.

## Données

Sélectionnez un rectangle avec des titres distincts, des identifiants uniques en première colonne et au moins deux variables numériques complètes non constantes. Limites de 2 000 observations et 100 variables. Les calculs sont locaux. Les identifiants du dendrogramme sont masqués au-delà de 50 observations.

Le ruban et la copie dans le classeur d’origine restent à valider dans Excel 2019.
