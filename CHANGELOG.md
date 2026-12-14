# Changelog

## 0.2.0 alpha 4 — scientific setup for Linux, Windows and macOS

- Detect the current interpreter and architecture, including Apple Silicon and Intel. Keep existing working libraries and offer a consent-based installation from PyPI when needed.
- Verify NumPy, Ward and K-means numerically before activation and inside Calc. Support repair with backup and confirmed removal of the dedicated libraries from Calc.
- Run the installed extension with a temporary profile in CI. Keep the direct range selector and extension identifier from alpha 3.

## 0.2.0 alpha 3 — direct reference entry

- Keep the data dialog visible while users select ranges in Calc. Highlight the active field and fill a separate ID range automatically when selected.
- Support Ctrl-drag and explicit append for disjoint blocks, typed A1 references and a compact picker beside each field.
- Clear Calc's prior selection mark before a drag to prevent accidental cell moves. Recheck suggested IDs after changing the data range. Keep user-selected ID modes.
- Add an installed-extension regression test covering cancellation, direct selection and a Ward report. Statistical methods and dependencies are unchanged.

## 0.2.0 alpha 2 — selection and dendrograms

- Native Calc mouse-based range selection, multiple disjoint ranges, independent ID range (header optional), validation preview.
- Automatic IDs start at 1; physical row numbers remain available.
- Hierarchical clustering reports use R-style merge indices with explicit IDs, partition-colored dendrograms, cutoff only where justified by distinct merge heights, selectable orientation and Ward inertia scale.
- Statistical engines and dependencies unchanged.

## 2.0.0a1
- Migrate the 1.3.1 calculations and adapters into Python packages.
- Declarative OXT menu and central command registry; no menu installer macro.
- Scoped UNO context, shared UI and report helpers.
- Numeric test suite and three-OS CI configuration.
- No new statistical method; no guarantee of full GUI or cross-platform integration yet.

## 0.1.0 alpha 1 — Windows pilot

- LibreStats visible identity and extension icon.
- Optional per-user Windows scientific dependencies; historical internal package retained.

## 0.1.0 alpha 2 — candidate

- Internal `librestats` package and `LibreStats_` report identity.
- Optional scientific setup wizard with French and English interface, explicit consent and local logs.
- Windows-only automatic dependency installation in a separate ABI-specific user directory; temporary staging, lock and scientific verification before activation.
- Background worker and UNO progress callbacks with preserved script context; normal document-close and termination protection.
- Removed the technical parameter sheet and temporary progress simulation. Example data are only created on explicit request.
- 83 automated tests pass in the Linux build environment; isolated headless LibreOffice checks pass. Clean Windows installation and final interactive acceptance remain pending.

## 0.1.0 alpha 2 — revision 1 candidate

- Original alpha 2: integrated installation and K-means confirmed on Windows 10 after a Windows restart and OXT reinstall (11 December 2026).
- Recheck dedicated runtime paths before each command; invalidate import caches and refuse mixed native-library environments.
- Diagnostic shows the dedicated directory and imported library origins; progress includes an elapsed-time activity indicator.
- Offline Windows maintenance helper with explicit consent, repair by backup and reinstallation, and removal of the current ABI only. Linux and macOS system packages are never modified.
- Revision 1 automated checks pass; live Windows restart without OXT reinstall and offline maintenance remain to be verified.

## 0.1.0 alpha 2 — revision 2 candidate

- Clustering standardization now matches R `scale()` (sample SD, n-1), including class profile plots.
- Ward merge reports distinguish height from the increase in within-cluster inertia (height squared / 2).
- Added mathematical regression checks and independent base R reference comparisons.
- PCA and unstandardized clustering calculations remain unchanged.

## 0.2.0 alpha 1 — Data selection and applied statistics

- Common input adapter: optional IDs, disjoint ranges, aligned physical rows, unequal independent samples (including different worksheets), explicit paired complete cases.
- Exploration: data profile, missing patterns, Pearson/Spearman matrices with pairwise counts, correlation heatmap, scatter matrix, Tukey flags, partial Pearson correlations.
- Factor analysis: FAMD, quantitative MFA, Gaussian ML exploratory factor analysis with orthogonal rotations, supplementary individuals in PCA.
- Clustering and mapping: PAM, Gower dissimilarity, average/complete clustering on dissimilarities, DBSCAN, hierarchical clustering on PCA scores with optional consolidation, subsampling stability, classical MDS.
- Modeling: binary logit, Poisson GLM (equal exposure), Ridge/Lasso/PLS with within-fold preprocessing, OLS influence and HC3 standard errors.
- Marketing: respondent-level conjoint heterogeneity and conditional preference simulation; ordinal Likert summaries and optional composite scores.
- Quality: I–MR and equal-size Xbar–R charts, capability, Pareto, complete two-level factorial design generator, balanced fixed-effects factorial ANOVA.
- New methods are alpha features. Existing numerical conventions and scientific runtime remain intact. See `docs/ALPHA-0.2.md` for limits and validation.
