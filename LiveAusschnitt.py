import ctypes
import io
import ipaddress
import json
import os
import secrets
import socket
import ssl
import threading
import time
import sys
import traceback
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

APP_ID = 'LiveAusschnitt.Desktop.V5'
VERSION = '5.1.1-beta'
if os.name == 'nt':
    try: ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception: pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try: ctypes.windll.user32.SetProcessDPIAware()
        except Exception: pass

import mss
from PIL import Image, ImageTk
import qrcode
from local_tls import issue_local_certificate
from cursor_overlay import draw_cursor
from latest_stream import AUTO, LatestStream
from apk_delivery import APK_NAME, APK_ROUTE, APK_PORT, android_version, make_apk_server
QUALITY_LIMITS = {AUTO:1920,'Original':None,'1920 px':1920,'1280 px':1280,'960 px':960}

BASE = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
ANDROID_VERSION = android_version(BASE)
FORMATS = {'Frei': None, '16:9 – Quer': 16/9, '18:9 – Quer': 18/9, '19,5:9 – Quer': 19.5/9, '20:9 – Quer': 20/9, '9:16 – Hoch': 9/16, '9:18 – Hoch': 9/18, '9:19,5 – Hoch': 9/19.5, '9:20 – Hoch': 9/20, '4:3 – Quer': 4/3, '3:4 – Hoch': 3/4}

def constrained_end(start, end, bounds, ratio):
    x,y=start; a,b=end; w,h=bounds
    if ratio is None: return a,b
    dx,dy=a-x,b-y
    sx=1 if dx>=0 else -1; sy=1 if dy>=0 else -1
    # Fit the largest rectangle consistent with the drag and monitor edges.
    width=max(abs(dx),abs(dy)*ratio)
    width=min(width,w-x if sx>0 else x,(h-y if sy>0 else y)*ratio)
    return x+sx*width,y+sy*width/ratio

def set_windows_icon(root):
    icon=BASE / 'LiveAusschnitt.ico'
    try: root.iconbitmap(default=str(icon))
    except tk.TclError: pass
    if os.name!='nt': return
    try:
        from ctypes import wintypes
        u=ctypes.windll.user32
        u.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT]; u.GetAncestor.restype=wintypes.HWND
        u.LoadImageW.argtypes=[wintypes.HINSTANCE,wintypes.LPCWSTR,wintypes.UINT,ctypes.c_int,ctypes.c_int,wintypes.UINT]; u.LoadImageW.restype=wintypes.HANDLE
        u.SendMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]; u.SendMessageW.restype=ctypes.c_ssize_t
        hwnd=u.GetAncestor(root.winfo_id(),2)
        root._icon_handles=[]
        for kind, mx, my in [(0,49,50),(1,11,12)]:
            handle=u.LoadImageW(None,str(icon),1,u.GetSystemMetrics(mx),u.GetSystemMetrics(my),0x10)
            if handle:
                root._icon_handles.append(handle); u.SendMessageW(hwnd,0x80,kind,handle)
    except Exception: pass
PORT = 8765
V4_CONFIG = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'LiveAusschnitt' / 'config.json'
CONFIG = V4_CONFIG.parent.with_name('LiveAusschnitt-V5') / 'config.json'
TLS_DIR = CONFIG.parent / 'tls'

def tls_directory(ip):
    # Separate stable certificates for each WLAN / USB network IP.
    return TLS_DIR / str(ipaddress.IPv4Address(ip))
