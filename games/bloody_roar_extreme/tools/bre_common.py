"""Shared by all bre_*.py tools: friendly errors, file helpers, names. Not run by hand."""
import json
import os
import sys

if sys.version_info < (3, 8):
    sys.exit("ERROR: Python 3.8 or newer is needed.")
try:
    import numpy  # noqa: F401
    import PIL    # noqa: F401
except ImportError as e:
    sys.exit("ERROR: the Python package '%s' is missing. Use the Python that comes with FightingEngine "
             "(see EXTRACT.md, step 1); it has everything." % e.name)


class Problem(Exception):
    """An error the user can act on. Printed without a traceback."""


def run(main):
    """Run a command line main() and turn expected errors into one readable line."""
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="replace", line_buffering=True)
        sys.exit(main() or 0)
    except Problem as e:
        print("ERROR: %s" % e, file=sys.stderr)
        sys.exit(2)
    except PermissionError as e:
        print("ERROR: no permission to open or write %s. Is it open in another program?" % e.filename, file=sys.stderr)
        sys.exit(2)
    except KeyboardInterrupt:
        print("Stopped by the user.", file=sys.stderr)
        sys.exit(130)


def need_file(path, what="file"):
    if not os.path.isfile(path):
        raise Problem("%s not found: %s" % (what, path))
    return path


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"))


FORMS = {"0": "human", "1": "beast", "2": "form3"}


def model_name(code):
    """'0010' -> 'beast_costume1'. Digits: 0, costume, form, 0."""
    return "%s_costume%d" % (FORMS.get(code[2], "form" + code[2]), int(code[1]) + 1)


# Role number -> bone name. Role numbers come from the game (.jcv); the names are ours.
ROLES = {0: "Travel", 1: "HipMove", 2: "HipFix", 3: "Pelvis", 4: "Spine", 5: "Chest", 6: "Head", 7: "R_Clavicle",
         8: "R_UpperArm", 9: "R_ForeArm", 10: "R_Hand", 11: "L_Clavicle", 12: "L_UpperArm", 13: "L_ForeArm",
         14: "L_Hand", 15: "R_Thigh", 16: "R_Shin", 17: "R_Foot", 18: "L_Thigh", 19: "L_Shin", 20: "L_Foot", 21: "Neck"}


def role_name(r):
    return ROLES.get(r, "Role_%03d" % r)
