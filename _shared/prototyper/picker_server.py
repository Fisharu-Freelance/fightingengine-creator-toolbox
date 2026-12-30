"""Serve the local prototype picker. Usage: python picker_server.py WORK [PORT]."""

import json
import os
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from clip_index import read_json
from suggest import suggest
from tune import problems, warnings


def reject_constant(value):
    raise ValueError(value)


class Picker(BaseHTTPRequestHandler):
    def parse_request(self):
        if not super().parse_request():
            return False
        hosts = self.server.hosts
        if (self.headers.get_all("Host") not in [[h] for h in hosts] or
                self.command == "POST" and
                self.headers.get_all("Origin") not in [["http://" + h] for h in hosts]):
            self.send_error(403)
            return False
        if self.command not in ("GET", "POST"):
            self.send_error(404)
            return False
        return True

    def reply(self, data, status=200, mime="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlsplit(self.path)
        s = self.server
        if url.path == "/api/data":
            query = parse_qs(url.query, keep_blank_values=True)
            names = query.get("name", [])
            styles = query.get("style", ["all_round"])
            if (len(names) > 1 or names and not re.fullmatch(r"[a-z][a-z0-9_]{0,39}", names[0])
                    or len(styles) != 1 or styles[0] not in s.slots["style_shift"]):
                return self.send_error(400)
            saved = None
            if names:
                path = s.work / names[0] / "prototype.json"
                if path.resolve() == path and path.is_file():
                    saved = read_json(path)
            return self.reply(dict(slots=s.slots, clips=s.clips, saved=saved,
                                   suggestions=suggest(s.clips, s.slots, styles[0])))
        try:
            if url.path == "/":
                return self.reply((HERE / "picker.html").read_bytes(), mime="text/html; charset=utf-8")
            if url.path.startswith("/pictures/"):
                relative = unquote(url.path[len("/pictures/"):])
                root = s.work / "pictures"
                if ":" not in relative and not relative.startswith(("/", "\\")):
                    path = (root / relative).resolve()
                    if root in path.parents and path.suffix == ".webp" and path.is_file():
                        return self.reply(path.read_bytes(), mime="image/webp")
        except (OSError, ValueError, RuntimeError):
            pass
        self.send_error(404)

    def do_POST(self):
        route = urlsplit(self.path).path
        if route not in ("/api/warn", "/api/save"):
            return self.send_error(404)
        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) != 1 or not re.fullmatch("[0-9]+", lengths[0]) or "Transfer-Encoding" in self.headers:
            return self.send_error(400)
        digits = lengths[0].lstrip("0") or "0"
        if len(digits) > 7 or int(digits) > 1_000_000:
            return self.send_error(413)
        s = self.server
        try:
            raw = self.rfile.read(int(digits))
            if len(raw) != int(digits):
                return self.send_error(400)
            body = json.loads(raw.decode("utf-8"), parse_constant=reject_constant)
            if route == "/api/warn":
                slot = s.slot_ids[body["slot"]]
                clip = s.clip_ids[body["clip"]]
                if not isinstance(body["tune"], dict):
                    return self.send_error(400)
                return self.reply({"warnings": warnings(slot, clip, body["tune"])})
        except (ValueError, KeyError, TypeError, RecursionError):
            return self.send_error(400)

        errors = problems(body, s.clips, s.slots)
        if errors:
            return self.reply({"problems": errors}, 400)
        path = s.work / body["name"] / "prototype.json"
        tmp = path.with_suffix(".json.tmp")
        try:
            with s.save_lock:
                if path.resolve() != path or tmp.resolve() != tmp:
                    return self.send_error(403)
                path.parent.mkdir(exist_ok=True)
                tmp.write_bytes(raw)
                os.replace(tmp, path)
        except OSError:
            return self.send_error(500)
        self.reply({"saved": str(path)})


if __name__ == "__main__":
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8766
    with ThreadingHTTPServer(("127.0.0.1", port), Picker) as server:
        server.work = Path(sys.argv[1]).resolve()
        server.slots = read_json(HERE / "slots.json")
        server.clips = read_json(server.work / "clips.json")["clips"]
        server.slot_ids = {slot["id"]: slot for slot in server.slots["slots"]}
        server.clip_ids = {clip["id"]: clip for clip in server.clips}
        server.save_lock = threading.Lock()
        server.hosts = [f"{host}:{server.server_port}" for host in ("127.0.0.1", "localhost")]
        print("http://" + server.hosts[0], flush=True)
        server.serve_forever()