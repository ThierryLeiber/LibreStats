<p align="center">
  <img src="assets/icons/librestats.svg" width="100" alt="Logo LibreStats">
</p>

<h1 align="center">LibreStats</h1>

<p align="center">
  <strong>Statistique · Analyse de données · Modélisation mathématique · Optimisation</strong>
</p>

<p align="center">
  Le calcul scientifique dans les environnements tableurs
</p>

<p align="center">
  <a href="README.md">English version</a>
</p>

**[Télécharger LibreStats.oxt · 0.2.0 alpha 6.7](https://raw.githubusercontent.com/ThierryLeiber/LibreStats/refs/tags/v0.2.0-alpha6.7/downloads/LibreStats.oxt)**

Ouvrez le fichier OXT avec LibreOffice, confirmez l’installation et redémarrez complètement LibreOffice. Dans Calc, ouvrez **LibreStats → Environnement scientifique → Assistant de configuration** ou utilisez **Extension → Configuration**. Testez le menu **Classer** avec les données de démonstration.

**[Excel 2019 64 bits pour Windows · ZIP alpha 5](https://raw.githubusercontent.com/ThierryLeiber/LibreStats/refs/tags/v0.2.0-alpha6.7/downloads/LibreStats-Excel-alpha5.zip)** · [Guide détaillé](excel/README.md)

Extrayez toute l’archive dans un dossier permanent. Installez Python 3.12 64 bits avec le lanceur py et Tcl/Tk. Ouvrez `Exemple.xlsx`, sélectionnez `A1:C13` et lancez `LibreStats.cmd` pour installer les bibliothèques. Pour charger le ruban à chaque démarrage, sélectionnez **Développeur → Compléments Excel → Parcourir**, puis `LibreStats.xlam`. Gardez le complément non signé avec les autres fichiers et conservez les protections globales d’Excel.

Dans **Extension**, cliquez sur une icône ou son nom pour ouvrir les commandes. **Configuration** permet aussi de réafficher la barre de menus. Aucun réglage préalable. Si la barre séparée reste visible, décochez **Affichage → Barres d’outils → LibreStats**. La personnalisation de l’onglet dédié décrite ci-dessous est facultative et incompatible avec LibreOffice 26.8.

![LibreStats](docs/Calc-extension-66.png)

**[Onglet LibreStats dans Calc](docs/Calc-onglet.png)** — En mode Onglets, cliquez sur **Configuration → Ajouter ou retirer l’onglet LibreStats…** dans l’onglet Extension. Vous pouvez aussi utiliser le menu classique **LibreStats → Environnement scientifique**. Confirmez puis quittez entièrement LibreOffice et relancez Calc.

Cette option crée une copie personnalisée de la NotebookBar dans votre profil et masque la barre séparée. Avant de désinstaller LibreStats ou de mettre LibreOffice à niveau, retirez l’onglet par la même commande. Si vous modifiez ensuite la disposition, le retrait automatique sera bloqué pour préserver vos modifications. Testé dans Calc 25.2 sous Linux.

Le bandeau Calc regroupe les 39 commandes du menu classique sous six boutons. Pour le retrouver, ouvrez **Affichage → Barres d’outils → LibreStats**. Pour un premier essai, cliquez sur **Configuration → Données de démonstration**, puis sur **Classer → CAH**.

[Aperçu dans Calc](docs/Calc-alpha6.png) · [Revenir à l’alpha4](https://github.com/ThierryLeiber/LibreStats/raw/refs/tags/v0.2.0-alpha4/downloads/LibreStats.oxt)

![Version](https://img.shields.io/badge/version-0.2.0--alpha.6.7-blue)
![Python](https://img.shields.io/badge/language-Python-blue)
![Status](https://img.shields.io/badge/status-experimental-orange)

## Présentation

LibreStats est un projet de calcul scientifique destiné à rendre
accessibles les méthodes statistiques, la modélisation
mathématique et l'optimisation dans les environnements tableurs.

LibreStats a vocation à
devenir un environnement scientifique modulaire, reproductible
et indépendant des plateformes.

Le projet s'adresse aux étudiants, enseignants, chercheurs
et professionnels.

## Principes scientifiques

- Rigueur mathématique et statistique.
- Transparence et documentation des méthodes.
- Reproductibilité des résultats numériques.
- Validation scientifique indépendante.
- Modularité et maintenabilité du code.
- Traitement local et confidentialité des données.
- Accessibilité pédagogique et professionnelle.

## Méthodes disponibles

| Domaine scientifique | Méthodes |
| --- | --- |
| Statistique descriptive | Indicateurs et résumés numériques |
| Statistique inférentielle | Tests paramétriques et non paramétriques, corrélations |
| Analyse factorielle | ACP, AFC, ACM, rotations factorielles |
| Classification | K-means, Ward, Single, Complete, Average |
| Régression | Régression linéaire et non linéaire |
| Modélisation des préférences | Analyse conjointe |
| Optimisation | Optimisation locale sous contraintes |

L'extension LibreOffice produit des rapports intégrés
comportant des tableaux numériques et des représentations
graphiques.

### Conventions de classification

Le K-means et les quatre méthodes de CAH utilisent l'écart-type corrigé
(diviseur n − 1) lorsque le centrage-réduction est demandé, comme `scale(X)` dans R.
L'inertie totale est la somme des carrés des écarts : (n − 1)p pour p variables
non constantes centrées-réduites. Les hauteurs de Ward correspondent à
`hclust(dist(scale(X)), method="ward.D2")`, hors ex æquo et arrondis ;
le rapport indique également l'accroissement de l'inertie intraclasse, h²/2.
Les profils graphiques utilisent toujours ce même écart-type pour leur lecture.
L'ACP conserve sa convention actuelle (diviseur n). Le K-means de R et celui de
Python peuvent converger vers des optima locaux différents.

## Version actuelle

**LibreStats 0.2.0 alpha 6.7 — version expérimentale**

### Sélection directe dans Calc

Ouvrez une analyse depuis le menu LibreStats. La fenêtre reste ouverte à côté de la feuille.
Le champ bleu indique où s’inscrira la prochaine sélection.

1. Cliquez dans **Données avec en-têtes** et faites glisser la souris sur les cellules, par exemple `B1:B13`. Une nouvelle sélection remplace la précédente.
2. Pour ajouter `D1:D13`, maintenez **Ctrl** pendant le glisser ou utilisez **+ Ajouter une plage**. Vous pouvez aussi saisir `B1:B13; D1:D13`.
3. Si les identifiants sont dans une autre colonne, cliquez dans **ID (en-tête facultatif)** et sélectionnez `A2:A13` ou `A1:A13`. LibreStats choisit alors **Plage ID distincte**.
4. Cliquez sur **Vérifier / aperçu**. Les données de l’exemple donnent 12 lignes et 2 variables. Cliquez sur **Continuer**.

La flèche **↑** réduit temporairement la fenêtre pour atteindre des cellules masquées. Dans ce mode, **Échap** revient à la fenêtre sans remplacer la référence. Dans la fenêtre principale du sélecteur, **Échap** annule la saisie.

La sélection directe a été testée dans LibreOffice Calc sous Linux. Les essais à la souris sous Windows et macOS restent à faire. Les dépendances scientifiques sont inchangées.

## Installation sous Linux, Windows et macOS

Si vous utilisiez le prototype précédent, retirez son extension avant d’ajouter LibreStats.oxt. LibreStats conserve ses bibliothèques dans un dossier distinct. Les anciens classeurs restent inchangés.

1. Dans le gestionnaire d’extensions de LibreOffice, ajoutez `LibreStats.oxt` pour votre utilisateur. Quittez complètement LibreOffice puis relancez-le.
2. Ouvrez un classeur Calc, puis **LibreStats → Environnement scientifique → Assistant de configuration…**. Le bandeau indique le système, le processeur utilisé par LibreOffice et la version de Python.
3. Si Ward et K-means fonctionnent déjà, fermez l’assistant. Sinon cliquez sur **Installer** et confirmez le téléchargement. L’assistant installe un ensemble compatible de NumPy, SciPy, scikit-learn et de leurs dépendances depuis PyPI. Il vérifie les calculs avant de mettre les fichiers en service. Les bibliothèques système restent intactes.
4. Quittez complètement LibreOffice, relancez Calc et ouvrez **LibreStats → Configuration → Diagnostic / À propos**. Vérifiez la présence de **UNO: OK**, **Ward OK** et **K-means OK**.

L’installation automatique requiert Internet, un Python LibreOffice 64 bits compatible (3.10 ou plus récent), le support des macros Python et des paquets binaires disponibles pour cette plateforme. Sous Debian, le fournisseur de scripts Python est fourni par `python3-uno` et les paquets LibreOffice associés. Une installation Linux où les calculs fonctionnent déjà reste utilisable hors ligne. Les éditions confinées peuvent bloquer les téléchargements ou le lancement du Python de LibreOffice.

### Réparer ou supprimer les bibliothèques

Ouvrez **LibreStats → Environnement scientifique → Localiser / réparer / supprimer…**. Le chemin affiché correspond à la version de Python et au processeur utilisés. Une réparation télécharge et vérifie une copie neuve avant de conserver l’ancienne dans un dossier de sauvegarde. La suppression nécessite une seconde confirmation. Quittez entièrement LibreOffice et ouvrez le diagnostic après redémarrage pour terminer l’opération.

Les bibliothèques dédiées sont communes aux profils LibreOffice du même utilisateur pour cette architecture et cette version de Python. Les autres versions, les sauvegardes et les journaux sont conservés. Si vous souhaitez aussi désinstaller l’extension, terminez d’abord la suppression des bibliothèques.

| Système | Dossier personnel de LibreStats |
| --- | --- |
| Linux | `$XDG_DATA_HOME/LibreStats` ou `~/.local/share/LibreStats` |
| macOS Intel et Apple Silicon | `~/Library/Application Support/LibreStats` |
| Windows | `%LOCALAPPDATA%/LibreStats` |

Les sous-dossiers `runtime` et `logs` contiennent les bibliothèques et les journaux. Les [tests automatisés dans Calc](validation/README.md) utilisent un profil temporaire. Le test interactif à la souris a été réalisé sous Linux.

## Développement

Cloner le dépôt et créer un environnement Python isolé :

    python -m venv .venv

Activer cet environnement, puis exécuter :

    python -m pip install -e ".[test]"
    python -m pytest -v
    python tools/build.py

L'extension produite se trouve dans :

    dist/LibreStats.oxt

Les menus et boutons utilisent un service UNO indépendant du nom du fichier depuis l’alpha 6.5.

Sur Debian, lorsque les dépendances système sont déjà
disponibles, les tests peuvent également être exécutés avec :

    PYTHONPATH="$PWD/src" /usr/bin/python3 -m pytest -v
    /usr/bin/python3 tools/build.py

## Validation scientifique

La version actuelle comporte 212 tests automatisés couvrant
les moteurs numériques, les méthodes statistiques,
la production de rapports et certains aspects de sécurité.

Un dispositif de validation indépendante avec R est
également disponible et sera progressivement enrichi.

GitHub Actions permet d'exécuter automatiquement les tests
sur plusieurs systèmes et versions de Python.

La réussite des tests automatisés ne constitue pas
une validation scientifique exhaustive du logiciel.

Consulter :

- [Documentation de validation](docs/VALIDATION.md)
- [Comparaisons indépendantes avec R](validation/README.md)

## Architecture

Les moteurs scientifiques sont séparés des interfaces
avec les tableurs.

LibreOffice Calc constitue le premier adaptateur.

À terme, LibreStats doit disposer d'un moteur scientifique
autonome et d'une interface commune permettant de développer
des adaptateurs pour Microsoft Excel, ONLYOFFICE
et Google Sheets.

Ces adaptateurs supplémentaires restent à développer.

Consulter la [documentation technique](docs/ARCHITECTURE.md).

## Contributions

LibreStats a vocation à devenir un projet scientifique
collaboratif international.

Les contributions pourront porter sur :

- Les méthodes statistiques et mathématiques.
- La validation scientifique et les données de référence.
- Le développement informatique.
- La documentation et les exemples pédagogiques.
- La compatibilité multiplateforme.
- Les traductions.

Consulter [CONTRIBUTING.md](CONTRIBUTING.md).

## Feuille de route

Consulter [ROADMAP.md](ROADMAP.md) et les Issues GitHub.

## Licence

La Mozilla Public License 2.0 (MPL-2.0) est proposée.

Le choix définitif de la licence et les conditions
de publication restent à confirmer.

Consulter LICENSE-PROPOSED.txt.

## Historique

Le prototype historique est archivé séparément.

Consulter [CHANGELOG.md](CHANGELOG.md).

### Alpha 0.2 : statistiques appliquées et sélection libre

Le dialogue de données commun accepte les plages disjointes, les identifiants facultatifs et les échantillons indépendants de tailles différentes. Nouveaux modules : exploration, AFDM, AFM quantitative, AFE, PAM/Gower, DBSCAN, HCPC, stabilité, MDS classique, GLM, Ridge/Lasso/PLS, simulation de préférences, Likert, cartes de contrôle et capabilité, Pareto et plans factoriels équilibrés. Les nouvelles méthodes restent expérimentales. Les conventions, limites et validations sont précisées dans [le document technique](docs/ALPHA-0.2.md). Aucune nouvelle dépendance scientifique.
