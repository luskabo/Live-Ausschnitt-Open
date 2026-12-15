@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
cscript //nologo "Verknuepfungen.vbs"
if errorlevel 1 goto failed
echo.
echo Einrichtung abgeschlossen. Start ueber Live-Ausschnitt im Startmenue oder Desktop.
pause
exit /b 0
:failed
echo Einrichtung fehlgeschlagen. Python 3 mit py-Launcher und Internetverbindung pruefen.
pause
exit /b 1
