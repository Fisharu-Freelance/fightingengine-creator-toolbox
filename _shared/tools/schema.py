"""Small standard-library JSON Schema validator for the toolbox schemas."""
import csv
import json
import math
from pathlib import Path
import re


def _matches_type(value, kind):
    if kind == "null":
        return value is None
    if kind == "object":
        return isinstance(value, dict)
    if kind == "array":
        return isinstance(value, list)
    if kind == "string":
        return isinstance(value, str)
    if kind == "boolean":
        return isinstance(value, bool)
    if kind in ("number", "integer"):
        if isinstance(value, bool):
            return False
        if isinstance(value, int):
            return True
        return (isinstance(value, float) and math.isfinite(value)
                and (kind == "number" or value.is_integer()))
    return False


def _equal(left, right):
    """JSON equality: booleans are distinct from numbers; 1 and 1.0 are equal."""
    if isinstance(left, bool) or isinstance(right, bool):
        return isinstance(left, bool) and isinstance(right, bool) and left is right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return left == right
    if type(left) is not type(right):
        return False
    if isinstance(left, list):
        return len(left) == len(right) and all(_equal(a, b) for a, b in zip(left, right))
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(_equal(left[k], right[k]) for k in left)
    return left == right


def validate(value, schema, path="$", errors=None):
    """Append concise field-path errors and return the error list."""
    if errors is None:
        errors = []
    expected = schema.get("type")
    if expected is not None:
        choices = expected if isinstance(expected, list) else [expected]
        if not any(_matches_type(value, item) for item in choices):
            errors.append("%s: expected %s" % (path, " or ".join(choices)))
            return errors
    if "enum" in schema and not any(_equal(value, option) for option in schema["enum"]):
        errors.append("%s: not an allowed value" % path)
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errors.append("%s.%s: required" % (path, key))
        properties = schema.get("properties", {})
        for key, child in value.items():
            if key in properties:
                validate(child, properties[key], "%s.%s" % (path, key), errors)
            elif schema.get("additionalProperties") is False:
                errors.append("%s.%s: additional property" % (path, key))
            elif isinstance(schema.get("additionalProperties"), dict):
                validate(child, schema["additionalProperties"], "%s.%s" % (path, key), errors)
    if isinstance(value, list) and isinstance(schema.get("items"), dict):
        for index, child in enumerate(value):
            validate(child, schema["items"], "%s[%d]" % (path, index), errors)
    if isinstance(value, str) and "pattern" in schema:
        try:
            matched = re.search(schema["pattern"], value) is not None
        except re.error:
            errors.append("%s: invalid schema pattern" % path)
        else:
            if not matched:
                errors.append("%s: pattern mismatch" % path)
    return errors


ROOT = Path(__file__).resolve().parents[2]


def schema_kind(path):
    """Identify the schema from the path relative to the toolbox root."""
    if path.name == "manifest.json":
        return "manifest"
    if path.name == "moves.csv":
        return "moves"
    try:
        folder, directory, name = path.absolute().relative_to(ROOT).parts
    except ValueError:
        return None
    if (folder, directory) == ("_shared", "mechanics") and path.suffix == ".json":
        return "mechanic"
    if folder == "characters" and name == "recipe.json":
        return "recipe"
    if folder == "games" and name in ("route.json", "adapter.json"):
        return path.stem
    return None


def read_json(path):
    def reject_constant(value):
        raise ValueError("not a JSON constant: " + value)

    with path.open(encoding="utf-8") as stream:
        return json.load(stream, parse_constant=reject_constant)


def read_moves(path, spec):
    """Read CSV cells unchanged and reject malformed or unrecognized headers."""
    known = spec["items"]["properties"]
    required = set(spec["items"]["required"])
    with path.open(encoding="utf-8-sig", newline="") as stream:
        first = stream.readline()
        stream.seek(0)
        reader = csv.DictReader(stream, delimiter=";" if first.count(";") > first.count(",") else ",",
                                strict=True)
        header = reader.fieldnames or []
        errors = []
        if not header:
            return [], ["$: missing header"]
        if any(not name or name.strip() != name for name in header):
            errors.append("$: blank or whitespace-padded header")
        if len(set(header)) != len(header):
            errors.append("$: duplicate header")
        for name in header:
            if name not in known:
                errors.append("$.%s: unknown column" % name)
        for name in sorted(required - set(header)):
            errors.append("$.%s: required column" % name)
        rows = []
        for index, raw in enumerate(reader, 2):
            if None in raw:
                errors.append("$[%d]: extra cells" % index)
                continue
            if None in raw.values():
                # The move reader ignores spreadsheet comments, which may be one cell wide.
                if (raw.get("input") or "").lstrip().startswith("#"):
                    continue
                errors.append("$[%d]: missing cells" % index)
                continue
            if all(value == "" for value in raw.values()):
                continue
            rows.append(raw)
        return rows, errors


def main(args):
    if len(args) != 1:
        print("usage: pipeline validate <file>")
        return 2
    path = Path(args[0]).resolve()
    kind = schema_kind(path)
    if kind is None:
        print("%s: unsupported location" % args[0])
        return 2
    try:
        schema = read_json(ROOT / "schemas" / (kind + ".schema.json"))
    except (OSError, ValueError) as error:
        print("%s: schema unavailable (%s)" % (kind, error))
        return 2
    try:
        if kind == "moves":
            data, header_errors = read_moves(path, schema)
        else:
            data, header_errors = read_json(path), []
    except OSError as error:
        print("%s: cannot read file (%s)" % (args[0], error.strerror))
        return 2
    except (ValueError, csv.Error) as error:
        print("%s: invalid %s (%s)" % (args[0], "CSV" if kind == "moves" else "JSON", error))
        return 1
    errors = header_errors + validate(data, schema)
    print("%s: %s" % (args[0], "invalid" if errors else "valid"))
    for error in errors:
        print("  " + error)
    return int(bool(errors))
