# LibreStats 0.1.0 alpha 2 — validation and acceptance / validation et recette

## Scope

Candidate built from the development archive supplied on 11 December 2026.
No scientific algorithm in `src/librestats/core/` was modified by this review.
The 50 existing numerical/report tests were retained. No license decision,
Git commit or public release was made.

## Executed checks (Linux build environment)

- Python 3.13.5, NumPy 2.3.5, SciPy 1.17.0, scikit-learn 1.8.0.
- Baseline archive: 74 pytest cases passed. Reviewed candidate: 83 passed.
- Standalone scientific smoke test: NumPy mean, Ward hierarchy, K-means inertia.
- OXT archive integrity and Python syntax, registered command list, no simulation or technical parameter sheet.
- LibreOffice 25.2.3.2, disposable non-root profile, headless: extension registered; installed menu inspected; example macro produced only the requested `LibreStats_Exemple` sheet (A2 = S01); real UNO close veto tested; real asynchronous callback restored the macro context; actual progress control updated to 80 and was non-closeable.
- Initial registration with inherited desktop environment failed; rerun in a clean environment with temporary HOME and XDG_RUNTIME_DIR succeeded. The original profiles were not touched.

These are not full GUI, Windows, macOS or R validation. The build host's system Python with UNO did not have SciPy/scikit-learn; numerical tests used a separate scientific Python. No live dependency download was performed.

## Regression fixes

The command context is scoped by a ContextVar and is reset once a macro returns.
Deferred UNO callbacks now capture and restore the context, ensuring final
messages and language lookup have access to the correct document. The installation
session keeps strong references to the worker, callback, progress dialog and guard.
The guard also listens for document close requests. Python discovery uses the
actual LibreOffice program directory via UNO; an explicitly supplied path is
not silently replaced by another installation. The external Python platform
and ABI are checked. Staged scientific validation excludes normal site packages
and checks the origin of the principal packages and their usual dependencies.
Pip's external configuration is disabled, and stage messages are written to the
local journal. The runtime search order matches the staged test. Failure of an
observer notification does not abort the scientific transaction.

## Final acceptance on the target machines

### Debian

Use the isolated `LibreStats-Lab/profile-2.0` profile. The deployment script can
remove the previous LibreStats extension and install the candidate there only.
In a new empty Calc document, check Diagnostic (0.1.0a2), the scientific wizard
(all libraries available, Install disabled), the absence of the simulation menu,
and K-means on explicitly requested example data (no parameter sheet).
Do not delete old sheets from existing workbooks automatically.

### Windows 10: actual clean-runtime installation

1. Close all LibreOffice windows/processes normally. Open Explorer at
   `%LOCALAPPDATA%\LibreStats\runtime` and rename the existing ABI directory
   `cp313-64` to a unique name such as `cp313-64-alpha1-backup`. Do not delete it.
   If the current Python ABI differs, use the directory shown by Diagnostic.
2. Install the rebuilt `LibreStats.oxt`,
   removing the older LibreStats first and restarting Calc. Use an empty document.
3. Open the scientific setup wizard. Missing libraries should be reported.
   Click Install, then Cancel: no download or runtime should be created.
   Reopen the wizard, click Install and agree: progress should be displayed,
   the application should remain responsive, and success or a diagnostic error
   with a log path should appear. Do not run the manual PowerShell installer
   in parallel, and do not force-close LibreOffice.
4. On success, close all LibreOffice processes normally and restart Calc.
   Diagnostic must show NumPy, SciPy and scikit-learn; the wizard must disable
   Install. Run K-means on the same known data used with alpha 1 and compare
   inertia, silhouette and class sizes (class labels can be permuted).
5. Keep the backup until the new runtime and analysis are confirmed. If rollback
   is needed, close LibreOffice, rename any new runtime to a separate unique
   name, then rename the alpha 1 backup to the original ABI directory. Preserve
   the logs in `%LOCALAPPDATA%\LibreStats\logs` (review private paths before sharing).

If all libraries remain available after renaming, do not delete system packages:
this VM is not a clean dependency scenario. Use a disposable Windows account or
snapshot instead. If a stale `.lock` directory blocks installation after a crash,
check that **no installer or LibreOffice process is running** before manually
renaming the lock; do not delete an existing validated runtime.

## Known limits / limites connues

- First real Windows download/installation, English and French live rendering,
  interactive close behavior on Windows and macOS integration are not certified.
- Normal close vetoes are not protection against process termination, forced
  disposal or power failure; stale staging directories/locks can remain.
- Stage percentages are milestones, not transfer progress or remaining time.
  The current assistant does not offer cancellation once installation starts.
  A persistent failure of UNO notifications can prevent display of the final result;
  the local log and runtime directory remain the diagnostic reference.
- Automatic installation only on Windows, no automatic repair or upgrades of an
  existing runtime. Internet access required; HTTPS/PyPI binary wheels are used,
  but reproducible dependency pins and a separately verified pip artifact hash
  are not yet implemented. Enterprise proxies/certificate policy may block downloads.
- Only the new assistant is bilingual; historical scientific dialogs/reports and
  technical logs have not all been translated.
- Full scientific validation against R and all GUI methods remain future work.
- The PowerShell pilot is historical; it does not share the integrated lock and
  must not be used simultaneously with the assistant.

## Revision 1 — Windows feedback and remaining acceptance

On 11 December 2026, the target Windows 10 VM installed the scientific packages
via the original integrated wizard. Immediately afterward, imports failed. After
a full Windows restart and an OXT reinstall, the libraries were detected and
K-means ran successfully. This confirms persistent installation, but does not
isolate the exact cause of the initial failed imports.

Revision 1 refreshes the runtime search path before every registered command,
invalidates import caches and refuses mixing already-loaded native libraries.
It displays actual module origins, the dedicated directory and elapsed activity
time. Maintenance is deliberately offline: the helper checks that LibreOffice
is closed, locks the current ABI directory, and preserves unrelated runtimes.
Repair moves the old runtime aside for recovery, then the user reinstalls from
the wizard. Removal of the current ABI is explicit and permanent. Backups and
logs remain unless the user elects to delete them separately.

Acceptance for revision 1: update the OXT; verify diagnostic and K-means; open
the maintenance menu; close LibreOffice; use Repair to preserve the previous
runtime; restart Calc, install from the wizard, and observe the elapsed timer.
Close all LibreOffice processes normally and reopen Calc WITHOUT reinstalling
the extension. Diagnostic must show libraries loaded from the dedicated runtime,
and K-means must succeed. If normal close does not suffice, capture the
diagnostic before restarting Windows. Test explicit removal only if willing to
reinstall or restore the saved runtime; do not remove system packages.

The revision is not yet a certified Windows or macOS release. Git integration
may use a fast-forward into develop after acceptance; no formal pull request
is required for this team.
