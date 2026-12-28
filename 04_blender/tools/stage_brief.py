"""Writes the page with sizes, triangle counts and prompts for all stages of stage_designs.py: 07_test/stages/brief/index.html

    <FightingEngine python> stage_brief.py        first build every stage with build_stage.py <name> --pictures
"""
import base64
import html
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(os.path.dirname(os.path.dirname(HERE)))
from stage_designs import STAGES  # noqa: E402

E=html.escape
pic=lambda n,s:"data:image/jpeg;base64,"+base64.b64encode(open("07_test/stages/pictures/%s_%s.jpg"%(n,s),"rb").read()).decode()
EXTRA={"NeonAlley":"Engine adds: falling rain, five coloured point lights, one flickering sign, glow, fog. Fence breaks into a yard on the same level.",
"FreightTrain":"Engine adds: the land races past under a standing train, wind dust, low sun, haze. Barrier breaks to a car 0.9 m lower.",
"MoonFlowers":"Engine adds: drifting petals, moonlight, night mist. No visible walls; the arena ends 22 m out.",
"TempleCourt":"Engine adds: slow snowfall, cold clear light, distance haze. Gate breaks to a garden 1.8 m lower.",
"SchoolRoof":"Engine adds: low evening sun, two warm lamps, haze over the city. Fence breaks to the gym roof 2.2 m lower."}
TONE={"NeonAlley":("#1a1030","#f3e9ff"),"FreightTrain":("#a8451f","#fff4e6"),"MoonFlowers":("#16264f","#e8efff"),"TempleCourt":("#dfe8f1","#16202c"),"SchoolRoof":("#7b3f55","#fff0ea")}
secs=[]; total=0
AG="You are making a matching set of %d game models for one fighting game stage: \"%s\". %s Use one consistent style, color mood and level of detail for the whole set: realistic, slightly stylized, like a modern 3D fighting game. Make each object as a separate model, never a scene. For every model: one single object, front facing the viewer, closed back and sides, flat bottom, no ground plate, no people, no readable text or logos, no baked shadows or light, no transparent parts. Settings: triangle mesh at the triangle count I give, 2K textures with PBR maps (base color, roughness, metallic, normal), export GLB. Name each file exactly as I name it. Start with the first object and wait for my OK on the look before you make the others."
for n,s in STAGES.items():
    bg,fg=TONE[n]; A=s["arena"]; total+=len(s["assets"])
    size="%g × %g m"%(A["right"]-A["left"],2*A["half"])
    rows="".join('<tr><td><b>%s.glb</b></td><td>%s</td><td>%s</td><td>%d×</td><td><details><summary>Prompt</summary><p id="%s">%s</p><button data-c="%s">Copy prompt</button></details></td></tr>'%(a["name"]," × ".join("%g"%v for v in a["size"]),format(a["triangles"],","),len(a["places"]),n+a["name"],E(a["text"]),n+a["name"]) for a in s["assets"])
    who="".join('<tr><td><b>%s.glb</b></td><td>%.2f m</td><td>%s</td><td><details><summary>Prompt</summary><p id="%s">%s</p><button data-c="%s">Copy prompt</button></details></td></tr>'%(p["name"],p["height"],E(p["motion"]),n+"_p_"+p["name"],E(p["text"]),n+"_p_"+p["name"]) for p in s.get("people",[]))
    if who: who='<h3>Animated background people (optional)</h3><table class="stack"><thead><tr><th>File</th><th>Height</th><th>Motion</th><th>Text</th></tr></thead><tbody>'+who+'</tbody></table>'
    ims="".join('<tr><td><b>%s.png</b></td><td>%d × %d%s</td><td><details><summary>Prompt</summary><p id="%s">%s</p><button data-c="%s">Copy prompt</button></details></td></tr>'%(i["name"],*i["size"],", transparent" if i["clear"] else "",n+"_i_"+i["name"],E(i["text"]),n+"_i_"+i["name"]) for i in s["images"])
    secs.append(f'''<section id="{n}" style="--b:{bg};--f:{fg}"><div class="in"><h2>{E(s["title"])}</h2><p class="lead">{E(s["idea"])}</p>
<div class="pics"><figure><img src="{pic(n,"engine")}" alt="Blockout of {E(s["title"])} from the fight camera"><figcaption>Fight camera, drawn by the engine.</figcaption></figure><figure><img src="{pic(n,"above")}" alt="Blockout of {E(s["title"])} from above"><figcaption>From above, with two figures 1.8 m tall. Fighting area {size}.</figcaption></figure></div>
<p>Inspired by {E(s["inspired"])}. {E(EXTRA[n])}</p>
<h3>First message for the Meshy agent</h3><div class="msg"><p id="{n}_a">{E(AG%(len(s["assets"]),s["title"],s["idea"]))}</p><button data-c="{n}_a">Copy message</button></div>
<h3>Models for Meshy</h3><table class="stack"><thead><tr><th>File</th><th>Width × depth × height, m</th><th>Triangles</th><th>Used</th><th>Text</th></tr></thead><tbody>{rows}</tbody></table>
{who}
<h3>Pictures for an image generator</h3><table class="stack"><thead><tr><th>File</th><th>Pixels</th><th>Text</th></tr></thead><tbody>{ims}</tbody></table>
<p class="path">Folder: <code>07_test/stages/assets/{n}/</code></p></div></section>''')
nav="".join('<a href="#%s">%s</a>'%(n,E(s["title"])) for n,s in STAGES.items())
page=f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Stage asset brief</title>
<meta name="claude:search" content="Design brief for five 3D fighting game stages: neon alley, freight train, moonlit flower field, temple courtyard and school rooftop. Shows blockout pictures of each stage and lists every model with size, triangle count and a prompt to copy into Meshy, plus texture and sky prompts.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=Barlow:wght@400;600&display=swap">
<style>:root{{color-scheme:light dark;--bg:light-dark(#fff,#14151a);--ink:light-dark(#17181d,#ececf1)}}:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}html{{scroll-padding-top:20px}}body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 Barlow,system-ui,sans-serif;overflow-x:clip}}
h1,h2,h3{{font-family:"Barlow Condensed",Impact,sans-serif;line-height:1.05;margin:0}}h1{{font-size:clamp(34px,5vw,52px)}}h2{{font-size:clamp(32px,4.4vw,46px)}}h3{{font-size:25px;margin:34px 0 10px}}
.in{{max-width:1240px;margin:auto;padding:clamp(30px,5vw,64px) max(4vw,16px)}}p{{max-width:70ch}}.lead{{font-size:20px}}img{{display:block;width:100%;border-radius:6px}}
section{{background:var(--b);color:var(--f)}}.pics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:16px;margin:22px 0}}figure{{margin:0}}figcaption{{font-size:15px;padding-top:6px}}
nav{{display:flex;gap:10px;overflow-x:auto;padding:18px 0 4px}}nav a{{flex:none;color:inherit;border:1.5px solid;border-radius:6px;padding:10px 14px;text-decoration:none;font-weight:600}}
table{{border-collapse:collapse;width:100%;font-size:16px}}th{{text-align:start;font-weight:600}}th,td{{padding:9px 14px 9px 0;border-bottom:1px solid color-mix(in srgb,currentColor 30%,transparent);vertical-align:top}}
summary{{cursor:pointer;font-weight:600;min-height:28px}}button{{font:600 16px Barlow,sans-serif;min-height:44px;padding:0 18px;border:0;border-radius:6px;background:var(--f,var(--ink));color:var(--b,var(--bg));cursor:pointer}}
.msg{{border:1.5px solid color-mix(in srgb,currentColor 45%,transparent);border-radius:6px;padding:4px 18px 18px}}a:focus-visible,button:focus-visible,summary:focus-visible{{outline:3px solid;outline-offset:3px}}code{{overflow-wrap:anywhere}}
ol li,ul li{{margin:7px 0;max-width:74ch}}.two{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr));gap:0 48px}}
@media(max-width:700px){{.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px;border-bottom:1px solid color-mix(in srgb,currentColor 30%,transparent)}}.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em}}.stack td::before{{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em}}}}
</style></head><body>
<header class="in"><h1>Five stages, {total} models to generate</h1><p class="lead">Each stage already exists as a playable blockout. Put a finished file with the right name in the stage's folder, run one command, and it takes the place of its stand-in.</p><nav>{nav}</nav>
<div class="two"><div><h3>Settings for every model</h3><ul>
<li><b>Model:</b> a triangle-mesh model with a triangle target. Meshy T2.5 takes 100 to 30,000.</li><li><b>Triangles:</b> the number in the table. 50% more is fine; beyond that the builder thins the model out.</li>
<li><b>Textures:</b> 2K, PBR on. If there is a "remove lighting" switch, turn it on.</li><li><b>Export:</b> GLB with textures inside. Not STL or 3MF.</li>
<li><b>One object per file.</b> No scene, no ground plate, no animation or skeleton.</li><li><b>Front:</b> the side you see in Meshy's front view must be the object's front.</li>
<li><b>No see-through parts.</b> Fences and the moon come as transparent PNG from an image generator.</li><li><b>Prompt limit:</b> 800 characters. All prompts here are shorter.</li></ul></div>
<div><h3>What the builder does for you</h3><ul><li>Scales to the size in the table; the size in your file doesn't matter, only its proportions.</li><li>Sets it on the floor, centred, and places every copy.</li><li>Shrinks textures above 2048 pixels.</li>
<li>Makes neon and windows glow from their own colours.</li><li>Gives the fighters their own neutral light, so they stay readable in dark stages.</li><li>Adds arena walls, breakable wall, drop, light, fog, rain, snow, petals and shadows.</li><li>Reports what is missing, too heavy or turned the wrong way.</li></ul>
<h3>Animated people, step by step</h3><ul><li>Generate with texture, in A-pose, at most 20,000 triangles.</li><li>In Meshy: Rig as biped, set the height from the table, then choose one preset motion that loops.</li><li>Export the animated version <b>with skin</b> as GLB, one motion per file. Choose 60 fps if it asks.</li><li>Leave a person out and the stage still works. They can't be hit.</li></ul>
<h3>Sky and floor pictures</h3><ul><li><b>Floor:</b> seamless square, 2048 px; one tile covers 4 m (train land: 14 m).</li><li><b>Sky:</b> 4096 × 2048 px, left and right edges match, horizon one quarter up from the bottom.</li></ul></div></div>
<h3>Order that saves credits</h3><ol><li>Make one stage first. The temple courtyard shows the most with ordinary solid objects.</li><li>In it, make the largest model first and settle the style. Then the rest with the same agent chat.</li><li>Save each file under the exact name into the stage's folder.</li><li>Run <code>python 04_blender/tools/build_stage.py TempleCourt</code>, or ask Claude to. Read its report.</li><li>Open <code>07_test/stages/TempleCourt/stage.json</code> in the editor with Stage, Open Stage. Use Save as before you change anything there: testing saves the stage too.</li></ol></header>
{"".join(secs)}
<script>{{for(const c of document.querySelectorAll('.stack td'))c.dataset.l=c.closest('table').rows[0].cells[c.cellIndex].textContent;
document.addEventListener('click',async e=>{{const b=e.target.closest('button[data-c]');if(!b)return;const t=document.getElementById(b.dataset.c),o=b.textContent;try{{await navigator.clipboard.writeText(t.textContent);b.textContent='Copied'}}catch{{const r=document.createRange();r.selectNodeContents(t);const s=getSelection();s.removeAllRanges();s.addRange(r);b.textContent='Selected: press Ctrl+C'}}setTimeout(()=>b.textContent=o,1800)}})}}</script></body></html>'''
os.makedirs("07_test/stages/brief",exist_ok=True); open("07_test/stages/brief/index.html","w",encoding="utf-8").write(page); print(total,"models",sum(len(s["images"]) for s in STAGES.values()),"pictures",len(page)//1024,"KB")
