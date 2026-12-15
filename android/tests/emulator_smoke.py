"""Install is done by CI; verify actual Android pairing and ACKs on emulator."""
import hashlib
import os
import re
import shlex
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import LiveAusschnitt as app
import latest_stream
from test_live import FakeMSS, REGION, TOKEN
from local_tls import issue_local_certificate

PACKAGE='de.liveausschnitt.v5'
ACTIVITY=PACKAGE+'/de.liveausschnitt.secure.MainActivity'

def adb(*args):
    return subprocess.check_output(['adb',*args],text=True,timeout=25,stderr=subprocess.STDOUT)

def nodes():
    adb('shell','uiautomator','dump','/sdcard/live-ui.xml')
    return list(ET.fromstring(adb('shell','cat','/sdcard/live-ui.xml')).iter('node'))

def tap_node(node):
    x,y,x2,y2=map(int,re.findall(r'\d+',node.get('bounds')))
    adb('shell','input','tap',str((x+x2)//2),str((y+y2)//2))


def edit_link(link):
    # Explicitly focus the edit field; emulator IME can be slow after cold boot.
    for attempt in range(3):
        fields=[n for n in nodes() if n.get('class')=='android.widget.EditText']
        if not fields:
            time.sleep(1);continue
        tap_node(fields[0])
        adb('shell','input','keyevent','KEYCODE_MOVE_END')
        old=fields[0].get('text') or ''
        # Clear any partially entered text by selecting all using a hardware key combination.
        if old and not old.startswith('https://192.168…'):
            adb('shell','input','keycombination','113','29')
            adb('shell','input','keyevent','67')
        adb('shell','input','text',shlex.quote(link))
        time.sleep(1)
        if any(n.get('class')=='android.widget.EditText' and n.get('text')==link for n in nodes()):
            return
    raise AssertionError('The emulator did not enter the complete pairing link')


def tap_label(label):
    end=time.monotonic()+15
    while time.monotonic()<end:
        for node in nodes():
            if (node.get('text') or '').casefold()==label.casefold():
                tap_node(node);return
        time.sleep(.5)
    raise AssertionError('UI label missing: '+label)

def wait_for(predicate, seconds, description):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        if predicate(): return
        time.sleep(.2)
    raise AssertionError(description)

def main():
    # Emulator reaches host loopback through 10.0.2.2; certificate is for that address.
    with tempfile.TemporaryDirectory() as name,patch.object(latest_stream.mss,'mss',FakeMSS):
        root=Path(name);issue_local_certificate('10.0.2.2',root)
        context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);context.load_cert_chain(root/'cert.pem',root/'key.pem')
        fingerprint=hashlib.sha256(ssl.PEM_cert_to_DER_cert((root/'cert.pem').read_text())).hexdigest()
        server=app.make_server('127.0.0.1',REGION,TOKEN,context,{'fps':30,'quality':app.AUTO})
        worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            adb('shell','am','start','-W','-n',ACTIVITY)
            time.sleep(2)
            tap_label('Link')
            time.sleep(.5)
            link='https://10.0.2.2:8765/'+TOKEN+'/#sha256='+fingerprint
            edit_link(link)
            tap_label('Verbinden')
            wait_for(lambda:server.stream.ack_count>=8,60,'No successful TLS frame acknowledgements from Android')
            print('Android acknowledged',server.stream.ack_count,'live frames over a single TLS session.')
            # Test pause/stop disconnect, then reconnect using saved pairing.
            adb('shell','am','force-stop',PACKAGE)
            wait_for(lambda:server.stream.clients==0,6,'Stream not disconnected after Android stop')
            count=server.stream.ack_count
            adb('shell','am','start','-W','-n',ACTIVITY)
            wait_for(lambda:server.stream.ack_count>=count+8,60,'Saved pairing did not reconnect')
            print('Android install, launch, pairing, live frame reception, disconnect and reconnection passed.')
        except Exception:
            print('ACKs:',server.stream.ack_count,'clients:',server.stream.clients,flush=True)
            try:
                print('Visible Android UI:', [n.get('text') for n in nodes() if n.get('text')],flush=True)
                print(adb('logcat','-d','-t','150','AndroidRuntime:E','System.err:W','ActivityTaskManager:I','*:S'),flush=True)
            except Exception as diagnostic_error: print('Could not read diagnostics:',diagnostic_error,flush=True)
            raise
        finally:
            try: adb('shell','am','force-stop',PACKAGE)
            finally: server.stream.close();server.shutdown();server.server_close();worker.join(2)

if __name__=='__main__':main()