PAGE = r'''<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><title>Live-Ausschnitt</title><meta name="theme-color" content="#000000"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes"><link rel="manifest" href="/manifest.webmanifest"><link rel="icon" type="image/png" sizes="192x192" href="/icon-192.png"><link rel="apple-touch-icon" href="/icon-192.png">
<style>html,body{margin:0;width:100%;height:100%;background:#000;color:white;font:16px system-ui,sans-serif;overflow:hidden}#screen{width:100%;height:100%;object-fit:contain;display:block}#status{position:fixed;top:8px;left:8px;right:8px;background:#962525;padding:10px;border-radius:6px;max-width:400px}#controls{position:fixed;bottom:max(8px,env(safe-area-inset-bottom));right:8px;left:8px;display:flex;justify-content:flex-end;align-items:center;gap:6px;flex-wrap:wrap}#wakevideo{width:16px;height:16px}button{background:#20272dee;color:white;padding:10px;border:1px solid #87939b;border-radius:8px;font:inherit}#message{position:fixed;bottom:72px;right:8px;left:8px;background:#20272df2;padding:10px;border-radius:8px;max-width:420px;margin-left:auto} [hidden]{display:none!important}</style></head>
<body><img id="screen" alt=""><div id="status">Verbinde …</div><div id="message" hidden role="status"></div><div id="controls"><video id="wakevideo" muted loop playsinline hidden preload="none"></video><button id="install" hidden>App installieren</button><button id="pair" hidden>Neu koppeln</button><button id="wake">Wach halten</button><button id="fit">Ausfüllen</button><button id="full">Vollbild</button><button id="hide" aria-label="Bedienleiste ausblenden">Ausblenden</button></div><script>
const img=document.getElementById('screen'),status=document.getElementById('status'),message=document.getElementById('message'),controls=document.getElementById('controls');let old=null,last=0,ended=false,noticeTimer,failures=0;
// The install manifest and app entry point never contain the access token.
const validPath=p=>typeof p==='string'&&/^\/[A-Za-z0-9_-]{16,128}\/$/.test(p);
let accessPath=null;const pairButton=document.getElementById('pair');
if(validPath(location.pathname)){accessPath=location.pathname;try{localStorage.setItem('live-ausschnitt-access-path',accessPath);if(window.isSecureContext)history.replaceState(null,'','/app/')}catch(e){}}
else{try{const saved=localStorage.getItem('live-ausschnitt-access-path');if(validPath(saved))accessPath=saved}catch(e){}}
pairButton.onclick=async()=>{const entered=window.prompt('Vollständigen Zugangslink aus dem Windows-Programm einfügen.');if(!entered)return;try{const link=new URL(entered.trim());if(link.origin!==location.origin||!validPath(link.pathname)||link.search||link.hash)throw Error();const response=await fetch(link.pathname,{cache:'no-store'});if(!response.ok)throw Error();location.replace(link.pathname);}catch(e){notice('Link ungültig oder PC nicht erreichbar. Neuen QR-Code in Chrome öffnen.');}};
if(!accessPath)pairButton.hidden=false;
let installPrompt=null;const installButton=document.getElementById('install');
window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();installPrompt=e;installButton.hidden=false});
installButton.onclick=async()=>{if(!installPrompt)return;const prompt=installPrompt;installPrompt=null;installButton.hidden=true;try{await prompt.prompt();await prompt.userChoice}catch(e){notice('Installation über das Chrome-Menü versuchen.')}};
window.addEventListener('appinstalled',()=>{installPrompt=null;installButton.hidden=true});
if(window.isSecureContext && 'serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js').catch(()=>{});}
function notice(text){message.textContent=text;message.hidden=false;clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>message.hidden=true,6500);}
async function pollLoop(){if(ended)return;const start=performance.now();try{const controller=new AbortController();const timeout=setTimeout(()=>controller.abort(),1500);let r,b;try{r=await fetch(accessPath+'frame',{cache:'no-store',signal:controller.signal});if(!r.ok)throw Error('HTTP '+r.status);b=await r.blob();}finally{clearTimeout(timeout)}const u=URL.createObjectURL(b);const next=new Image();next.src=u;try{await next.decode()}catch(e){URL.revokeObjectURL(u);throw e}img.src=u;if(old)URL.revokeObjectURL(old);old=u;last=Date.now();img.style.visibility='visible';status.hidden=true;pairButton.hidden=true;failures=0;}catch(e){failures++;const invalid=e.message==='HTTP 404';pairButton.hidden=!invalid;if(invalid)controls.hidden=false;status.textContent=invalid?'Zugang nicht gültig – neu koppeln oder QR-Code scannen.':'Warte auf den PC – automatische Wiederverbindung';status.hidden=false;img.style.visibility='hidden';}setTimeout(pollLoop,failures?Math.min(2000,400*failures):Math.max(0,50-(performance.now()-start)));}
let streamController=null,streamGeneration=0,pendingJpeg=null,decoding=false;
async function renderLatest(gen){if(decoding)return;decoding=true;try{while(pendingJpeg&&gen===streamGeneration&&!ended){const b=pendingJpeg;pendingJpeg=null;const u=URL.createObjectURL(new Blob([b],{type:'image/jpeg'}));const next=new Image();next.src=u;try{await next.decode();if(gen!==streamGeneration||ended){URL.revokeObjectURL(u);return;}img.src=u;if(old)URL.revokeObjectURL(old);old=u;last=Date.now();img.style.visibility='visible';status.hidden=true;pairButton.hidden=true;}catch(e){URL.revokeObjectURL(u);}}}finally{decoding=false;if(pendingJpeg&&!ended)renderLatest(streamGeneration);}}
async function loop(){if(ended)return;if(!window.ReadableStream){pollLoop();return;}const gen=++streamGeneration;const controller=new AbortController();streamController=controller;let timer,reader,chunk=new Uint8Array(0),offset=0;
function touch(){clearTimeout(timer);timer=setTimeout(()=>controller.abort(),2500);}
async function exact(n){const result=new Uint8Array(n);let pos=0;while(pos<n){if(offset===chunk.length){const part=await reader.read();if(part.done)throw Error('Stream beendet');chunk=part.value;offset=0;}const size=Math.min(n-pos,chunk.length-offset);result.set(chunk.subarray(offset,offset+size),pos);pos+=size;offset+=size;}return result;}
try{touch();const response=await fetch(accessPath+'stream',{cache:'no-store',signal:controller.signal});if(response.status===404||!response.body){controller.abort();clearTimeout(timer);pollLoop();return;}if(!response.ok||response.headers.get('Content-Type')!=='application/x-live-frames')throw Error('Streamfehler');reader=response.body.getReader();while(!ended&&gen===streamGeneration){const header=new DataView((await exact(12)).buffer);const length=header.getUint32(8);if(length<1||length>33554432)throw Error('Bildgrenze');pendingJpeg=await exact(length);touch();renderLatest(gen);}}
catch(e){if(gen===streamGeneration&&!ended){streamGeneration++;pendingJpeg=null;status.textContent='Warte auf den PC – automatische Wiederverbindung';status.hidden=false;img.style.visibility='hidden';setTimeout(loop,500);}}finally{clearTimeout(timer);controller.abort();if(reader)try{await reader.cancel()}catch(e){}}}
setInterval(()=>{if(accessPath&&last&&Date.now()-last>1500){img.style.visibility='hidden';if(status.hidden){status.textContent='Keine aktuellen Bilder';status.hidden=false;}}},300);
const wakeButton=document.getElementById('wake'),video=document.getElementById('wakevideo');let desired=false,lock=null,pending=false,retryWake=null;if(accessPath)video.src=accessPath+'wach.mp4';try{desired=window.isSecureContext&&localStorage.getItem('live-ausschnitt-wake')==='1'}catch(e){}
async function enableWake(){if(pending||!desired||document.hidden||lock)return;pending=true;try{if(navigator.wakeLock){try{const acquired=await navigator.wakeLock.request('screen');if(!desired||document.hidden){await acquired.release();return}lock=acquired;wakeButton.textContent='Wach: aktiv';video.pause();video.hidden=true;acquired.addEventListener('release',()=>{if(lock===acquired)lock=null;if(desired){wakeButton.textContent='Wach: unterbrochen';if(!document.hidden){clearTimeout(retryWake);retryWake=setTimeout(enableWake,1500)}}});return}catch(e){}}video.hidden=false;try{await video.play();if(!desired||document.hidden){video.pause();video.hidden=true;return}wakeButton.textContent='Wach: Versuch';notice('Video-Ersatzmethode aktiv. Android kann das Display dennoch abschalten. Bildschirm-Timeout ggf. verlängern.');}catch(e){video.hidden=true;desired=false;wakeButton.textContent='Wach halten';notice('Wachhalten nicht verfügbar. Bitte Bildschirm-Timeout in Android verlängern.');}}finally{pending=false;}}
async function disableWake(){desired=false;clearTimeout(retryWake);video.pause();video.hidden=true;const previous=lock;lock=null;if(previous){try{await previous.release()}catch(e){}}wakeButton.textContent='Wach halten';}
wakeButton.onclick=()=>{if(desired)disableWake();else{desired=true;enableWake()}try{localStorage.setItem('live-ausschnitt-wake',desired?'1':'0')}catch(e){}};if(desired&&accessPath)enableWake();
document.addEventListener('visibilitychange',()=>{if(document.hidden){video.pause();video.hidden=true}else if(desired)enableWake()});
window.addEventListener('pagehide',()=>{ended=true;streamGeneration++;pendingJpeg=null;if(streamController)streamController.abort();disableWake();if(old)URL.revokeObjectURL(old)});window.addEventListener('pageshow',e=>{if(e.persisted&&accessPath){ended=false;loop();try{desired=window.isSecureContext&&localStorage.getItem('live-ausschnitt-wake')==='1'}catch(e){}if(desired)enableWake()}});
const fit=document.getElementById('fit');let cover=false;try{cover=localStorage.getItem('live-ausschnitt-cover')==='1'}catch(e){}function applyFit(){img.style.objectFit=cover?'cover':'contain';fit.textContent=cover?'Ganzes Bild':'Ausfüllen';}applyFit();fit.onclick=()=>{cover=!cover;applyFit();try{localStorage.setItem('live-ausschnitt-cover',cover?'1':'0')}catch(e){}if(cover)notice('Ausfüllen: Bildränder können abgeschnitten sein.');};
document.getElementById('hide').onclick=()=>{controls.hidden=true;notice('Tippe auf das Bild, um die Bedienleiste wieder einzublenden.');};img.onclick=()=>{controls.hidden=false;};status.onclick=()=>{controls.hidden=false;};
document.getElementById('full').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}catch(e){notice('Vollbild wird vom Browser nicht unterstützt.')}};if(accessPath)loop();else{status.textContent='Noch nicht verbunden – vollständigen Zugangslink am PC anzeigen und mit Chrome öffnen.';}</script></body></html>
'''


