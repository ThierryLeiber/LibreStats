# Architecture

Core engines are pure Python and use NumPy/SciPy/scikit-learn. The initial split preserves the 1.3.1 numerical algorithms. Legacy dialogs and reporting remain in the adapter modules. Descriptive statistics and statistical test calculations are also extracted into pure engines. The registry describes shipped commands, not externally installable plugins. No auto-discovery of arbitrary third-party code yet.

`context.py` scopes the UNO script context to each command. `ui/async_bridge.py` captures and restores that context for deferred callbacks. `installer.py` and `install_worker.py` contain the optional cross-platform installer and worker. `modules/setup.py` owns consent and the native UNO progress interface. `ui/common.py` owns document access and dialogs, `reports/common.py` owns shared sheet/report and SVG functions. The extension build generates Addons.xcu and the script bridge from the registry. The fixed filename `LibreStats.oxt` is required by script URLs in this alpha. Use the same extension identifier for updates.

## Cross-platform strategy
- Scientific core: ordinary Python wheels; CI matrix for Linux, Windows and macOS.
- LibreOffice adapter: UNO + Python scripting provider. Native LibreOffice Python environment must have compatible NumPy/SciPy/scikit-learn. Do not assume system Python or pip-installed packages are visible to LibreOffice.
- `managed.py` derives a per-user path for the native interpreter and handles a locked, deferred repair or removal. Repair publishes a validated staging directory and backs up the old runtime on the next launch. `runtime_maintenance.py` is the historical Windows helper for previous releases.
- `scientific_check.py` tests mean, Ward heights and K-means inertia in a separate interpreter before activation and in Calc diagnostics. The installer verifies the SHA-256 of the pip bootstrap wheel and requests binary wheels only. A compatible existing environment needs no network access.
- Next milestone: optionally isolate numerical engines in an external managed virtual environment, with a versioned, local JSON request/response interface, strict schema, timeout and no shell interpolation. The UNO adapter then need not import binary scientific dependencies. This is a design target, not implemented in the alpha. Solver interacting with Calc cells requires a separate adapter and careful evaluation semantics.

## Release gates
1. Numeric tests across OS/Python versions.
2. Reference comparisons with R on representative and edge-case data.
3. Install, upgrade, menu visibility, command invocation, remove on each OS, in isolated profiles.
4. Check user-facing errors, report sheet preservation, language and accessibility.
5. Review license and third-party notices before public publication.
