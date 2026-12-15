# Changelog

## V5.1.1-beta / Android 2.4.1-beta

- Veröffentlichungsstand: GPLv3, Copyright, Anleitung, Datenschutz, Sicherheit und Drittanbieter-Lizenzhinweise.
- Build-Pakete enthalten die Lizenztexte und den passenden Quellcode; öffentliche Builds benötigen dauerhafte Android-Signatur.
- Keine Änderung am Übertragungsprotokoll, an der Bildqualität oder an der Bedienung außer der Versions-/Lizenzangabe.

## V5.1-beta / Android 2.4-beta

- Unter **Handy verbinden** zeigt **App installieren (QR)** einen Download-QR direkt im bestehenden Bedienfeld. Kein Ausschnitt und keine laufende Bildschirmübertragung nötig. Der PC stellt ausschließlich die im Build enthaltene APK auf HTTP-Port 8766 für höchstens zehn Minuten bereit. Danach oder beim Verlassen der Download-Ansicht wird der Downloadserver geschlossen. Der Pfad `/android.apk` bleibt gleich; bei IP-Wechsel neuen QR anzeigen. Nur im eigenen vertrauenswürdigen Netzwerk verwenden; ggf. Windows-Firewall nur für private Netze freigeben. Die Bildschirmübertragung bleibt unverändert und verwendet weiterhin ihren eigenen TLS-Server.
- Der kombinierte GitHub-Build prüft und signiert die Android-APK zuerst, übernimmt genau dieses geprüfte Artefakt nach SHA-256-Abgleich in die Windows-EXE und prüft das installierte Paket. Beide Artefakte sind im selben Workflow verfügbar.
- Windows- und Android-Version sind im Info-Bereich bzw. Android-Menü unter Version sichtbar. Keine automatische Update-Suche. Für installierbare Updates mit identischer Signatur müssen die Repository-Secrets `ANDROID_KEYSTORE_B64` und `ANDROID_KEYSTORE_PASSWORD` einen dauerhaften privaten Schlüssel bereitstellen. Solange sie fehlen, verwendet der Beta-Build wie bisher einen temporären Schlüssel und die vorherige Beta muss vor dem Update deinstalliert werden. V4 bleibt unberührt.

## V5.0-beta.2 (Entwicklungsbranch, separat installierbar)

- Windows- und Android-Beta nutzen getrennte Installations-/App-IDs; V4 bleibt unberührt. V4-Profile und Einstellungen werden beim ersten Start gelesen, nicht verändert. Automatisches Teilen wird zunächst deaktiviert.
- Native Android-App 2.3-beta: eine dauerhafte gepinnte TLS-Verbindung mit Empfangsbestätigung je JPEG; maximal ein nicht bestätigtes Bild im Transport. Server, Decoder und UI behalten jeweils nur das aktuellste Bild. Ältere Clients können weiterhin `/frame` bzw. `/stream` verwenden. Der Browser nutzt den kontinuierlichen JPEG-Stream, falls unterstützt.
- Auto-Auflösung bis 1920 px mit JPEG-Qualitäts- und Auflösungsstufen anhand Kodier-/Übertragungsdauer; manuelle Auflösung und FPS bleiben wählbar. 30/60 FPS sind Zielwerte, keine garantierte Leistung. JPEG bleibt bewusst bei 4:4:4 für Karten und Text.
- USB-Tethering: Handy per USB verbinden, USB-Tethering aktivieren; Windows-Netzwerk-IP aktualisieren und die private Adresse des USB-Adapters auswählen. WLAN entsprechend auswählen. Beim Wechsel der IP neu per QR koppeln; Zertifikate werden je IP getrennt erstellt. Nicht gleichzeitig V4 und V5 auf derselben IP/Port starten.
- Die H.264-Hardwarebeschleunigung ist noch kein Transportmodus. `python codec_probe.py` testet vorhandene FFmpeg-Encoder tatsächlich mit kurzen Testframes. Das Android-Menü Codec-Diagnose listet H.264-Decoder. GPU-/USB-/WLAN-Leistung und Ende-zu-Ende-Latenz müssen mit den Zielgeräten gemessen werden.
- Windows-Workflow führt synthetische TLS-/Streaming-Tests aus, installiert die Beta und prüft das installierte Programm erneut. Android-Workflow prüft das Frame-Protokoll, signiert die APK und führt einen Emulator-Test für Kopplung, TLS-Streaming und Wiederverbindung aus.
- Falls kein dauerhaftes Android-Signaturgeheimnis eingerichtet ist, verwendet CI einen temporären Beta-Schlüssel. Erstinstallation neben V4 möglich, spätere Beta-Updates können eine Deinstallation der Beta erfordern. V4 nicht deinstallieren.


## 3.2.1 – Testversion

- Klare QR-Kopplung und automatische Wiederverbindungsanzeige.
- Neukopplung am gleichen Ursprung bei ungültigem Zugangscode.
- Anzeigeformat und gewünschtes HTTPS-Wachhalten werden lokal gespeichert.
- Zugriffsschutz, Server-Neustart und TLS-Zertifikate automatisiert getestet.

## 3.2 – Testversion

- Lokaler HTTPS-Zertifikatsassistent; CA-Privatschlüssel wird nicht gespeichert.
- Prüfung von Zertifikatsgültigkeit und IP-Adresse.
- Offline-App-Oberfläche und automatische Wiederverbindung, keine Live-Bilder im Cache.
- Laufende Übertragung nach Auswahl eines Ausschnitts oder Profils automatisch wieder aufnehmen.
- Android-Installationsanleitung und Abhängigkeiten aktualisiert.

## 3.1 – Testversion

- Web-App-Manifest mit eigenen Icons und eigenständigem Anzeigemodus.
- App-Einstieg ohne Zugangscode im Manifest; lokale Speicherung im Browser.
- Optionaler HTTPS-Betrieb mit eigenen vertrauenswürdigen Zertifikaten.
- Installationsschaltfläche bei unterstütztem Browser.
- Bestehender HTTP-Betrieb und Windows-Konfiguration bleiben erhalten.
- Dokumentation für Android und Repository-Schutz ergänzt.

## 3.0

- Neue Oberfläche, Ausschnittprofile, Formatvorgaben, Taskleisten-Icon, EXE-Buildskript und mobile Bedienleiste.

