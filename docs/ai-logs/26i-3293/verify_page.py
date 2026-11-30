import base64
import hashlib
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


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, format, *args):
        pass


class CDPClient:
    def __init__(self, ws_url):
        assert ws_url.startswith("ws://")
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
        assert b"HTTP/1.1 101 " in buf, buf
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
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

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
                # pong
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
    # Verify untouched empty files
    for rel in ["index.html", "css/theme.css", "js/data.js", "js/shell.js", "js/store.js"]:
        p = ROOT / rel
        assert p.exists() and p.stat().st_size == 0, f"{rel} was modified!"

    server = socketserver.TCPServer(("127.0.0.1", 0), QuietHandler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()

    # Find free debug port
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    dbg_port = s.getsockname()[1]
    s.close()

    profile_dir = tempfile.mkdtemp(prefix="chrome_test_")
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

        ws_url = targets[0]["webSocketDebuggerUrl"]
        cdp = CDPClient(ws_url)
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")
        cdp.call("Emulation.setDeviceMetricsOverride", {"width": 1280, "height": 800, "deviceScaleFactor": 1, "mobile": False})

        url = f"http://127.0.0.1:{port}/pages/photography-about.html"
        cdp.call("Page.navigate", {"url": url})
        time.sleep(0.6)

        # 1. Desktop layout & content checks
        info = cdp.eval("""(() => {
          const toggle = document.getElementById('next-meeting-toggle');
          const marker = document.getElementById('next-meeting-marker');
          const panel = document.getElementById('next-meeting-panel');
          const navToggle = document.getElementById('nav-toggle');
          const activeTab = document.querySelector('.tab-link[aria-current="page"]');
          return {
            title: document.querySelector('h1')?.textContent,
            tagline: document.querySelector('.society-tagline')?.textContent,
            activeTab: activeTab?.textContent,
            meetingTitle: document.getElementById('meeting-title')?.textContent,
            meetingLine: document.getElementById('meeting-line')?.textContent,
            countdown: document.getElementById('meeting-countdown')?.textContent,
            meetingNote: document.getElementById('meeting-note')?.textContent,
            expanded: toggle?.getAttribute('aria-expanded'),
            marker: marker?.textContent,
            panelHidden: panel?.hidden,
            joinNoteHidden: document.getElementById('join-request-note')?.hidden,
            navToggleDisplay: getComputedStyle(navToggle).display,
            overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth,
            scrollW: document.documentElement.scrollWidth,
            clientW: document.documentElement.clientWidth
          };
        })()""")
        print("Desktop initial:", json.dumps(info, ensure_ascii=False))
        assert info["title"] == "Photography Society"
        assert info["activeTab"] == "About"
        assert info["meetingTitle"] == "Campus Photo Walk"
        assert info["meetingLine"] == "Thu, 3 Dec · 4:00–5:30 pm · Main Courtyard"
        assert info["countdown"].startswith("Starts in ")
        assert info["meetingNote"] == "Bring a phone or camera."
        assert info["expanded"] == "true"
        assert info["marker"] == "−"
        assert info["panelHidden"] is False
        assert info["joinNoteHidden"] is True
        assert info["navToggleDisplay"] == "none"
        assert info["overflow"] is False

        # 2. Mouse click to close, reload persistence
        cdp.eval("document.getElementById('next-meeting-toggle').click()")
        after_click = cdp.eval("({exp: document.getElementById('next-meeting-toggle').getAttribute('aria-expanded'), marker: document.getElementById('next-meeting-marker').textContent, hidden: document.getElementById('next-meeting-panel').hidden, stored: localStorage.getItem('unisync.photography.nextMeetingOpen')})")
        print("After click:", after_click)
        assert after_click == {"exp": "false", "marker": "+", "hidden": True, "stored": "false"}

        cdp.call("Page.reload")
        time.sleep(0.5)
        after_reload = cdp.eval("({exp: document.getElementById('next-meeting-toggle').getAttribute('aria-expanded'), marker: document.getElementById('next-meeting-marker').textContent, hidden: document.getElementById('next-meeting-panel').hidden})")
        print("After reload:", after_reload)
        assert after_reload == {"exp": "false", "marker": "+", "hidden": True}

        # 3. Keyboard Enter and Space via real CDP Input.dispatchKeyEvent
        cdp.call("Page.bringToFront")
        cdp.eval("document.getElementById('next-meeting-toggle').focus()")
        cdp.call("Input.dispatchKeyEvent", {"type": "rawKeyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
        cdp.call("Input.dispatchKeyEvent", {"type": "char", "key": "Enter", "text": "\r", "unmodifiedText": "\r"})
        cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
        after_enter = cdp.eval("({exp: document.getElementById('next-meeting-toggle').getAttribute('aria-expanded'), marker: document.getElementById('next-meeting-marker').textContent, hidden: document.getElementById('next-meeting-panel').hidden})")
        print("After Enter:", after_enter)
        assert after_enter == {"exp": "true", "marker": "−", "hidden": False}

        cdp.call("Input.dispatchKeyEvent", {"type": "rawKeyDown", "key": " ", "code": "Space", "windowsVirtualKeyCode": 32, "nativeVirtualKeyCode": 32})
        cdp.call("Input.dispatchKeyEvent", {"type": "char", "key": " ", "text": " ", "unmodifiedText": " "})
        cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": " ", "code": "Space", "windowsVirtualKeyCode": 32, "nativeVirtualKeyCode": 32})
        after_space = cdp.eval("({exp: document.getElementById('next-meeting-toggle').getAttribute('aria-expanded'), marker: document.getElementById('next-meeting-marker').textContent, hidden: document.getElementById('next-meeting-panel').hidden})")
        print("After Space:", after_space)
        assert after_space == {"exp": "false", "marker": "+", "hidden": True}

        # 4. Join request note cases: broken JSON, incomplete object, valid object
        cdp.eval("localStorage.setItem('unisync.photography.joinRequest', '{broken')")
        cdp.call("Page.reload"); time.sleep(0.4)
        assert cdp.eval("document.getElementById('join-request-note').hidden") is True

        cdp.eval("localStorage.setItem('unisync.photography.joinRequest', JSON.stringify({name:'A', activity:'Photo walks', savedAt:{}}))")
        cdp.call("Page.reload"); time.sleep(0.4)
        assert cdp.eval("document.getElementById('join-request-note').hidden") is True

        cdp.eval("localStorage.setItem('unisync.photography.joinRequest', JSON.stringify({name:'Ayla', activity:'Campus Photo Walks', savedAt:'2026-11-28T01:00:00Z'}))")
        cdp.call("Page.reload"); time.sleep(0.4)
        jr = cdp.eval("({hidden: document.getElementById('join-request-note').hidden, text: document.getElementById('join-request-note').textContent})")
        print("Join request valid:", jr)
        assert jr == {"hidden": False, "text": "Join request saved · Campus Photo Walks"}

        # 5. Mobile 360px viewport + menu toggle + Escape
        cdp.call("Emulation.setDeviceMetricsOverride", {"width": 360, "height": 780, "deviceScaleFactor": 2, "mobile": True})
        time.sleep(0.2)
        mob = cdp.eval("""(() => {
          const btn = document.getElementById('nav-toggle');
          const nav = document.getElementById('primary-nav');
          const beforeOpen = {btnDisplay: getComputedStyle(btn).display, navDisplay: getComputedStyle(nav).display, exp: btn.getAttribute('aria-expanded'), overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth};
          btn.click();
          const afterOpen = {navDisplay: getComputedStyle(nav).display, exp: btn.getAttribute('aria-expanded'), isOpen: nav.classList.contains('is-open')};
          return {beforeOpen, afterOpen};
        })()""")
        print("Mobile 360px:", json.dumps(mob))
        assert mob["beforeOpen"]["btnDisplay"] in ("flex", "inline-flex")
        assert mob["beforeOpen"]["navDisplay"] == "none"
        assert mob["beforeOpen"]["overflow"] is False
        assert mob["afterOpen"]["navDisplay"] == "block"
        assert mob["afterOpen"]["exp"] == "true"

        cdp.call("Input.dispatchKeyEvent", {"type": "rawKeyDown", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27})
        cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27})
        after_esc = cdp.eval("({exp: document.getElementById('nav-toggle').getAttribute('aria-expanded'), focusedId: document.activeElement?.id})")
        print("Mobile Escape:", after_esc)
        assert after_esc == {"exp": "false", "focusedId": "nav-toggle"}

        # 6. Blocked localStorage resilience
        cdp.call("Page.addScriptToEvaluateOnNewDocument", {"source": "Object.defineProperty(window, 'localStorage', { get() { throw new Error('blocked'); } });"})
        cdp.call("Page.reload"); time.sleep(0.4)
        blocked_res = cdp.eval("""(() => {
          const t = document.getElementById('next-meeting-toggle');
          const init = t.getAttribute('aria-expanded');
          t.click();
          const after = t.getAttribute('aria-expanded');
          return {init, after, line: document.getElementById('meeting-line').textContent};
        })()""")
        print("Blocked localStorage:", blocked_res)
        assert blocked_res == {"init": "true", "after": "false", "line": "Thu, 3 Dec · 4:00–5:30 pm · Main Courtyard"}

        # 7. Countdown state checks ("happening now", "finished") using virtual Date override before load
        cdp2 = CDPClient(ws_url)
        cdp2.call("Page.enable")
        cdp2.call("Runtime.enable")
        # Test "This meeting is happening now" (2026-12-03 16:30 local)
        script_id_now = cdp2.call("Page.addScriptToEvaluateOnNewDocument", {
            "source": "const RealDate = Date; window.Date = class extends RealDate { constructor(...args) { return args.length ? new RealDate(...args) : new RealDate(2026, 11, 3, 16, 30, 0); } };"
        })["identifier"]
        cdp2.call("Page.reload"); time.sleep(0.4)
        now_text = cdp2.eval("document.getElementById('meeting-countdown').textContent")
        print("Countdown during meeting:", now_text)
        assert now_text == "This meeting is happening now"
        cdp2.call("Page.removeScriptToEvaluateOnNewDocument", {"identifier": script_id_now})

        # Test "This meeting has finished" (2026-12-03 18:00 local)
        script_id_done = cdp2.call("Page.addScriptToEvaluateOnNewDocument", {
            "source": "const RealDate = Date; window.Date = class extends RealDate { constructor(...args) { return args.length ? new RealDate(...args) : new RealDate(2026, 11, 3, 18, 0, 0); } };"
        })["identifier"]
        cdp2.call("Page.reload"); time.sleep(0.4)
        done_text = cdp2.eval("document.getElementById('meeting-countdown').textContent")
        print("Countdown after meeting:", done_text)
        assert done_text == "This meeting has finished"
        cdp2.call("Page.removeScriptToEvaluateOnNewDocument", {"identifier": script_id_done})
        cdp2.close()

        cdp.close()
        print("ALL BROWSER CHECKS PASSED")
    finally:
        proc.terminate()
        server.shutdown()


if __name__ == "__main__":
    main()
