"""Preview extraction commands, or execute them with --run.

Set ENGINE_PYTHON or BLENDER_PYTHON to the corresponding python executable.
--out is the extractor's output argument (parent for Fighter Maker and BRE).
Run embedded checks with python -m unittest _shared.tools.extract
"""
import argparse
from contextlib import contextmanager, ExitStack
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


def problem(kind, where, what, why, fix):
    return dict(id=kind, level="error", where=str(where), what=what, why=why, fix=fix)


def plan(game, fighter, source, out=None, root=ROOT):
    data = json.loads((root / "games" / game / "adapter.json").read_text(encoding="utf8"))
    result = dict(commands=[], outputs=[], manual=data["manual"], problems=[])
    if not data["commands"]:
        return result
    codes = data["codes"]
    names = {v.lower(): k for k, v in codes.items()}
    name = names.get(fighter.lower(), fighter.lower().replace("-", "_"))
    code = codes.get(name)
    if not code:
        if game == "fighter_maker" and re.fullmatch(r"\w+=\w+", name, re.ASCII):
            code, name = name.upper(), name.replace("=", "_")
        elif game == "kof_maximum_impact" and re.fullmatch("[a-z]{2}", name):
            code = name
        elif game == "mugen" and re.fullmatch("[a-z0-9_]+", name):
            code = name
        else:
            result["problems"].append(problem("FIGHTER", fighter, "Unknown fighter.",
                data["inputs"], "Choose from " + ", ".join(codes.values())))
            return result
    raw = root / "01_extract" / "raw" / game
    if game not in ("fighter_maker", "bloody_roar_extreme"):
        raw /= name
    out = Path(out).resolve() if out else raw
    source = Path(source).resolve()
    env = data["python"].upper() + "_PYTHON"
    python = os.environ.get(env, sys.executable if env == "ENGINE_PYTHON" else "{BLENDER_PYTHON}")
    values = dict(python=python, source=source, out=out, fighter=name, code=code)
    errors = result["problems"]
    if "extensions" in data:
        found = {p.suffix.lower() for p in source.iterdir() if p.is_file()} if source.is_dir() else set()
        for ext in data["extensions"]:
            if "." + ext not in found:
                errors.append(problem("INPUT", source, f"Missing .{ext} file.", data["inputs"],
                                      "Point --source at the complete character folder."))
    elif not source.is_file():
        errors.append(problem("INPUT", source, "Missing image.", data["inputs"], "Check --source."))
    for template in data["commands"]:
        cmd = [arg.format(**values) for arg in template]
        if not (root / cmd[1]).is_file():
            errors.append(problem("TOOL", cmd[1], "Missing tool.", "Required for extraction.",
                                  "Restore the tool from the repository."))
        result["commands"].append(cmd)
    pieces = data.get("pieces", {}).get(code)
    if pieces:
        result["commands"][0].extend(["--pieces", pieces])
    result["outputs"] = [s.format(**values) for s in data["outputs"]]
    result.update(out=str(out), default=str(raw), interpreter=env)
    return result


@contextmanager
def preserve(path):
    # Keep the recovery copy if restoration itself fails.
    if not path.is_file():
        yield
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        backup = Path(tmp.name)
    os.replace(path, backup)
    try:
        yield
    finally:
        os.replace(backup, path)


def execute(cmd, root, out, default):
    def invoke(args):
        return subprocess.run(args, cwd=root, capture_output=True)

    if Path(cmd[1]).name != "pj_table.py":
        return invoke(cmd)
    char = Path("characters") / cmd[2]
    (root / char).mkdir(parents=True, exist_ok=True)
    if out == default:
        return invoke(cmd)

    # pj_table locates raw files and characters relative to its script.
    with tempfile.TemporaryDirectory() as folder:
        stage = Path(folder)
        script = stage / cmd[1]
        script.parent.mkdir(parents=True)
        shutil.copy2(root / cmd[1], script)
        raw = stage / default.relative_to(root)
        raw.mkdir(parents=True)
        for item in out.glob("*.json"):
            shutil.copy2(item, raw)
        if (out / "clips").is_dir():
            shutil.copytree(out / "clips", raw / "clips")
        (stage / char).mkdir(parents=True)
        if (root / char / "strings.csv").is_file():
            shutil.copy2(root / char / "strings.csv", stage / char)
        proc = invoke([cmd[0], str(script), cmd[2]])
        if not proc.returncode:
            if (raw / "clips_moves").is_dir():
                shutil.copytree(raw / "clips_moves", out / "clips_moves", dirs_exist_ok=True)
            if (stage / char / "moves.csv").is_file():
                shutil.copy2(stage / char / "moves.csv", root / char)
        return proc


