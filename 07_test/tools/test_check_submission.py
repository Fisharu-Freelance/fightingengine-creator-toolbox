"""Small, made-up cases for the public-submission checker. Run with plain Python."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_submission


def main():
    rows = b"1,2,3,4,5\n" * 2000
    fake_key = b"0x" + b"a" * 64
    cases = [
        ("guide.md", b"A normal guide with harmless examples.\n", False, None),
        ("fake/sample.txt", b"A normal test file with no private information.\n", False, None),
        ("guide.md", ("Contact author" + chr(64) + "example.net for details.\n").encode(),
         False, "an email address"),
        ("sample.json", ("[" + ",".join(["0"] * 500) + "]").encode(), False,
         "almost only numbers"),
        ("motion.csv", rows, False, None),
        ("motion.csv", rows + b"1", False, "almost only numbers"),
        ("motion.txt", rows + b"1", False, "almost only numbers"),
        ("guide.md", b"Example number: " + fake_key[:-1], False, None),
        ("guide.md", b"Write to author@example.org", False, None),
        ("notes.txt", b"before\x00after", False, "not plain text"),
        ("notes.txt", b"bad byte: \xff", False, "UTF-8"),
        (r"Projects\Sample\notes.md", b"local notes", True, "private folder"),
        ("01_extract/raw/fake/sample.txt", b"made-up local fixture\n", False, "private folder"),
        ("guide.md", ("-----BEGIN " + "PRIVATE KEY" + "-----\nmade-up\n").encode(), False,
         "a password or access key"),
        (".github/CODEOWNERS", b"* @owner\n", True, None),
        (".github/CODEOWNERS", b"* @owner\n", False, "not a type of file"),
        ("CODEOWNERS", b"* @owner\n", True, "not a type of file"),
    ]
    failures = []
    # Public logs should locate the problem without printing the key.
    reasons = check_submission.problems("notes.txt", b"Heading\n" + fake_key)
    if reasons != ["holds something that looks like a decryption key, line 2"]:
        failures.append("notes.txt: expected only a key warning on line 2")
    for name, data, owner, expected in cases:
        reasons = check_submission.problems(name, data, owner)
        matched = expected is None and not reasons or expected is not None and any(expected in r for r in reasons)
        if not matched:
            failures.append("%s: expected %r, got %r" % (name, expected, reasons))
    if failures:
        raise SystemExit("FAIL\n" + "\n".join(failures))
    print("%d submission-check cases passed" % (len(cases) + 1))


if __name__ == "__main__":
    main()
