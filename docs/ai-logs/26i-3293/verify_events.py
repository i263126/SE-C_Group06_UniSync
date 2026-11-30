import base64
import http.server
import json
import os
import pathlib
import socket
import socketserver
import struct
import subprocess
import tempfile
import threading
import time
import urllib.request

ROOT = pathlib.Path(r"C:\Users\home\OneDrive\Documents\GitHub\SE-C_Group06_UniSync")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

OVERRIDE_JS_TEXT = None


class TestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        if self.path.startswith("/js/photography.js") and OVERRIDE_JS_TEXT is not None:
            data = OVERRIDE_JS_TEXT.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        super().do_GET()

    def log_message(self, format, *args):
        pass


class CDPClient:
    def __init__(self, ws_url):
        rest = ws_url[5:]
        host_port, path = rest.split("/", 1)
        host, port = host_port.split(":")
        self.sock = socket.create_connection((host, int(port)), timeout=10)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            f"GET /{path} HTTP/1.1\r\n"
            f"Host: {host_port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += self.sock.recv(4096)
        assert b"HTTP/1.1 101 " in buf
        self.msg_id = 0

    def _send_frame(self, text):
        payload = text.encode("utf-8")
        mask = os.urandom(4)
        header = bytearray([0x81])
        n = len(payload)
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack(">H", n))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack(">Q", n))
        header.extend(mask)
        self.sock.sendall(bytes(header) + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def _recv_exact(self, n):
        data = bytearray()
        while len(data) < n:
            chunk = self.sock.recv(n - len(data))
            if not chunk:
                raise EOFError("WebSocket closed")
            data.extend(chunk)
        return bytes(data)

    def _recv_frame(self):
        while True:
            b1, b2 = self._recv_exact(2)
            opcode = b1 & 0x0F
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack(">H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack(">Q", self._recv_exact(8))[0]
            if b2 & 0x80:
                mask = self._recv_exact(4)
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(self._recv_exact(length)))
            else:
                payload = self._recv_exact(length)
            if opcode == 0x8:
                raise EOFError("Close frame")
            if opcode == 0x9:
                continue
            return payload.decode("utf-8")

    def call(self, method, params=None):
        self.msg_id += 1
        mid = self.msg_id
        self._send_frame(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self._recv_frame())
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(msg["error"])
                return msg.get("result", {})

    def eval(self, expr):
        res = self.call("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
        if "exceptionDetails" in res:
            raise RuntimeError(res["exceptionDetails"])
        return res.get("result", {}).get("value")

    def close(self):
        self.sock.close()


def main():
    global OVERRIDE_JS_TEXT

    # Verify untouched existing files
    for rel in ["index.html", "css/theme.css", "js/data.js", "js/shell.js", "js/store.js"]:
        p = ROOT / rel
        assert p.exists() and p.stat().st_size == 0, f"{rel} was modified!"

    server = socketserver.TCPServer(("127.0.0.1", 0), TestHandler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()

    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    dbg_port = s.getsockname()[1]
    s.close()

    profile_dir = tempfile.mkdtemp(prefix="chrome_events_")
    proc = subprocess.Popen(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            f"--remote-debugging-port={dbg_port}",
            f"--user-data-dir={profile_dir}",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        targets = None
        for _ in range(40):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{dbg_port}/json/list") as resp:
                    targets = json.loads(resp.read().decode())
                    if targets:
                        break
            except Exception:
                time.sleep(0.15)
        assert targets, "Chrome CDP did not start"

        cdp = CDPClient(targets[0]["webSocketDebuggerUrl"])
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")
        cdp.call("Emulation.setDeviceMetricsOverride", {"width": 1280, "height": 800, "deviceScaleFactor": 1, "mobile": False})

        url = f"http://127.0.0.1:{port}/pages/photography-events.html"
        cdp.call("Page.navigate", {"url": url})
        time.sleep(0.5)

        # 1. Desktop render & card check
        info = cdp.eval("""(() => {
          const card = document.querySelector('#events-list .content-card');
          const timeEl = card?.querySelector('time');
          const joinBtn = document.getElementById('events-join-btn');
          const joinNote = document.getElementById('events-join-note');
          const activeTab = document.querySelector('.tab-link[aria-current="page"]');
          const bodyText = document.body.innerText;
          return {
            h1: document.querySelector('h1')?.textContent,
            subtitle: document.querySelector('.society-tagline')?.textContent,
            activeTab: activeTab?.textContent,
            title: card?.querySelector('.event-title')?.textContent,
            timeText: timeEl?.textContent,
            timeAttr: timeEl?.getAttribute('datetime'),
            venue: card?.querySelectorAll('.event-meta')?.[1]?.textContent,
            duration: card?.querySelector('.event-duration')?.textContent,
            durationWeight: getComputedStyle(card.querySelector('.event-duration')).fontWeight,
            note: card?.querySelector('.event-note')?.textContent,
            btnText: joinBtn?.textContent,
            btnHref: joinBtn?.getAttribute('href'),
            btnInsideCard: card?.contains(joinBtn),
            joinNoteHidden: joinNote?.hidden,
            hasUndefined: bodyText.includes('undefined'),
            hasNaN: bodyText.includes('NaN'),
            overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth
          };
        })()""")
        print("Events desktop:", json.dumps(info, ensure_ascii=False))
        assert info["h1"] == "Events"
        assert info["subtitle"] == "Photography Society"
        assert info["activeTab"] == "Events"
        assert info["title"] == "Campus Photo Walk"
        assert info["timeText"] == "Thu, 3 Dec · 4:00–5:30 pm"
        assert info["timeAttr"] == "2026-12-03T16:00"
        assert info["venue"] == "Main Courtyard"
        assert info["duration"] == "90 minutes"
        assert int(info["durationWeight"]) >= 700
        assert info["note"] == "Bring a phone or camera."
        assert info["btnText"] == "Join this society"
        assert info["btnHref"] == "photography-join.html"
        assert info["btnInsideCard"] is False
        assert info["joinNoteHidden"] is True
        assert info["hasUndefined"] is False
        assert info["hasNaN"] is False
        assert info["overflow"] is False

        # 2. Join request saved / corrupted / missing
        cdp.eval("localStorage.setItem('unisync.photography.joinRequest', JSON.stringify({name:'Ayla', activity:'Photo walks', savedAt:'2026-11-28T10:00:00Z'}))")
        cdp.call("Page.reload", {"ignoreCache": True}); time.sleep(0.4)
        saved_state = cdp.eval("({btnText: document.getElementById('events-join-btn').textContent, btnHref: document.getElementById('events-join-btn').getAttribute('href'), noteHidden: document.getElementById('events-join-note').hidden, noteText: document.getElementById('events-join-note').textContent})")
        print("Join saved:", saved_state)
        assert saved_state == {
            "btnText": "View your join request",
            "btnHref": "photography-join.html",
            "noteHidden": False,
            "noteText": "You have already requested to join",
        }

        cdp.eval("localStorage.setItem('unisync.photography.joinRequest', '{corrupt')")
        cdp.call("Page.reload", {"ignoreCache": True}); time.sleep(0.4)
        corrupt_state = cdp.eval("({btnText: document.getElementById('events-join-btn').textContent, noteHidden: document.getElementById('events-join-note').hidden})")
        print("Join corrupt:", corrupt_state)
        assert corrupt_state == {"btnText": "Join this society", "noteHidden": True}

        cdp.eval("localStorage.removeItem('unisync.photography.joinRequest')")

        # 3. Mobile 360px layout + hamburger menu
        cdp.call("Emulation.setDeviceMetricsOverride", {"width": 360, "height": 780, "deviceScaleFactor": 2, "mobile": True})
        time.sleep(0.2)
        mob = cdp.eval("""(() => {
          const btn = document.getElementById('nav-toggle');
          const nav = document.getElementById('primary-nav');
          const overflow = document.documentElement.scrollWidth > document.documentElement.clientWidth;
          btn.click();
          const open = nav.classList.contains('is-open') && btn.getAttribute('aria-expanded') === 'true';
          return {overflow, open};
        })()""")
        print("Mobile 360px:", mob)
        assert mob == {"overflow": False, "open": True}

        # 4. Empty array & invalid/unsorted events (virtual in-memory JS override)
        base_js = (ROOT / "js/photography.js").read_text(encoding="utf-8")
        OVERRIDE_JS_TEXT = base_js.replace("const EVENTS = [NEXT_MEETING];", "const EVENTS = [];")
        cdp.call("Page.reload", {"ignoreCache": True}); time.sleep(0.4)
        empty_res = cdp.eval("({text: document.getElementById('events-list').innerText.trim(), count: document.querySelectorAll('#events-list .content-card').length})")
        print("Empty EVENTS:", empty_res)
        assert empty_res == {"text": "No events planned yet.", "count": 1}

        OVERRIDE_JS_TEXT = base_js.replace(
            "const EVENTS = [NEXT_MEETING];",
            """const EVENTS = [
              null,
              { title: "Broken Time", date: "2026-12-05", start: "16:00", end: "15:00", venue: "Room 1" },
              { title: "Missing Venue", date: "2026-12-05", start: "10:00", end: "11:00" },
              { title: "Later Walk", date: "2026-12-10", start: "10:00", end: "11:15", venue: "Botanical Gate" },
              NEXT_MEETING
            ];"""
        )
        cdp.call("Page.reload", {"ignoreCache": True}); time.sleep(0.4)
        sorted_res = cdp.eval("""(() => {
          const cards = Array.from(document.querySelectorAll('#events-list .content-card'));
          return {
            titles: cards.map(c => c.querySelector('.event-title')?.textContent),
            durations: cards.map(c => c.querySelector('.event-duration')?.textContent),
            hasUndefined: document.body.innerText.includes('undefined'),
            hasNaN: document.body.innerText.includes('NaN')
          };
        })()""")
        print("Sorted + filtered:", sorted_res)
        assert sorted_res == {
            "titles": ["Campus Photo Walk", "Later Walk"],
            "durations": ["90 minutes", "75 minutes"],
            "hasUndefined": False,
            "hasNaN": False,
        }

        # 5. Blocked localStorage resilience
        OVERRIDE_JS_TEXT = None
        cdp.call("Page.addScriptToEvaluateOnNewDocument", {"source": "Object.defineProperty(window, 'localStorage', { get() { throw new Error('blocked'); } });"})
        cdp.call("Page.reload", {"ignoreCache": True}); time.sleep(0.4)
        blocked = cdp.eval("({btn: document.getElementById('events-join-btn').textContent, noteHidden: document.getElementById('events-join-note').hidden, title: document.querySelector('.event-title')?.textContent})")
        print("Blocked localStorage:", blocked)
        assert blocked == {"btn": "Join this society", "noteHidden": True, "title": "Campus Photo Walk"}

        cdp.close()
        print("ALL EVENTS PAGE CHECKS PASSED")
    finally:
        proc.terminate()
        server.shutdown()


if __name__ == "__main__":
    main()
