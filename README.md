<p align="center">
  <img src="assets/icons/librestats.svg" width="100" alt="LibreStats logo">
</p>

<h1 align="center">LibreStats</h1>

<p align="center">
  <strong>Statistics · Data Analysis · Mathematical Modeling · Optimization</strong>
</p>

<p align="center">
  Scientific computing for spreadsheet environments
</p>

<p align="center">
  <a href="README-fr.md">Version française</a>
</p>

**[Download LibreStats.oxt · 0.2.0 alpha 6.7](https://raw.githubusercontent.com/ThierryLeiber/LibreStats/refs/tags/v0.2.0-alpha6.7/downloads/LibreStats.oxt)**

Open the OXT in LibreOffice, confirm installation and fully restart LibreOffice. In Calc, open the setup wizard from the LibreStats menu or use **Extension → Settings**. Try **Cluster** with the demo data.

**[Excel 2019 64-bit for Windows · alpha 5 ZIP](https://raw.githubusercontent.com/ThierryLeiber/LibreStats/refs/tags/v0.2.0-alpha6.7/downloads/LibreStats-Excel-alpha5.zip)**

Extract the entire archive to a permanent local folder. Install 64-bit Python 3.12 with the py launcher and Tcl/Tk. Open `Exemple.xlsx`, select `A1:C13` and run `LibreStats.cmd`. Enter **O** to install dependencies. Cancel the Ward dialog. For automatic ribbon loading, choose **Developer → Excel Add-ins → Browse**, select `LibreStats.xlam`, decline copying and check LibreStats. Review the unsigned add-in before enabling it. Keep Excel’s global protections in place. Try Ward with three clusters.

In **Extension**, click an icon or its label to open its commands. **Settings** also restores the menu bar. No setup is required. Hide any separate toolbar under **View → Toolbars → LibreStats**. The optional dedicated tab described below is incompatible with LibreOffice 26.8.

![LibreStats](docs/Calc-extension-66.png)

**[LibreStats tab in Calc](docs/Calc-onglet.png)** — In Tabbed mode, choose **Settings → Add or remove the LibreStats tab…** in the Extension tab, confirm and restart LibreOffice. This creates a customized NotebookBar in your profile and hides the separate toolbar. Remove the tab using the same command before uninstalling LibreStats or upgrading LibreOffice. Later layout edits block automatic removal to protect your changes. Tested on Linux with Calc 25.2.

The Calc toolbar groups all 39 classic menu commands under six buttons. Show it under **View → Toolbars → LibreStats**. Open Settings to load sample data, then choose Cluster.

[Calc preview](docs/Calc-alpha6.png) · [Download alpha 4](https://github.com/ThierryLeiber/LibreStats/raw/refs/tags/v0.2.0-alpha4/downloads/LibreStats.oxt)

![Version](https://img.shields.io/badge/version-0.2.0--alpha.6.7-blue)
![Python](https://img.shields.io/badge/language-Python-blue)
![Status](https://img.shields.io/badge/status-experimental-orange)

## Overview

LibreStats is a scientific computing project designed to make
statistical analysis, mathematical modeling and optimization
accessible within spreadsheet environments.

LibreStats aims to evolve into a modular, reproducible and
platform-independent scientific computing framework.

The project is intended for students, teachers, researchers
and practitioners.

## Scientific principles

LibreStats is built around the following principles:

- Mathematical and statistical rigor.
- Transparent and documented methodologies.
- Reproducible numerical results.
- Independent scientific validation.
- Modular and maintainable software architecture.
- Local data processing and privacy.
- Accessibility for educational and professional use.

## Available methods

| Scientific domain | Methods |
| --- | --- |
| Descriptive statistics | Numerical summaries |
| Statistical inference | Parametric and nonparametric tests, correlations |
| Factor analysis | PCA, CA, MCA, factor rotations |
| Clustering | K-means, Ward, Single, Complete, Average |
| Regression | Linear and nonlinear regression |
| Preference modeling | Conjoint analysis |
| Optimization | Local constrained optimization |

The LibreOffice adapter provides integrated statistical reports,
including numerical tables and graphical representations.

### Clustering conventions

K-means and all four hierarchical methods use the sample standard deviation
(divisor n − 1) when standardization is enabled, matching R `scale(X)`.
Total inertia is the sum of squared deviations: (n − 1)p for p nonconstant
standardized variables. Ward heights match `hclust(dist(scale(X)), method="ward.D2")`
up to ties and rounding; the report also gives the increase in within-cluster
inertia, h²/2. Class profile plots always use the same sample SD for display.
PCA retains its existing population-variance convention. R and Python K-means
can select different local optima because their initializations and algorithms differ.

## Current release

**LibreStats 0.2.0 alpha 6.7 — experimental**

### Direct selection in Calc

Start an analysis from the LibreStats menu. The dialog stays open beside the sheet.
The blue field shows which reference will receive the next selection.

1. Click **Data with headers** and drag over the cells, for example `B1:B13`. A new drag replaces the current entry.
2. To include `D1:D13`, hold **Ctrl** while dragging or use **+ Add a range**. You can also type `B1:B13; D1:D13`.
3. For IDs in a separate column, click **ID (header optional)** and select `A2:A13` or `A1:A13`. LibreStats selects **Separate ID range** automatically.
4. Click **Check / preview**. The built-in example yields 12 rows and 2 variables. Click **Continue**.

Use **↑** to collapse the dialog to reach cells underneath it. In this mode **Esc** returns without replacing the reference. In the main selector **Esc** cancels data entry.

Direct selection has been tested in LibreOffice Calc on Linux. Interactive mouse checks on Windows and macOS are pending. Scientific dependencies are unchanged.

## Installation on Linux, Windows and macOS

Remove the predecessor extension before installing LibreStats.oxt. LibreStats uses a separate library folder. Existing workbooks remain unchanged.

1. Install `LibreStats.oxt` for the current user through LibreOffice's extension manager. Quit and restart LibreOffice.
2. In Calc, choose **LibreStats → Scientific environment → Setup wizard…**. Check the system, architecture and Python version.
3. If Ward and K-means already work, close the wizard. Otherwise choose **Install** and confirm the download. LibreStats installs a consistent set of NumPy, SciPy, scikit-learn and dependencies from PyPI, then validates actual numerical results before activation.
4. Quit LibreOffice completely and restart Calc. Open **LibreStats → Configuration → Diagnostics / About** and look for **UNO: OK**, **Ward OK** and **K-means OK**.

Automatic installation requires Internet access, a compatible 64-bit LibreOffice Python 3.10 or later, the Python script provider and available binary wheels. Sandboxed editions may prevent downloads or launching the interpreter. Working system packages can be used offline.

### Repair and removal

Open **LibreStats → Scientific environment → Locate / repair / remove…**. A repair stages and validates new libraries before backing up the previous set. Removal requires a second confirmation. Quit all LibreOffice processes and open diagnostics after restart to complete either action. Remove libraries before uninstalling the OXT if you want to delete both.

The runtime is shared between LibreOffice profiles for the same user, Python ABI and architecture. System libraries, other ABIs, logs and backups are preserved. Find `runtime` and `logs` under `$XDG_DATA_HOME/LibreStats` (default `~/.local/share/LibreStats`), `~/Library/Application Support/LibreStats` or `%LOCALAPPDATA%/LibreStats`. See [installed Calc tests](validation/README.md) for the automated coverage. Interactive mouse tests were performed on Linux.

## Development

Clone the repository and create an isolated Python environment.

    python -m venv .venv

Activate the environment for your operating system, then run:

    python -m pip install -e ".[test]"
    python -m pytest -v
    python tools/build.py

The generated extension is:

    dist/LibreStats.oxt

Since alpha 6.5 menus and buttons use a filename-independent UNO service.

## Scientific validation

The current development version includes 212 automated tests
covering numerical engines, statistical methods, report
generation and selected security checks.

An independent validation framework using R is also provided
and will be progressively extended.

GitHub Actions runs automated tests across multiple operating
systems and Python versions.

Passing automated tests does not establish complete scientific
validation of every method or platform.

See:

- [Validation documentation](docs/VALIDATION.md)
- [Independent R comparisons](validation/README.md)

## Architecture

The scientific engines are separated from the spreadsheet
interface.

LibreOffice Calc is the first adapter.

The long-term objective is to develop an independent LibreStats
scientific core and a common interface for additional
spreadsheet environments, including Microsoft Excel,
ONLYOFFICE and Google Sheets.

These additional adapters are future development objectives.

See [Architecture](docs/ARCHITECTURE.md).

## Contributing

LibreStats aims to become an international collaborative
scientific software project.

Contributions may include:

- Statistical and mathematical methods.
- Scientific validation and reference datasets.
- Software engineering.
- Documentation and educational examples.
- Platform compatibility.
- Translations.

See [Contribution guidelines](CONTRIBUTING.md).

## Project roadmap

See the [roadmap](ROADMAP.md) and GitHub Issues.

## License

Mozilla Public License 2.0 (MPL-2.0) is currently proposed.

The final license decision and publication conditions
remain subject to review.

See LICENSE-PROPOSED.txt.

## Project history

The original prototype is archived separately.

See [Changelog](CHANGELOG.md).

### Alpha 0.2: applied statistics and flexible input

The common data selector accepts disjoint ranges, optional IDs and unequal independent samples. New modules cover exploration, FAMD, quantitative MFA, exploratory factor analysis, PAM/Gower, DBSCAN, HCPC, stability, classical MDS, GLMs, penalized prediction, conjoint preference simulation, Likert scales, SPC/capability, Pareto and balanced factorial designs. See [scope and validation](docs/ALPHA-0.2.md) for precise statistical limits and reproducibility checks. The release remains experimental.
