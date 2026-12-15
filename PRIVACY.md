# Datenschutz und Datenverarbeitung

Live-Ausschnitt ist eine lokal arbeitende Anwendung. Es gibt im Programm keine Cloud-Anbindung, Benutzerkonten, Telemetrie, Werbung oder automatische Update-Suche.

## Verarbeitete Daten

- Der ausgewählte Bildschirmbereich wird am Windows-PC aufgenommen und als JPEG-Bild an berechtigte lokale Clients gesendet. Beim Nutzer aktivierter Mauszeiger kann mit übertragen werden. Die Software speichert Live-Bilder nicht absichtlich als Bilddateien auf dem Datenträger; sie verarbeitet aktuelle Frames vorübergehend im Arbeitsspeicher. Betriebssysteme, andere Programme oder Nutzer können unabhängig davon Inhalte speichern.
- Windows speichert Profile und Einstellungen, Monitor-/Ausschnittdaten, Netzwerk-IP und einen geheimen Zugangslink-Token lokal unter `%LOCALAPPDATA%\LiveAusschnitt-V5`. Lokale TLS-Zertifikate und der private Serverschlüssel werden ebenfalls dort gespeichert; bei Fehlern kann eine lokale Logdatei entstehen. Diese Dateien nicht weitergeben.
- Android speichert den Kopplungslink inklusive Zertifikatsfingerabdruck in privaten App-Einstellungen. Die Kamera wird zum Scannen eines Kopplungs-QR-Codes verwendet; die QR-Verarbeitung erfolgt lokal. Netzwerkzugriff und gegebenenfalls Berechtigungen für Geräte in der Nähe dienen der Verbindung. Die App enthält keine Werbe- oder Analyse-SDKs.
- Für den vorübergehenden APK-Download wird ein eigener HTTP-Server aktiviert. Er liefert ausschließlich die mitgelieferte APK aus; keine Live-Bilder.
- Die optionale Browser-Ansicht kann Web-App-Daten und den Zugangslink lokal speichern. Die Live-Bilder werden nicht absichtlich in den Web-App-Cache übernommen.

Die native Android-Übertragung ist verschlüsselt, solange die geprüfte HTTPS-Kopplung genutzt wird. Optionale HTTP-Browser-Übertragungen und der APK-Download sind unverschlüsselt; nur vertrauenswürdige private Netze verwenden.

## Verantwortliche Nutzung und Löschen

Wer das Programm einsetzt, entscheidet selbst, welche Inhalte freigegeben werden. Keine vertraulichen oder personenbezogenen Bildschirmdaten ohne geeignete Rechtsgrundlage und Berechtigung übertragen. Insbesondere bei beruflicher Nutzung gelten die eigenen bzw. betrieblichen Datenschutz- und Sicherheitsvorgaben. Der QR-Code und die Konfiguration sind vertraulich.

Zum Löschen die lokalen V5-Konfigurationsdaten bzw. die App-Daten unter Android nach Anleitung entfernen. Browserdaten können in den jeweiligen Browser-Einstellungen gelöscht werden.

Beim Besuch von GitHub, bei Downloads von GitHub und der Verwendung der dortigen Issues gelten unabhängig von Live-Ausschnitt die Datenschutzbestimmungen des Plattformbetreibers. GitHub-Nutzer müssen dort ggf. selbst Angaben machen. Bitte keine personenbezogenen Daten, QR-Codes, Logs mit Zugangsdaten oder vertrauliche Screenshots in Issues veröffentlichen.
