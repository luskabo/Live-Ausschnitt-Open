# Live-Ausschnitt – Bedienungsanleitung

## 1. Windows installieren

Lade das freigegebene Windows-Paket unter **Releases** herunter und entpacke es. Starte die Setup-EXE oder die portable EXE aus dem entpackten Ordner. Python muss dafür nicht installiert sein. Die Windows-V5-Beta verwendet eigene Einstellungsdaten und kann neben älteren Versionen installiert bleiben. Beende eine andere laufende Live-Ausschnitt-Version, bevor dieselbe Netzwerk-IP und derselbe Port verwendet werden.

Windows kann bei einem neuen Programm oder Installer eine Sicherheits- bzw. Firewallabfrage anzeigen. Prüfe, dass die Datei aus dem offiziellen Release stammt und die Prüfsumme stimmt. Keine Schutzfunktionen abschalten; Netzwerkzugriff nur für private Netze freigeben, soweit benötigt.

## 2. Android installieren

PC und Handy müssen im selben erreichbaren privaten Netzwerk sein. Öffne in der Windows-App **Handy verbinden → App installieren (QR)**. Der PC stellt die im Paket enthaltene APK vorübergehend zur Verfügung. Scanne den QR mit der normalen Kamera/QR-Funktion des Handys und öffne den Download im Browser. Installiere die APK bewusst. Bei blockierter Installation ggf. die Browser-App vorübergehend zum Installieren aus unbekannten Quellen berechtigen; diese Freigabe anschließend wieder deaktivieren.

Der Downloadserver verwendet HTTP (Port 8766) und läuft höchstens zehn Minuten. Bei Rückkehr zur Kopplungsansicht endet er vorzeitig. Bei geänderter IP den QR-Code neu anzeigen. Öffne Downloads ausschließlich im eigenen vertrauenswürdigen Netzwerk. Alternativ die offizielle APK aus GitHub Releases verwenden.

## 3. Ausschnitt wählen und koppeln

1. Unter **Übertragung** den Monitor wählen, dann **Ausschnitt wählen** und ein Rechteck aufziehen (Esc bricht ab). Alternativ **Ganzer Monitor**. Ein Seitenverhältnis wirkt beim nächsten Aufziehen. Der Ausschnitt entspricht einem physischen Bildschirmbereich, nicht einem verdeckten Fenster.
2. In **Einstellungen** eine erreichbare private Netzwerk-IP wählen. HTTPS für die native Android-App aktiviert lassen.
3. **Übertragung starten**. Beim ersten Start erzeugt der PC, falls erforderlich, ein lokales Zertifikat für die IP.
4. In der Android-App **QR** antippen und den Kopplungs-QR aus **Handy verbinden** scannen. Alternativ den vollständigen Link über **Link** eingeben. Den Zertifikatsfingerabdruck nicht entfernen. Bei Aufforderung die erforderliche Kamera- und Netzwerkberechtigung erlauben; ohne Kamera ist die manuelle Kopplung möglich.
5. Die Anzeige sollte sich verbinden. Bei späteren Starts genügt in der Regel das App-Icon, sofern Adresse, Zugangslink und Zertifikat unverändert bleiben. Neue IP oder Zertifikatswechsel erfordern erneute Kopplung.

**Wichtig:** Es gibt zwei unterschiedliche QR-Codes – der erste installiert die APK, der zweite koppelt das Handy mit dem PC.

## 4. Bedienung und Bildqualität

- **Profile:** Ausschnitt auswählen, unter Profile speichern, bei Bedarf wieder auswählen oder löschen.
- **Mauszeiger übertragen:** Optional aktivieren.
- **Vollbild:** Auf dem Smartphone das Menü über den Bildschirm ein-/ausblenden; mit zwei Fingern zoomen und den vergrößerten Ausschnitt verschieben. Im Menü Zoom zurücksetzen.
- **Auflösung/Bildrate:** Auto passt die JPEG-Qualität und Auflösung an. Alternativ Original, 1920, 1280 oder 960 px sowie 5–60 FPS als Ziel wählen. 1280 px und 20 FPS sind ein guter Ausgangspunkt; bei großen Ausschnitten oder langsamer Verbindung reduzieren. Tatsächliche Werte können abweichen. Hardware-Videokodierung ist derzeit nicht als Transportmodus umgesetzt. Ton und Remote-Eingaben werden nicht übertragen.
- **Sofortstart:** Nur bewusst aktivieren, wenn die automatische Freigabe des gespeicherten Ausschnitts beim PC-Programmstart gewünscht ist.

