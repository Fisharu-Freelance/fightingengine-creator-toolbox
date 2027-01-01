"""Read-only route catalogue and manual extraction plans. Never evaluate guide text."""
import argparse
import json
from pathlib import Path
import re

from diagnose import diagnose, disc_platforms

GAMES = Path(__file__).resolve().parents[1] / "games"


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON field")
    return result


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def load_card(games, game, entry):
    path = games / game / "route.json"
    if not path.is_file():
        return None
    card = read_json(path)
    fields = {"status", "scope", "platform", "input", "tools", "steps", "outputs", "stop"}
    if not isinstance(card, dict) or set(card) != fields:
        raise ValueError("expected fields " + ", ".join(sorted(fields)))
    if (any(not isinstance(card[k], str) or not card[k].strip() for k in fields - {"steps"})
            or card["status"] not in ("verified", "partial", "unknown")
            or not re.fullmatch(r"folder|unknown|\.[a-z0-9]+", card["input"])
            or not isinstance(card["steps"], list)
            or any(not isinstance(s, str) or not s.strip() for s in card["steps"])):
        raise ValueError("invalid route field")
    guide = entry["extraction_route"]
    if guide not in ("EXTRACT.md", "format.md", "game.md"):
        raise ValueError("missing extraction guide reference")
    lines = (path.parent / guide).read_text(encoding="utf-8").splitlines()
    # A unique prefix selects a complete command from the human guide.
    for i, step in enumerate(card["steps"]):
        if step.startswith("@"):
            matches = [line for line in lines if line.startswith(step[1:])]
            if len(matches) != 1:
                raise ValueError("expected one guide line for " + step)
            card["steps"][i] = matches[0]
    if card["status"] == "verified":
        if not card["steps"] or any(str(v).lower() == "unknown" or "todo" in str(v).lower()
                                    for v in card.values()):
            raise ValueError("incomplete verified route")
    return card


def show(game, entry, card, source):
    print(f"{game} [{card['status']}] {card['platform']} - {card['scope']}")
    print(f"Guide: games/{game}/{entry['extraction_route']}")
    print("Input:", card["input"])
    print("Required tools:", card["tools"])
    print("Expected outputs:", card["outputs"])
    print("Stop if:", card["stop"])
    if source is not None:
        kind = "folder" if source.is_dir() else source.suffix.lower()
        if kind != card["input"]:
            print("BLOCKED: source does not match the required input.")
            return 1
        if source.is_file() and disc_platforms(source) - {card["platform"]}:
            print("BLOCKED: platform clue conflicts with route. Verify the release.")
            return 1
    print("Manual steps only. Confirm release and use a fresh private destination first.")
    print("Run one line at a time from the project root. Replace example paths and stop on any error.")
    if any("$source" in step for step in card["steps"]):
        print("  $source = Read-Host 'Paste the source path without quotes'")
    for step in card["steps"]:
        print("  " + step)
    if card["status"] != "verified":
        print("BLOCKED: no verified fighter extraction route. See _shared/qa4_creator_toolbox_import.md.")
        return 1
    return 0


def main(argv=None, games=GAMES):
    parser = argparse.ArgumentParser(prog="pipeline", description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("route").add_argument("game", nargs="?")
    plan = commands.add_parser("import")
    plan.add_argument("game")
    plan.add_argument("source", type=Path)
    args = parser.parse_args(argv)
    source = getattr(args, "source", None)
    if source is not None:
        try:
            print(*diagnose(source), sep="\n")
        except (ValueError, OSError) as error:
            parser.error(str(error))
    try:
        index = read_json(games / "blueprints.json")["games"]
        if not isinstance(index, dict):
            raise ValueError("expected a game index")
        if args.action == "import" and (games / args.game / "adapter.json").is_file():
            import sys
            tools = str(games.parent / "01_extract" / "tools")
            if tools not in sys.path:
                sys.path.insert(0, tools)
            from adapter import load_adapter
            load_adapter(args.game, root=games.parent)
        for game in [args.game] if args.game else sorted(index):
            entry = index.get(game)
            card = load_card(games, game, entry) if entry and re.fullmatch("[a-z0-9_]+", game) else None
            if not args.game:
                print(game, card["status"] if card else "unknown")
            elif card:
                return show(game, entry, card, source)
            else:
                print("BLOCKED: no verified route for", game)
                if entry:
                    print(f"Notes: games/{game}/{entry['entry']}")
                print("Confirm platform, release and source format. See games/_template/route.json",
                      "and _shared/qa4_creator_toolbox_import.md.")
                return 1
    except (ValueError, OSError, KeyError, TypeError) as error:
        print("BLOCKED: invalid route data:", error)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
