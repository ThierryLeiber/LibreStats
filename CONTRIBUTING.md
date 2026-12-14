# Contributing to LibreStats

For this small team, use `develop` for ordinary changes, local tests and pushes; reserve `main` for published stable versions. Use issues for useful notes or defects, not mandatory paperwork. A dedicated feature branch is optional for risky changes; after acceptance, integrate it with a fast-forward merge when possible. A pull request is optional for maintainers and useful for external contributions or independent review. Describe scientific assumptions, formulas and expected outputs in the relevant documentation and tests.

## Module convention (provisional, API 0)
- Put numerical calculations in `src/librestats/core/` or a new pure Python module. Never import UNO there; no file, spreadsheet or network side effects.
- Put interactive adapters in `src/librestats/modules/`; reuse `ui/common.py` and `reports/common.py`. These are internal interfaces, not a stable public plugin API yet.
- Add each public command to `src/librestats/registry.json` with an identifier and French/English labels. The build tool generates the macro bridge and menus.
- For a new category, give its `module` a Python filename in `modules/`; command identifiers must be unique and point to callables in that module.
- Keep source data unchanged. One analysis produces one new report sheet. Validate missing data, dimensions, rank, convergence and assumptions explicitly.
- Tests must run without LibreOffice; test UI independently using a disposable profile. Include a reference calculation (R, published example, analytical result).
- Document differences in conventions (e.g. n vs n−1, Ward.D2, factor signs, random seeds, exact vs asymptotic tests).

Use English for new source comments, identifiers and technical documentation. Keep translations separate when adding new UI. Do not submit confidential datasets. No automatic installation of system libraries or execution of arbitrary formulas.

Before committing or publishing: `python -m pip install -e ".[test]"`, `python -m pytest -q`, `python tools/build.py`.
