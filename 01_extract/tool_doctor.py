"""Check local tool availability from a JSON manifest without running tools."""
import argparse
import importlib.util
import json
import re
import shutil
from pathlib import Path


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field.")
        result[key] = value
    return result


def validate(manifest):
    if not isinstance(manifest, dict) or set(manifest) != {"tools"}:
        raise ValueError("Expected an object with a tools array.")
    tools = manifest["tools"]
    if not isinstance(tools, list) or not tools:
        raise ValueError("Expected a nonempty tools array.")
    fields = ("name", "install_url", "expected_version", "verify", "manual")
    for index, tool in enumerate(tools, 1):
        prefix = f"Tool {index}: "
        if not isinstance(tool, dict):
            raise ValueError(prefix + "expected an object.")
        if set(tool).difference(fields, {"required", "executable", "module"}):
            raise ValueError(prefix + "unknown field.")
        if not isinstance(tool.get("required", True), bool):
            raise ValueError(prefix + "required must be true or false.")
        if ("executable" in tool) == ("module" in tool):
            raise ValueError(prefix + "specify exactly one executable or module.")
        kind = "module" if "module" in tool else "executable"
        for field in (*fields, kind):
            value = tool.get(field)
            if not isinstance(value, str) or not value.strip() or not value.isprintable():
                raise ValueError(prefix + f"{field} must be nonempty single-line text.")
        # Dotted module lookups can import the parent package.
        pattern = r"[A-Za-z_]\w*" if kind == "module" else r"[A-Za-z0-9_][A-Za-z0-9_.+-]*"
        if not re.fullmatch(pattern, tool[kind], re.ASCII):
            raise ValueError(prefix + f"expected a bare {kind} name.")
        if not re.fullmatch(r"https://[A-Za-z0-9][A-Za-z0-9.-]*(?:/[^\s\\]*)?", tool["install_url"]):
            raise ValueError(prefix + "expected an HTTPS install_url.")
    return tools


def report(manifest):
    lines = []
    missing = False
    for tool in validate(manifest):
        if "module" in tool:
            found = importlib.util.find_spec(tool["module"]) is not None
            check = "Python module " + tool["module"]
        else:
            found = shutil.which(tool["executable"]) is not None
            check = tool["executable"] + " on PATH"
        status = "OK" if found else "MISSING" if tool.get("required", True) else "OPTIONAL"
        missing |= status == "MISSING"
        lines.extend([
            f"{status} {tool['name']} ({check})",
            f"  Official install URL: {tool['install_url']}",
            f"  Expected version: {tool['expected_version']}",
            f"  Verify manually: {tool['verify']}",
            f"  Manual alternative: {tool['manual']}",
        ])
    return lines, missing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"),
                              object_pairs_hook=unique_fields)
        lines, missing = report(manifest)
    except (ValueError, OSError, RecursionError) as error:
        parser.error(str(error))
    print(*lines, sep="\n")
    return int(missing)


if __name__ == "__main__":
    raise SystemExit(main())
