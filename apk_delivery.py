"""Explicit, short-lived, LAN-only APK download; never exposes screen data."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import shutil
from pathlib import Path

APK_ROUTE = '/android.apk'
APK_PORT = 8766
APK_NAME = 'LiveAusschnitt.apk'
VERSION_NAME = 'AndroidVersion.txt'


def android_version(directory):
    try:
        value = (Path(directory) / VERSION_NAME).read_text(encoding='ascii').strip()
        if value and all(c.isascii() and (c.isalnum() or c in '.-') for c in value) and len(value) <= 40:
            return value
    except (OSError, UnicodeError):
        pass
    return 'unbekannt'


def download_filename(directory):
    return f'Live-Ausschnitt-Android-{android_version(directory)}.apk'


def make_apk_server(ip, apk_path, port=APK_PORT):
    apk = Path(apk_path)
    if not apk.is_file():
        raise FileNotFoundError('Android-APK ist in diesem Build nicht enthalten.')
    filename = download_filename(apk.parent)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def setup(self):
            super().setup()
            self.connection.settimeout(10)

        def deliver(self, body):
            if self.path != APK_ROUTE:
                self.send_error(404)
                return
            try:
                with apk.open('rb') as source:
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/vnd.android.package-archive')
                    self.send_header('Content-Disposition', f'attachment; filename="{filename}"')
                    self.send_header('Content-Length', str(apk.stat().st_size))
                    self.send_header('Cache-Control', 'no-store')
                    self.send_header('X-Content-Type-Options', 'nosniff')
                    self.end_headers()
                    if body:
                        shutil.copyfileobj(source, self.wfile, length=64 * 1024)
            except OSError:
                # A disconnected phone must not interrupt the desktop stream.
                self.close_connection = True

        def do_GET(self):
            self.deliver(True)

        def do_HEAD(self):
            self.deliver(False)

    class DownloadServer(ThreadingHTTPServer):
        daemon_threads = True

    return DownloadServer((ip, port), Handler)