def private_lan_ip(value):
    try:
        ip=ipaddress.IPv4Address(value)
        return any(ip in ipaddress.IPv4Network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))
    except (ValueError,TypeError): return False


def addresses():
    result=[]
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.connect(('192.0.2.1',9))  # routing lookup only; sends no packet
            result.append(s.getsockname()[0])
    except OSError: pass
    try:
        result.extend(x[4][0] for x in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET))
    except OSError: pass
    # Windows DNS enumeration can miss the USB/RNDIS adapter. Query all unicast IPv4 interfaces.
    if os.name == 'nt':
        try:
            import subprocess
            raw=subprocess.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command',
                'Get-NetIPAddress -AddressFamily IPv4 | Select-Object -ExpandProperty IPAddress'],
                creationflags=subprocess.CREATE_NO_WINDOW, timeout=4, text=True)
            result.extend(raw.split())
        except (OSError, subprocess.SubprocessError): pass
    return list(dict.fromkeys(x for x in result if private_lan_ip(x)))


def monitors():
    with mss.mss() as s:
        return [dict(x) for x in s.monitors[1:]]


def valid_region(r, screens):
    try:
        if not all(type(r[k]) is int for k in ('left','top','width','height')): return False
        if min(r['width'],r['height']) < 10: return False
        return any(r['left'] >= m['left'] and r['top'] >= m['top'] and r['left']+r['width'] <= m['left']+m['width'] and r['top']+r['height'] <= m['top']+m['height'] for m in screens)
    except (KeyError, TypeError): return False


def web_manifest():
    return {'id':'/app/','name':'Live-Ausschnitt','short_name':'Live-Ausschnitt',
            'description':'Lokale Live-Anzeige eines Windows-Bildschirmbereichs',
            'lang':'de','start_url':'/app/','scope':'/','display':'standalone',
            'background_color':'#000000','theme_color':'#000000',
            'icons':[{'src':f'/icon-{size}.png','sizes':f'{size}x{size}','type':'image/png','purpose':'any'} for size in (192,512)]}


SW = r"""const CACHE='live-ausschnitt-shell-v5.1.1-beta';
const SHELL=['/app/','/manifest.webmanifest','/icon-192.png','/icon-512.png'];
self.addEventListener('install',event=>event.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(SHELL)).then(()=>self.skipWaiting())));
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('live-ausschnitt-shell-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',event=>{const url=new URL(event.request.url);if(event.request.method!=='GET'||url.origin!==self.location.origin||!SHELL.includes(url.pathname)||url.search)return;event.respondWith(fetch(event.request).then(response=>{if(response.ok){const copy=response.clone();return caches.open(CACHE).then(cache=>cache.put(event.request,copy)).catch(()=>{}).then(()=>response);}return response;}).catch(()=>caches.match(event.request).then(saved=>saved||Response.error())));});
"""


