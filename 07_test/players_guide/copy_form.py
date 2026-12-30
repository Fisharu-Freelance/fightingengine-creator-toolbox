"""A form for writing the guide's words by hand: every text, section by section; what you leave alone stays as it is.

    <Python> 07_test/players_guide/copy_form.py <folder with the built guide>      -> "Guide copy form.html" there

Fill it in, press Save, put the saved guide_copy.json into 07_test/players_guide and build the guide again. The file holds {old text: new text}.
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIELDS = (("epithet", "Line under the name"), ("burst", "Star sticker (| = new line)"), ("story", "Story"), ("plan", "Game plan in one line"), ("tips", "Game plan tips"), ("fish", "Fish says"),
          ("system_title", "Title of the special rules page"), ("system", "Special rules"), ("strings", "Remarks on strings"), ("combos", "Combo names and remarks"), ("moves", "Remarks on moves"), ("facts", "Vital data"))
PROSE = re.compile(r'<(p|li|div class="e")(?: [^>]*)?>((?:[^<]|</?b>|</?i>)+)</(?:p|li|div)>')


def words(key, value):
    """The texts in a fighter's field; inputs and numbers are left out."""
    if isinstance(value, str):
        return [value]
    if key in ("story", "tips"):
        return list(value)
    pick = {"system": (0, 1), "strings": (1,), "combos": (0, 4), "moves": (4,), "facts": (1,)}[key]
    return [row[i] for row in value for i in pick if i < len(row) and row[i]]


def replace(value, new):
    if isinstance(value, str):
        return new.get(value, value)
    if isinstance(value, (list, tuple)):
        return type(value)(replace(v, new) for v in value)
    return value


def load():
    p = os.path.join(HERE, "guide_copy.json")
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as f:
        return {k: v for k, v in json.load(f).items() if v.strip() and v != k}


def fighters(FIGHTERS, STAGES, new):
    for f in FIGHTERS:
        for k, _ in FIELDS:
            if k in f:
                f[k] = replace(f[k], new)
    return FIGHTERS, [tuple(s[:3]) + (new.get(s[3], s[3]),) for s in STAGES]


def prose(pages, new, skip):
    """Texts of the other pages. Gives back [(page title, [texts])] and puts the new ones in. ** = bold."""
    parts = []
    for n, body in enumerate(pages):
        if n in skip:
            continue
        name = re.search(r'aria-label="([^"]+)"', body)
        found = [m[2] for m in PROSE.finditer(body)]
        found = [t for t in dict.fromkeys(found) if len(re.sub("<[^>]+>", "", t)) > 12]
        if found:
            parts.append((n + 1, name[1] if name else "", [plain(t) for t in found]))
        for t in found:
            if plain(t) in new:
                safe = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(new[plain(t)], quote=False))
                pages[n] = pages[n].replace(">%s<" % t, ">%s<" % safe)
    return parts


def plain(t):
    return html.unescape(re.sub("</?i>", "", re.sub("</?b>", "**", t)))


