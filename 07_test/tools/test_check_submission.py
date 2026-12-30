"""Small, made-up cases for the public-submission checker. Run with plain Python."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_submission


def main():
    cases = [
        ("guide.md", b"A normal guide with harmless examples.\n", False, None),
        ("fake/sample.txt", b"A normal test file with no private information.\n", False, None),
        ("guide.md", ("Contact author" + chr(64) + "example.net for details.\n").encode(),
         False, "an email address"),
        ("sample.json", ("[" + ",".join(["0"] * 500) + "]").encode(), False,
         "almost only numbers"),
        ("01_extract/raw/fake/sample.txt", b"made-up local fixture\n", False, "private folder"),
        ("guide.md", ("-----BEGIN " + "PRIVATE KEY" + "-----\nmade-up\n").encode(), False,
         "a password or access key"),
    ]
    failures = []
    for name, data, owner, expected in cases:
        reasons = check_submission.problems(name, data, owner)
        matched = expected is None and not reasons or expected is not None and any(expected in r for r in reasons)
        if not matched:
            failures.append("%s: expected %r, got %r" % (name, expected, reasons))
    if failures:
        raise SystemExit("FAIL\n" + "\n".join(failures))
    print("%d submission-check cases passed" % len(cases))


if __name__ == "__main__":
    main()
