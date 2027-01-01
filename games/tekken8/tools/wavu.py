"""Save Wavu API snapshots locally; run from an ordinary Toolbox checkout.

    python games/tekken8/tools/wavu.py "Main Page" "Generic movelist"
    python games/tekken8/tools/wavu.py --move-prefix Generic-

Snapshots under .checkpoints/wavu/ are deliberately not refreshed in place.
They include raw API replies: do not commit them. Check the site's access
policy before fetching. Run one reader process at a time.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = "https://wavu.wiki/w/api.php"
CACHE = Path(__file__).resolve().parents[3] / ".checkpoints" / "wavu"
FIELDS = "id,input,target,damage,startup,block,hit,ch,crush,recv,tot,notes"


def download(request):
    with urlopen(request, timeout=30) as response:
        return json.load(response)


class Reader:
    def __init__(self, cache=CACHE, *, transport=download, clock=time.monotonic, sleep=time.sleep):
        self.cache = Path(cache)
        self.transport = transport
        self.clock = clock
        self.sleep = sleep
        self.last_request = None

    def request(self, **params):
        params.update(format="json", formatversion="2")
        url = API + "?" + urlencode(sorted(params.items()))
        key = hashlib.sha256(url.encode()).hexdigest()
        path = self.cache / (key + ".json")
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
        if self.last_request is not None:
            delay = 1 - (self.clock() - self.last_request)
            if delay > 0:
                self.sleep(delay)
        self.last_request = self.clock()
        answer = self.transport(Request(url, headers={"User-Agent": "FightingEngineAudit/1.0"}))
        if "error" in answer:
            raise ValueError(f"Wavu API: {answer['error']}")
        snapshot = {"request": params, "fetched_at": datetime.now(timezone.utc).isoformat(),
                    "response": answer}
        self.save(path, snapshot)
        return snapshot

    def save(self, path, snapshot):
        self.cache.mkdir(parents=True, exist_ok=True)
        pending = path.with_suffix(".tmp")
        pending.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        pending.replace(path)

    def page(self, title):
        if not title.strip() or "|" in title:
            raise ValueError("expected one non-empty page title")
        query = self.request(action="query", titles=title, redirects="1")["response"]["query"]
        page, = query["pages"]
        if page.get("missing") or page.get("invalid"):
            raise ValueError(f"page not found: {title}")
        target = page["title"]
        fragment = next((r.get("tofragment") for r in reversed(query.get("redirects", []))
                         if r["to"] == target and r.get("tofragment")), None)
        parsed = self.request(action="parse", page=target, prop="wikitext|sections|revid|text")
        content = parsed["response"]["parse"]
        revision = content["revid"]
        metadata = self.request(action="query", revids=str(revision), prop="revisions",
                                rvprop="ids|timestamp")["response"]["query"]
        edit, = (rev for page in metadata["pages"] for rev in page.get("revisions", [])
                 if rev["revid"] == revision)
        return {"requested_title": title, "title": target, "fragment": fragment,
                "revision": revision, "edited_at": edit["timestamp"], "fetched_at": parsed["fetched_at"],
                "content": content}

    def moves(self, prefix):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 -]*", prefix):
            raise ValueError("move prefix must be literal letters, numbers, spaces or hyphens")
        rows, offset, timestamps = [], 0, []
        while True:
            result = self.request(action="cargoquery", tables="Move", fields=FIELDS,
                                  where=f"id LIKE '{prefix}%'", order_by=FIELDS,
                                  limit="500", offset=str(offset))
            timestamps.append(result["fetched_at"])
            batch = result["response"]["cargoquery"]
            rows.extend(item["title"] for item in batch)
            if len(batch) < 500:
                break
            offset += len(batch)
        # Cargo does not expose a MediaWiki page revision for the query result.
        return {"prefix": prefix, "revision": None, "edited_at": None,
                "fetched_at": timestamps[0], "fetch_times": timestamps, "rows": rows}

    def write_snapshot(self, kind, name, result):
        key = hashlib.sha256(name.encode()).hexdigest()
        path = self.cache / f"{kind}-{key}.json"
        self.save(path, result)
        return path


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("titles", nargs="*")
    parser.add_argument("--move-prefix")
    args = parser.parse_args()
    if bool(args.titles) == bool(args.move_prefix):
        parser.error("give page titles or one move prefix")
    reader = Reader()
    try:
        if args.move_prefix:
            moves = reader.moves(args.move_prefix)
            path = reader.write_snapshot("moves", args.move_prefix, moves)
            print(f"{len(moves['rows'])} rows -> {path}")
        else:
            for title in args.titles:
                page = reader.page(title)
                path = reader.write_snapshot("page", title, page)
                print(f"{title} -> {page['title']} rev {page['revision']} ({page['edited_at']}) -> {path}")
    except (OSError, URLError, ValueError, KeyError) as error:
        parser.exit(1, f"Wavu reader: {error}\n")


if __name__ == "__main__":
    main()
