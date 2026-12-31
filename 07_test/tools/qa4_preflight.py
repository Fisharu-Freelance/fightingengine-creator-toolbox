"""Repository-only preflight for the QA4 fresh-install release candidate."""
from pathlib import Path
import argparse
import re

ROOT = Path(__file__).resolve().parents[2]
WORKSHEET = "07_test/qa/CT-013.md"
ROW_MATRIX = (
    "QA4-01, QA4-02", "QA4-02, QA4-03", "QA4-04", "QA4-05", "QA4-06",
    "QA4-07", "QA4-08", "QA4-09", "QA4-10", "QA4-11", "QA4-12", "QA4-13",
    "QA4-14", "QA4-14", "QA4-15", "QA4-17", "QA4-18",
)
REQUIRED = (
    WORKSHEET,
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


def check_worksheet(text):
    """Check only the public blank template. Never print cell contents."""
    errors = []
    sections = {}
    section = None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("## "):
            section = line[3:]
        elif line.startswith("|"):
            sections.setdefault(section, []).append([cell.strip() for cell in line[1:].split("|")])

    def table(title, header, count):
        rows = sections.get(title, [])
        # The trailing pipe contributes one empty cell.
        if (len(rows) != count + 2 or rows[0] != header + [""]
                or any(len(row) != len(header) + 1 or row[-1] for row in rows)
                or not all(re.fullmatch(r":?-{3,}:?", cell) for cell in rows[1][:-1])):
            errors.append(f"CT-013: check {title} columns and expected {count} data rows")
            return []
        return [row[:-1] for row in rows[2:]]

    rows = table("Runbook rows", ["Row", "Matrix", "Action and required observation",
                                  "Stop when", "Status", "Result IDs"], len(ROW_MATRIX))
    for number, row in enumerate(rows, 1):
        if row[:2] != [str(number), ROW_MATRIX[number - 1]]:
            errors.append(f"CT-013 row {number}: expected row {number} and {ROW_MATRIX[number - 1]}")
        if not all(row[2:4]):
            errors.append(f"CT-013 row {number}: missing action or stop condition")
        if row[4:] != ["NOT RUN", ""]:
            errors.append(f"CT-013 row {number}: expected NOT RUN and blank result IDs")

    decisions = table("Additional matrix decisions",
                      ["Matrix", "Required separate record", "Status", "Result IDs"], 2)
    for matrix, row in zip(("QA4-16", "QA4-19"), decisions):
        if row[0] != matrix or not row[1] or row[2:] != ["NOT RUN", ""]:
            errors.append(f"CT-013: expected separate {matrix} record with NOT RUN and blank result IDs")

    log = table("Result log", ["Result ID / UTC", "Row / QA4 ID", "Automated or human / reviewer",
                               "Class", "Command or action / inputs", "Expected", "Exit or N/A / actual",
                               "Artifact ID", "Status"], 1)
    if log and log[0] != [""] * 8 + ["NOT RUN"]:
        errors.append("CT-013: result log must be blank except for NOT RUN")
    return errors


def check(root=ROOT):
    errors = []
    for relative in REQUIRED:
        if not (root / relative).is_file():
            errors.append("missing required file: " + relative)
    worksheet = root / WORKSHEET
    if worksheet.is_file():
        errors.extend(check_worksheet(worksheet.read_text(encoding="utf-8")))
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
