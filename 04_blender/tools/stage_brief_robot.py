"""The robot version of the stage brief: everything the 3D generator needs as plain text to paste: one complete prompt per stage, from stage_designs.py.

    <FightingEngine python> stage_brief_robot.py      -> 07_test/stages/brief_robot/index.html and <stage>.txt
stage_brief.py writes the version for people.
"""
import html
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from stage_designs import PERSON, STAGES, TAIL  # noqa: E402

TONE = {"NeonAlley": ("#1a1030", "#f3e9ff"), "FreightTrain": ("#a8451f", "#fff4e6"), "MoonFlowers": ("#16264f", "#e8efff"), "TempleCourt": ("#dfe8f1", "#16202c"), "SchoolRoof": ("#7b3f55", "#fff0ea")}
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "07_test", "stages", "brief_robot")
RULES = """TASK
Generate %d separate static 3D models%s for one stage of a 3D fighting game. One model per list entry, never a whole scene. The list is sorted by importance: work from top to bottom. I may stop after any model.

RULES FOR EVERY STATIC MODEL
- @TAIL@
- Flat bottom. No transparent parts. No shadows or light baked into the texture.
- Triangle mesh. Target the triangle count of the entry; never more than 1.5 times that.
- Keep the proportions of the size given as width x depth x height in meters. Width runs left to right in the front view.
- 2K textures with PBR maps: base color, metallic, roughness, normal.
- Export: GLB, textures embedded, one file per model, file name exactly as given. No skeleton, no animation.
- All models share one style, color mood and level of detail.
%s
WORKFLOW
1. Make only the first model and show it to me. Wait for my OK on the style.
2. Then make the others one after another in the same style. Finish each model completely before you start the next. No extra variants unless I ask: my credits are limited.
3. If you lose track, continue at the first file name not made yet.
4. If something can't be done as asked, say so. Don't leave it out silently.""".replace("@TAIL@", TAIL.strip())
CHARACTERS = """
RULES FOR EVERY ANIMATED CHARACTER
- %s
- At most 20,000 triangles, textured. Rig as biped with the height given. Apply one preset motion that loops.
- Export: the animated GLB with skin, 60 fps if available, one motion per file, file name exactly as given.
""" % PERSON.strip()


def stage(s):
    who = s.get("people", [])
    lines = [RULES % (len(s["assets"]), " and %d animated character%s" % (len(who), "s" * (len(who) > 1)) if who else "", CHARACTERS if who else ""), "", "STAGE: " + s["title"], "Mood: " + s["idea"], "", "LIST"]
    for n, a in enumerate(sorted(s["assets"], key=lambda a: -a["size"][0] * a["size"][2]), 1):       # what fills most of the picture first
        lines.append("%d. %s.glb | %s m | %d triangles | %s" % (n, a["name"], " x ".join("%g" % v for v in a["size"]), a["triangles"], a["text"].replace(TAIL, "").strip()))
    for n, p in enumerate(who, len(s["assets"]) + 1):
        lines.append("%d. %s.glb | ANIMATED CHARACTER | height %.2f m | motion: %s | %s" % (n, p["name"], p["height"], p["motion"], p["text"].replace(PERSON, "").strip()))
    return "\n".join(lines)


def pictures(s):
    lines = ["Generate %d separate flat pictures for one stage of a 3D fighting game: %s. One picture per entry, PNG, file name and pixel size exactly as given. \"Transparent\" means a real alpha channel with hard edges." % (len(s["images"]), s["title"]), "Mood: " + s["idea"], ""]
    return "\n".join(lines + ["- %s.png | %d x %d%s | %s" % (i["name"], *i["size"], " | transparent" if i["clear"] else "", i["text"].strip()) for i in s["images"]])


