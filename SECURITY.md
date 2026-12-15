# Sicherheit

## Sichere Nutzung

- Die native App mit HTTPS und Zertifikatsfingerabdruck koppeln; keine Warnung ignorieren und keine unbekannte Zertifizierungsstelle installieren.
- Nur das eigene vertrauenswürdige private WLAN bzw. USB-Tethering nutzen. Keine Router-Portfreigaben, keine Freigabe in öffentlichen Netzen, keine Sicherheitssoftware deaktivieren.
- TCP 8765 ist für die Bildschirmübertragung, TCP 8766 für den kurzzeitig aktivierten APK-Download vorgesehen. Die APK-Downloadadresse allein gewährt keinen Zugriff auf Bilder.
- Zugangslinks, QR-Codes, Konfiguration, private Schlüssel und Logs nicht veröffentlichen. Keine vertraulichen Inhalte aufnehmen, für deren Übertragung keine Berechtigung besteht.
- Installationen ausschließlich aus dem eigenen PC oder den offiziellen GitHub Releases. SHA-256-Prüfsumme und bei APKs den veröffentlichten Zertifikatsfingerabdruck prüfen, soweit möglich. Die Windows-EXE ist derzeit nicht mit einem öffentlichen Code-Signing-Zertifikat signiert.
- Der lokale APK-Download nutzt HTTP. Er ist auf das eigene vertrauenswürdige Netz beschränkt und zeitlich begrenzt, aber keine kryptografische Transportauthentifizierung. Android prüft die APK-Signatur; bei Erstinstallation muss die Quelle vertrauenswürdig sein.
- Live-Ausschnitt ist eine Beta, keine Lösung für sicherheitskritische, medizinische oder sonstige Anwendungen, bei denen Übertragungsstörungen gefährlich sein können.

## Schwachstellen melden

Wenn im GitHub-Repository **Security → Report a vulnerability** verfügbar ist, diese private Meldefunktion verwenden. Sonst zunächst ein Issue ohne sensible Details eröffnen und um einen privaten Meldeweg bitten. Keine Proof-of-Concepts mit echten Zugangsdaten, privaten Schlüsseln, personenbezogenen Bildern oder internen Netzwerkinformationen öffentlich einstellen. Eine Reaktionszeit oder permanente Wartung wird nicht zugesichert.

## Update- und Signaturpraxis

Offizielle Android-Releases werden mit einem dauerhaften privaten Signaturschlüssel signiert. Temporär signierte Entwicklungs-Builds sind keine offiziellen Releases. Die Signatur, Prüfsummen und der zugehörige Quellcode werden dem jeweiligen Release zugeordnet. Ein aktualisiertes Programm wird nicht automatisch installiert; Nutzer entscheiden selbst über Downloads und Updates.
