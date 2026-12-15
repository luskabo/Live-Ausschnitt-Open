"""Server regression tests with synthetic screenshots. No live desktop is captured."""
import io
import json
import ssl
import socket
import struct
import time
import tempfile
import threading
import types
import unittest
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from unittest.mock import patch
from PIL import Image

SCREENS = [{'left': 0, 'top': 0, 'width': 160, 'height': 120}]
class FakeMSS:
    monitors = [SCREENS[0], *SCREENS]
    def __enter__(self): return self
    def __exit__(self, *exc): pass
    def grab(self, region):
        w,h = region['width'],region['height']
        return types.SimpleNamespace(size=(w,h),bgra=b'\x08\x54\xA0\xff'*(w*h))

import LiveAusschnitt as app
import latest_stream
from local_tls import issue_local_certificate, validate_certificate

TOKEN = 'local_test_token_1234567890'
REGION = {'left': 10, 'top': 10, 'width': 100, 'height': 50}
REGION2 = {'left': 5, 'top': 5, 'width': 60, 'height': 40}

class ServerTests(unittest.TestCase):
    def setUp(self):
        self.server = None
        self.capture=patch.object(latest_stream.mss,'mss',FakeMSS)
        self.capture.start(); self.addCleanup(self.capture.stop)
        self.old_port = app.PORT
        app.PORT = 0
    def tearDown(self):
        self.stop()
        app.PORT = self.old_port
    def start(self, region=REGION, context=None, client_context=None):
        self.server = app.make_server('127.0.0.1',region,TOKEN,context,{'fps':60,'quality':app.AUTO})
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={'poll_interval':0.02},daemon=True)
        self.thread.start()
        self.base = ('https' if context else 'http') + f'://127.0.0.1:{self.server.server_port}'
        self.client_context = client_context
    def stop(self):
        if self.server:
            self.server.stream.close()
            self.server.shutdown(); self.server.server_close(); self.thread.join(2); self.server=None
    def request(self, path):
        return urllib.request.urlopen(self.base+path,timeout=3,context=self.client_context)
    def test_routes_and_access(self):
        self.start()
        for route in ['/', '/wrong/frame','/app/frame','/frame','/'+TOKEN+'/frame?x=1','/'+TOKEN+'/stream-v2','/wrong/stream','/wrong/stream-v2']:
            with self.assertRaises(urllib.error.HTTPError) as error: self.request(route)
            self.assertEqual(error.exception.code,404)
        for route in ['/app/', '/'+TOKEN+'/', '/'+TOKEN, '/sw.js', '/manifest.webmanifest','/icon-192.png','/icon-512.png']:
            with self.request(route) as resp:
                self.assertEqual(resp.status,200)
                self.assertEqual(resp.headers['Cache-Control'],'no-store')
                self.assertNotIn(TOKEN.encode(),resp.read())
        with self.request('/manifest.webmanifest') as resp:
            manifest=json.load(resp)
            self.assertEqual(manifest['start_url'],'/app/')
            self.assertEqual(manifest['display'],'standalone')
        with self.request('/'+TOKEN+'/frame') as resp:
            self.assertEqual(resp.headers['Content-Type'],'image/jpeg')
            self.assertEqual(Image.open(io.BytesIO(resp.read())).size,(100,50))
        self.server.stopping.set()
        with self.assertRaises(urllib.error.HTTPError) as error: self.request('/'+TOKEN+'/frame')
        self.assertEqual(error.exception.code,503)
    def test_same_link_after_restart(self):
        self.start(); port=self.server.server_port; base=self.base; self.stop(); app.PORT=port
        self.start(REGION2)
        self.assertEqual(self.base,base)
        with self.request('/'+TOKEN+'/frame') as resp:
            self.assertEqual(Image.open(io.BytesIO(resp.read())).size,(60,40))
    def test_tls_certificate_and_trust(self):
        # Issue a cert for a private LAN IP; on loopback use explicit hostname override for the test.
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); ca,fingerprint=issue_local_certificate('192.168.1.50',p)
            validate_certificate('192.168.1.50',p/'cert.pem')
            with self.assertRaises(ValueError): validate_certificate('192.168.1.51',p/'cert.pem')
            with self.assertRaises(FileExistsError): issue_local_certificate('192.168.1.50',p)
            self.assertEqual(set(x.name for x in p.iterdir()),{'cert.pem','key.pem','Live-Ausschnitt-CA.cer'})
            self.assertEqual(len(fingerprint.split(':')),32)
            server=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); server.load_cert_chain(p/'cert.pem',p/'key.pem')
            client=ssl.create_default_context(cadata=ssl.DER_cert_to_PEM_cert(ca.read_bytes())); client.check_hostname=False
            self.start(context=server,client_context=client)
            with self.request('/'+TOKEN+'/frame') as resp: self.assertEqual(resp.status,200)
            client.check_hostname=True
            with self.assertRaises(urllib.error.URLError): self.request('/'+TOKEN+'/frame')
    def test_legacy_stream(self):
        self.start()
        with self.request('/'+TOKEN+'/stream') as resp:
            self.assertEqual(resp.headers['Content-Type'],'application/x-live-frames')
            previous=0
            for _ in range(5):
                seq,elapsed,length=latest_stream.HEADER.unpack(resp.read(12))
                self.assertGreater(seq,previous); previous=seq
                self.assertEqual(Image.open(io.BytesIO(resp.read(length))).size,(100,50))

    def test_acknowledged_stream_and_backpressure(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); ca,_=issue_local_certificate('192.168.1.50',p)
            server=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); server.load_cert_chain(p/'cert.pem',p/'key.pem')
            client=ssl.create_default_context(cadata=ssl.DER_cert_to_PEM_cert(ca.read_bytes())); client.check_hostname=False
            self.start(context=server,client_context=client)
            def read_frame(reader):
                seq,elapsed,length=latest_stream.HEADER.unpack(reader.read(12))
                self.assertGreater(length,0); self.assertLessEqual(length,latest_stream.MAX_BYTES)
                self.assertEqual(Image.open(io.BytesIO(reader.read(length))).size,(100,50))
                return seq
            with client.wrap_socket(socket.create_connection(('127.0.0.1',self.server.server_port),timeout=3),server_hostname='192.168.1.50') as sock:
                sock.sendall(f'GET /{TOKEN}/stream-v2 HTTP/1.1\r\nHost: 192.168.1.50\r\nConnection: close\r\n\r\n'.encode())
                reader=sock.makefile('rb')
                self.assertIn(b'200',reader.readline());headers=b''
                while True:
                    line=reader.readline()
                    if line==b'\r\n':break
                    self.assertTrue(line);headers+=line
                self.assertIn(b'application/x-live-frames-v2',headers)
                first=read_frame(reader)
                time.sleep(.20)
                # No frame may be sent before an acknowledgement, while capture continues.
                import select
                self.assertFalse(sock.pending() or select.select([sock],[],[],0)[0])
                newest=self.server.stream.seq
                self.assertGreater(newest,first)
                sock.sendall(latest_stream.ACK.pack(first))
                second=read_frame(reader)
                self.assertGreaterEqual(second,newest) # skipped old frames instead of accumulating
                sock.sendall(latest_stream.ACK.pack(second))
                third=read_frame(reader);self.assertGreater(third,second)
                sock.sendall(latest_stream.ACK.pack((third+1)&0xffffffff))
                self.assertEqual(reader.read(1),b'') # invalid ack terminates session
                reader.close()
            self.assertTrue(self.server.stream.thread.is_alive())

    def test_adaptation_and_interface_selection(self):
        adaptive=latest_stream.AdaptiveQuality()
        before=adaptive.settings()
        for i in range(3): adaptive.observe(.1,.033,now=i)
        self.assertLess(adaptive.settings()[0], before[0])
        for i in range(90): adaptive.observe(.001,.033,now=6+i*.04)
        self.assertEqual(adaptive.settings(),before)
        self.assertTrue(app.private_lan_ip('192.168.42.101')) # USB tethering subnet
        self.assertTrue(app.private_lan_ip('10.0.0.3'))
        self.assertFalse(app.private_lan_ip('127.0.0.1'))
        self.assertFalse(app.private_lan_ip('169.254.1.2'))
        self.assertNotEqual(app.tls_directory('192.168.42.101'),app.tls_directory('192.168.1.50'))

    def test_apk_download_is_isolated(self):
        from apk_delivery import make_apk_server, APK_ROUTE, VERSION_NAME, download_filename
        with tempfile.TemporaryDirectory() as d:
            apk=Path(d)/'app.apk'
            payload=b'PK synthetic APK payload'
            apk.write_bytes(payload)
            (Path(d)/VERSION_NAME).write_text('2.4-beta',encoding='ascii')
            server=make_apk_server('127.0.0.1',apk,port=0)
            thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':0.02},daemon=True)
            thread.start()
            base=f'http://127.0.0.1:{server.server_port}'
            try:
                with urllib.request.urlopen(base+APK_ROUTE,timeout=3) as resp:
                    self.assertEqual(resp.read(),payload)
                    self.assertEqual(resp.headers['Content-Type'],'application/vnd.android.package-archive')
                    self.assertIn(download_filename(d),resp.headers['Content-Disposition'])
                    self.assertEqual(resp.headers['Cache-Control'],'no-store')
                with urllib.request.urlopen(urllib.request.Request(base+APK_ROUTE,method='HEAD'),timeout=3) as resp:
                    self.assertEqual(int(resp.headers['Content-Length']),len(payload))
                    self.assertEqual(resp.read(),b'')
                for path in ('/','/frame','/'+TOKEN+'/frame','/android.apk?x=1','/../../config.json'):
                    with self.assertRaises(urllib.error.HTTPError) as error: urllib.request.urlopen(base+path,timeout=3)
                    self.assertEqual(error.exception.code,404)
            finally:
                server.shutdown(); server.server_close(); thread.join(2)
            with self.assertRaises(OSError): make_apk_server('127.0.0.1',Path(d)/'missing.apk',port=0)

    def test_packaged_apk(self):
        from apk_delivery import APK_NAME, android_version
        if not getattr(sys,'frozen',False): return
        self.assertNotEqual(android_version(app.BASE),'unbekannt')
        with zipfile.ZipFile(app.BASE / APK_NAME) as apk:
            self.assertIn('AndroidManifest.xml',apk.namelist())
            self.assertIn('classes.dex',apk.namelist())
            self.assertIsNone(apk.testzip())

    def test_geometry(self):
        self.assertTrue(app.valid_region(REGION,SCREENS))
        self.assertFalse(app.valid_region({'left':150,'top':0,'width':100,'height':50},SCREENS))
        end=app.constrained_end((0,0),(100,70),(160,120),16/9)
        self.assertAlmostEqual(end[0]/end[1],16/9)

def run_tests():
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(ServerTests)
    stream=sys.stderr if sys.stderr is not None else io.StringIO()
    return unittest.TextTestRunner(stream=stream,verbosity=2).run(suite).wasSuccessful()

if __name__ == '__main__': sys.exit(0 if run_tests() else 1)

