@echo off
REM Builds dist\GhostType\GhostType.exe (no console window). Run from the project folder
REM inside the environment that has requirements.txt installed.
REM Zip the whole dist\GhostType folder to give to a trial user.
setlocal
pip install pyinstaller || exit /b 1
pyinstaller --noconfirm --clean --windowed --name GhostType ^
  --collect-all faster_whisper --collect-all ctranslate2 ^
  --hidden-import pynput.keyboard._win32 --hidden-import pynput.mouse._win32 ^
  main.py || exit /b 1
echo.
echo Built dist\GhostType\GhostType.exe
echo NOTE: the speech model is NOT bundled; it downloads on first launch (needs internet once).
