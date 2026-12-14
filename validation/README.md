# R comparison

From the repository root, after installing the Python package in a development environment:

```sh
python validation/make_reference.py
Rscript validation/compare.R
```

This produces deterministic data and compares OLS coefficients, standard errors, test statistics and p-values, PCA eigenvalues (variance divided by n), a one-sample t-test, free-form sigmoid fitting and Ward partitions up to a permutation of class labels. The R script uses base R only. It is included for independent review; R was not available in the build environment, so these checks have not yet been executed there.

## Clustering — R convention (alpha 2 revision 2)

```sh
PYTHONPATH=src python validation/make_clustering_reference.py
Rscript validation/compare_clustering.R
```

This additional check compares standardized data, all four hierarchical merge
height sequences and partitions (up to class label permutations), and K-means
partition and inertias on a separated deterministic fixture. The R K-means uses
fixed starting centers; this is not a general equivalence of random starts or
algorithms. Ward's inertia increment is height squared divided by two.

## Advanced methods (0.2 alpha)

Run `PYTHONPATH=src python validation/make_advanced_reference.py`, then `Rscript --vanilla validation/compare_advanced.R` from the repository root. Base R verifies numerical conventions; the optional `cluster` package checks Gower and PAM. No package is automatically installed. `validation/uno_smoke_advanced.py` is an optional Linux/UNO smoke test using an isolated temporary LibreOffice profile and automated dialog responses; it requires PyUNO and scientific dependencies in the launching Python environment.

## Direct reference entry in the installed OXT (0.2 alpha 3)

This test drives real mouse and keyboard events. Use an isolated Xvfb display without a window manager. The script installs the locally built extension into a disposable profile. It expects Debian-style LibreOffice Calc with the Python script provider, PyUNO and scientific dependencies, plus Xvfb, xauth and xdotool.

```sh
python3 tools/build.py
SAL_USE_VCLPLUGIN=gen LIBRESTATS_XVFB=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  xvfb-run -a -s '-screen 0 1280x900x24 -dpi 96 -nolisten tcp' \
  /usr/bin/python3 validation/uno_direct_selection.py
```

The check cancels once, reopens the selector, drags over an existing selection, adds a second column with Ctrl, selects IDs without their header, previews the result and runs Ward clustering. It verifies the original cells, variables, IDs, class sizes and five charts. Coordinates may require adjustment for different fonts or VCL themes.

## Installed extension and scientific runtime (alpha 4)

Build the extension with `python tools/build.py`. On Linux with LibreOffice and
its Python script provider, run the following in a disposable test session.

```sh
/usr/bin/python3 validation/office_runtime.py /usr/lib/libreoffice/program --install
```

This opt-in test downloads the wheels from PyPI to a temporary directory.
It uses a fresh LibreOffice profile, installs the OXT via unopkg, launches
headless Calc and calls the example and diagnostic macros from the installed
extension. It checks the generated sheet, UNO and the results of Ward and
K-means. Omitting `--install` checks the existing scientific environment instead.
The GitHub workflow includes the corresponding Windows and macOS commands.
The two macOS runners exercise Intel and Apple Silicon. Headless checks do
not exercise mouse interactions or the visual layout of the dialogs.
