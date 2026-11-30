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


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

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
    for rel in ["index.html", "css/theme.css", "js/data.js", "js/shell.js", "js/store.js"]:
        p = ROOT / rel
        assert p.exists() and p.stat().st_size == 0, f"{rel} was modified!"

    server = socketserver.TCPServer(("127.0.0.1", 0), QuietHandler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()

    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    dbg_port = s.getsockname()[1]
    s.close()

    profile_dir = tempfile.mkdtemp(prefix="chrome_join_")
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
        cdp.call("Page.bringToFront")
        cdp.call("Emulation.setDeviceMetricsOverride", {"width": 1280, "height": 800, "deviceScaleFactor": 1, "mobile": False})

        join_url = f"http://127.0.0.1:{port}/pages/photography-join.html"
        cdp.call("Page.navigate", {"url": join_url})
        time.sleep(0.5)

        # State 1: Empty form & JS-built select options
        s1 = cdp.eval("""(() => {
          const sel = document.getElementById('join-activity');
          const activeTab = document.querySelector('.tab-link[aria-current="page"]');
          return {
            h1: document.querySelector('h1')?.textContent,
            subtitle: document.querySelector('.society-tagline')?.textContent,
            activeTab: activeTab?.textContent,
            formHidden: document.getElementById('join-form').hidden,
            savedHidden: document.getElementById('join-saved-card').hidden,
            nameVal: document.getElementById('join-name').value,
            options: Array.from(sel.options).map(o => ({value: o.value, text: o.textContent})),
            overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth
          };
        })()""")
        print("State 1 (start):", json.dumps(s1))
        assert s1["h1"] == "Join"
        assert s1["subtitle"] == "Photography Society"
        assert s1["activeTab"] == "Join"
        assert s1["formHidden"] is False
        assert s1["savedHidden"] is True
        assert s1["nameVal"] == ""
        assert s1["options"] == [
            {"value": "", "text": "Choose one"},
            {"value": "Join photo walks", "text": "Join photo walks"},
            {"value": "Learn camera basics", "text": "Learn camera basics"},
        ]
        assert s1["overflow"] is False

        # State 3a: Submit with whitespace name and no activity -> both errors, focus on name
        cdp.eval("""(() => {
          const name = document.getElementById('join-name');
          name.value = '   ';
          document.querySelector('#join-form button[type="submit"]').click();
        })()""")
        err_both = cdp.eval("""(() => ({
          nameErr: document.getElementById('join-name-error').textContent,
          nameErrHidden: document.getElementById('join-name-error').hidden,
          nameInvalid: document.getElementById('join-name').getAttribute('aria-invalid'),
          actErr: document.getElementById('join-activity-error').textContent,
          actErrHidden: document.getElementById('join-activity-error').hidden,
          actInvalid: document.getElementById('join-activity').getAttribute('aria-invalid'),
          activeId: document.activeElement?.id
        }))()""")
        print("State 3a (both invalid):", err_both)
        assert err_both == {
            "nameErr": "Enter your name.",
            "nameErrHidden": False,
            "nameInvalid": "true",
            "actErr": "Choose one activity.",
            "actErrHidden": False,
            "actInvalid": "true",
            "activeId": "join-name",
        }

        # State 2 & live error clearing on name input, then submit with activity still empty -> focus on select
        cdp.eval("""(() => {
          const name = document.getElementById('join-name');
          name.value = 'Ayla';
          name.dispatchEvent(new Event('input', {bubbles: true}));
        })()""")
        after_name_fix = cdp.eval("""(() => ({
          nameErrHidden: document.getElementById('join-name-error').hidden,
          nameInvalid: document.getElementById('join-name').getAttribute('aria-invalid'),
          actErrHidden: document.getElementById('join-activity-error').hidden
        }))()""")
        print("After fixing name:", after_name_fix)
        assert after_name_fix == {"nameErrHidden": True, "nameInvalid": "false", "actErrHidden": False}

        cdp.eval("""document.querySelector('#join-form button[type="submit"]').click()""")
        err_act_only = cdp.eval("""(() => ({
          nameVal: document.getElementById('join-name').value,
          actErr: document.getElementById('join-activity-error').textContent,
          activeId: document.activeElement?.id
        }))()""")
        print("State 3b (activity invalid):", err_act_only)
        assert err_act_only == {
            "nameVal": "Ayla",
            "actErr": "Choose one activity.",
            "activeId": "join-activity",
        }

        # Length bounds check: 1 char fails, 61 chars fails
        cdp.eval("""(() => {
          const name = document.getElementById('join-name');
          const sel = document.getElementById('join-activity');
          sel.value = 'Join photo walks';
          sel.dispatchEvent(new Event('change', {bubbles: true}));
          name.value = 'A';
          document.querySelector('#join-form button[type="submit"]').click();
        })()""")
        err_short = cdp.eval("({hidden: document.getElementById('join-name-error').hidden, invalid: document.getElementById('join-name').getAttribute('aria-invalid'), actHidden: document.getElementById('join-activity-error').hidden})")
        print("Short name check:", err_short)
        assert err_short == {"hidden": False, "invalid": "true", "actHidden": True}

        cdp.eval("""(() => {
          const name = document.getElementById('join-name');
          name.value = 'X'.repeat(61);
          document.querySelector('#join-form button[type="submit"]').click();
        })()""")
        assert cdp.eval("document.getElementById('join-name-error').hidden") is False

        # State 4: Valid submit trims name, saves JSON, replaces form, focuses heading
        cdp.eval("""(() => {
          const name = document.getElementById('join-name');
          const sel = document.getElementById('join-activity');
          name.value = '  Ayla Malik  ';
          name.dispatchEvent(new Event('input', {bubbles: true}));
          sel.value = 'Join photo walks';
          sel.dispatchEvent(new Event('change', {bubbles: true}));
          document.querySelector('#join-form button[type="submit"]').click();
        })()""")
        s4 = cdp.eval("""(() => ({
          formHidden: document.getElementById('join-form').hidden,
          savedHidden: document.getElementById('join-saved-card').hidden,
          heading: document.getElementById('join-saved-heading').textContent,
          summary: document.getElementById('join-saved-summary').textContent,
          backHref: document.querySelector('#join-saved-card a').getAttribute('href'),
          backText: document.querySelector('#join-saved-card a').textContent,
          activeId: document.activeElement?.id,
          stored: JSON.parse(localStorage.getItem('unisync.photography.joinRequest'))
        }))()""")
        print("State 4 (saved):", json.dumps(s4))
        assert s4["formHidden"] is True
        assert s4["savedHidden"] is False
        assert s4["heading"] == "Join request saved"
        assert s4["summary"] == "Photography Society · Join photo walks"
        assert s4["backHref"] == "photography-about.html"
        assert s4["backText"] == "Back to society"
        assert s4["activeId"] == "join-saved-heading"
        assert s4["stored"]["name"] == "Ayla Malik"
        assert s4["stored"]["activity"] == "Join photo walks"
        assert isinstance(s4["stored"]["savedAt"], str) and len(s4["stored"]["savedAt"]) > 10

        # Reload persistence -> State 4 directly
        cdp.call("Page.reload"); time.sleep(0.4)
        after_reload = cdp.eval("({formHidden: document.getElementById('join-form').hidden, savedHidden: document.getElementById('join-saved-card').hidden, summary: document.getElementById('join-saved-summary').textContent})")
        print("Reload saved state:", after_reload)
        assert after_reload == {
            "formHidden": True,
            "savedHidden": False,
            "summary": "Photography Society · Join photo walks",
        }

        # Cross-page check on About & Events
        cdp.call("Page.navigate", {"url": f"http://127.0.0.1:{port}/pages/photography-about.html"})
        time.sleep(0.4)
        about_note = cdp.eval("document.getElementById('join-request-note').textContent")
        print("About page note:", about_note)
        assert about_note == "Join request saved · Join photo walks"

        cdp.call("Page.navigate", {"url": f"http://127.0.0.1:{port}/pages/photography-events.html"})
        time.sleep(0.4)
        events_btn = cdp.eval("document.getElementById('events-join-btn').textContent")
        print("Events page btn:", events_btn)
        assert events_btn == "View your join request"

        # Corrupted localStorage falls back to State 1
        cdp.call("Page.navigate", {"url": join_url})
        time.sleep(0.3)
        cdp.eval("localStorage.setItem('unisync.photography.joinRequest', '{corrupt')")
        cdp.call("Page.reload"); time.sleep(0.4)
        corrupt_res = cdp.eval("({formHidden: document.getElementById('join-form').hidden, savedHidden: document.getElementById('join-saved-card').hidden})")
        print("Corrupt storage fallback:", corrupt_res)
        assert corrupt_res == {"formHidden": False, "savedHidden": True}

        # Blocked storage on save -> shows friendly storage error, stays on form
        cdp.eval("""(() => {
          localStorage.removeItem('unisync.photography.joinRequest');
          Storage.prototype.setItem = function () { throw new Error('QuotaExceededError'); };
          document.getElementById('join-name').value = 'Ayla';
          document.getElementById('join-activity').value = 'Learn camera basics';
          document.querySelector('#join-form button[type="submit"]').click();
        })()""")
        storage_fail = cdp.eval("({formHidden: document.getElementById('join-form').hidden, savedHidden: document.getElementById('join-saved-card').hidden, errHidden: document.getElementById('join-storage-error').hidden, errText: document.getElementById('join-storage-error').textContent})")
        print("Storage save failure:", storage_fail)
        assert storage_fail["formHidden"] is False
        assert storage_fail["savedHidden"] is True
        assert storage_fail["errHidden"] is False
        assert len(storage_fail["errText"]) > 10

        # Mobile 360px check
        cdp.call("Page.reload"); time.sleep(0.3)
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

        cdp.close()
        print("ALL JOIN PAGE CHECKS PASSED")
    finally:
        proc.terminate()
        server.shutdown()


if __name__ == "__main__":
    main()
