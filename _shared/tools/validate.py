"""Check a fighter by name or recipe path without an editor import.

Input, move and clip rules must agree with 05_generate/tools/build_character.py.
Run tests with python -B -m unittest _shared.tools.validate
"""
import argparse
import csv
import difflib
import json
import math
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
KEYS = {
    "recipe": "game name steps vars model rig sheet",
    "model": "name parts skeleton height root_scale clips out weights drop_materials textures materials knuckle_pads keep_bones height_bone",
    "rig": "forward pose roles",
    "sheet": ("project import root_bone moves clips skeleton root_scale health movement fill buttons "
              "throw_break system chains looks motions voice chain_push guard_cancel power supers throws "
              "bombs limits held chain forms costumes anti_air bre effects jumps_2d air_jump blend_frames throw_bone kof"),
    "moves": ("input after cancel name clip frames start end level damage bone from_bone radius reaction "
              "counter air rules boxes flight leap safe shot freeze"),
}
PAD = "u d f b df db uf ub n".split()
BUTTONS = list("1234")


def valid_input(command, aliases):
    for step in command.replace(" ", "").split(","):
        tokens = step.split("+")
        if any(x not in PAD + BUTTONS and x not in aliases for x in tokens):
            return False
    return any(x in BUTTONS or x in aliases for x in tokens)


