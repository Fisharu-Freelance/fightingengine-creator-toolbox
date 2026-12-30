"""Browse mechanics and edit recipe.sheet. Pass a character name, folder or recipe.json.
Use JSON for numbers, booleans, arrays and objects. Text may be unquoted.
Example: python mechanics.py add myfighter power_gauge bars=4 start=1
"""
import argparse
import json
import math
import sys
import tempfile
from pathlib import Path

SHARED = Path(__file__).resolve().parents[1]
TYPES = {"number": (int, float), "integer": (int,), "string": (str,),
         "boolean": (bool,), "object": (dict,), "array": (list,)}


def catalogue():
    entries = {}
    for path in sorted((SHARED / "mechanics").glob("*.json")):
        entry = json.loads(path.read_text(encoding="utf8"))
        entries[entry["id"]] = entry
    return entries


def configured(entry, pairs):
    fields = {s["name"]: s["type"] for s in entry["settings"]}
    block = entry["block"]
    value = entry["defaults"]
    if isinstance(value, dict):
        value = value.copy()
    for pair in pairs:
        key, sep, raw = pair.partition("=")
        if not sep or key not in fields:
            raise ValueError(f"Unknown setting {pair}. Use key=value with {', '.join(fields)}.")
        kind = fields[key]
        try:
            item = json.loads(raw)
        except json.JSONDecodeError:
            item = raw
        if type(item) not in TYPES[kind] or (type(item) is float and not math.isfinite(item)):
            raise ValueError(f"{key} requires a JSON {kind}. See show {entry['id']}.")
        if key == block:
            value = item
        else:
            value[key] = item
    if block == "power" and not 0 <= value["start"] <= value["bars"]:
        raise ValueError("Set start between zero and bars.")
    return value


def recipe_path(character):
    path = Path(character)
    if path.name == "recipe.json":
        return path
    if not path.is_dir() and path.parent == Path("."):
        path = SHARED.parent / "characters" / path
    return path / "recipe.json"


def edit(path, action, entry, pairs, entries):
    if entry["state"] != "recipe setting":
        raise ValueError(entry["reason"])
    original = path.read_bytes()
    recipe = json.loads(original)
    if not isinstance(recipe, dict) or not isinstance(recipe.get("sheet"), dict):
        raise ValueError("Choose a recipe with a sheet object.")
    sheet = recipe["sheet"]
    block = entry["block"]
    if action == "add":
        value = configured(entry, pairs)
        if block in sheet:
            raise ValueError(f"sheet.{block} already exists. Remove it first to replace it.")
        for key in entry["needs"]:
            if not sheet.get(key):
                raise ValueError(f"Set sheet.{key} before adding {entry['id']}.")
        sheet[block] = value
    else:
        if block not in sheet:
            raise ValueError(f"Nothing to remove. sheet.{block} is absent.")
        for other in entries.values():
            if block in other["needs"] and sheet.get(other["block"]):
                raise ValueError(f"Remove {other['id']} first. It needs sheet.{block}.")
        del sheet[block]

    data = json.dumps(recipe, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    backup = path.with_suffix(".json.bak")
    backup.write_bytes(original)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        pending = Path(temp.name)
    try:
        pending.write_bytes(data.encode("utf8"))
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)
    return {"action": action, "block": "sheet." + block, "backup": str(backup)}


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    machine = "--json" in args
    if machine:
        args.remove("--json")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print JSON for any command")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("list")
    commands.add_parser("show").add_argument("id")
    for action in ("add", "remove"):
        command = commands.add_parser(action)
        command.add_argument("character")
        command.add_argument("id")
        if action == "add":
            command.add_argument("settings", nargs="*", metavar="key=value")
    try:
        options = parser.parse_args(args)
    except SystemExit as exc:
        return exc.code
    try:
        entries = catalogue()
        if options.action == "list":
            result = list(entries.values())
            if not machine:
                for entry in result:
                    print(entry["id"], entry["state"], entry["what"], sep="  ")
                return 0
        else:
            if options.id not in entries:
                raise ValueError(f"Unknown mechanic {options.id}. Run mechanics.py list.")
            result = entries[options.id]
            if options.action != "show":
                result = edit(recipe_path(options.character), options.action, result,
                              getattr(options, "settings", []), entries)
    except (ValueError, OSError) as exc:
        problem = dict(id="MECHANIC_ERROR", level="error", where=getattr(options, "character", "catalogue"),
                       what=str(exc), why="The requested operation could not finish.",
                       fix="Check the recipe path and use list or show to check the settings.")
        print(json.dumps([problem]) if machine else str(exc))
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
