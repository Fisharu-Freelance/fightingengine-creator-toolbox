"""Exercise Studio editing and validate its exported screenpack ZIP."""
import base64
import io
import json
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory, TemporaryFile
from time import monotonic
from zipfile import ZipFile


HARNESS = Path(__file__).with_name("character_select_browser.html").resolve()
STUDIO = "/05_generate/character_select/studio.html"
PAGES = {"/07_test/tools/character_select_browser.html": HARNESS,
         STUDIO: HARNESS.parents[2] / STUDIO.lstrip("/")}
ENGINE = Path(os.environ.get("FE_DIR", Path.home() / "AppData/Local/Programs/FightingEngine/0.1.0"))


def export_base():
    base = ENGINE / "Screenpacks/Default"
    if (base / "screenpack.json").is_file():
        return {p.relative_to(base).as_posix(): p.read_bytes() for p in base.rglob("*") if p.is_file()}
    data = {"screenpack.json": {"format": "fightingengine.screenpack", "version": 1, "name": "Base"},
            "system.json": {"schema": 1, "info": {"localcoord": [1280, 720]}, "screens": {
                "title": {"elements": []}, "select": {"elements": [], "grid": {"x": 0, "y": 0,
                    "columns": 5, "rows": 2, "visible_rows": 2, "cell_width": 81, "cell_height": 81,
                    "cell_spacing": 6, "portrait": [3, 3, 75, 75], "cursors": [{}, {}]}},
                "stage_select": {"elements": []}}}, "fight.json": {"schema": 1}}
    return {name: json.dumps(value).encode() for name, value in data.items()}


def validate_export(data, base, scratch):
    with ZipFile(io.BytesIO(data)) as archive:
        assert archive.testzip() is None
        pack = json.loads(archive.read("screenpack.json"))
        system = json.loads(archive.read("system.json"))
        original = json.loads(base["system.json"].decode("utf-8-sig"))
        assert pack["name"] == system["info"]["name"] == "Studio export check"
        select, stage = (system["screens"][key] for key in ("select", "stage_select"))
        assert select["grid"]["x"] == 416 and select["grid"]["y"] == 520
        assert [(e["side"], e["x"]) for e in select["elements"] if e["type"] == "portrait"] == [(1, 872), (0, 56)]
        assert {"{p1_name}", "{p2_name}"} <= {e.get("text") for e in select["elements"]}
        assert all(e["type"] != "timer" for e in select["elements"])
        images = [e["image"] for e in select["elements"] if "image" in e]
        has_frames = bool(original["screens"]["select"]["grid"].get("cell_image"))
        assert len(images) == 2 + has_frames
        assert all(archive.read(p).startswith(b"\x89PNG\r\n\x1a\n") for p in images)
        if has_frames:
            assert "cell_image" not in select["grid"]
            frame = next(e for e in select["elements"] if e.get("image") and e["x"] == 416 and e["y"] == 520)
            assert (frame["width"], frame["height"], frame["smooth"]) == (429, 168, False)
        assert any(e["type"] == "rect" for e in stage["elements"])
        assert any(e.get("binding") == "stage_preview" for e in stage["elements"])
        assert any(e.get("text") == "{stage}" for e in stage["elements"])
        assert all(system["screens"][key] == value for key, value in original["screens"].items()
                   if key not in ("select", "stage_select"))
        assert all(archive.read(name) == content for name, content in base.items()
                   if name not in ("screenpack.json", "system.json"))
        checker = ENGINE / "Runtime/bin/check_screen_pack.exe"
        if checker.is_file() and (ENGINE / "Screenpacks/Default/screenpack.json").is_file():
            with TemporaryDirectory(dir=scratch) as output:
                archive.extractall(output)
                subprocess.run([str(checker), output], check=True, timeout=30)
        else:
            print("Native screenpack checker not run (FightingEngine installation unavailable).")


class BrowserCheck(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/export-base":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({name: base64.b64encode(data).decode()
                                         for name, data in self.server.base.items()}).encode())
            return
        page = PAGES.get(self.path)
        if not page or not page.is_file():
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(page.read_bytes())

    def do_POST(self):
        size = int(self.headers.get("Content-Length", 0))
        if self.path == "/export-zip" and 0 < size <= 32 * 1024 * 1024:
            self.server.export = self.rfile.read(size)
        elif self.path == "/result" and 0 < size <= 4096:
            self.server.result = self.rfile.read(size).decode("utf-8")
        else:
            self.send_error(400)
            return
        self.send_response(204)
        self.end_headers()

    def log_message(self, *_args):
        pass


def main():
    roots = [Path(os.environ[key]) for key in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA") if key in os.environ]
    candidates = [root / name for root in roots for name in
                  ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe")]
    browser = Path(sys.argv[1]) if len(sys.argv) > 1 else next((p for p in candidates if p.is_file()), None)
    if not browser or not browser.is_file():
        raise SystemExit("Pass the path to a Chrome or Edge executable.")
    scratch = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "hermes/cache/scratch"
    scratch.mkdir(parents=True, exist_ok=True)
    with (TemporaryDirectory(dir=scratch, ignore_cleanup_errors=True) as profile,
          TemporaryFile(dir=scratch) as log,
          ThreadingHTTPServer(("127.0.0.1", 0), BrowserCheck) as server):
        server.timeout = 0.2
        server.result = None
        server.base = export_base()
        server.export = None
        url = f"http://127.0.0.1:{server.server_port}/07_test/tools/character_select_browser.html"
        with subprocess.Popen([str(browser), f"--user-data-dir={profile}", "--headless", "--disable-gpu", "--no-first-run", url],
                              stdout=subprocess.DEVNULL, stderr=log) as process:
            deadline = monotonic() + 20
            try:
                while server.result is None and process.poll() is None and monotonic() < deadline:
                    server.handle_request()
            finally:
                browser_exit = process.poll()
                process.terminate()
        if server.result is None:
            log.seek(0)
            details = log.read().decode("utf-8", errors="replace").strip()
            state = f"browser exited ({browser_exit})" if browser_exit is not None else "20-second timeout"
            raise SystemExit(f"No browser test result ({state}).\n{details}")
        outcome = server.result
        if outcome.startswith("PASS: "):
            validate_export(server.export, server.base, scratch)
    if not outcome.startswith("PASS: "):
        raise SystemExit(outcome)
    print(outcome)


if __name__ == "__main__":
    main()