class Check:
    def __init__(self, root):
        self.root = root
        self.problems = []
        self.clips = {}
        self.complete = True
        self.bones = None

    def issue(self, code, where, what, why, fix, level="error"):
        self.problems.append(dict(id=code, level=level, where=str(where), what=what, why=why, fix=fix))

    def keys(self, block, section):
        for key in block:
            allowed = KEYS[section].split()
            if key not in allowed:
                nearest = difflib.get_close_matches(key, allowed, 1, cutoff=0)[0]
                self.issue("UNKNOWN_KEY", section, f"Unknown key {key!r}", "It will be ignored.",
                           f"Did you mean {nearest!r}?")

    def path(self, value, where, asset=False, folder=False):
        if (not isinstance(value, str) or not value.strip() or "<" in value
                or "path/to/" in value.replace("\\", "/")):
            self.issue("PATH_INVALID", where, f"Missing or placeholder path {value!r}",
                       "The file cannot be located.", "Replace it with your actual path.")
            return
        p = self.root / value
        if not (p.is_file() or folder and p.is_dir()):
            self.issue("PATH_MISSING", where, f"Cannot find {value}", "Checks using this input are skipped.",
                       "Supply the file or correct the path.", "warning" if asset else "error")
            return
        return p

    def read(self, path):
        try:
            return json.loads(path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as exc:
            self.issue("JSON_INVALID", f"{path} line {exc.lineno}", exc.msg,
                       "Cannot read this document.", f"Check column {exc.colno}.")
        except (OSError, UnicodeError) as exc:
            self.issue("READ_FAILED", path, str(exc), "Cannot read this file.", "Provide readable UTF-8 text.")

    def clip_files(self, path):
        if not path:
            self.complete = False
            return
        for file in sorted(path.glob("*.json")) if path.is_dir() else [path]:
            data = self.read(file)
            if not isinstance(data, dict) or "tracks" not in data:
                continue
            name, frames = data.get("name"), data.get("frames")
            if not isinstance(name, str) or not name or type(frames) is not int or frames < 1:
                self.issue("CLIP_INVALID", file, "Invalid clip name or length", "Moves need a named clip.",
                           "Supply a name and a positive integer frame count.")
            else:
                self.clips[name] = frames

    def length(self, name, where):
        if not name or self.complete and name not in self.clips:
            self.issue("CLIP_MISSING", where, f"Unknown clip {name!r}", "No matching animation.",
                       "Use the name inside a clip JSON file.")
        return self.clips.get(name)

    def moves(self, path, aliases):
        states, paths, links = set(), {}, []
        try:
            with path.open(encoding="utf-8-sig", newline="") as stream:
                head = stream.readline()
                stream.seek(0)
                rows = csv.DictReader(stream, delimiter=";" if head.count(";") > head.count(",") else ",", strict=True)
                rows.fieldnames = [x.strip() for x in rows.fieldnames or []]
                self.keys(rows.fieldnames, "moves")
                if not {"input", "clip"}.issubset(rows.fieldnames):
                    self.issue("TABLE_INVALID", path, "Missing columns", "Moves need commands and clips.",
                               "Add input and clip headers.")
                for raw in rows:
                    row = {k: (v or "").strip() for k, v in raw.items() if k}
                    command = row.get("input", "")
                    if command.startswith("#") or not any(row.values()):
                        continue
                    where = f"{path.name} line {rows.line_num}"
                    if None in raw:
                        self.issue("TABLE_INVALID", where, "Extra cells", "Columns may be shifted.",
                                   "Quote cells containing the delimiter.")
                    after = row.get("after", "")
                    rules = row.get("rules", "").lower()
                    air = rules == "air"
                    chain = f"{after} > {command}" if after else command
                    state = air, re.sub("[^a-z0-9]+", "_", chain.lower()).strip("_")
                    if state in states:
                        self.issue("MOVE_DUPLICATE", where, chain, "Two moves share a state.",
                                   "Change input or after.")
                    states.add(state)
                    length, cancel = self.row(row, command, aliases, where)
                    paths[air, chain] = length
                    if after:
                        links.append((where, (air, after), cancel))
        except (csv.Error, OSError, UnicodeError) as exc:
            self.issue("TABLE_INVALID", path, str(exc), "Cannot read the table.", "Check UTF-8 and CSV quoting.")
        for where, key, cancel in links:
            if key not in paths:
                self.issue("AFTER_MISSING", where, f"Missing previous move {key[1]!r}",
                           "Strings need a matching ground or air move.", "Use its full input path separated by >.")
            elif cancel and paths[key] and cancel > paths[key]:
                self.frame_error(where, "cancel", paths[key])

    def frame_error(self, where, field, length):
        self.issue("FRAME_RANGE", where, f"Invalid {field}", "Frames must be in order and within the animation.",
                   f"Use whole frames from 1 to {length or 'the last frame'}.")

    def row(self, row, command, aliases, where):
        auto = command.startswith("auto")
        if not auto and not valid_input(command, aliases):
            self.issue("INPUT_INVALID", where, command, "Unknown input or missing final button.",
                       "Use directions and finish with 1, 2, 3, 4 or a button alias.")
        level = row.get("level", "").lower() or "mid"
        for field, value, choices in [
            ("level", level, "high mid low unblockable any overhead none"),
            ("rules", row.get("rules", "").lower() or "ground", "ground line air"),
        ]:
            if value not in choices.split():
                self.issue("VALUE_INVALID", where, f"Invalid {field} {value!r}", "Unsupported move setting.", choices)
        nums = {}
        for key in "frames start end damage cancel radius".split():
            value = row.get(key, "")
            if not value and (level == "none" or key not in ("start", "end", "damage")):
                continue
            try:
                n = float(value.replace(",", "."))
                if not math.isfinite(n) or key not in ("damage", "radius") and not n.is_integer():
                    raise ValueError
                nums[key] = n
            except ValueError:
                self.issue("NUMBER_INVALID", where, f"Invalid {key} {value!r}", "Missing or invalid number.",
                           "Enter a number. Frame values must be integers.")
        if auto and not (row.get("after") and nums.get("cancel")):
            self.issue("AUTO_INVALID", where, command, "Automatic moves need a trigger.", "Set after and cancel.")
        size = self.length(row.get("clip", ""), where)
        length = nums.get("frames", size)
        start = nums.get("start", 1)
        end = nums.get("end", start)
        if size and length > size:
            self.frame_error(where, "frames", size)
        elif start < 1 or end < start or length is not None and end > length:
            self.frame_error(where, "frames/start/end", length if length and length > 0 else size)
        for field in ("safe", "boxes", "flight", "leap"):
            if row.get(field):
                try:
                    for first, last in ranges(field, row[field]):
                        if first < 1 or first > last or length and last > length:
                            self.frame_error(where, field, length)
                except ValueError:
                    self.issue("VALUE_INVALID", where, f"Invalid {field}", "Cannot parse move details.",
                               "Check frame ranges and numeric components.")
        if nums.get("cancel", 1) < 1:
            self.frame_error(where, "cancel", None)
        for field in ("bone", "from_bone"):
            bone = row.get(field, "")
            if not bone and (field == "from_bone" or level == "none" or row.get("boxes")):
                continue
            if not bone or self.bones is not None and bone not in self.bones:
                self.issue("BONE_MISSING", where, f"Unknown {field} {bone!r}", "Hit cannot attach to the model.",
                           "Use a name from the skeleton.")
        return length, nums.get("cancel")

    def run(self, path):
        recipe = self.read(path)
        if not isinstance(recipe, dict):
            if not self.problems:
                self.invalid("recipe")
            return
        self.keys(recipe, "recipe")
        for field in ("game", "name"):
            if not isinstance(recipe.get(field), str) or not recipe[field]:
                self.invalid(field)
        if "steps" in recipe:
            self.path(recipe["steps"], "steps")
        for section in ("model", "rig", "sheet"):
            block = recipe.get(section)
            if not isinstance(block, dict):
                self.invalid(section)
                continue
            self.keys(block, section)
            if section == "rig":
                continue
            skeleton = self.path(block.get("skeleton"), section + ".skeleton", True)
            if section == "sheet" and skeleton:
                data = self.read(skeleton)
                if isinstance(data, list) and all(isinstance(b, dict) and isinstance(b.get("name"), str) for b in data):
                    self.bones = {b["name"] for b in data}
                else:
                    self.invalid("sheet.skeleton")
            for key in (["parts", "clips"] if section == "model" else ["clips"]):
                values = block.get(key)
                if not isinstance(values, list) or not values:
                    self.invalid(section + "." + key)
                    self.complete = False
                    continue
                for i, value in enumerate(values):
                    p = self.path(value, f"{section}.{key}[{i}]", True, key == "clips")
                    if section == "sheet":
                        self.clip_files(p)
        sheet = recipe.get("sheet")
        if not isinstance(sheet, dict):
            return
        for key in ("project", "import"):
            if not isinstance(sheet.get(key), str) or not sheet[key]:
                self.invalid("sheet." + key)
        if sheet.get("fill", "paul") not in ("paul", "fightman"):
            self.invalid("sheet.fill (paul or fightman)")
        aliases = sheet.get("buttons", {})
        if not isinstance(aliases, dict) or any(not k or k in PAD + BUTTONS or v not in BUTTONS for k, v in aliases.items()):
            self.invalid("sheet.buttons (new names for 1, 2, 3 or 4)")
            aliases = {}
        if sheet.get("system"):
            self.path(sheet["system"], "sheet.system")
        else:
            table = self.path(sheet.get("moves"), "sheet.moves")
            if table:
                self.moves(table, aliases)
        movement = sheet.get("movement", {})
        if not isinstance(movement, dict):
            self.invalid("sheet.movement")
            return
        for state, value in movement.items():
            where = "sheet.movement." + state
            if not isinstance(value, list) or len(value) != 2 or not isinstance(value[0], str):
                self.invalid(where + " ([clip, frames])")
                continue
            size = self.length(value[0], where)
            if type(value[1]) is not int or value[1] < 1 or size and value[1] > size:
                self.frame_error(where, "movement length", size)

    def invalid(self, field):
        self.issue("RECIPE_INVALID", field, "Missing or invalid value", "The recipe cannot be used as written.",
                   "Follow the structure in characters/_template/recipe.json.")


def ranges(field, value):
    """Check numeric components and yield explicit frame intervals."""
    def interval(text):
        first, _, last = text.partition("-")
        return int(first), int(last or first)

    def vector(text, count):
        parts = text.split()
        if len(parts) != count or not all(math.isfinite(float(x)) for x in parts):
            raise ValueError

    if field == "safe":
        yield interval(value)
    elif field == "leap":
        vector(value, 3)
    elif field == "boxes":
        for hit in value.split("|"):
            frames, damage, boxes = hit.split(":")
            yield interval(frames)
            vector(damage, 1)
            for box in boxes.split("+"):
                vector(box, 4)
    else:
        for hit in value.split(";"):
            speeds, _, frames = hit.partition("@")
            if frames:
                yield interval(frames)
            for speed in speeds.split("|"):
                if speed.strip() != "-":
                    vector(speed, 2)


def validate(target):
    path = Path(target)
    if not path.suffix and len(path.parts) == 1:
        path = ROOT / "characters" / path / "recipe.json"
    path = path.absolute()
    root = path.parents[2] if path.parent.parent.name == "characters" else path.parent
    check = Check(root)
    check.run(path)
    return check.problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target")
    parser.add_argument("--json", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return exc.code
    problems = validate(args.target)
    if args.json:
        print(json.dumps(problems))
    else:
        for p in problems:
            print("{level} {id} {where}: {what}. {why} {fix}".format(**p))
        print(f"{len(problems)} problems")
    return int(bool(problems))


class ValidatorTests(unittest.TestCase):
    def setUp(self):
        from tempfile import TemporaryDirectory
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = self.root / "recipe.json"
        self.table = self.root / "moves.csv"
        self.clip = self.root / "jab.json"
        self.clip.write_text('{"tracks": [], "name": "jab", "frames": 8}')
        (self.root / "bones.json").write_text('[{"name":"hand"}]')
        assets = dict(skeleton="bones.json", clips=["jab.json"])
        self.recipe = dict(game="sample", name="Demo", rig={}, model=dict(assets, parts=["body.glb"]),
                           sheet=dict(assets, project="Demo", moves="moves.csv", buttons={"P": "1"},
                                      movement={"idle": ["jab", 8]}, **{"import": "Demo-import"}))
        (self.root / "body.glb").touch()
        self.header = "input,clip,start,end,damage,bone,after,level,cancel\n"
        self.table.write_text(self.header + '"d,df,f+P",jab,1,8,5,hand,,,\n')

    def check_ids(self, *expected):
        self.path.write_text(json.dumps(self.recipe))
        problems = validate(self.path)
        self.assertEqual({p["id"] for p in problems}, set(expected), problems)
        for p in problems:
            self.assertEqual(set(p), set("id level where what why fix".split()))
        return problems

    def test_valid(self):
        self.check_ids()

    def test_documents(self):
        self.assertEqual(validate(self.path)[0]["id"], "READ_FAILED")
        self.path.write_text("{\n!")
        problem, = validate(self.path)
        self.assertEqual(problem["id"], "JSON_INVALID")
        self.assertIn("line 2", problem["where"])
        del self.recipe["rig"]
        self.recipe["shete"] = {}
        problems = self.check_ids("UNKNOWN_KEY", "RECIPE_INVALID")
        self.assertIn("sheet", problems[0]["fix"])

    def test_paths(self):
        self.recipe["model"]["parts"] = ["C:/path/to/body.glb", "absent.glb"]
        problems = self.check_ids("PATH_INVALID", "PATH_MISSING")
        self.assertEqual([p["level"] for p in problems], ["error", "warning"])

    def test_animation(self):
        self.recipe["sheet"]["movement"] = {"idle": ["missing", 5], "walk": ["jab", 9]}
        self.check_ids("CLIP_MISSING", "FRAME_RANGE")
        self.clip.write_text('{"tracks": [], "frames": 0}')
        self.check_ids("CLIP_INVALID", "CLIP_MISSING")

    def test_rows(self):
        self.table.write_text("input\n")
        self.check_ids("TABLE_INVALID")
        self.table.write_text(self.header + "d,jab,1,9,foo,arm,,bad,\n"
                              "auto,jab,1,2,3,hand,,,\n2,no,1,2,3,hand,3,,2\n"
                              "2,jab,1,2,3,hand,3,,2\n")
        self.check_ids("INPUT_INVALID", "FRAME_RANGE", "NUMBER_INVALID", "BONE_MISSING",
                       "VALUE_INVALID", "AUTO_INVALID", "CLIP_MISSING", "AFTER_MISSING", "MOVE_DUPLICATE")

    def test_strings(self):
        self.table.write_text(self.header + "3,jab,1,2,4,hand,1 > 2,,8\n"
                              "1,jab,1,2,4,hand,,,\n2,jab,1,2,4,hand,1,,9\n")
        self.check_ids("FRAME_RANGE")


if __name__ == "__main__":
    raise SystemExit(main())