FORM = r"""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Guide copy form</title><meta name="viewport" content="width=device-width">
<style>body{margin:0;background:#160B2E;color:#eee;font:16px/1.5 Segoe UI,Arial}header{position:sticky;top:0;background:#0B051D;border-bottom:4px solid #FF1E6E;padding:12px 20px;display:flex;gap:14px;align-items:center;flex-wrap:wrap;z-index:2}
h1{font:italic 900 22px Arial Black,Arial;color:#FFD600;margin:0}main{max-width:860px;margin:auto;padding:20px}button{font:700 15px Segoe UI;background:#00E5FF;color:#0B051D;border:0;padding:9px 16px;cursor:pointer}button.two{background:#3b1a86;color:#fff}
details{background:#221244;margin:10px 0;border-left:5px solid #00E5FF}details.done{border-color:#39FF14}summary{cursor:pointer;padding:12px 16px;font-weight:700;font-size:18px}summary small{font-weight:400;opacity:.75}.in{padding:4px 16px 16px}
h3{color:#00E5FF;margin:16px 0 4px;font-size:15px}textarea{width:100%;box-sizing:border-box;background:#fff;color:#160B2E;border:2px solid #fff;font:15px/1.45 Segoe UI,Arial;padding:7px;resize:vertical;margin-top:6px}textarea.new{border-color:#39FF14}
.c{font-size:12px;opacity:.8;display:flex;justify-content:space-between}.c.long{color:#FFD600;opacity:1}.c a{color:#00E5FF;cursor:pointer}</style>
<header><h1>GUIDE COPY FORM</h1><button id=save>Save my texts</button><button id=copy class=two>Copy for chat</button><span id=n></span></header>
<main><p>Open only the sections you want to change. Everything holds the current text; whatever you don't touch stays as it is. Your typing is kept in this browser until you're done.</p>
<p>Signs like <b>{qcf+2}</b> become button pictures, <b>**word**</b> becomes bold. The counter turns yellow when a text is much longer than the old one and may not fit the page.</p><div id=f></div></main>
<script>const D=@@DATA@@,K="guide_copy";let N=JSON.parse(localStorage.getItem(K)||"{}");const f=document.getElementById("f");
function count(){const n=Object.keys(N).length;document.getElementById("n").textContent=n?n+" changed":"nothing changed yet"}
for(const [name,groups] of D){const d=document.createElement("details"),s=document.createElement("summary"),b=document.createElement("div");b.className="in";s.textContent=name+" ";const m=document.createElement("small");s.append(m);d.append(s,b);f.append(d);
 const all=[];const mark=()=>{const k=all.filter(o=>o in N).length;m.textContent=k?"("+k+" changed)":"";d.classList.toggle("done",k>0);count()};
 for(const [h,list] of groups){if(h){const x=document.createElement("h3");x.textContent=h;b.append(x)}
  for(const o of list){all.push(o);const t=document.createElement("textarea"),c=document.createElement("div"),l=document.createElement("span"),r=document.createElement("a");t.value=N[o]??o;t.rows=Math.max(1,Math.ceil(o.length/95));c.className="c";r.textContent="put the old text back";c.append(l,r);b.append(t,c);
   const up=()=>{const v=t.value.trim();if(v&&v!==o)N[o]=v;else delete N[o];t.classList.toggle("new",o in N);r.style.display=o in N?"":"none";l.textContent=v.length+" / "+o.length+" characters";c.classList.toggle("long",v.length>o.length*1.15+10);localStorage.setItem(K,JSON.stringify(N));mark()};
   t.oninput=up;r.onclick=()=>{t.value=o;up()};up()}}}
document.getElementById("save").onclick=()=>{const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([JSON.stringify(N,null,1)],{type:"application/json"}));a.download="guide_copy.json";a.click()};
document.getElementById("copy").onclick=async e=>{await navigator.clipboard.writeText("My guide texts:\n"+JSON.stringify(N,null,1));e.target.textContent="Copied, paste it in the chat"};count()</script></html>"""


def main(folder):
    from guide_text import FIGHTERS, STAGES
    with open(os.path.join(folder, "copy_parts.json"), encoding="utf-8") as f:
        parts = json.load(f)
    seen = set()

    def fresh(texts):
        out = [t for t in dict.fromkeys(texts) if t not in seen]
        seen.update(out)
        return out
    data = [[f["name"], [[label, w] for k, label in FIELDS if k in f for w in [fresh(words(k, f[k]))] if w]] for f in FIGHTERS]
    data.append(["The stages", [[s[1], w] for s in STAGES for w in [fresh([s[3]])] if w]])
    other = [["Page %d%s" % (n, ": " + t if t else ""), [["", w]]] for n, t, texts in parts for w in [fresh(texts)] if w]
    data = other[:5] + data + other[5:]
    out = os.path.join(folder, "Guide copy form.html")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(FORM.replace("@@DATA@@", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))
    print("form: %d sections, %d texts: %s" % (len(data), len(seen), out))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    sys.path.insert(0, HERE)
    main(sys.argv[1])
