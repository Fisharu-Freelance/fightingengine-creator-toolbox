"""Read-only CT-007 preflight for the six HTML checklists and optional saved marks."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "characters"
IDS = {
    "alice": ("M1 M2 M3 M4 H1 H2 H3 H4 H5 G1 G2 G3 G4 G5 BN0 BN1 BN2 BN3 BC0 BC1 BC2 BC3 "
              "R1 R2 R3 R4 R5 R6 R7 R8 R9 B1 B2 B3 B4 B5 B6 V1 V2 V3 V5 V4 W1 C1 F1 AA1 O1 O2 O3 O4 O5"),
    "donald": "M1 M2 A1 A2 A3 A4 A5 S1 S2 S3 S4 S5 S6 S7 T1 T2 T3 T4 T5 T6 F1 F2",
    "paul": ("10 4b O14 ADV TOR W3b O9 G15 G13 G16 G17 G14 T1 T7 T9 T3 T5 T4 K1 K2 K3 "
             "N1 N2 N3 N4 N5 N6 N7 N8 N9 N10 N11 G1 G7 G21 G5 G8 O17 G6 G2 G4 G9 O10 O8 AA1"),
    "powered_akira": "M1 M2 M3 A1 A2 A3 A4 A5 S1 S2 S3 T1 T2 T3 T4 T5 T6 F1",
    "terry": "M1 M2 M3 M4 A1 A2 A3 A4 A5 W1 W2 W3 W4 W5 G1 G2 G3 G4 G5 G6 G7 V1 V2 C1 F1 F2",
    "zaki": "M1 M2 M3 A1 A2 A3 A4 A5 S1 S2 T1 T2 T3 T4 T5 T6 F1",
}


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def rows(html):
    # Parse data only. Paul's last section omits the optional section note.
    if html.count("const G=") != 1:
        raise ValueError("expected one checklist array")
    data = html.split("const G=")[1].replace('["3. The rest",,[', '["3. The rest","",[')
    groups, end = json.JSONDecoder().raw_decode(data)
    if not isinstance(groups, list) or not data[end:].startswith(";"):
        raise ValueError("invalid checklist array")
    seen = set()
    errors = []
    for number, group in enumerate(groups, 1):
        if not isinstance(group, list) or len(group) < 3 or not isinstance(group[2], list):
            raise ValueError(f"invalid section {number}")
        if len(group) != 3:
            errors.append(f"section {number} has data outside its displayed rows")
        for row in group[2]:
            if not isinstance(row, list) or len(row) != 4 or not nonempty(row[0]):
                raise ValueError(f"invalid row or missing ID in section {number}")
            key, quick, action, expected = row
            if key in seen:
                errors.append(f"duplicate ID {key}")
            seen.add(key)
            if type(quick) is not int or quick not in (0, 1):
                errors.append(f"{key} invalid short-round flag")
            if not nonempty(action) or not nonempty(expected):
                errors.append(f"{key} requires action and expected result")
    return seen, errors


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate saved key")
    return result


def check(html, expected, saved="{}"):
    seen, errors = rows(html)
    errors.extend(f"missing ID {key}" for key in sorted(expected - seen))
    errors.extend(f"unexpected ID {key}" for key in sorted(seen - expected))
    marks = json.loads(saved, object_pairs_hook=unique_object)
    if not isinstance(marks, dict):
        raise ValueError("expected saved object")
    if "_version" in marks and not nonempty(marks.pop("_version")):
        errors.append("invalid package version")
    if marks.keys() - seen:
        errors.append("saved ID outside displayed rows")
    states = {}
    for key in sorted(seen):
        mark = marks.get(key, {})
        if not isinstance(mark, dict) or mark.keys() - {"r", "n"}:
            errors.append(f"{key} invalid mark fields")
            continue
        code, note = mark.get("r", ""), mark.get("n", "")
        if code not in ("", "skip", "ok", "bad") or not isinstance(note, str):
            errors.append(f"{key} invalid result or note")
            continue
        if code == "bad" and not note.strip():
            errors.append(f"{key} failure requires observation")
        states[key] = {"": "NOT RUN", "skip": "NOT RUN (skip)",
                       "ok": "reported ok", "bad": "reported bad"}[code]
    return states, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fighter", nargs="?", choices=IDS)
    parser.add_argument("--results", type=Path)
    args = parser.parse_args()
    if args.results and not args.fighter:
        parser.error("--results requires a fighter")
    print("Editor unverified. Checking structure only.")
    blocked = False
    for name in ([args.fighter] if args.fighter else IDS):
        try:
            html = (ROOT / name / "test_checklist.html").read_text(encoding="utf-8")
            saved = args.results.read_text(encoding="utf-8") if args.results else "{}"
            states, errors = check(html, set(IDS[name].split()), saved)
        except (OSError, UnicodeError, RecursionError):
            states, errors = {}, ["cannot read checklist or results"]
        except ValueError as exc:
            states, errors = {}, [str(exc)]
        if errors:
            blocked = True
            for error in errors:
                print(name, error)
        else:
            for key, state in states.items():
                print(name, key, state, "(unverified)")
    return int(blocked)


if __name__ == "__main__":
    raise SystemExit(main())
