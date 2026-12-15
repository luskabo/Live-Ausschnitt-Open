# Live-Ausschnitt

**Live screen region streaming for Windows and Android**

[Deutsch](#deutsch) · [English](#english)

## Deutsch

Einen frei wählbaren Bereich deines Windows-Bildschirms live auf einem Android-Smartphone oder Tablet anzeigen – lokal, kostenlos und ohne Benutzerkonto.

**Windows 5.1.1-beta · Android 2.4.1-beta** · Open Source (GPLv3)

## Was kann Live-Ausschnitt?

- Einen Bildschirmbereich oder ganzen Monitor auf dem Smartphone live anzeigen.
- Ausschnitte als Profile speichern, Format frei oder vorgegeben wählen.
- Auf dem Handy zoomen, verschieben und die Anzeige im Vollbild verwenden.
- Optional den Mauszeiger übertragen; Auflösung und Bildrate einstellen.
- Über WLAN oder ein privates USB-Tethering-Netz verbinden.
- Die Android-App per QR-Code direkt vom PC laden und anschließend per separatem QR-Code koppeln.

Live-Ausschnitt überträgt **nur das Bild**, keine Maus- oder Tastatureingaben vom Handy zum PC und keinen Ton. Die Übertragung benötigt keinen externen Cloud-Dienst; FPS und Verzögerung hängen von Hardware, Ausschnitt und Netzwerk ab.

## Download

Freigegebene Installationspakete werden im Bereich **Releases** dieses Repositorys angeboten (Windows-Setup/Portable, Android-APK, passender Quellcode, Lizenzhinweise und SHA-256-Prüfsummen). Solange dort kein Release angezeigt wird, befindet sich die Veröffentlichung in Vorbereitung. Verwendet nur offiziell freigegebene Dateien; Build-Artefakte können vorläufig sein und ablaufen.

**Voraussetzungen:** Windows-PC (getesteter CI-Build für 64-Bit-Windows), Android ab Version 8 (API 26), erreichbares privates Netzwerk. Bei der Windows-EXE ist keine separate Python-Installation erforderlich.

## In wenigen Schritten starten

1. Windows-ZIP entpacken und das Setup ausführen oder die Portable-EXE verwenden.
2. Live-Ausschnitt öffnen. Unter **Handy verbinden → App installieren (QR)** den Download-QR anzeigen.
3. Den Download-QR mit der Smartphone-Kamera im eigenen WLAN scannen. Android-App installieren. Nur bei Bedarf der zum Download verwendeten Browser-App das Installieren aus unbekannter Quelle erlauben und anschließend wieder deaktivieren.
4. Zur Kopplungsansicht wechseln, am PC einen Ausschnitt wählen und die Übertragung starten. Auf dem Handy Live-Ausschnitt öffnen, erforderliche Berechtigungen bestätigen und über **QR** den Kopplungs-QR scannen.

Die ausführliche [Anleitung](ANLEITUNG.md) beschreibt auch USB-Tethering, Einstellungen, Aktualisierung und Fehlerbehebung.

## Datenschutz und Sicherheit

Die native App nutzt eine lokale, verschlüsselte Verbindung (HTTPS/TLS mit geprüftem Zertifikatsfingerabdruck). Der separat aktivierte APK-Download arbeitet vorübergehend über HTTP im privaten Netzwerk. Nur im eigenen vertrauenswürdigen Netz nutzen, QR-Codes vertraulich behandeln und keine Router-Ports freigeben. Die Browser-Alternative kann unverschlüsselt sein.

- [Datenschutz](PRIVACY.md)
- [Sicherheit und Meldung von Schwachstellen](SECURITY.md)

## Quellcode, Lizenz und Stand

Live-Ausschnitt ist ein kostenloses Open-Source-Projekt. Die eigenen Projektbestandteile stehen unter [GNU GPL Version 3](LICENSE); eingebundene Fremdkomponenten unter ihren jeweiligen Lizenzen ([Lizenzhinweise](THIRD_PARTY_NOTICES.md)).

Copyright © 2026 Lukas Bofinger. Konzept und Entwicklung mit KI-Unterstützung. [Copyright](COPYRIGHT.md)

Die Anwendung wird ohne Zusicherung bestimmter Eigenschaften bereitgestellt. Sie ist eine Beta und keine sicherheitskritische Fernüberwachungs- oder Fernsteuerungslösung. Zwingende gesetzliche Haftungsregelungen bleiben unberührt. Es besteht kein Anspruch auf Support oder zukünftige Aktualisierungen.

- [Änderungen](CHANGELOG.md)
- [Build-Anleitung für Entwickler](BUILD.md)

Fehlerberichte und allgemeine Fragen bitte über GitHub Issues, wenn verfügbar; keine Zugangsdaten, personenbezogenen Bildschirmfotos oder Schlüssel öffentlich einstellen.

---

## English

Live-Ausschnitt streams a freely selected area of your Windows screen to an Android phone or tablet in real time, on your local network. Free, open source and no account required.

### Features

- Stream a rectangular screen region or a full monitor.
- Save regions as profiles; choose a free or fixed aspect ratio.
- Zoom, pan and use full-screen mode on Android.
- Optionally show the mouse cursor and adjust image resolution and frame rate.
- Connect via Wi-Fi or a private USB-tethering network.
- Download the bundled Android APK from the PC using a QR code, then pair using a separate QR code.

This app streams the image only: no audio and no remote keyboard or mouse control. Streaming does not require a cloud service. Performance depends on your network, hardware and selected region.

### Downloads and getting started

Official release packages will appear under **Releases**. Until an actual release is published, the project is in release preparation. Use released files, not temporary CI artifacts. Windows x64 and Android 8 (API 26) or newer; a private network accessible to both devices. The Windows EXE does not require a separate Python installation.

1. Extract the Windows ZIP and run the setup or portable EXE.
2. Open Live-Ausschnitt and choose **Handy verbinden → App installieren (QR)**.
3. Scan the download QR code with the phone's camera on your own Wi-Fi. Install the APK. If necessary, temporarily allow the browser to install unknown apps, then disable that permission again.
4. Return to the pairing view, select the screen region and start streaming. Open the Android app, grant the necessary permissions and scan the separate pairing QR code using **QR**.

The current application interface and [detailed manual](ANLEITUNG.md) are in German.

### Privacy and security

The native Android client uses HTTPS/TLS with a verified certificate fingerprint. The temporary, separate APK download uses HTTP; the optional browser view may also use unencrypted HTTP. Use a trusted private network, keep the access links and QR codes confidential, and do not forward router ports.

- [Privacy information (German)](PRIVACY.md)
- [Security and vulnerability reporting (German)](SECURITY.md)

### License and development

The project's own copyrightable components are released under [GNU GPL version 3](LICENSE) (GPL-3.0-only); third-party components keep their respective licenses ([notices](THIRD_PARTY_NOTICES.md)).

Copyright © 2026 Lukas Bofinger. Concept and development with AI assistance. [Copyright information](COPYRIGHT.md)

This beta is provided without warranties to the extent allowed by applicable law. It is not intended for safety-critical monitoring or remote control. No support or future updates are guaranteed.

- [Changelog (German)](CHANGELOG.md)
- [Build instructions (German)](BUILD.md)

Use GitHub Issues, where available, for ordinary questions and bug reports. Do not post private keys, access links or personal screen content.
