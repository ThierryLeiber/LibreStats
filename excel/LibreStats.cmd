@echo off
setlocal
cd /d "%~dp0"
set "ENV=%LOCALAPPDATA%\LibreStats\Excel-alpha5"
if exist "%ENV%\ready.txt" goto run
echo LibreStats Excel alpha 6.9 - Python 3.12 64 bits requis.
echo Installation locale des bibliotheques depuis PyPI dans %ENV%
choice /C ON /M "Installer maintenant ?"
if errorlevel 2 exit /b 0
py -3.12-64 -m venv "%ENV%" || goto failed
"%ENV%\Scripts\python.exe" -I -m pip --isolated install --only-binary=:all: -r requirements.txt || goto failed
echo ok > "%ENV%\ready.txt"
:run
"%ENV%\Scripts\python.exe" -I ward.py || goto failed
exit /b 0
:failed
echo Verifiez Python, Excel et la selection. Consultez le guide.
pause
exit /b 1
