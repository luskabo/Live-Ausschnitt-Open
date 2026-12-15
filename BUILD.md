# Build aus Quellcode

## Überblick

Die freigegebene Windows-EXE enthält genau die Android-APK aus demselben kombinierten Workflow. Zum Entwickeln können einzelne Komponenten lokal gebaut und getestet werden. Die Releases enthalten den dazugehörigen Quellcode, GPL-Lizenz, beim Build gesammelte Fremdlizenztexte und SHA-256-Prüfsummen. Insbesondere die vollständigen Lizenztexte der gebündelten nativen Bibliotheken sind vor der ersten öffentlichen Freigabe zusätzlich zu prüfen. Eine veröffentlichte Binärdatei muss dem entsprechenden Quellcode zugeordnet bleiben.

### Windows-Entwicklung

Python 3.12 mit Tkinter verwenden. Im Repository-Ordner:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe test_live.py
.\.venv\Scripts\python.exe LiveAusschnitt.py
```

Der lokale Start aus dem Quellcode kann ohne mitgelieferte Android-APK verwendet werden; der APK-Download ist dann nicht verfügbar. Für einen Paketbuild siehe den kombinierten Workflow `.github/workflows/windows.yml`. Er verwendet PyInstaller, Inno Setup, die getestete Android-APK, Lizenzen und den passenden Quellcode.

### Android

Der Workflow `.github/workflows/android.yml` verwendet Java 17, Android SDK/Build Tools 36.0.0 und ZXing Core 3.5.3. Er prüft die Java-Protokollfunktionen, erstellt die APK, überprüft die Signatur und führt einen Emulator-Kopplungs-/Streaming-Test durch. Keine USB-Debugging-Einrichtung beim normalen Endnutzer erforderlich.

### Veröffentlichungsbuild

Ein öffentlicher Workflow sowie ein manuell ausgelöster Veröffentlichungsbuild setzen die dauerhaften Repository-Secrets `ANDROID_KEYSTORE_B64` und `ANDROID_KEYSTORE_PASSWORD` voraus. Ohne beide Secrets wird ein öffentlicher Build abgebrochen, damit veröffentlichte Updates nicht jedes Mal einen anderen Signaturschlüssel verwenden. Für private Entwicklung bleibt eine temporäre Beta-Signatur möglich.

Zur einmaligen Schlüsselgenerierung dient `android/Configure-Signing.ps1` (Windows mit GitHub CLI und Java-JDK). Signaturschlüssel und Passwort ausschließlich privat speichern und sichern; niemals in Git-Dateien, Issues oder Uploads ablegen. Mit `powershell -ExecutionPolicy Bypass -File android/Configure-Signing.ps1 -Repository OWNER/REPO` das richtige Zielrepository ausdrücklich angeben.

Zur Veröffentlichung in GitHub **Actions → Windows + Android → Run workflow** auf dem Branch main die Option **publish_release** aktivieren. Erst nach erfolgreichen Windows- und Android-Tests und Prüfung der dauerhaften Android-Signatur wird ein Beta-Release mit ZIP, APK, Quellcode, Zertifikatsfingerabdruck und Prüfsummen erstellt. Bestehende Release-Tags werden nicht überschrieben.

Vor Veröffentlichung: Build und Tests erfolgreich, APK-Signatur dauerhaft und dokumentiert, Versionsnummern und Prüfsummen überprüfen, Fremdlizenzen vollständig prüfen; Quellcode aus dem identischen Commit zum Release anbieten. Private Build-Logs und alte Git-Historie nicht veröffentlichen.

### Beiträge

Beiträge können über Issues und Pull Requests vorgeschlagen werden. Änderungen sollen unter der Projektlizenz beigetragen werden. Keine privaten Daten oder fremden Code ohne geeignete Rechte einreichen.
