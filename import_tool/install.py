"""Operations return a list of problems. Empty means success.

Use Importer(game_folder, external_state_folder). For example:
    tool.add(folder, game="Example")
    tool.rules(2, ready=1, intro=3, result=5, time_limit=60, spawn=1.5)
    tool.images("health", png_folder)
    tool.thresholds(low=.3, critical=.1)
    tool.restore("health")
    tool.restore("fighter:Example")
    tool.undo()  # restore everything in the latest transaction

Custom pack selection and additional fighter dependencies remain unverified.
The threshold and spawn bounds are tool policy. No installed game was inspected.
"""
from datetime import datetime, timezone
from functools import wraps
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

from .check import FILES, check_tree, error, fighter, number, png, read, safe_name


CUSTOM = "Screenpacks/Custom"
DEFAULT = "Screenpacks/Default"
GROUPS = {"health": ("health", "lost", "empty"),
          "gauge": ("gauge", "gauge-fill"),
          "combo": ("callout_counter", "callout_punish")}
TIMES = ("ready", "intro", "result", "time_limit")


def save(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf8")


def copy(src, dst):
    check_tree(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        shutil.copytree(src, dst)
    else:
        shutil.copy2(src, dst)


def operation(fn):
    @wraps(fn)
    def run(self, *args, **kwargs):
        try:
            issues = fn(self, *args, **kwargs)
        except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError, RecursionError):
            issues = [error("DATA", fn.__name__)]
        try:
            log = self.state / "logs/import.log"
            log.parent.mkdir(parents=True, exist_ok=True)
            with log.open("a", encoding="utf8") as stream:
                print(datetime.now(timezone.utc), fn.__name__,
                      ",".join(i["id"] for i in issues) or "OK", file=stream)
        except OSError:
            pass  # A log failure cannot change the transaction outcome.
        return issues
    return run


def texture(fight, key):
    spec = fight["textures"][key]
    file = spec["file"]
    if not file.lower().endswith(".png") or not safe_name(file[:-4]):
        raise ValueError
    size = spec["width"], spec["height"]
    if any(type(i) is not int or i <= 0 for i in size):
        raise ValueError
    return file, size


class Importer:
    def __init__(self, root, state=Path(__file__).parent):
        self.root = Path(root).resolve(strict=True)
        self.state = Path(state).resolve()
        if self.state.is_relative_to(self.root):
            raise ValueError("Keep backups outside the game folder.")
        self.identity = hashlib.sha256(os.fsencode(self.root)).hexdigest()
        self.backups = self.state / "backups"

    def _path(self, rel):
        path = self.root / rel
        if path.resolve() != path or not path.is_relative_to(self.root) or path.is_symlink():
            raise ValueError
        return path

    def _history(self, item=None):
        for directory in sorted(self.backups.glob("*"), reverse=True):
            manifest = directory / "manifest.json"
            if manifest.is_file():
                data = read(manifest)
                if data["root"] == self.identity and (item is None or data["item"] == item):
                    yield directory, data

    def _commit(self, item, changes):
        # Each value is a source path, JSON object, staging callback or deletion.
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        backup = self.backups / stamp
        temp = Path(tempfile.mkdtemp(dir=self.root))
        old = temp / "old"
        new = temp / "new"
        moved = []
        installed = []
        manifest = backup / "manifest.json"
        try:
            backup.mkdir(parents=True)
            for rel, value in changes.items():
                target = self._path(rel)
                if not target.parent.is_dir():
                    raise ValueError
                if target.exists():
                    copy(target, backup / rel)
                stage = new / rel
                stage.parent.mkdir(parents=True, exist_ok=True)
                if callable(value):
                    value(stage)
                elif isinstance(value, dict):
                    save(stage, value)
                elif value is not None:
                    copy(value, stage)
            save(manifest, dict(item=item, root=self.identity, paths=list(changes),
                                existed=[r for r in changes if (backup / r).exists()]))
            for rel, value in changes.items():
                target = self._path(rel)
                if target.exists():
                    (old / rel).parent.mkdir(parents=True, exist_ok=True)
                    os.replace(target, old / rel)
                    moved.append(rel)
                if value is not None:
                    os.replace(new / rel, target)
                    installed.append(rel)
        except Exception:
            try:
                for rel in reversed(installed):
                    os.replace(self.root / rel, new / rel)
                for rel in reversed(moved):
                    os.replace(old / rel, self.root / rel)
                manifest.unlink(missing_ok=True)
            except OSError:
                return [error("ROLLBACK", "backup")]
            shutil.rmtree(temp, ignore_errors=True)
            return [error("WRITE", "game folder")]
        shutil.rmtree(temp, ignore_errors=True)
        return []

    @operation
    def undo(self):
        latest = next(self._history(), None)
        if not latest:
            return [error("BACKUP", "last change")]
        directory, data = latest
        changes = {}
        for rel in data["paths"]:
            if rel not in ("scene.json", "roster.json", CUSTOM):
                if not rel.startswith("Characters/") or not safe_name(rel[11:]):
                    raise ValueError
            changes[rel] = directory / rel if rel in data["existed"] else None
        return self._commit("undo", changes)

    def _roster(self, name):
        roster = read(self._path("roster.json"))
        matches = [i for i, row in enumerate(roster["fighters"])
                   if row["name"].casefold() == name.casefold()]
        return roster, matches

    @operation
    def add(self, folder, game, name=None, replace=False):
        folder = Path(folder).resolve()
        name = folder.name if name is None else name
        issues = fighter(folder, name)
        if issues:
            return issues
        if self.root.is_relative_to(folder) or self.state.is_relative_to(folder):
            raise ValueError
        roster, matches = self._roster(name)
        rel = "Characters/" + name
        rows = roster["fighters"]
        entry = {k: rel + "/" + v for k, v in FILES.items()}
        if matches or self._path(rel).exists():
            if (not replace or len(matches) != 1 or
                    rows[matches[0]]["character"] != entry["character"]):
                return [error("DUPLICATE", "roster.json")]
            rows[matches[0]].update(entry, name=name, game=game)
        else:
            rows.append(dict(entry, name=name, game=game))
        return self._commit("fighter:" + name, {rel: folder, "roster.json": roster})

    @operation
    def remove(self, name):
        if not safe_name(name):
            return [error("NAME", "fighter")]
        roster, matches = self._roster(name)
        rel = "Characters/" + name
        if len(matches) != 1 or roster["fighters"][matches[0]]["character"] != rel + "/fighter.json":
            return [error("DATA", "roster.json")]
        roster["fighters"].pop(matches[0])
        return self._commit("fighter:" + name, {"roster.json": roster, rel: None})

    @operation
    def rules(self, wins, ready, intro, result, time_limit, spawn):
        issues = []
        rounds = {"wins_required": wins}
        if type(wins) is not int or not 1 <= wins <= 9:
            issues.append(error("RULE_WINS", "wins"))
        for key, seconds in zip(TIMES, (ready, intro, result, time_limit)):
            if not number(seconds) or seconds < 1 or not number(seconds * 60):
                issues.append(error("RULE_TIME", key))
            else:
                rounds[key + "_frames"] = round(seconds * 60)
        if not number(spawn) or not 0 < spawn <= 10:
            issues.append(error("RULE_SPAWN", "spawn"))
        if issues:
            return issues
        roster = read(self._path("roster.json"))
        scene = read(self._path("scene.json"))
        roster["match"]["rounds"].update(rounds)
        scene["rounds"].update(rounds)
        roster["match"]["spawn_distance"] = spawn
        left, right = scene["actors"]
        for actor, x in ((left, -spawn / 2), (right, spawn / 2)):
            position = actor["position"]
            position["x" if isinstance(position, dict) else 0] = x
        return self._commit("rules", {"roster.json": roster, "scene.json": scene})

    def _pack(self, item, folder=None, damage=None):
        custom = self._path(CUSTOM)
        stock = self._path(DEFAULT)
        base = custom if custom.exists() else stock
        check_tree(base)
        fight = read(base / "fight.json")
        changes = {}
        issues = []
        if damage is not None:
            fight["damage"].update(damage)
        else:
            for key in GROUPS[item]:
                file, size = texture(fight, key)
                source = Path(folder) / file
                issues.extend(png(source, size))
                changes[file] = source
        if issues:
            return issues

        def build(stage):
            copy(base, stage)
            if base == stock:
                pack = read(stage / "screenpack.json")
                system = read(stage / "system.json")
                pack["name"] = system["info"]["name"] = "Custom"
                save(stage / "screenpack.json", pack)
                save(stage / "system.json", system)
            if damage is not None:
                save(stage / "fight.json", fight)
            for file, source in changes.items():
                copy(source, stage / file)

        return self._commit(item, {CUSTOM: build})

    @operation
    def images(self, group, folder):
        return self._pack(group, folder=folder)

    @operation
    def thresholds(self, low, critical):
        if not (number(low) and number(critical) and 0 <= critical < low <= 1):
            return [error("THRESHOLD", "damage")]
        return self._pack("thresholds", damage=dict(low=low, critical=critical))

    @operation
    def restore(self, item):
        """Remove a customization while preserving other panels' changes."""
        if item in GROUPS:
            return self._pack(item, folder=self._path(DEFAULT))
        if item == "thresholds":
            damage = read(self._path(DEFAULT + "/fight.json"))["damage"]
            return self._pack(item, damage={k: damage[k] for k in ("low", "critical")})
        history = list(self._history(item))
        if not history:
            return [error("BACKUP", "original")]
        directory, data = history[-1]
        original = read(directory / "roster.json")
        if item == "rules":
            roster = read(self._path("roster.json"))
            for key in ("rounds", "spawn_distance"):
                roster["match"][key] = original["match"][key]
            scene = read(self._path("scene.json"))
            before = read(directory / "scene.json")
            scene["rounds"] = before["rounds"]
            for actor, previous in zip(scene["actors"], before["actors"]):
                actor["position"] = previous["position"]
            return self._commit(item, {"roster.json": roster, "scene.json": scene})
        name = item.removeprefix("fighter:")
        if not item.startswith("fighter:") or not safe_name(name):
            raise ValueError
        roster, matches = self._roster(name)
        if len(matches) > 1:
            raise ValueError
        if matches:
            roster["fighters"].pop(matches[0])
        for index, row in enumerate(original["fighters"]):
            if row["name"] == name:
                roster["fighters"].insert(index, row)
        rel = "Characters/" + name
        source = directory / rel if rel in data["existed"] else None
        return self._commit(item, {rel: source, "roster.json": roster})
