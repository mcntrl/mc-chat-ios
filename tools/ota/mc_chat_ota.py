#!/usr/bin/env python3
"""Mission Control Chat iOS OTA server (MIS-294; same shape as Capsule's capsule_ota.py).

Serves OTA_DIR on 127.0.0.1:18109 under /mc-chat-ios/. `tailscale serve --bg --set-path=/mc-chat-ios
http://127.0.0.1:18109/mc-chat-ios` maps https://missionserver.tail2dabe4.ts.net/mc-chat-ios here, tailnet only
(never Funnel): iOS needs an HTTPS URL with a real certificate for itms-services installs.
tools/ota/publish_ota.py fills OTA_DIR. Only the files publish_ota writes are ever served.
"""
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

OTA_DIR = Path(os.environ.get("MC_CHAT_OTA_DIR", Path.home() / ".local/share/mc-chat-ios/ota"))
PREFIX = "/mc-chat-ios"
PORT = int(os.environ.get("MC_CHAT_OTA_PORT", "18109"))
ALLOWED = {"index.html", "manifest.plist", "MCChat.ipa", "icon-57.png", "icon-512.png", "build.json"}
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".plist": "application/xml",
    ".ipa": "application/octet-stream",
    ".png": "image/png",
    ".json": "application/json",
}


class Handler(SimpleHTTPRequestHandler):
    server_version = "MCChatOTA/1"
    sys_version = ""

    def _resolve(self):
        path = self.path.split("?", 1)[0].split("#", 1)[0]
        if path in (PREFIX, PREFIX + "/", "/"):
            return "index.html"
        if path.startswith(PREFIX + "/"):
            path = path[len(PREFIX) + 1:]
        else:
            path = path.lstrip("/")
        return path if path in ALLOWED else None

    def _send(self, head_only):
        name = self._resolve()
        f = OTA_DIR / name if name else None
        if not f or not f.is_file():
            self.send_error(404)
            return
        data = f.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", TYPES.get(f.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if not head_only:
            self.wfile.write(data)

    def do_GET(self):
        self._send(False)

    def do_HEAD(self):
        self._send(True)

    def log_message(self, format, *args):  # noqa: A002
        who = self.headers.get("Tailscale-User-Login", "-") if self.headers else "-"
        ua = (self.headers.get("User-Agent", "-") if self.headers else "-")[:120]
        print("%s [%s] [%s] %s" % (self.address_string(), who, ua, format % args), flush=True)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
