"""Build manifest.json for an FModel export folder.

Usage: python build_manifest.py raw/tekken8/paul
Writes <folder>/manifest.json and <folder>/missing.md.
"""
import hashlib
import json
import sys
from pathlib import Path

EXT_TYPES = {
    ".psk": "mesh", ".pskx": "mesh", ".glb": "mesh", ".gltf": "mesh", ".fbx": "mesh", ".uemodel": "mesh",
    ".psa": "anim",
    ".png": "texture", ".tga": "texture", ".dds": "texture",
    ".wem": "audio", ".bnk": "audio", ".wav": "audio", ".ogg": "audio",
    ".json": "data",
}
REQUIRED = ["mesh", "anim", "texture", "audio"]


def classify(p: Path) -> str:
    kind = EXT_TYPES.get(p.suffix.lower(), "other")
    low = str(p).lower()
    if kind == "texture" and any(k in low for k in ("/ui/", "\\ui\\", "portrait", "icon", "select")):
        return "ui"
    if kind == "data" and any(k in low for k in ("material", "/mi_", "\\mi_", "/m_", "\\m_")):
        return "material"
    return kind


def sha1(p: Path) -> str:
    h = hashlib.sha1()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    root = Path(sys.argv[1]).resolve()
    if not root.is_dir():
        sys.exit(f"Not a folder: {root}")
    entries = []
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.name not in ("manifest.json", "missing.md"):
            entries.append({
                "path": p.relative_to(root).as_posix(),
                "size": p.stat().st_size,
                "sha1": sha1(p),
                "type": classify(p),
            })
    counts = {}
    for e in entries:
        counts[e["type"]] = counts.get(e["type"], 0) + 1
    (root / "manifest.json").write_text(json.dumps({"root": str(root), "counts": counts, "files": entries}, indent=2), encoding="utf-8")
    missing = [k for k in REQUIRED if not counts.get(k)]
    lines = ["# Missing items", ""]
    lines += [f"- No {k} files found" for k in missing] or ["Nothing missing"]
    lines += ["", "## Counts"] + [f"- {k}: {v}" for k, v in sorted(counts.items())]
    (root / "missing.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(counts, indent=2))
    print("Missing:", ", ".join(missing) or "none")


if __name__ == "__main__":
    main()
