@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -m venv .venv || goto :stop
)
".venv\Scripts\python.exe" -m pip --disable-pip-version-check install -r requirements.txt || goto :stop
if not exist releve_exemple.csv (
    ".venv\Scripts\python.exe" make_sample.py || goto :stop
)
".venv\Scripts\python.exe" app.py --open-browser
:stop
pause
