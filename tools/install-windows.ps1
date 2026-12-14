param([string]$LibreOfficePython = "$env:ProgramFiles\LibreOffice\program\python.exe")
$ErrorActionPreference = 'Stop'
if (!(Test-Path -LiteralPath $LibreOfficePython)) { throw "LibreOffice Python not found: $LibreOfficePython" }
if (Get-Process soffice,soffice.bin -ErrorAction SilentlyContinue) { throw 'Close LibreOffice completely before installing.' }
$abi = & $LibreOfficePython -c "import sys,struct; print('cp%d%d-%d' % (sys.version_info.major,sys.version_info.minor,struct.calcsize('P')*8))"
if ($LASTEXITCODE -ne 0 -or $abi -notmatch '^cp\d+-64$') { throw 'Expected a working 64-bit LibreOffice Python.' }
$root = Join-Path $env:LOCALAPPDATA 'LibreStats\runtime'
$target = Join-Path $root $abi
if (Test-Path $target) { throw "Runtime already exists: $target. No files replaced." }
$stage = Join-Path $root ([guid]::NewGuid().ToString())
$pip = Join-Path $stage 'pip.pyz'
$packages = Join-Path $stage 'packages'
New-Item -ItemType Directory -Path $stage -Force | Out-Null
try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -UseBasicParsing -Uri 'https://bootstrap.pypa.io/pip/pip.pyz' -OutFile $pip
    & $LibreOfficePython $pip --isolated install --index-url https://pypi.org/simple --only-binary=:all: --target $packages 'numpy>=1.26' 'scipy>=1.11' 'scikit-learn>=1.3'
    if ($LASTEXITCODE -ne 0) { throw 'pip installation failed.' }
    & $LibreOfficePython -c "import site,sys; site.addsitedir(sys.argv[1]); import numpy,scipy,sklearn; from sklearn.cluster import KMeans; from scipy.cluster.hierarchy import linkage; x=numpy.array([[0.,0.],[1.,1.],[9.,9.]]); KMeans(n_clusters=2,n_init=2,random_state=42).fit(x); linkage(x); print(numpy.__version__,scipy.__version__,sklearn.__version__)" $packages
    if ($LASTEXITCODE -ne 0) { throw 'Scientific smoke test failed.' }
    Move-Item -LiteralPath $packages -Destination $target
    Write-Host "Runtime installed: $target"
} finally { Remove-Item -LiteralPath $stage -Recurse -Force }
