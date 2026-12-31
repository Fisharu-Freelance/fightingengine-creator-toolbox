"""Record private import evidence for explicitly selected local files."""
import argparse
import hashlib
import json
from pathlib import Path, PureWindowsPath
import re


ROOT = Path(__file__).resolve().parents[1]
SECRET = re.compile(
    r"(?i)\b(password|passwd|authorization|bearer|token|secret|credentials?|"
    r"(?:api|private|access|decryption|aes)[ _-]?key|key)\b|[a-f0-9]{32,}|://|@|="
)


def metadata(value):
    value = value.strip()
    if not value or not value.isprintable() or SECRET.search(value):
        raise ValueError("use nonempty, single-line metadata without credentials or URLs")
    return value


def local_path(value):
    if str(value).replace("\\", "/").startswith("//") or "://" in str(value):
        raise ValueError("use local filesystem paths")
    if not str(value).strip():
        raise ValueError("empty path")
    return Path(value)


def write_manifest(destination, *, inputs, statement, platform, release, tools,
                   outputs, confirm_local_use=False):
    """Write a new private record. Inputs and tools are sequences of pairs."""
    if confirm_local_use is not True:
        raise ValueError("explicit local-use confirmation required")
    target = local_path(destination).resolve()
    if ROOT in target.parents or target == ROOT:
        raise ValueError("save private evidence outside the checkout")

    versions = {}
    for name, version in tools:
        name = metadata(name)
        if name in versions:
            raise ValueError("duplicate tool")
        versions[name] = metadata(version)
    locations = sorted({metadata(str(local_path(p))) for p in outputs})
    record = {
        "version": 1,
        "local_use_confirmed": True,
        "statement": metadata(statement),
        "platform": metadata(platform),
        "release": metadata(release),
        "tools": versions,
        "outputs": locations,
        "inputs": {},
    }
    for label, source in inputs:
        label = metadata(label)
        if PureWindowsPath(label).name != label or label == ".." or label in record["inputs"]:
            raise ValueError("use unique source labels without paths")
        path = local_path(source)
        if not path.is_file():
            raise ValueError("each input must be a regular file")
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        record["inputs"][label] = {"sha256": digest.hexdigest()}
    if not versions or not locations or not record["inputs"]:
        raise ValueError("provide inputs, tool versions and output locations")

    payload = json.dumps(record, sort_keys=True, indent=2) + "\n"
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(payload.encode("utf-8"))
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("destination")
    parser.add_argument("--input", dest="inputs", action="append", nargs=2,
                        metavar=("LABEL", "FILE"), required=True)
    parser.add_argument("--tool", dest="tools", action="append", nargs=2,
                        metavar=("NAME", "VERSION"), required=True)
    parser.add_argument("--output", dest="outputs", action="append", required=True)
    for field in ("statement", "platform", "release"):
        parser.add_argument("--" + field, required=True)
    parser.add_argument("--confirm-local-use", action="store_true", required=True,
                        help="I am authorized to inspect these files for private local use")
    args = parser.parse_args(argv)
    try:
        write_manifest(**vars(args))
    except ValueError as error:
        parser.error(str(error))
    except OSError:
        parser.error("check readable inputs and a new writable destination")


if __name__ == "__main__":
    main()
