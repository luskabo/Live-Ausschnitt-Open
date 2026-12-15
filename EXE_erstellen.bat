@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto failed
".venv\Scripts\python.exe" collect_notices.py windows legal-bundle
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --onefile --name LiveAusschnitt --icon LiveAusschnitt.ico --add-data "LiveAusschnitt.ico;." --add-data "wach.mp4;." --add-data "icon-192.png;." --add-data "icon-512.png;." --add-data "legal-bundle;legal" LiveAusschnitt.py
if errorlevel 1 goto failed
echo EXE liegt im Ordner dist. Bei Bedarf neue Firewall-Freigabe fuer private Netze pruefen.
pause
exit /b 0
:failed
echo Build fehlgeschlagen. Python und Ausgabe pruefen.
pause
exit /b 1
