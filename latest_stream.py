"""One latest-JPEG mailbox. V2 flow control allows one unacknowledged frame per client."""
import contextlib
import io
import socket
import struct
import threading
import time

import mss
from PIL import Image
from cursor_overlay import draw_cursor

HEADER = struct.Struct('!III')  # sequence, capture+encode microseconds, JPEG bytes
ACK = struct.Struct('!I')
MAX_BYTES = 32 * 1024 * 1024
AUTO = 'Auto (bis 1920 px)'
# Highest quality first; 4:4:4 JPEG keeps fine text and map labels legible.
LEVELS = ((1920, 90), (1600, 86), (1280, 82), (960, 78), (720, 74), (540, 70))


class AdaptiveQuality:
    def __init__(self):
        self.level = self.slow = self.fast = 0
        self.last_change = float('-inf')
        self.lock = threading.Lock()

    def observe(self, seconds, period, now=None):
        now = time.monotonic() if now is None else now
        with self.lock:
            if seconds > period * 1.10:
                self.slow += 1; self.fast = 0
            elif seconds < period * .65:
                self.fast += 1; self.slow = 0
            else:
                self.slow = self.fast = 0
            if self.slow >= 3 and now - self.last_change >= .6 and self.level < len(LEVELS)-1:
                self.level += 1; self.last_change = now; self.slow = self.fast = 0
            elif self.fast >= 90 and now - self.last_change >= 3 and self.level > 0:
                self.level -= 1; self.last_change = now; self.slow = self.fast = 0

    def settings(self):
        with self.lock: return LEVELS[self.level]


def valid_capture(region, monitors):
    return any(region['left'] >= m['left'] and region['top'] >= m['top']
               and region['left']+region['width'] <= m['left']+m['width']
               and region['top']+region['height'] <= m['top']+m['height'] for m in monitors)


class LatestStream:
    def __init__(self, region, options, limits, stop):
        self.region, self.options, self.limits, self.stop = region, options, limits, stop
        self.condition = threading.Condition()
        self.latest = None
        self.seq = 0
        self.clients = 0
        self.ack_count = 0
        self.keep_until = 0.0
        self.adaptive = AdaptiveQuality()
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def period(self):
        return 1 / max(5, min(60, int(self.options.get('fps', 30))))

    @contextlib.contextmanager
    def subscribe(self):
        with self.condition:
            self.clients += 1
            self.condition.notify_all()
        try: yield
        finally:
            with self.condition:
                self.clients -= 1
                self.keep_until = time.monotonic() + 1.0
                self.condition.notify_all()

    def active(self):
        return self.clients > 0 or time.monotonic() < self.keep_until

    def run(self):
        while not self.stop.is_set():
            with self.condition:
                if not self.active():
                    self.latest = None
                    self.condition.wait(timeout=.25)
                    continue
            try:
                with mss.mss() as capture:
                    while not self.stop.is_set():
                        with self.condition:
                            if not self.active(): break
                        start = time.monotonic()
                        if not valid_capture(self.region, capture.monitors[1:]):
                            raise ValueError('Selected screen region no longer available')
                        shot = capture.grab(self.region)
                        im = Image.frombytes('RGB', shot.size, shot.bgra, 'raw', 'BGRX')
                        if self.options.get('cursor'):
                            try: draw_cursor(im, self.region)
                            except Exception: pass
                        auto = self.options.get('quality') == AUTO
                        limit, quality = self.adaptive.settings() if auto else (self.limits.get(self.options.get('quality')), 92)
                        if limit and max(im.size) > limit:
                            im.thumbnail((limit, limit), Image.Resampling.BILINEAR)
                        out = io.BytesIO(); im.save(out, format='JPEG', quality=quality, subsampling=0)
                        data = out.getvalue()
                        elapsed = time.monotonic() - start
                        if len(data) > MAX_BYTES: raise ValueError('Frame too large')
                        if auto and elapsed > self.period() * 1.1:
                            self.adaptive.observe(elapsed, self.period())
                        with self.condition:
                            if self.stop.is_set(): break
                            self.seq += 1
                            self.latest = (self.seq, int(elapsed*1000000), data, time.monotonic())
                            self.condition.notify_all()
                        self.stop.wait(max(0, self.period() - elapsed))
            except Exception:
                with self.condition:
                    self.latest = None
                    self.condition.notify_all()
                self.stop.wait(.25)
        with self.condition:
            self.latest = None
            self.condition.notify_all()

    def next_frame(self, after=0, timeout=1.5):
        def ready():
            return self.stop.is_set() or (self.latest is not None and self.latest[0] > after and time.monotonic()-self.latest[3] < 1)
        with self.condition:
            if not self.condition.wait_for(ready, timeout) or self.stop.is_set(): return None
            return self.latest

    def close(self):
        self.stop.set()
        with self.condition: self.condition.notify_all()
        self.thread.join(timeout=2)

    def serve(self, handler, acknowledged=False):
        handler.close_connection = True
        if self.stop.is_set():
            handler.send_error(503); return
        handler.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        handler.connection.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 32768)
        handler.connection.settimeout(1.5)
        handler.send_response(200)
        handler.send_header('Content-Type', 'application/x-live-frames-v2' if acknowledged else 'application/x-live-frames')
        handler.send_header('Cache-Control', 'no-store')
        handler.send_header('Connection', 'close')
        handler.end_headers()
        last = 0
        with self.subscribe():
            while not self.stop.is_set():
                item = self.next_frame(last)
                if item is None: return  # reconnect rather than stream stale pictures
                last, elapsed, data, _ = item
                sequence = last & 0xffffffff
                start = time.monotonic()
                try:
                    handler.wfile.write(HEADER.pack(sequence, elapsed, len(data)) + data)
                    if acknowledged:
                        # Send the next newest frame only after receipt, never queue old frames in TCP.
                        if handler.rfile.read(ACK.size) != ACK.pack(sequence): return
                        with self.condition: self.ack_count += 1
                except (OSError, ValueError):
                    if self.options.get('quality') == AUTO and not self.stop.is_set():
                        self.adaptive.observe(self.period()*3, self.period())
                    return
                if self.options.get('quality') == AUTO:
                    self.adaptive.observe(max(elapsed/1000000, time.monotonic()-start), self.period())
