"""Recognize local sources by name only. Never open files or launch extractors."""
import argparse
import importlib.util
import os
import re
import shutil
from pathlib import Path


def files(source):
    if source.is_file():
        yield source
        return
    if not source.is_dir():
        raise ValueError("Choose an existing local folder or archive file.")

    def fail(error):
        raise error

    for root, dirs, names in os.walk(source, onerror=fail):
        base = Path(root)
        dirs[:] = [d for d in dirs if not (base / d).is_symlink()
                   and not getattr(os.path, "isjunction", lambda p: False)(base / d)]
        for name in names:
            path = base / name
            if not path.is_symlink() and path.is_file():
                yield path


def disc_platforms(path):
    if path.suffix.lower() not in (".iso", ".bin", ".cue", ".chd"):
        return set()
    tags = {"ps2": "PlayStation 2", "ps1": "PlayStation", "psx": "PlayStation",
            "xbox": "Xbox", "dreamcast": "Dreamcast"}
    return {tags[word] for word in re.split("[^a-z0-9]+", path.name.lower()) if word in tags}


def diagnose(source):
    types, platforms, tools, advice = set(), set(), set(), set()
    extensions = set()
    pairs = set()
    unreal_pak = False
    for path in files(source):
        name = path.name.lower()
        ext = path.suffix.lower()
        extensions.add(ext)
        if ext in (".utoc", ".ucas"):
            pairs.add((path.parent, path.stem.lower(), ext))
        platforms.update(disc_platforms(path))
        if name == "default.xbe":
            types.add("Xbox disc files")
            platforms.add("Xbox")
        if ext == ".pak" and (name.startswith("pakchunk") or path.parent.name.lower() == "paks"):
            unreal_pak = True
        if ext == ".exe" or re.search(r"\bwindows(noeditor)?\b", name):
            platforms.add("Windows")
        if ext == ".gdi" or name == "1st_read.bin":
            types.add("Dreamcast disc")
            platforms.add("Dreamcast")

    if pairs:
        types.add("Unreal IoStore")
        tools.add("FModel")
        for parent, stem, ext in pairs:
            other = ".ucas" if ext == ".utoc" else ".utoc"
            if (parent, stem, other) not in pairs:
                if source.is_file() and source.with_suffix(other).is_file():
                    continue
                advice.add(f"Check for a matching {other} beside the {ext} file.")
    if ".pak" in extensions:
        types.add("likely Unreal PAK" if unreal_pak else "PAK")
        if unreal_pak:
            tools.add("FModel")
        else:
            advice.add("Check the game guide for the PAK format. Unreal PAKs use FModel.")
    if extensions & {".psk", ".pskx", ".psa", ".uemodel", ".glb", ".gltf", ".fbx"}:
        types.add("exported assets")
        advice.add("Use 01_extract/build_manifest.py on the export folder with Python 3.")
    if ".iso" in extensions:
        types.add("ISO disc image")
    if ".cue" in extensions:
        types.add("CUE disc layout")
        if ".bin" not in extensions:
            advice.add("Check the track files referenced by the CUE before continuing.")
    elif ".bin" in extensions and "Dreamcast" not in platforms:
        types.add("BIN (possibly a disc track)")
    if ".chd" in extensions:
        types.add("CHD")
        tools.add("chdman")
    archives = extensions & {".7z", ".rar", ".zip"}
    if archives:
        types.update(e[1:].upper() for e in archives)
        advice.add("Check the contents locally before choosing a game extractor.")
        if extensions & {".7z", ".rar"}:
            tools.add("7z")
        if ".zip" in extensions:
            advice.add("ZIP support is built into Python 3.")
    if not types or extensions & {".iso", ".bin", ".cue", ".chd", ".gdi", ".xbe"}:
        advice.add("Identify the game and version, then check games/<game>/EXTRACT.md or game.md for the extractor and runtime.")

    lines = ["Source: " + (", ".join(sorted(types)) or "unknown"),
             "Likely platform: " + (", ".join(sorted(platforms)) or "unknown")]
    if ".iso" in extensions and platforms & {"PlayStation 2", "Xbox"}:
        lines.append("For the documented PS2/Xbox ISO tools, use FightingEngine's Python.")
        for module, package in (("numpy", "numpy"), ("PIL", "Pillow")):
            if importlib.util.find_spec(module) is None:
                lines.append(f"Missing in this Python: {package}. Switch to the bundled Python "
                             f"or run python -m pip install {package} in your extraction environment.")
            else:
                lines.append(f"Found in this Python: {package}")
    for tool in sorted(tools):
        if shutil.which(tool):
            lines.append(f"Required tool: {tool} found on PATH")
        else:
            lines.append(f"Missing from PATH: {tool}. Install it or add its folder to PATH.")
    return lines + sorted(advice)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    try:
        print(*diagnose(args.source), sep="\n")
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
