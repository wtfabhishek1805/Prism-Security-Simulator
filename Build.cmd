@echo off
setlocal
cd /d "%~dp0"
echo Building Prism for 64-bit Windows using Python 3.12
if not exist ".venv\Scripts\python.exe" (
    py -3.12-64 -m venv .venv
    if errorlevel 1 goto fail
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import sys,struct;sys.exit(0 if sys.version_info[:2]==(3,12) and struct.calcsize('P')==8 else 1)" || goto fail
"%PY%" -m pip install --disable-pip-version-check -r requirements.txt || goto fail
"%PY%" -m unittest discover -s tests -p test_engine.py -v || goto fail
"%PY%" -m unittest discover -s tests -p test_ui.py -v || goto fail
"%PY%" -m unittest discover -s tests -p test_deploy.py -v || goto fail
"%PY%" -m PyInstaller --clean --noconfirm --distpath frozen Prism.spec || goto fail
"%PY%" tools\wrap.py || goto fail
"%PY%" -m PyInstaller --onefile --console --noconfirm --noupx --name Deploy_to_E --specpath build --distpath . --icon assets\Prism.ico deploy_usb.py || goto fail
"%PY%" -m unittest discover -s tests -p test_release.py -v || goto fail
echo Build verified. Test dist\Prism-1.1.exe locally before deploying.
pause
exit /b 0
:fail
echo Build failed. See the error above. Python 3.12 x64 with the py launcher is required.
pause
exit /b 1
