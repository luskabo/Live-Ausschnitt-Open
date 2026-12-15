# Drittanbieter-Lizenzen / Third-party notices

Live-Ausschnitt selbst: GPL-3.0-only, siehe LICENSE und COPYRIGHT.md. Die folgenden unabhängigen Komponenten bleiben unter ihren eigenen Lizenzbedingungen; die GPL ersetzt diese nicht.

## Windows und lokale Übertragung

| Komponente | Zweck | Lizenz / Originalquelle |
| --- | --- | --- |
| CPython, Standardbibliothek | Laufzeit | [PSF und weitere mitgelieferte Lizenzbedingungen](https://docs.python.org/3/license.html) |
| Tcl/Tk | Benutzeroberfläche | [Tcl](https://github.com/tcltk/tcl), [Tk](https://github.com/tcltk/tk), Tcl/Tk-Lizenzbedingungen |
| MSS | Bildschirmaufnahme | [MIT](https://github.com/BoboTiG/python-mss) |
| Pillow | Bilder/JPEG | [MIT-CMU und Lizenzen eingebundener Bibliotheken](https://github.com/python-pillow/Pillow) |
| qrcode | QR-Code-Erzeugung | [BSD-3-Clause](https://github.com/lincolnloop/python-qrcode) |
| cryptography | TLS-Zertifikate/Kryptografie | [Apache-2.0 OR BSD-3-Clause](https://github.com/pyca/cryptography) |
| OpenSSL | TLS und Kryptografie | [OpenSSL-Lizenz](https://github.com/openssl/openssl) |
| cffi, pycparser, ggf. weitere Laufzeitabhängigkeiten | Python-Abhängigkeiten | Lizenztexte der tatsächlich verwendeten Distributionen |

Windows-Binärdateien können Microsoft-Laufzeitkomponenten enthalten; deren weitergehende Bedingungen bleiben unberührt. Das beim Build erzeugte Lizenzverzeichnis enthält die Lizenz- und Attributionsdateien aus den relevanten installierten Paketen, die Original-Lizenztexte der tatsächlich verwendeten Tcl- und OpenSSL-Versionen sowie weitere verfügbare Laufzeitlizenztexte und eine Versionsliste. Es kann auch Hinweise reiner Build-Abhängigkeiten enthalten. Hinweise, Copyrights und zusätzliche Lizenzen in diesen Texten sind zu beachten.

## Android

ZXing Core 3.5.3 (QR-Code-Erkennung) – Copyright ZXing authors and contributors. [Apache License 2.0](LICENSES/Apache-2.0.txt); [Originalprojekt/Quellcode](https://github.com/zxing/zxing/tree/zxing-3.5.3). Die vollständigen [Original-Lizenzbedingungen](LICENSES/ZXing-3.5.3-LICENSE.txt) und [NOTICE](LICENSES/ZXing-3.5.3-NOTICE.txt) des exakten Tags sowie ggf. weitere Hinweise aus dem verwendeten JAR werden der APK und dem Release beigefügt. Android-Plattformbibliotheken werden über die Android-Schnittstellen genutzt.

## Build-Werkzeuge

PyInstaller: [GPLv2 mit Bootloader-Ausnahme und weitere Lizenzbedingungen](https://pyinstaller.org/en/stable/license.html). Inno Setup: [eigene Lizenzbedingungen](https://jrsoftware.org/isinfo.php), einschließlich ggf. kommerzieller Lizenzanforderungen. Java-JDK, Android SDK/Build-Tools und GitHub Actions sind Build- bzw. Testwerkzeuge, keine pauschal unter der Projektlizenz stehenden Bestandteile. Ihre jeweiligen Bedingungen sind zu beachten.

Der Build sammelt Lizenztexte und konkrete Versionsdaten in einem separaten Verzeichnis. Vor dem ersten öffentlichen Release muss geprüft werden, ob die Lizenztexte und Hinweise aller tatsächlich gebündelten nativen Komponenten vollständig sind. Der Projektname in dieser Liste impliziert keine Unterstützung durch Dritte.
