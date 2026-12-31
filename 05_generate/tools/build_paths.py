"""Common FightingEngine build paths and path-based module loading."""
import importlib.util
import os


def build_paths():
    pipe = os.environ.get("PIPE") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    fe = os.environ.get("FE_DIR") or os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser(r"~\AppData\Local")),
                                                  "Programs", "FightingEngine", "0.1.0")
    fightman = os.path.join(fe, "Characters", "FightMan")
    imported = os.path.join(fe, "Projects", os.environ.get("PAUL_IMPORT_PROJECT", "Character-02"))
    return pipe, fe, fightman, imported


PIPE, FE, FIGHTMAN, IMPORTED = build_paths()


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
