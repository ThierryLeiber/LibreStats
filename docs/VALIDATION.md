# Validation report — 0.2.0 alpha 4

## Recorded baseline: 13 December 2026

GitHub Actions run 16, commit `9260ced`, completed with 8 successful jobs out of 10.

| Check | Result |
| --- | --- |
| Scientific tests and OXT build, Python 3.10 and 3.12, Linux | Passed |
| Scientific tests and OXT build, Python 3.10 and 3.12, Windows | Passed |
| Scientific tests and OXT build, Python 3.10 and 3.12, macOS | Passed |
| Installed Calc extension, macOS Intel | Passed |
| Installed Calc extension, macOS Apple Silicon | Passed |
| Installed Calc extension, Windows | Failed: example macro had no current document |
| Installed Calc extension, Ubuntu 24.04 | Failed: unopkg could not enable Python scripts |

On both failing platforms the isolated scientific runtime installation and numerical Ward and K-means checks succeeded before the integration failure. The README records 203 automated tests. The installed Calc test is headless and does not establish interactive GUI compatibility.

## Release gate

- [x] Scientific engine CI across all three operating systems.
- [x] Installed OXT smoke test on both macOS architectures.
- [ ] Re-run installed Calc checks after interpreter-environment and active-frame fixes; require green Windows and Linux jobs.
- [ ] Verify interactive direct range selection and setup dialogs on Windows and macOS.
- [ ] Verify repair, restart and removal in disposable profiles on each platform.
- [ ] Record independent R comparison results, distinguishing executed comparisons from available scripts.
- [ ] Build and distribute the exact tested LibreStats.oxt; keep the version experimental.

Do not merge or publish solely on the basis of the scientific unit tests. Use isolated LibreOffice profiles. See [validation scripts](../validation/README.md) for reproduction instructions.

## Historical alpha 1 baseline

# Validation report — 2.0.0a1

Executed in a Linux build environment:
- 40 pytest cases passed (scientific engines and registry), using Python 3.13, SciPy 1.17.0, scikit-learn 1.8.0. Tests cover descriptive statistics, 18 inference procedures against SciPy, OLS, nonlinear sigmoid fit, restricted expression parsing, PCA, CA, three orthogonal rotations, and five clustering methods.
- LibreOffice 25.2.3.2 headless, disposable user profile, non-root: OXT registration verified; forced reinstall of the rebuilt extension under the same extension identifier succeeded; all seven menu groups were found in the configuration; macro URI resolved; example macro executed and produced the expected sheets and cell A2=S01; unopkg removal left no deployed user extensions.
- Initial OXT registration attempts failed with std::bad_alloc in the inherited build environment. A minimal script-only OXT reproduced the failure. With an isolated, clean environment (system PATH, no inherited Python/desktop settings, temporary HOME), registration and the integration smoke test succeeded. No change to LibreOffice settings outside the disposable profiles.

Not yet validated: interactive menu rendering and dialogs, scientific procedures through the LibreOffice Python interpreter (system SciPy/scikit-learn unavailable in the build environment), version-increment upgrade beyond forced reinstall, removal of menu in a GUI session, Windows/macOS integration, and R comparison scripts. The GitHub CI matrix is configured but has not run on GitHub.

This is an alpha, not a production-ready release. The original 1.3.1 lab should not be overwritten. Use a new isolated profile for the OXT test.
