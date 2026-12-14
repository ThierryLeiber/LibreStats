#!/bin/bash
# GitHub macOS runner. Use a disposable LibreOffice user profile.
set -euo pipefail
cd "$(dirname "$0")/.."
app="/Applications/LibreOffice.app/Contents"
if [[ ! -x "$app/MacOS/soffice" ]]; then
    brew install --cask libreoffice
fi
"$app/MacOS/soffice" --version
python_lo=$(python3 -c 'import sys; sys.path.insert(0, "src"); from librestats.installer import find_libreoffice_python; print(find_libreoffice_python(sys.argv[1]) or "")' "$app/MacOS")
if [[ ! -x "$python_lo" ]]; then
    find "$app" -maxdepth 5 -name 'python*' -print
    echo "Missing LibreOffice Python launcher" >&2
    exit 1
fi
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
"$python_lo" -u validation/office_runtime.py "$app/MacOS" --install
