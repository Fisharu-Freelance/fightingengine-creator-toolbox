"""Load game adapters and provide a small interface over declarative routes.

Declarative adapters use games/<game>/adapter.json and the existing extraction
planner/runner. They do not print source data or captured command output.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]


def _result(status: str, *, data: Any = None, outputs=None, manual: str = "", problems=None):
    return {
        "status": status,
        "data": data if data is not None else {},
        "outputs": list(outputs or []),
        "manual": manual,
        "problems": list(problems or []),
    }


class Adapter:
    """Interface implemented by a game adapter."""

    def probe(self, source):
        raise NotImplementedError

    def inventory(self, source):
        raise NotImplementedError

    def extract(self, source, out=None):
        raise NotImplementedError

    def normalize(self, out):
        raise NotImplementedError


class DeclarativeAdapter(Adapter):
    """Implement the adapter interface from one game's adapter.json."""

    def __init__(self, game: str, fighter: str | None = None, *, root: Path = ROOT):
        self.game = game
        self.root = Path(root).resolve()
        self.config = json.loads((self.root / "games" / game / "adapter.json").read_text(encoding="utf-8"))
        self.fighter = fighter or next(iter(self.config["codes"]), "")
        route = self.root / "games" / game / "route.json"
        self.route = json.loads(route.read_text(encoding="utf-8")) if route.is_file() else {}

    @property
    def manual(self) -> str:
        return self.config.get("manual") or self.route.get("stop", "No supported extraction route.")

    def _planner(self):
        from _shared.tools import extract
        return extract

    def plan(self, source, out=None):
        return self._planner().plan(self.game, self.fighter, source, out, root=self.root)

    def probe(self, source):
        try:
            from diagnose import diagnose
        except ImportError:
            stage = str(self.root / "01_extract")
            if stage not in sys.path:
                sys.path.insert(0, stage)
            from diagnose import diagnose
        try:
            return _result("ok", data={"diagnosis": diagnose(Path(source))}, manual=self.manual)
        except (OSError, ValueError) as exc:
            return _result("error", manual=self.manual, problems=[str(exc)])

    def inventory(self, source):
        return _result("unsupported", manual="This declarative adapter has no inventory command. " + self.manual)

    def extract(self, source, out=None):
        planned = self.plan(source, out)
        if not planned["commands"]:
            return _result("unsupported", manual=planned.get("manual") or self.manual,
                           problems=planned.get("problems", []))
        if planned["problems"]:
            return _result("error", data=planned, outputs=planned.get("outputs"),
                           manual=planned.get("manual") or self.manual,
                           problems=planned["problems"])
        self._planner().run(planned, root=self.root)
        if planned["problems"]:
            return _result("error", data=planned, outputs=planned.get("outputs"),
                           manual=planned.get("manual") or self.manual,
                           problems=planned["problems"])
        return _result("ok", data=planned, outputs=planned.get("outputs"), manual=planned.get("manual", ""))

    def normalize(self, out):
        folder = Path(out).resolve()
        script = self.root / "01_extract" / "build_manifest.py"
        proc = subprocess.run([sys.executable, str(script), str(folder)], cwd=self.root,
                              capture_output=True, text=True)
        if proc.returncode:
            return _result("error", manual="Run the manifest builder on the exported folder.",
                           problems=[proc.stderr.strip() or proc.stdout.strip()])
        outputs = [str(folder / "manifest.json"), str(folder / "missing.md")]
        return _result("ok", data={"summary": proc.stdout.strip()}, outputs=outputs)


def load_adapter(game: str, fighter: str | None = None, *, root: Path = ROOT) -> DeclarativeAdapter:
    """Load the declarative adapter for *game* and optionally bind *fighter*."""
    if not game or not (root / "games" / game / "adapter.json").is_file():
        raise ValueError("no adapter for " + game)
    return DeclarativeAdapter(game, fighter, root=root)


# Short alias for callers that treat the loader as the module's main API.
load = load_adapter