def make_server(ip, region, token, tls_context=None, options=None):
    options = options if options is not None else {}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def setup(self):
            super().setup(); self.connection.settimeout(3)
        def send_bytes(self, data, kind):
            self.send_response(200); self.send_header('Content-Type',kind)
            self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store')
            self.send_header('Referrer-Policy','no-referrer'); self.send_header('X-Content-Type-Options','nosniff')
            self.end_headers(); self.wfile.write(data)
        def send_video(self):
            data=(BASE / 'wach.mp4').read_bytes()
            range_header=self.headers.get('Range','')
            if not range_header:
                self.send_bytes(data,'video/mp4'); return
            import re
            match=re.fullmatch(r'bytes=(\d*)-(\d*)',range_header)
            if not match or not any(match.groups()): self.send_error(416); return
            a,b=match.groups()
            if a:
                first=int(a); last=min(int(b),len(data)-1) if b else len(data)-1
            else:
                first=max(0,len(data)-int(b)); last=len(data)-1
            if first>last or first>=len(data): self.send_error(416); return
            chunk=data[first:last+1]
            self.send_response(206); self.send_header('Content-Type','video/mp4')
            self.send_header('Content-Range',f'bytes {first}-{last}/{len(data)}')
            self.send_header('Accept-Ranges','bytes'); self.send_header('Content-Length',str(len(chunk)))
            self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(chunk)
        def do_GET(self):
            try:
                if self.path == '/'+token:
                    self.send_response(302); self.send_header('Location','/'+token+'/'); self.end_headers()
                elif self.path in ('/'+token+'/', '/app/'):
                    self.send_bytes(PAGE.encode('utf-8'),'text/html; charset=utf-8')
                elif self.path == '/sw.js':
                    self.send_bytes(SW.encode('utf-8'),'application/javascript; charset=utf-8')
                elif self.path == '/manifest.webmanifest':
                    self.send_bytes(json.dumps(web_manifest(),ensure_ascii=False).encode('utf-8'),'application/manifest+json; charset=utf-8')
                elif self.path in ('/icon-192.png','/icon-512.png'):
                    self.send_bytes((BASE / self.path.rsplit('/',1)[1]).read_bytes(),'image/png')
                elif self.path == '/'+token+'/wach.mp4':
                    self.send_video()
                elif self.path == '/'+token+'/stream-v2' and tls_context is not None:
                    self.server.stream.serve(self, acknowledged=True)
                elif self.path == '/'+token+'/stream':
                    self.server.stream.serve(self)
                elif self.path == '/'+token+'/frame':
                    with self.server.stream.subscribe():
                        item=self.server.stream.next_frame(timeout=1.5)
                    if item is None or self.server.stopping.is_set(): self.send_error(503); return
                    data=item[2]
                    self.send_response(200); self.send_header('Content-Type','image/jpeg'); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.send_header('X-Frame-Rate',str(options.get('fps',30))); self.end_headers(); self.wfile.write(data)
                else: self.send_error(404)
            except (OSError,ConnectionError): pass
            except Exception:
                try: self.send_error(503)
                except OSError: pass
    class LocalServer(ThreadingHTTPServer):
        def process_request_thread(self, request, client_address):
            if tls_context is not None:
                try:
                    request.settimeout(3)
                    request=tls_context.wrap_socket(request,server_side=True)
                except (OSError, ssl.SSLError):
                    self.shutdown_request(request)
                    return
            super().process_request_thread(request,client_address)
    server=LocalServer((ip,PORT),Handler)
    server.daemon_threads=True; server.stopping=threading.Event()
    server.stream=LatestStream(region,options,QUALITY_LIMITS,server.stopping)
    return server


