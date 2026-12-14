# LibreStats 0.2.0 alpha 3 — Scope and validation

This version adds a common input contract and applied statistical modules without changing the existing scientific runtime installer or adding Python dependencies. The Calc UI remains the only production-target adapter in this release. The new computational modules are independent of UNO.

## Data input

The common selector is modeless. Focus the data or ID field and drag in the sheet. Use Ctrl-drag or **+ Add a range** for additional blocks. The arrow beside each field switches to the compact Calc range picker. Esc cancels a compact pick without clearing the previous reference. A preselected range is optional.

Data ranges include headers. Use semicolons between local A1 references, e.g. `B1:B21; E1:G21`. Bare references refer to the sheet shown at dialog creation. A sheet name may be written literally before `!`, e.g. `Other sheet!B3:B15`. Do not use semicolons or newlines in those names.

Automatic observation IDs start at 1. Physical row numbers, the first column and a separate one-column ID range are also available. A separate range may include its header or begin on the first observation. LibreStats suggests the first column for conventional ID headers such as `ID` or `Identifiant`. An explicit choice takes precedence.

Aligned ranges must share a sheet and observation rows. Independent samples can have different lengths and sheets. Each selected column is then a group and the ID controls are disabled. Empty cells remain empty. Paired procedures exclude incomplete rows. Formula errors, duplicate names, overlapping ranges and invalid IDs are rejected. Analyses produce new report sheets without changing source cells. The local solver retains its own cell-oriented dialog.

## New methods and limits

| Area | Scope and statistical conventions |
|---|---|
| Exploration | Pearson or Spearman, pairwise complete cases with pair counts; matrix may not be positive semidefinite. Heatmap max 12 variables, scatter matrix max 6, 400 displayed points per pair, all valid observations used in calculations. Tukey IQR flags, no automatic deletion. Partial correlations use common complete cases and classical t inference. |
| Factorial | FAMD: uniform 1/n row weights, quantitative population SD, indicator columns centered and divided by square root of frequency. MFA: quantitative groups only, centered or scaled, each group weighted by reciprocal first eigenvalue. EFA: Gaussian ML (scikit-learn FactorAnalysis), orthogonal rotations, local solution and convergence flags. Existing PCA uses the FactoMineR-style convention n; supplementary observations are projected from the active sample, specified by semicolon-delimited IDs. Supplementary individuals/variables are not yet generalized to CA/MCA/FAMD/MFA. |
| Clustering | Existing K-means / Ward / other hierarchical methods retain R sample SD n−1. HCPC: Ward on selected PCA scores without re-scaling component axes; optional K-means consolidation. Gower: equal weights, nominal categorical and continuous range-scaled variables, complete data, constant variables contribute zero but retain weight. No ordinal or asymmetric binary mode. PAM BUILD+SWAP (local minimum), maximum 500 observations and 30 medoids. Gower/MDS max 1000 observations, DBSCAN max 5000; silhouette excludes noise. Stability uses subsamples compared with the reference partition, not external validation. Classical MDS can use a supplied symmetric dissimilarity matrix; negative eigenvalues are reported. |
| Modeling | Logit: binary individual 0/1; Poisson: nonnegative integer counts, equal exposure, no offset. Full rank required, separation/recession checked, model-based Wald inference. Ridge, Lasso, PLS: quantitative predictors, fold-local scaling, shuffled K-fold tuning; the selected CV error is not an independent generalization estimate. OLS: HC3, leverage, internally studentized residual, Cook distance; diagnostic flags do not remove observations. |
| Marketing | Traditional additive conjoint (existing), individual preference heterogeneity, first-choice and softmax scenarios on distinct profiles in the design. These are conditional simulated preference shares, not calibrated probabilities or predicted market shares. Likert: explicit reverse coding, ordinal counts and discrete quartiles, optional complete-case composite score/alpha. |
| Quality | I–MR length 2 and Xbar–R with contiguous rational subgroups of equal size 2–10. Three-sigma limits, rule of points beyond limits only; specifications are separate. Cp/Cpk with within-range estimate, Pp/Ppk with global sample SD. Pareto counts/weights. Complete randomized 2^k design, 1–8 factors. Full fixed-effects balanced factorial ANOVA (2–3 factors, every cell replicated at least twice); rejects unbalanced data, no repeated-measures model. |

## Validation

- Existing 107 tests retained; additional automated tests exercise input alignment, missing data, scientific identities, known values, invalid inputs, report generation and registered commands.
- Independent statsmodels 0.14.6 cross-checks in the build environment: binary logit and Poisson coefficients, model-based standard errors, log-likelihood and deviance; OLS HC3 covariance. No new runtime dependency.
- Actual isolated LibreOffice/UNO smoke test: input from disjoint ranges, legacy and automatic IDs, unequal cross-sheet groups, formula errors, construction and automated reading of native dialog controls, writing a new report and importing two SVG graphics. This is not exhaustive interactive UI testing.
- `validation/make_advanced_reference.py` and `validation/compare_advanced.R` supply base R comparisons for GLMs, HC3, partial correlation, explicit FAMD/MFA transformations, classical MDS and balanced ANOVA; optional R package `cluster` checks Gower and PAM. The build environment has no R executable. The deployer runs these comparisons on the user's machine when Rscript is present. Existing R clustering comparisons are retained.
- Windows and macOS UI validation remains outstanding for these new features. New menu labels and common data dialogue are bilingual; a complete English translation of every report and analysis dialogue is still outstanding.

## Next

Generalize supplementary observations to other factorial methods, mixed-group MFA, unbalanced factorial ANOVA with explicit SS convention, generalized/categorical predictor encoding and Poisson exposure, additional conjoint candidate designs, richer visual dialogs and reproducible analysis specifications. Continue with the Excel prototype and macOS runtime validation without duplicating scientific engines.
