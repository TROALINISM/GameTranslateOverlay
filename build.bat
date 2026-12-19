@echo off
REM Builds dist\GameTranslateOverlay\GameTranslateOverlay.exe and a zip ready to share.
cd /d "%~dp0"
python -m pip install -r requirements.txt pyinstaller || exit /b 1
if exist licenses rmdir /s /q licenses
python tools\collect_licenses.py licenses || exit /b 1
python -m PyInstaller --noconfirm --clean --windowed --name GameTranslateOverlay ^
  --icon assets\icon.ico ^
  --collect-all translators --collect-submodules winrt ^
  --exclude-module cv2 --exclude-module numpy --exclude-module jedi --exclude-module IPython ^
  --exclude-module fastapi --exclude-module uvicorn --exclude-module pandas --exclude-module matplotlib ^
  --hidden-import pystray._win32 --add-data "assets\providers;assets\providers" --add-data "licenses;licenses" ^
  overlay.py || exit /b 1
REM build\ holds an incomplete exe that cannot run; remove it so nobody opens it by mistake.
rmdir /s /q build licenses
copy /y INSTRUCTIONS.md dist\GameTranslateOverlay\ >nul || exit /b 1
if defined SKIP_SELFTEST goto zip
dist\GameTranslateOverlay\GameTranslateOverlay.exe --selftest
if errorlevel 1 (echo SELF-TEST FAILED - see %%APPDATA%%\GameTranslateOverlay\log.txt & exit /b 1)
echo Self-test passed.
:zip
powershell -NoProfile -Command "Compress-Archive -Force -Path dist\GameTranslateOverlay -DestinationPath dist\GameTranslateOverlay-windows.zip"
echo.
echo Done: dist\GameTranslateOverlay-windows.zip