def run(result, root=ROOT):
    errors = result["problems"]
    commands = result["commands"]
    if errors or not commands:
        return
    if not shutil.which(commands[0][0]):
        errors.append(problem("PYTHON", commands[0][0], "Python not found.", "Required to run tools.",
                              "Set " + result["interpreter"] + " to the Python executable."))
        return
    out = Path(result["out"])
    out.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        for item in result["outputs"]:
            path = root / item
            if path.name == "moves.csv":
                stack.enter_context(preserve(path))
        for cmd in commands:
            proc = execute(cmd, root, out, Path(result["default"]))
            if proc.returncode:
                errors.append(problem("COMMAND", cmd[1], f"Stopped with exit code {proc.returncode}.",
                                      "Extraction failed.", "Check the image, fighter and Python packages."))
                return
        for item in result["outputs"]:
            path = root / item
            ok = path.is_dir() and any(path.iterdir()) if item.endswith("/") else path.is_file()
            if not ok:
                errors.append(problem("OUTPUT", item, "Missing output.", "Expected after extraction.",
                                      "Check the tool summary and source version."))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", choices=sorted(p.parent.name for p in ROOT.glob("games/*/adapter.json")))
    parser.add_argument("fighter")
    parser.add_argument("--source", required=True)
    parser.add_argument("--out")
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--json", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return exc.code
    result = dict(commands=[], problems=[], manual="")
    try:
        adapter = None
        adapter_file = ROOT / "games" / args.game / "adapter.json"
        if adapter_file.is_file():
            tools = str(ROOT / "01_extract" / "tools")
            if tools not in sys.path:
                sys.path.insert(0, tools)
            try:
                from adapter import load_adapter
                adapter = load_adapter(args.game, args.fighter, root=ROOT)
            except ImportError:
                # A copied standalone CLI still supports the legacy planner.
                adapter = None
        if adapter is None:
            result = plan(args.game, args.fighter, args.source, args.out)
            if args.run:
                run(result)
        else:
            result = adapter.plan(args.source, args.out)
            if args.run:
                executed = adapter.extract(args.source, args.out)
                result = executed.get("data") or result
    except (OSError, ValueError) as exc:
        result["problems"].append(problem("EXTRACT", args.game, str(exc), "Cannot finish extraction.",
                                          "Check paths, permissions and adapter settings."))
    if args.json:
        print(json.dumps(result))
    else:
        for cmd in result["commands"]:
            print(subprocess.list2cmdline(cmd))
        print(result["manual"])
        for error in result["problems"]:
            print("{where}: {what} {why} {fix}".format(**error))
    return int(bool(result["problems"]))


class AdapterTests(unittest.TestCase):
    def test_tools_and_inputs(self):
        for game in ("bloody_roar_extreme", "fighter_maker", "kof_maximum_impact",
                     "mugen", "project_justice", "street_fighter_ex2_plus", "tekken8"):
            adapter = ROOT / "games" / game / "adapter.json"
            data = json.loads(adapter.read_text())
            for cmd in data["commands"]:
                self.assertTrue((ROOT / cmd[1]).is_file(), cmd)
            if data["commands"]:
                result = plan(game, next(iter(data["codes"])), ROOT / "absent image")
                self.assertEqual({e["id"] for e in result["problems"]}, {"INPUT"})
                self.assertIn(str(ROOT / "absent image"), result["commands"][0])
                for cmd in result["commands"]:
                    self.assertFalse(any("{" in arg for arg in cmd[1:]))

    def test_run(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            tools = root / "games/project_justice/tools"
            tools.mkdir(parents=True)
            shutil.copy2(ROOT / "games/project_justice/adapter.json", tools.parent)
            cli = root / "_shared/tools/extract.py"
            cli.parent.mkdir(parents=True)
            shutil.copy2(__file__, cli)
            source = root / "track 3.bin"
            source.touch()
            table = root / "characters/zaki/moves.csv"
            table.parent.mkdir(parents=True)
            table.write_bytes(b"finished")
            args = [sys.executable, str(cli), "project_justice", "22", "--source", str(source), "--json"]

            def invoke(*extra):
                proc = subprocess.run(args + list(extra), capture_output=True,
                                      env=dict(os.environ, ENGINE_PYTHON=sys.executable))
                self.assertEqual(table.read_bytes(), b"finished")
                data = json.loads(proc.stdout)
                self.assertEqual(proc.returncode, int(bool(data["problems"])))
                return [e["id"] for e in data["problems"]]

            setup = "from pathlib import Path\nimport sys\nout = Path(sys.argv[-1])\n"
            first = tools / "pj_extract.py"
            first.write_text(setup + "assert sys.argv[2] == '22'\n(out/'moves.json').touch()")
            sound = tools / "pj_sound.py"
            sound.write_text(setup + "out.mkdir(exist_ok=True)\n(out/'sample.wav').touch()")
            last = tools / "pj_table.py"
            script = setup + """
root = Path(__file__).resolve().parents[3]
(root/'characters/zaki/moves.csv').write_bytes(b'draft')
clips = root/'01_extract/raw/project_justice/zaki/clips_moves'
clips.mkdir(exist_ok=True)
(clips/'clip.json').touch()
"""
            last.write_text(script)
            self.assertEqual(invoke(), [])
            self.assertFalse((root / "01_extract").exists())
            self.assertEqual(invoke("--run", "--out", str(root / "custom folder")), [])
            last.write_text(script + "sys.exit(3)")
            self.assertEqual(invoke("--run"), ["COMMAND"])
            last.write_text(script)
            self.assertEqual(invoke("--run"), [])
            first.write_text("raise SystemExit(1)")
            sound.write_text("open('unexpected', 'w').close()")
            self.assertEqual(invoke("--run"), ["COMMAND"])
            self.assertFalse((root / "unexpected").exists())
            first.write_text("pass")
            self.assertIn("OUTPUT", invoke("--run", "--out", str(root / "empty")))


if __name__ == "__main__":
    sys.exit(main())