class App:
    def __init__(self):
        self.root=tk.Tk(); self.root.title('Live-Ausschnitt '+VERSION)
        self.root.protocol('WM_DELETE_WINDOW',self.close)
        self.server=None; self.qrwin=None; self.position=None; self.previewwin=None; self.restart_job=None
        self.apk_server=None; self.apk_timer=None; self.apk_url=''
        try: self.cfg=json.loads(CONFIG.read_text(encoding='utf-8'))
        except (OSError,ValueError):
            # Import V4 profiles/settings once, without reusing its token or automatic sharing.
            try: self.cfg=json.loads(V4_CONFIG.read_text(encoding='utf-8'))
            except (OSError,ValueError): self.cfg={}
            if isinstance(self.cfg,dict):
                self.cfg.pop('token',None); self.cfg['autostart']=False
                self.cfg['fps']=30; self.cfg['quality']=AUTO
        if not isinstance(self.cfg,dict): self.cfg={}
        token=self.cfg.get('token')
        self.token=token if isinstance(token,str) and 16<=len(token)<=128 and all(c.isascii() and (c.isalnum() or c in '-_') for c in token) else secrets.token_urlsafe(18)
        self.region=self.cfg.get('region')
        self.ips=addresses(); self.screens=monitors()
        if not self.screens: raise RuntimeError('Kein Monitor gefunden.')
        if self.cfg.get('screens') != self.screens or not valid_region(self.region,self.screens): self.region=None
        raw=self.cfg.get('profiles',{})
        self.profiles={k:v for k,v in raw.items() if isinstance(k,str) and isinstance(v,dict)} if isinstance(raw,dict) else {}
        self.profile=tk.StringVar(value=self.cfg.get('profile','') if self.cfg.get('profile') in self.profiles else '')
        self.format=tk.StringVar(value=self.cfg.get('format') if self.cfg.get('format') in FORMATS else 'Frei')
        self.ip=tk.StringVar(value=self.cfg.get('ip') if self.cfg.get('ip') in self.ips else (self.ips[0] if self.ips else ''))
        self.autostart=tk.BooleanVar(value=bool(self.cfg.get('autostart',False)))
        self.https=tk.BooleanVar(value=bool(self.cfg.get('https',True)))
        self.cursor=tk.BooleanVar(value=bool(self.cfg.get('cursor',False)))
        self.quality=tk.StringVar(value=self.cfg.get('quality') if self.cfg.get('quality') in QUALITY_LIMITS else AUTO)
        self.fps=tk.StringVar(value=str(self.cfg.get('fps',30)) if str(self.cfg.get('fps',30)) in ('5','10','15','20','30','60') else '30')
        self.capture_options={'cursor':self.cursor.get(),'quality':self.quality.get(),'fps':int(self.fps.get())}
        self.info=tk.StringVar(); self.url=tk.StringVar(); self.state=tk.StringVar(value='BEREIT')
        style=ttk.Style(self.root); style.theme_use('clam')
        bg='#f6f0e9'; ink='#302820'; accent='#a65332'
        self.root.configure(bg=bg)
        style.configure('.',font=('Segoe UI',10),foreground=ink,background=bg)
        style.configure('TFrame',background=bg)
        style.configure('Card.TFrame',background='white')
        style.configure('Card.TLabel',background='white',foreground=ink)
        style.configure('Card.TCheckbutton',background='white')
        style.configure('Title.TLabel',font=('Segoe UI',19,'bold'),foreground=ink)
        style.configure('Heading.TLabel',background='white',font=('Segoe UI',11,'bold'),foreground=ink)
        style.configure('State.TLabel',font=('Segoe UI',10,'bold'),foreground=accent)
        style.configure('Primary.TButton',background=accent,foreground='white',font=('Segoe UI',11,'bold'),padding=(12,8))
        style.map('Primary.TButton',background=[('disabled','#c6b8aa'),('active','#874327')],foreground=[('disabled','#f1f1f1')])
        style.configure('TButton',padding=(8,5))
        frame=ttk.Frame(self.root,padding=16); frame.pack(fill='both',expand=True)
        nav=ttk.Frame(frame,padding=(0,8,14,0)); nav.pack(side='left',fill='y')
        ttk.Label(nav,text='Live-Ausschnitt',style='Title.TLabel').pack(anchor='w',pady=(0,22))
        body=ttk.Frame(frame); body.pack(side='left',fill='both',expand=True)
        pages={}
        def navigate(name):
            for page in pages.values(): page.pack_forget()
            pages[name].pack(fill='both',expand=True)
        for name in ('Übertragung','Profile','Einstellungen','Info'):
            ttk.Button(nav,text=name,command=lambda n=name:navigate(n),width=17).pack(fill='x',pady=3)
            pages[name]=ttk.Frame(body)
        home=pages['Übertragung']
        ttk.Label(home,text='Übertragung',style='Title.TLabel').pack(anchor='w',pady=(0,14))
        columns=ttk.Frame(home); columns.pack(fill='both',expand=True)
        left=ttk.Frame(columns,style='Card.TFrame',padding=14); left.pack(side='left',fill='both',expand=True,padx=(0,12))
        left.columnconfigure(1,weight=1)
        ttk.Label(left,text='Profil',style='Card.TLabel').grid(row=0,column=0,sticky='w',pady=5)
        self.profilebox=ttk.Combobox(left,textvariable=self.profile,values=sorted(self.profiles),state='readonly',width=22); self.profilebox.grid(row=0,column=1,sticky='ew',pady=5)
        self.profilebox.bind('<<ComboboxSelected>>',self.load_profile)
        ttk.Label(left,text='Monitor',style='Card.TLabel').grid(row=1,column=0,sticky='w',pady=5)
        self.monitor=ttk.Combobox(left,state='readonly',values=[f'Monitor {i+1}: {m["width"]} × {m["height"]}' for i,m in enumerate(self.screens)],width=27)
        self.monitor.current(next((i for i,m in enumerate(self.screens) if valid_region(self.region,[m])),0)); self.monitor.grid(row=1,column=1,sticky='ew',pady=5)
        ttk.Label(left,text='Format',style='Card.TLabel').grid(row=2,column=0,sticky='w',pady=5)
        ttk.Combobox(left,state='readonly',textvariable=self.format,values=list(FORMATS),width=19).grid(row=2,column=1,sticky='ew',pady=5)
        self.previewlabel=ttk.Label(left,text='Kein Ausschnitt',style='Card.TLabel',anchor='center'); self.previewlabel.grid(row=3,column=0,columnspan=2,sticky='nsew',pady=10)
        left.rowconfigure(3,weight=1)
        ttk.Label(left,textvariable=self.info,style='Card.TLabel').grid(row=4,column=0,columnspan=2,sticky='w')
        ttk.Button(left,text='Ausschnitt wählen',command=self.select).grid(row=5,column=0,columnspan=2,sticky='ew',pady=8)
        ttk.Button(left,text='Ganzer Monitor',command=self.select_monitor).grid(row=6,column=0,columnspan=2,sticky='ew')
        ttk.Checkbutton(left,text='Mauszeiger übertragen',variable=self.cursor,command=self.change_capture,style='Card.TCheckbutton').grid(row=7,column=0,columnspan=2,sticky='w',pady=8)
        right=ttk.Frame(columns,style='Card.TFrame',padding=14); right.pack(side='right',fill='y')
        self.qrheading=ttk.Label(right,text='Handy verbinden',style='Heading.TLabel'); self.qrheading.pack(pady=(0,12))
        self.qrlabel=ttk.Label(right,text='Übertragung starten',style='Card.TLabel',anchor='center',width=25); self.qrlabel.pack(fill='x',expand=True,pady=10)
        self.copybutton=ttk.Button(right,text='Link kopieren',command=self.copy,state='disabled'); self.copybutton.pack(fill='x',pady=6)
        self.apkbutton=ttk.Button(right,text='App installieren (QR)',command=self.toggle_apk_download); self.apkbutton.pack(fill='x',pady=(0,3))
        self.qrhint=ttk.Label(right,text='',style='Card.TLabel',anchor='center',justify='center'); self.qrhint.pack(fill='x')
        self.ip.trace_add('write',lambda *_: self.stop_apk_download() if self.apk_server else None)
        row=ttk.Frame(home); row.pack(fill='x',pady=12)
        self.startbutton=ttk.Button(row,text='Übertragung starten',style='Primary.TButton',command=self.start); self.startbutton.pack(side='left',fill='x',expand=True,padx=(0,6))
        self.stopbutton=ttk.Button(row,text='Stopp',command=self.stop,state='disabled'); self.stopbutton.pack(side='left')
        p=pages['Profile']; ttk.Label(p,text='Profile',style='Title.TLabel').pack(anchor='w',pady=(0,16))
        self.manageprofile=ttk.Combobox(p,textvariable=self.profile,values=sorted(self.profiles),state='readonly'); self.manageprofile.pack(fill='x',pady=5); self.manageprofile.bind('<<ComboboxSelected>>',self.load_profile)
        ttk.Button(p,text='Aktuellen Ausschnitt speichern',command=self.save_profile).pack(anchor='w',pady=5)
        ttk.Button(p,text='Ausgewähltes Profil löschen',command=self.delete_profile).pack(anchor='w',pady=5)
        c=pages['Einstellungen']; ttk.Label(c,text='Einstellungen',style='Title.TLabel').grid(row=0,column=0,columnspan=3,sticky='w',pady=(0,18)); c.columnconfigure(1,weight=1)
        ttk.Label(c,text='Netzwerk-IP (WLAN / USB)').grid(row=1,column=0,sticky='w',pady=5)
        self.ipbox=ttk.Combobox(c,textvariable=self.ip,values=self.ips,width=23); self.ipbox.grid(row=1,column=1,sticky='ew',padx=6)
        ttk.Button(c,text='Aktualisieren',command=self.refresh_ips).grid(row=1,column=2)
        self.httpsbox=ttk.Checkbutton(c,text='HTTPS (verschlüsselt)',variable=self.https); self.httpsbox.grid(row=2,column=0,columnspan=2,sticky='w',pady=8)
        self.tlsbutton=ttk.Button(c,text='HTTPS einrichten',command=self.setup_tls); self.tlsbutton.grid(row=2,column=2)
        ttk.Checkbutton(c,text='Beim Programmstart automatisch übertragen',variable=self.autostart,command=self.change_autostart).grid(row=3,column=0,columnspan=3,sticky='w',pady=8)
        ttk.Label(c,text='Auflösung').grid(row=4,column=0,sticky='w',pady=8)
        q=ttk.Combobox(c,state='readonly',textvariable=self.quality,values=list(QUALITY_LIMITS)); q.grid(row=4,column=1,sticky='ew'); q.bind('<<ComboboxSelected>>',self.change_capture)
        ttk.Label(c,text='Ziel-Bildrate (FPS)').grid(row=5,column=0,sticky='w',pady=8)
        fps=ttk.Combobox(c,state='readonly',textvariable=self.fps,values=('5','10','15','20','30','60')); fps.grid(row=5,column=1,sticky='ew'); fps.bind('<<ComboboxSelected>>',self.change_capture)
        ttk.Label(c,text='Auto passt die Bildqualität an. 30–60 FPS sind Zielwerte.').grid(row=6,column=0,columnspan=3,sticky='w')
        p=pages['Info']; ttk.Label(p,text='Live-Ausschnitt '+VERSION,style='Title.TLabel').pack(anchor='w')
        ttk.Label(p,text='© 2026 Lukas Bofinger · GPLv3').pack(anchor='w')
        ttk.Label(p,text='Android-APK '+ANDROID_VERSION if (BASE / APK_NAME).is_file() else 'Android-APK nicht enthalten').pack(anchor='w',pady=(8,0))
        ttk.Label(p,text='Lokale Bildschirmübertragung. Keine Cloud.\nAndroid: QR-Code in der App scannen und Geräte in der Nähe zulassen.\nKopplungslink vertraulich behandeln.',justify='left').pack(anchor='w',pady=15)
        navigate('Übertragung')
        bottom=ttk.Frame(body); bottom.pack(side='bottom',fill='x')
        ttk.Label(bottom,textvariable=self.state,style='State.TLabel').pack(side='left')
        ttk.Label(bottom,text='Version '+VERSION).pack(side='right')
        self.describe()
        self.root.update_idletasks(); set_windows_icon(self.root)
        req_w=self.root.winfo_reqwidth(); req_h=self.root.winfo_reqheight()
        self.root.minsize(req_w,req_h); self.root.geometry(f'{req_w+12}x{req_h+8}')
        self.restore_position(); self.root.bind('<Configure>',self.track_position,add='+')
        if self.autostart.get() and self.region and self.cfg.get('ip') in self.ips:
            self.restart_job=self.root.after(500,self.start)
        elif self.autostart.get(): self.info.set('Sofortstart ausgesetzt: IP oder Ausschnitt prüfen.')
    def describe(self):
        r=self.region
        self.refresh_preview()
        self.info.set(f'{r["width"]} × {r["height"]} px  ·  {r["width"]/r["height"]:.2f}:1' if r else 'Noch kein Ausschnitt ausgewählt.')
    def refresh_preview(self):
        if not hasattr(self,'previewlabel'): return
        try:
            if not self.region: raise ValueError()
            with mss.mss() as screen: shot=screen.grab(self.region)
            pic=Image.frombytes('RGB',shot.size,shot.bgra,'raw','BGRX')
            pic.thumbnail((360,200),Image.Resampling.LANCZOS)
            self.previewlabel.image=ImageTk.PhotoImage(pic)
            self.previewlabel.configure(image=self.previewlabel.image,text='')
        except Exception:
            self.previewlabel.configure(image='',text='Vorschau nicht verfügbar')
    def select_monitor(self):
        resume=self.server is not None
        self.stop()
        self.region=dict(self.screens[self.monitor.current()])
        self.profile.set(''); self.describe(); self.save()
        if resume:self.start()
    def change_capture(self,event=None):
        self.capture_options.update(cursor=self.cursor.get(),quality=self.quality.get(),fps=int(self.fps.get()))
        self.save()
    def refresh_ips(self):
        self.ips=addresses(); self.ipbox.configure(values=self.ips)
        if not self.server and self.ip.get() not in self.ips: self.ip.set(self.ips[0] if self.ips else '')
    def save_profile(self):
        if not valid_region(self.region,self.screens): messagebox.showwarning('Profil','Bitte zuerst einen Ausschnitt wählen.'); return
        name=simpledialog.askstring('Profil speichern','Name des Ausschnittprofils:',initialvalue=self.profile.get(),parent=self.root)
        if not name or not name.strip(): return
        name=name.strip()[:80]
        if name in self.profiles and not messagebox.askyesno('Profil','Vorhandenes Profil überschreiben?'): return
        self.profiles[name]={'region':dict(self.region),'screens':self.screens,'format':self.format.get()}
        self.profile.set(name); self.profilebox.configure(values=sorted(self.profiles)); self.manageprofile.configure(values=sorted(self.profiles)); self.save()
    def load_profile(self,event=None):
        p=self.profiles.get(self.profile.get(),{})
        if p.get('screens')!=self.screens or not valid_region(p.get('region'),self.screens):
            self.profile.set(''); messagebox.showwarning('Profil','Monitoranordnung hat sich geändert. Ausschnitt neu wählen.'); return
        resume=self.server is not None; self.stop(); self.region=dict(p['region']); self.format.set(p.get('format') if p.get('format') in FORMATS else 'Frei')
        self.monitor.current(next(i for i,m in enumerate(self.screens) if valid_region(self.region,[m]))); self.describe(); self.save()
        if resume: self.start()
    def delete_profile(self):
        name=self.profile.get()
        if name in self.profiles and messagebox.askyesno('Profil löschen',f'Profil „{name}“ löschen?'):
            del self.profiles[name]; self.profile.set(''); self.profilebox.configure(values=sorted(self.profiles)); self.manageprofile.configure(values=sorted(self.profiles)); self.save()
    def track_position(self,event=None):
        if event is not None and event.widget is not self.root: return
        if self.root.state()!='normal' or not self.root.winfo_ismapped(): return
        if os.name=='nt':
            try:
                from ctypes import wintypes
                user32=ctypes.windll.user32
                user32.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT]; user32.GetAncestor.restype=wintypes.HWND
                hwnd=user32.GetAncestor(self.root.winfo_id(),2)
                rect=wintypes.RECT()
                if user32.GetWindowRect(hwnd,ctypes.byref(rect)):
                    self.position=[rect.left,rect.top]; return
            except Exception: pass
        self.position=[self.root.winfo_x(),self.root.winfo_y()]
    def restore_position(self):
        pos=self.cfg.get('position')
        if not isinstance(pos,list) or len(pos)!=2 or not all(type(v) is int for v in pos): return
        x,y=pos
        # Keep the title bar accessible after monitor changes.
        if not any(m['left']<=x<=m['left']+m['width']-80 and m['top']<=y<=m['top']+m['height']-60 for m in self.screens): return
        self.position=pos
        if os.name=='nt':
            try:
                from ctypes import wintypes
                user32=ctypes.windll.user32
                user32.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT]; user32.GetAncestor.restype=wintypes.HWND
                self.root.update_idletasks()
                hwnd=user32.GetAncestor(self.root.winfo_id(),2)
                user32.SetWindowPos.argtypes=[wintypes.HWND,wintypes.HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,wintypes.UINT]
                if user32.SetWindowPos(hwnd,None,x,y,0,0,0x0001|0x0004|0x0010): return
            except Exception: pass
        if x>=0 and y>=0: self.root.geometry(f'+{x}+{y}')
    def save(self):
        CONFIG.parent.mkdir(parents=True,exist_ok=True)
        data=dict(self.cfg,token=self.token,region=self.region,ip=self.ip.get().strip(),screens=self.screens,autostart=self.autostart.get(),position=self.position,profiles=self.profiles,profile=self.profile.get(),format=self.format.get(),https=self.https.get(),cursor=self.cursor.get(),quality=self.quality.get(),fps=int(self.fps.get()))
        tmp=CONFIG.with_suffix('.tmp'); tmp.write_text(json.dumps(data,indent=2),encoding='utf-8'); tmp.replace(CONFIG); self.cfg=data
    def change_autostart(self):
        if self.autostart.get() and not messagebox.askyesno('Sofortstart','Beim Öffnen des Programms wird der gespeicherte Bildschirmausschnitt ohne erneute Bestätigung im lokalen Netz freigegeben. Aktivieren?'):
            self.autostart.set(False)
        try: self.save()
        except OSError as e: messagebox.showwarning('Speichern',str(e))
    def show_qr(self):
        downloading=self.apk_server is not None
        url=self.apk_url if downloading else self.url.get()
        self.qrheading.configure(text='App installieren' if downloading else 'Handy verbinden')
        self.apkbutton.configure(text='Zurück zur Kopplung' if downloading else 'App installieren (QR)')
        self.qrhint.configure(text=f'Android {ANDROID_VERSION}\nIm eigenen WLAN · 10 Min.' if downloading else '')
        self.copybutton.configure(state='normal' if url else 'disabled')
        if not url:
            self.qrlabel.configure(image='',text='Übertragung starten')
            self.qrlabel.image=None
            return
        code=qrcode.QRCode(box_size=4,border=4); code.add_data(url); code.make(fit=True)
        self.qrlabel.image=ImageTk.PhotoImage(code.make_image(fill_color='black',back_color='white').convert('RGB'))
        self.qrlabel.configure(image=self.qrlabel.image,text='')
    def copy(self):
        url=self.apk_url if self.apk_server else self.url.get()
        if url: self.root.clipboard_clear(); self.root.clipboard_append(url)
    def toggle_apk_download(self):
        if self.apk_server:
            self.stop_apk_download(); return
        ip=self.ip.get().strip()
        try:
            if not private_lan_ip(ip) or ip not in addresses():
                raise ValueError('Bitte unter Einstellungen eine erreichbare private WLAN- oder USB-IP auswählen.')
            server=make_apk_server(ip,BASE / APK_NAME)
            self.apk_server=server
            self.apk_url=f'http://{ip}:{APK_PORT}{APK_ROUTE}'
            threading.Thread(target=lambda: server.serve_forever(poll_interval=0.1),daemon=True).start()
            self.apk_timer=self.root.after(600000,self.stop_apk_download)
            self.show_qr()
        except (OSError,ValueError) as e:
            self.stop_apk_download()
            messagebox.showwarning('APK-Download',str(e))
    def stop_apk_download(self):
        if self.apk_timer is not None:
            self.root.after_cancel(self.apk_timer); self.apk_timer=None
        if self.apk_server:
            self.apk_server.shutdown(); self.apk_server.server_close(); self.apk_server=None
        self.apk_url=''
        self.show_qr()
    def stop(self):
        if self.restart_job is not None:
            self.root.after_cancel(self.restart_job); self.restart_job=None
        if self.server:
            self.server.stream.close(); self.server.shutdown(); self.server.server_close(); self.server=None
        if self.qrwin and self.qrwin.winfo_exists(): self.qrwin.destroy()
        self.qrwin=None
        self.url.set(''); self.show_qr(); self.describe(); self.state.set('BEREIT'); self.startbutton.configure(state='normal'); self.stopbutton.configure(state='disabled'); self.ipbox.configure(state='normal'); self.httpsbox.configure(state='normal'); self.tlsbutton.configure(state='normal')
    def setup_tls(self):
        if self.server:
            messagebox.showinfo('App einrichten','Bitte zuerst die Übertragung stoppen.'); return
        ip=self.ip.get().strip()
        try:
            if not private_lan_ip(ip): raise ValueError('Private IPv4-Adresse erforderlich.')
            directory=tls_directory(ip)
            directory.mkdir(parents=True,exist_ok=True)
            if (directory/'cert.pem').exists() or (directory/'key.pem').exists():
                messagebox.showinfo('Zertifikate vorhanden','Für diese IP vorhandene Zertifikate werden nicht überschrieben.')
            else:
                if not messagebox.askyesno('HTTPS einrichten','Ein lokales Zertifikat für '+ip+' erstellen? Die native Android-App prüft den Fingerabdruck direkt. Keine CA-Installation nötig. HTTP bleibt optional verfügbar.'):
                    return
                public, fingerprint=issue_local_certificate(ip,directory)
                messagebox.showinfo('Zertifikat erstellt','Für die native Android-App ist keine CA-Installation nötig. HTTPS aktivieren, Übertragung starten und den vollständigen Link direkt in der App unter Koppeln einfügen. Niemals key.pem weitergeben.')
            from local_tls import validate_certificate
            validate_certificate(ip,directory/'cert.pem')
            self.https.set(True)
            self.save()
            messagebox.showinfo('App einrichten','HTTPS ist aktiviert. Starte die Übertragung und kopiere den vollständigen Link mit SHA-256-Fingerabdruck direkt in die Android-App.')
        except Exception as e:
            messagebox.showerror('Zertifikat',str(e))
    def start(self):
        if self.restart_job is not None:
            self.root.after_cancel(self.restart_job); self.restart_job=None
        if self.server: self.stop()
        if self.screens != monitors() or not valid_region(self.region,self.screens):
            messagebox.showwarning('Ausschnitt','Bitte den Ausschnitt bei unveränderter Monitoranordnung neu wählen. Bei geänderter Anordnung Programm neu starten.'); return
        ip=self.ip.get().strip()
        try:
            a=ipaddress.IPv4Address(ip)
            if not private_lan_ip(str(a)): raise ValueError('Private IPv4-Adresse erforderlich.')
            context=None
            if self.https.get():
                directory=tls_directory(ip)
                cert=directory / 'cert.pem'; key=directory / 'key.pem'
                if not cert.is_file() and not key.is_file():
                    issue_local_certificate(ip,directory)
                if not cert.is_file() or not key.is_file():
                    raise ValueError(f'HTTPS benötigt cert.pem und key.pem in {directory}. Über App einrichten erzeugen oder eigene Zertifikate hinterlegen. Kein automatischer HTTP-Rückfall.')
                context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                context.minimum_version=ssl.TLSVersion.TLSv1_2
                from local_tls import validate_certificate
                validate_certificate(ip,cert)
                context.load_cert_chain(str(cert),str(key))
            self.server=make_server(ip,dict(self.region),self.token,context,self.capture_options)
            threading.Thread(target=lambda server=self.server: server.serve_forever(poll_interval=0.1),daemon=True).start()
            self.save()
        except Exception as e:
            if self.server: self.stop()
            messagebox.showerror('Start nicht möglich',str(e)); return
        scheme='https' if self.https.get() else 'http'
        suffix=''
        if self.https.get():
            import hashlib
            suffix='#sha256='+hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert.read_text(encoding='ascii'))).hexdigest()
        self.url.set(f'{scheme}://{ip}:{PORT}/{self.token}/{suffix}'); self.state.set('● LIVE'); self.show_qr(); self.startbutton.configure(state='disabled'); self.stopbutton.configure(state='normal'); self.ipbox.configure(state='disabled'); self.httpsbox.configure(state='disabled'); self.tlsbutton.configure(state='disabled')
    def select(self):
        resume=self.server is not None; self.stop(); self.track_position(); m=self.screens[self.monitor.current()]; self.root.withdraw()
        self.root.after(350,lambda:self.preview(m,resume))
    def preview(self,m,resume=False):
        try:
            with mss.mss() as s: shot=s.grab(m)
            im=Image.frombytes('RGB',shot.size,shot.bgra,'raw','BGRX')
        except Exception as e:
            self.root.deiconify(); messagebox.showerror('Aufnahme',str(e))
            if resume: self.restart_job=self.root.after(300,self.start)
            return
        win=tk.Toplevel(self.root); win.title('Ausschnitt wählen – mit der Maus aufziehen')
        maxw=max(300, self.root.winfo_screenwidth()-100); maxh=max(240,self.root.winfo_screenheight()-180)
        scale=min(1,maxw/im.width,maxh/im.height); w=max(1,round(im.width*scale)); h=max(1,round(im.height*scale))
        picture=ImageTk.PhotoImage(im.resize((w,h),Image.Resampling.LANCZOS)); canvas=tk.Canvas(win,width=w,height=h,highlightthickness=0,cursor='crosshair'); canvas.pack(); canvas.create_image(0,0,image=picture,anchor='nw'); canvas.image=picture
        ratio=FORMATS[self.format.get()]
        preview_ratio=ratio*(w/m['width'])/(h/m['height']) if ratio else None
        measure=tk.StringVar(value=f'{self.format.get()} · Rechteck aufziehen. Esc = Abbrechen.')
        ttk.Label(win,textvariable=measure).pack(pady=5)
        state={}
        def close():
            win.destroy(); self.root.deiconify()
            if resume: self.restart_job=self.root.after(350,self.start)
        def point(e): return max(0,min(w,e.x)),max(0,min(h,e.y))
        def down(e):
            state['start']=point(e); x,y=state['start']; canvas.delete('selection'); canvas.create_rectangle(x,y,x,y,outline='#ffffff',width=2,tags='selection')
        def move(e):
            if 'start' in state:
                end=constrained_end(state['start'],point(e),(w,h),preview_ratio)
                canvas.coords('selection',*state['start'],*end)
                measure.set(f'{self.format.get()} · {round(abs(end[0]-state["start"][0])*m["width"]/w)} × {round(abs(end[1]-state["start"][1])*m["height"]/h)} px')
        def up(e):
            if 'start' not in state:return
            x,y=state['start']; a,b=constrained_end((x,y),point(e),(w,h),preview_ratio); x0,x1=sorted((x,a)); y0,y1=sorted((y,b)); left=round(x0*m['width']/w); right=round(x1*m['width']/w); top=round(y0*m['height']/h); bottom=round(y1*m['height']/h)
            r={'left':m['left']+left,'top':m['top']+top,'width':right-left,'height':bottom-top}
            if valid_region(r,self.screens):
                self.region=r; self.profile.set(''); close(); self.describe()
                try: self.save()
                except OSError as err: messagebox.showwarning('Speichern',str(err))
        canvas.bind('<ButtonPress-1>',down); canvas.bind('<B1-Motion>',move); canvas.bind('<ButtonRelease-1>',up); win.bind('<Escape>',lambda e:close()); win.protocol('WM_DELETE_WINDOW',close); win.focus_force()
    def close(self):
        self.track_position()
        try: self.save()
        except OSError as e: messagebox.showwarning('Speichern',str(e))
        self.stop_apk_download(); self.stop(); self.root.destroy()

def report_error(exc, value, tb):
    detail=''.join(traceback.format_exception(exc,value,tb))
    try:
        CONFIG.parent.mkdir(parents=True,exist_ok=True)
        (CONFIG.parent / 'fehler.log').write_text(detail,encoding='utf-8')
    except OSError: pass
    if os.name=='nt':
        ctypes.windll.user32.MessageBoxW(None, str(value)+'\n\nDetails: '+str(CONFIG.parent / 'fehler.log'),'Live-Ausschnitt – Fehler',0x10)
    else: print(detail,file=sys.stderr)

if __name__=='__main__':
    if '--self-test' in sys.argv:
        import test_live
        test_live.app=sys.modules[__name__]
        sys.exit(0 if test_live.run_tests() else 1)
    sys.excepthook=report_error
    try:
        app=App(); app.root.report_callback_exception=report_error; app.root.mainloop()
    except Exception:
        report_error(*sys.exc_info())

