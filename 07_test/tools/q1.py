"""Focused throw comparisons. See WORKFLOW.md and the QA4 matrix for editor follow-up."""
from collections import Counter
from pathlib import Path

import regression


GROUPS = {
    "air throw": 13,
    "paul throw rule": 11,
    "dummy drill 6": 3,
}

MANUAL = r"""MANUAL EDITOR | All six checklists remain manual. No marks written.
Donald T1, Zaki and Powered Akira T1/T2 | throws, body alignment, D or F
Paul G8/O17, Alice G4/G5/R9, Terry G4/G5 | breaks, timing and recovery
All fighters | visuals, sound, camera, controls, feel and every other row
Use _shared/throw_breaks.md for Paul G8 and Alice R9. Open with .\pipeline checklist."""


def selected(lines, group):
    return [line for line in lines if group in line.partition(" | ")[0]]


def compare(group, expected, actual):
    missing = Counter(expected) - Counter(actual)
    extra = Counter(actual) - Counter(expected)
    if missing or extra:
        print(f"DIFF | {group} | {len(expected)} baseline, {len(actual)} simulated")
        for sign, rows in [("-", missing), ("+", extra)]:
            for line in rows.elements():
                print(sign + line)
        return False
    print(f"UNCHANGED | {group} | {len(actual)} simulator results")
    return True


def configure_stage():
    # suites() reads Dojo even when the selected matches use no stage.
    if not Path(regression.M.DOJO).is_file():
        regression.M.DOJO = str(Path(regression.M.FE) / "Stages/Dojo/stage.json")


def main():
    print(MANUAL)
    print("SIMULATOR ONLY | Comparing health and state traces to 07_test/baseline.txt")
    configure_stage()
    baseline = Path(regression.BASE).read_text(encoding="utf-8").splitlines()
    changed = False
    for group, count in GROUPS.items():
        expected = selected(baseline, group)
        names = {line.partition(" | ")[0] for line in expected}
        if len(names) != count or len(expected) != count:
            print(f"BLOCKED | {group} | expected {count} distinct baseline cases")
            return 2
        stop, _ = regression.M.preflight(full=True)
        if stop:
            print("BLOCKED | " + " | ".join(stop))
            return 2
        print(f"RUN | {group}", flush=True)
        actual = regression.report(only=group)
        if not compare(group, expected, actual):
            changed = True
    return int(changed)


if __name__ == "__main__":
    try:
        status = main()
    except (OSError, RuntimeError, ValueError, KeyError, SystemExit) as error:
        print(f"BLOCKED | {error}")
        status = 2
    raise SystemExit(status)
