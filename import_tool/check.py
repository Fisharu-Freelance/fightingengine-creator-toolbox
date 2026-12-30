"""Read-only fighter check. The full engine minimum remains undocumented."""
import argparse
import json
import math
import ntpath
from pathlib import Path, PureWindowsPath

from PIL import Image


ERRORS = {
    "NAME": ("The name is unsafe.", "It must work as a Windows folder.", "Use letters, digits, spaces, dashes or underscores."),
    "FILES": ("A fighter file is missing or empty.", "The export is incomplete.", "Export the fighter again with both portraits."),
    "DATA": ("Cannot read the expected fields.", "The file or folder is incomplete or unsafe.", "Check the export and use local files without links."),
    "PNG": ("Cannot open the image.", "A complete PNG is required.", "Save the image as PNG."),
    "SIZE": ("The image has the wrong size.", "It must match the listed texture dimensions.", "Resize the PNG to the listed width and height."),
    "DUPLICATE": ("The name is already in use.", "Replacing it could overwrite another fighter.", "Choose another name or explicitly replace a single matching export."),
    "RULE_WINS": ("Invalid round count.", "Wins must be whole numbers.", "Enter 1 through 9."),
    "RULE_TIME": ("Invalid duration.", "Each duration needs at least one second.", "Enter seconds of 1 or more."),
    "RULE_SPAWN": ("Invalid starting distance.", "The tool accepts distances above zero through 10.", "Try 1.5."),
    "THRESHOLD": ("Invalid health thresholds.", "Critical must be below low.", "Use fractions from 0 through 1."),
    "BACKUP": ("No matching backup was found.", "This item has no saved original.", "Check the backup location."),
    "WRITE": ("The change failed.", "A file could not be copied or replaced.", "Close the game and check free space and permissions."),
    "ROLLBACK": ("Recovery was interrupted.", "A previous file could not be moved back.", "Keep the staging folder and recover from the saved backup."),
}


def error(code, where):
    what, why, fix = ERRORS[code]
    return dict(id=code, level="error", where=str(where), what=what, why=why, fix=fix)


def safe_name(name):
    return (isinstance(name, str) and bool(name) and name == name.strip()
            and not (ntpath.isreserved(name) if hasattr(ntpath, 'isreserved')
                     else PureWindowsPath(name).is_reserved())
            and all(c.isalnum() or c in " -_" for c in name))


def number(value):
    return type(value) in (int, float) and abs(value) < math.inf


def read(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError
    return data


def check_tree(path):
    if path.is_symlink() or getattr(path.lstat(), "st_file_attributes", 0) & 1024:
        raise ValueError
    if path.is_dir():
        for child in path.iterdir():
            check_tree(child)
    elif not path.is_file():
        raise ValueError


def png(path, size=None):
    try:
        if path.suffix.lower() != ".png":
            raise ValueError
        with Image.open(path, formats=["PNG"]) as image:
            image.verify()
        with Image.open(path, formats=["PNG"]) as image:
            image.load()
            if size and image.size != size:
                return [error("SIZE", f"{path.name} expected {size[0]} x {size[1]}")]
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return [error("PNG", path.name)]
    return []


FILES = dict(character="fighter.json", combat="character.fedef",
             portrait="portraits/portrait.png", portrait_large="portraits/portrait_large.png")


def fighter(folder, name=None):
    folder = Path(folder)
    name = folder.name if name is None else name
    issues = [] if safe_name(name) else [error("NAME", "fighter")]
    try:
        check_tree(folder)
        for file in FILES.values():
            path = folder / file
            if not path.is_file() or not path.stat().st_size:
                issues.append(error("FILES", file))
            elif file.endswith(".png"):
                issues.extend(png(path))
            elif file.endswith(".json"):
                read(path)
    except (OSError, ValueError, RecursionError):
        issues.append(error("DATA", "fighter folder"))
    return issues


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("folder")
    parser.add_argument("--json", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return exc.code
    issues = fighter(args.folder)
    if args.json:
        print(json.dumps(issues))
    elif not issues:
        print("PASS")
    else:
        for issue in issues:
            print("What happened: {what}\nWhy: {why}\nWhat to try:\n  1. {fix}\n"
                  "Details (for help): {where}, {id}".format(**issue))
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
