# LibreStats · Excel 2019 64 bits · alpha 5

Ce prototype Windows réalise une classification ascendante hiérarchique de Ward à partir de la sélection Excel active. Il réutilise le moteur Python de LibreStats Calc. Il fonctionne depuis un lanceur externe avec xlwings. Aucun complément VBA ni abonnement Microsoft 365 requis.

## Premier essai

1. Extrayez **tout** le ZIP dans un dossier personnel. Gardez les dossiers `excel` et `src` côte à côte.
2. Installez si nécessaire [Python 3.12 64 bits pour Windows](https://www.python.org/downloads/windows/) avec son lanceur `py`. Le Python de LibreOffice peut rester en place.
3. Dans une seule instance d’Excel, ouvrez `excel/Exemple.xlsx`. Sélectionnez **A1:C13**, titres et identifiants inclus. Laissez cette sélection active.
4. Double-cliquez sur `excel/LibreStats.cmd`. Au premier démarrage, tapez O pour autoriser le téléchargement des bibliothèques depuis PyPI. L’environnement dédié se trouve dans `%LOCALAPPDATA%\LibreStats\Excel-alpha5`.
5. Entrez **3** dans la fenêtre Excel et validez. Le rapport s’ouvre dans un nouveau classeur à enregistrer. Comparez-le avec `Rapport-Ward.xlsx`. On attend trois groupes de quatre personnes. La numérotation des groupes peut varier.

## Vos données

Choisissez un rectangle avec une ligne de titres distincts, une colonne d’identifiants uniques puis au moins deux colonnes numériques complètes et non constantes. Ce pilote accepte 2 000 observations et 100 variables au maximum. Le centrage et la réduction utilisent l’écart-type corrigé. Les identifiants du dendrogramme sont masqués au-delà de 50 observations.

Le calcul est local. Le lanceur ne modifie pas les données sources. En cas d’erreur, conservez le texte de la fenêtre. Fermez Excel avant de retirer le dossier dédié si vous désinstallez ce pilote. Les bibliothèques Calc sont indépendantes.

La production du rapport a été vérifiée sous Linux. Il reste à vérifier le lancement et la copie du rapport dans Excel 2019 sous Windows 10. Le ruban et le complément .xlam sont prévus pour une étape ultérieure.
