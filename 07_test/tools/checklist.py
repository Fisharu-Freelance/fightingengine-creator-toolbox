"""Shows the test checklists and saves every mark at once in characters/<name>/test_results.json.

    pipeline checklist              (or: python checklist.py [port] [--open])  then open http://127.0.0.1:8765/<name>, for example /paul

Open the checklists this way, not by double-clicking the .html: a page opened as a file may lose its marks when it is closed.
Only this computer can reach it. Stop it with Ctrl+C; the marks stay.
"""
import http.server
import json
import os
import re
import sys
import webbrowser

CHARS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "characters")
PORT = next((int(a) for a in sys.argv[1:] if a.isdigit()), 8765)
HOSTS = ("127.0.0.1:%d" % PORT, "localhost:%d" % PORT)


def page(name):
    return os.path.join(CHARS, name, "test_checklist.html")


def results(name):
    return os.path.join(CHARS, name, "test_results.json")


def names():
    return sorted(n for n in os.listdir(CHARS) if os.path.exists(page(n)))


class Handler(http.server.BaseHTTPRequestHandler):
    def send(self, code, text, kind="text/html"):
        data = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def name(self):
        n = self.path.strip("/")
        return n if self.headers.get("Host") in HOSTS and n in names() else None

    def do_GET(self):
        if self.path == "/":
            return self.send(200, "<!DOCTYPE html><title>Checklists</title><h1>Checklists</h1>" + "".join('<p><a href="/%s">%s</a>' % (n, n) for n in names()))
        n = self.name()
        if not n:
            return self.send(404, "no such checklist")
        saved = open(results(n), encoding="utf-8").read() if os.path.exists(results(n)) else "{}"
        html = open(page(n), encoding="utf-8").read()
        self.send(200, html.replace("<script>", "<script>window.SAVED=%s;</script><script>" % saved.replace("<", "\\u003c"), 1))

    def do_POST(self):
        n = self.name()
        origin = self.headers.get("Origin", "")
        if not n or re.sub("^http://", "", origin) not in HOSTS:
            return self.send(403, "refused")
        try:
            marks = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 1000000)))
            assert isinstance(marks, dict)
        except (ValueError, AssertionError):
            return self.send(400, "not valid")
        v = os.path.join(os.path.dirname(CHARS), "VERSION.txt")                # QA package: which build these marks belong to
        if os.path.exists(v):
            marks["_version"] = open(v, encoding="utf-8").readline().strip()
        tmp = results(n) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(marks, f, ensure_ascii=False, indent=1)
        os.replace(tmp, results(n))
        self.send(200, "saved", "text/plain")

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("Checklists: " + "  ".join("http://%s/%s" % (HOSTS[0], n) for n in names()), flush=True)
    server = http.server.HTTPServer(("127.0.0.1", PORT), Handler)
    if "--open" in sys.argv:
        webbrowser.open("http://%s/" % HOSTS[0])
    server.serve_forever()