def main():
    E, body, sizes, texts = html.escape, [], [], {}
    for n, s in STAGES.items():
        a, b = stage(s), pictures(s)
        texts[n] = a
        sizes.append(len(a))
        who = len(s.get("people", []))
        body.append('''<section id="%s" style="--b:%s;--f:%s"><div class="in"><h2>%s</h2><p>%d models%s. Paste into a new Meshy chat. Save the files in <code>07_test/stages/assets/%s/</code>.</p>
<button data-c="%s_m">Copy Meshy prompt</button><pre id="%s_m" tabindex="0">%s</pre>
<details><summary>Skies and floors: %d pictures for an image generator, not Meshy</summary><button data-c="%s_i">Copy picture prompt</button><pre id="%s_i" tabindex="0">%s</pre></details></div></section>'''
                    % (n, *TONE[n], E(s["title"]), len(s["assets"]), " and %d animated character%s (last in the list, optional)" % (who, "s" * (who > 1)) if who else "", n, n, n, E(a), len(s["images"]), n, n, E(b)))
    nav = "".join('<a href="#%s">%s</a>' % (n, E(s["title"])) for n, s in STAGES.items())
    page = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Stage asset brief (robot version)</title>
<meta name="claude:search" content="Robot version of the stage asset brief: five plain-text prompts, one per fighting game stage, to copy and paste into a 3D generation agent, each with rules, sizes, triangle counts and descriptions. A second prompt per stage covers sky and floor pictures.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@700&family=Barlow:wght@400;600&display=swap">
<style>:root{color-scheme:light dark;--bg:light-dark(#fff,#14151a);--ink:light-dark(#17181d,#ececf1);}:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 Barlow,system-ui,sans-serif;overflow-x:clip}
.in{max-width:1100px;margin:auto;padding:clamp(26px,4vw,52px) max(4vw,16px)}h1,h2{font-family:"Barlow Condensed",Impact,sans-serif;line-height:1.05;margin:0}h1{font-size:clamp(34px,5vw,50px)}h2{font-size:32px}p{max-width:70ch}
section{background:var(--b);color:var(--f)}nav{display:flex;flex-wrap:wrap;gap:10px}nav a{color:inherit;border:1.5px solid;border-radius:6px;padding:10px 14px;text-decoration:none;font-weight:600}button{font:600 18px Barlow,sans-serif;min-height:48px;padding:0 24px;border:0;border-radius:6px;background:var(--ink);color:var(--bg);cursor:pointer}section button{background:var(--f);color:var(--b)}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font:15px/1.5 ui-monospace,Consolas,monospace;border:1.5px solid color-mix(in srgb,currentColor 40%,transparent);border-radius:6px;padding:16px;max-height:52vh;overflow-y:auto}
details{border-bottom:1px solid color-mix(in srgb,currentColor 30%,transparent);padding:6px 0}summary{cursor:pointer;font-weight:600;min-height:44px;padding-top:9px}:focus-visible{outline:3px solid;outline-offset:3px}</style></head><body>
<header class="in"><h1>Robot version: one prompt per stage</h1><p>Each prompt is complete on its own: rules, sizes, triangle counts and descriptions. Do one stage, or stop anywhere in it. The most visible models come first, and whatever is missing stays a stand-in, so the stage remains playable.</p><nav>@NAV@</nav></header>
@BODY@
<script>{document.addEventListener('click',async e=>{const b=e.target.closest('button[data-c]');if(!b)return;const t=document.getElementById(b.dataset.c),o=b.dataset.o||(b.dataset.o=b.textContent);try{await navigator.clipboard.writeText(t.textContent);b.textContent='Copied'}catch{const r=document.createRange();r.selectNodeContents(t);const s=getSelection();s.removeAllRanges();s.addRange(r);b.textContent='Selected: press Ctrl+C'}setTimeout(()=>b.textContent=o,1800)})}</script></body></html>"""
    page = page.replace("@NAV@", nav).replace("@BODY@", "\n".join(body))
    os.makedirs(OUT, exist_ok=True)
    for name, text in [("index.html", page)] + [(n + ".txt", t) for n, t in texts.items()]:
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    print("prompt lengths:", dict(zip(STAGES, sizes)))


if __name__ == "__main__":
    main()
