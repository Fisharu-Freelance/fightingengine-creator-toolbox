"""Repository-only preflight for the QA4 fresh-install release candidate."""
from pathlib import Path
import argparse
import re

ROOT = Path(__file__).resolve().parents[2]
REQUIRED = (
    "README.md",
    "_shared/by_hand.md",
    "_shared/fresh_user_no_assets_test.md",
    "_shared/qa4_fresh_install_runbook.md",
    "_shared/qa4_creator_toolbox_import.md",
    "_shared/qa4_release_candidate_matrix.md",
    "_shared/game_blueprints.md",
    "01_extract/CONTRACT.md",
    "02_normalize/CONTRACT.md",
    "03_spec/CONTRACT.md",
    "05_generate/CONTRACT.md",
    "07_test/CONTRACT.md",
)
COMMANDS = (
    r".\pipeline",
    r".\pipeline system --measure",
    r".\pipeline dummy",
    r"python 07_test/tools/qa4_preflight.py",
)
PROHIBITED = re.compile(r"\.(?:iso|bin|cue|rom|pak|uasset|blend|glb|wav|mp3|png|jpg|jpeg)$", re.I)


def check(root=ROOT):
    errors = []
    for relative in REQUIRED:
        if not (root / relative).is_file():
            errors.append("missing required file: " + relative)
    runbook = root / "_shared" / "qa4_fresh_install_runbook.md"
    if runbook.is_file():
        text = runbook.read_text(encoding="utf-8")
        for command in COMMANDS:
            if command not in text:
                errors.append("runbook does not name command: " + command)
        if "manual" not in text.lower() or "editor" not in text.lower():
            errors.append("runbook must label manual/editor gates")
        for phrase in ("new-game entry", "new-game extraction route", "new-game format and blueprint"):
            if phrase not in text.lower():
                errors.append("runbook does not name new-game gate: " + phrase)
    for path in (root / "_shared").glob("qa4_*.md"):
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if PROHIBITED.search(line) and "prohibited" not in line.lower():
                errors.append("prohibited asset extension in QA4 document: %s:%d" % (path.name, line_number))
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    errors = check(args.root.resolve())
    if errors:
        print("QA4 PREFLIGHT: FAIL")
        for error in errors:
            print("- " + error)
        print("Manual, editor, clean-machine, and legal gates are not automated by this command.")
        return 1
    print("QA4 PREFLIGHT: PASS (repository prerequisites only)")
    print("Manual, editor, clean-machine, and legal gates remain NOT RUN.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