## 5. WLAN oder USB

Für WLAN beide Geräte ins gleiche private erreichbare Netz bringen. Gastnetze und Geräteisolation können den Zugriff sperren.

Für USB das Handy per Kabel verbinden und Android **USB-Tethering** aktivieren. In Windows unter Einstellungen die Netzwerk-IP aktualisieren und die private Adresse des USB-Netzwerkadapters wählen. Übertragung starten und neu koppeln. Kein USB-Debugging erforderlich. USB-Tethering muss vom Gerät unterstützt werden; falls Mobilfunkdaten unerwünscht sind, deren Nutzung am Handy prüfen. Beim Wechsel der IP erneute Kopplung.

## 6. Updates und Löschen

Das Programm sucht nicht automatisch nach Updates. Neue freigegebene Windows-Version installieren (vorher Programm beenden); bestehende V5-Einstellungen bleiben im Normalfall erhalten. Falls nötig die passende Android-App erneut über den Download-QR laden.

Ein Update der Android-App ohne Deinstallation ist möglich, wenn es mit demselben dauerhaften Signaturschlüssel wie die installierte Version signiert ist. Die früheren temporär signierten Beta-Versionen können beim einmaligen Übergang eine Deinstallation und danach Neukopplung erfordern. Alte V4-App und V5-Beta haben getrennte App-IDs. Keine funktionierende Version löschen, bevor das Update geprüft ist.

Die App über Windows/Android deinstallieren. Soll auch die lokale V5-Konfiguration gelöscht werden, nach Beenden des Programms den Ordner `%LOCALAPPDATA%\LiveAusschnitt-V5` bewusst entfernen; er kann Profile, einen Zugangslink-Token, Zertifikate und Fehlerprotokolle enthalten. Auf Android können unter App-Info → Speicher auch die App-Daten gezielt gelöscht werden.

## 7. Fehlerbehebung

| Problem | Prüfen |
| --- | --- |
| Keine Verbindung | Gleiches erreichbares Privatnetz; korrekte IP; aktive Übertragung; Windows-Firewall nur privat erlauben; Android-Berechtigungen |
| QR-Download nicht erreichbar | Downloadmodus aktiv? Zehn-Minuten-Frist abgelaufen? Erreichbarkeit bzw. Port 8766 im privaten Netz |
| TLS-Prüfung fehlgeschlagen | Nur direkt am eigenen PC erzeugten neuen Kopplungs-QR verwenden, keine Zertifikatsprüfung umgehen |
| Bild verzögert | Ausschnitt verkleinern, 1280/960 px und 20 FPS oder niedriger testen |
| APK-Update wird abgelehnt | Paketversion und Signatur prüfen; möglicherweise alte temporär signierte Beta |
| Geschützte Inhalte schwarz | Schutzmechanismen des jeweiligen Programms respektieren |
| Berechtigung verweigert | Android-Einstellungen → Apps → Live-Ausschnitt → Berechtigungen |

## 8. Browser-Alternative

Die Windows-Anwendung besitzt noch eine Browser-Ansicht als Alternative, nicht als primär empfohlene Android-App. Die native App benötigt keine Installation eines CA-Zertifikats im Android-System. Bei Browser-HTTP wird das Bild unverschlüsselt übertragen; lokale HTTPS-Zertifikate werden von Browsern ohne korrektes Vertrauen möglicherweise abgelehnt. Sicherheitswarnungen nicht umgehen. Die PWA-Installation ist von Browser und Geräteversion abhängig und nicht garantiert.
