"""Look of the Player's Guide: colours, boxes, buttons and arrows. The text is in guide_text.py, the pages are made by build_guide.py."""
import base64
import html
import io
import math
import os
import re

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ART = os.path.join(ROOT, "04_blender", "renders", "guide")
STAGES = os.path.join(ROOT, "07_test", "stages", "pictures")
PORTRAITS = os.path.join(ROOT, "04_blender", "renders", "portraits")

ARROW = dict(b="&#8592;", f="&#8594;", u="&#8593;", d="&#8595;", df="&#8600;", db="&#8601;", uf="&#8599;", ub="&#8598;")
MOTION = dict(qcf="d.df.f", qcb="d.db.b", dp="f.d.df")
COLOUR = {}
for names, c in (("1 LP X P", "cy"), ("2 HP Y B", "mg"), ("3 LK A K", "li"), ("4 HK Bb G", "pu"), ("HB", "go")):
    for n in names.split():
        COLOUR[n] = c

CSS = """
@page{size:148mm 210mm;margin:0}*{box-sizing:border-box}html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
:root{--mg:#FF1E6E;--uv:#160B2E;--cy:#00E5FF;--go:#FFD600;--li:#39FF14;--pa:#F7F2FF;--ink:#0B051D;--pu:#9D4EDD}
body{margin:0;background:#444;font:9.6pt/1.35 Arial,Helvetica,sans-serif;color:var(--ink)}
.pg{position:relative;width:148mm;height:210mm;overflow:hidden;break-after:page;background:var(--pa);padding:8mm 9mm 13mm}
.pg:last-child{break-after:auto}
.pg.l{background-image:linear-gradient(#e6daf8 1px,transparent 1px),linear-gradient(90deg,#e6daf8 1px,transparent 1px);background-size:6mm 6mm}
.pg.k{background:var(--uv);color:#fff}
.bg{position:absolute;inset:0;width:100%;height:100%}.on{position:relative}
.t{position:relative;display:inline-block;white-space:nowrap;font:italic 900 25pt/1 "Arial Black",Impact,sans-serif;letter-spacing:-.6px;text-transform:uppercase;margin:0;padding:0 .1em .06em 0}
.t:before{content:attr(data-t);position:absolute;left:4px;top:4px;color:var(--ink);z-index:0}
.k .t:before,.band .t:before{color:#ff1e6e66}
.t span{position:relative;background:linear-gradient(180deg,#FFD600 8%,#FF1E6E 62%,#7B2CBF 100%);-webkit-background-clip:text;background-clip:text;color:transparent;-webkit-text-stroke:1.3px var(--ink)}
.band .t span,.k .t span{-webkit-text-stroke:.5px #fff}
.band{position:relative;margin:-8mm -9mm 3.4mm;padding:5.5mm 9mm 4mm;background:var(--uv);color:#fff}
.band .e{color:var(--cy);font:700 10.5pt/1.2 Bahnschrift,"Arial Narrow",Arial;letter-spacing:.8px;text-transform:uppercase;margin-top:1mm}
.trim{height:10px;background:conic-gradient(from 45deg,var(--mg) 25%,var(--go) 0 50%,var(--mg) 0 75%,var(--cy) 0) 0 0/20px 10px;border-top:1.5px solid var(--ink);border-bottom:1.5px solid var(--ink)}
.band+.trim{margin:-3.4mm -9mm 3.4mm}
h3{display:table;font:700 11pt/1 Bahnschrift,"Arial Narrow",Arial;text-transform:uppercase;letter-spacing:.7px;color:#fff;background:var(--uv);border-left:5px solid var(--cy);padding:4px 14px 4px 8px;margin:3mm 0 1.6mm;transform:skewX(-10deg)}
p{margin:0 0 1.8mm;overflow-wrap:anywhere}
.box{position:relative;border:2.5px solid var(--ink);background:#fff;box-shadow:inset 0 0 0 1px #fff,4px 4px 0 var(--ink);padding:2.4mm 3mm;margin:0 0 3.4mm}
.box.d{background:var(--uv);color:#fff;border-color:var(--ink)}.box p:last-child{margin:0}
.tip{border:2.5px solid var(--li);background:var(--uv);color:#fff;padding:2.4mm 3mm 2.4mm 15mm;position:relative;margin:2mm 0;min-height:14mm;font-size:9pt}
.tip b.h{display:block;color:var(--li);font:italic 900 10pt/1.2 "Arial Black",Arial;text-transform:uppercase}
.tip img{position:absolute;left:2.4mm;top:2.2mm;width:10mm;image-rendering:pixelated}
table{border-collapse:collapse;width:100%;font-size:8.6pt;line-height:1.24;background:#fff;border:2px solid var(--ink)}
th{background:var(--mg);color:#fff;text-align:left;font:700 8.4pt/1.1 Bahnschrift,Arial;letter-spacing:.5px;text-transform:uppercase;padding:3px 6px}
td{padding:2.6px 6px;border-top:1px solid #d9cdee;vertical-align:middle}tr:nth-child(odd) td{background:#f3ecfd}
td b{font-size:8.7pt}td.n{white-space:nowrap;text-align:center;width:1%}td.i{white-space:nowrap;width:1%}td.i .in{flex-wrap:nowrap}
.k table td{color:var(--ink)}
.fd{font:700 8pt/1 Consolas,monospace;background:var(--ink);color:var(--cy);border-radius:7px;padding:2px 6px;display:inline-block}
.in{display:inline-flex;align-items:center;gap:2px;vertical-align:middle;flex-wrap:wrap;row-gap:2px}
.ar{background:var(--ink);color:var(--cy);border:1.2px solid var(--go);border-radius:9px;padding:0 5px;font:700 10.5pt/15px "Segoe UI Symbol",Arial;letter-spacing:1px}
.ho{background:var(--mg);color:#fff;border:1.2px solid var(--ink);border-radius:9px;padding:0 5px;font:700 8pt/15px Arial}
.bu{border-radius:50%;min-width:17px;height:17px;padding:0 3px;border:1.5px solid var(--ink);font:900 7.4pt/14px Arial;text-align:center;color:var(--ink);display:inline-block}
.bu.w{border-radius:9px}
.cy{background:var(--cy)}.mg{background:var(--mg);color:#fff}.li{background:var(--li)}.pu{background:var(--pu);color:#fff}.go{background:var(--go)}
.lnk{font:900 25pt/8px Georgia,serif;color:#9D4EDD;margin:0 3px;position:relative;top:-5px;height:15px}.d .lnk,.tip .lnk{color:#C77DFF}.pf{font:900 13pt/1 Arial;color:var(--mg)}.kc{display:inline-block;text-align:center;border:2px solid var(--ink);border-bottom-width:4px;border-radius:5px;background:#fff;min-width:22px;font:900 11pt/13px "Segoe UI Symbol",Arial;padding:1px 3px}.kc small{display:block;font:700 5.6pt/6px Arial;opacity:.65}.pl{font:900 9pt/1 Arial;color:var(--mg)}.d .pl,.k .pl{color:var(--go)}.se{color:#7B2CBF;font:900 9pt/1 Arial;margin:0 1px}.d .se{color:var(--go)}
.ca{color:var(--mg);font:900 9pt/1 Consolas,monospace;margin:0 1px}.wo{font:700 7.6pt/15px Bahnschrift,Arial;background:#e3d5fa;color:var(--ink);border-radius:3px;padding:0 4px;text-transform:uppercase}
.no{position:absolute;bottom:4mm;z-index:5;display:flex;align-items:center;gap:6px;font:900 10pt/1 "Arial Black",Arial;color:var(--uv)}.k .no{color:var(--go)}
.no img{height:28px;image-rendering:pixelated}.no small{font:700 7pt/1 Bahnschrift,Arial;letter-spacing:.6px;text-transform:uppercase;opacity:.75}
.no.e{left:9mm}.no.o{right:9mm;flex-direction:row-reverse}
.two{display:grid;grid-template-columns:1fr 1fr;gap:3.4mm}
.bar{display:grid;grid-template-columns:24mm 1fr;align-items:center;font:700 8.4pt/1 Bahnschrift,Arial;margin:1.1mm 0;text-transform:uppercase}
.bar i{display:inline-block;width:8.2%;height:8px;border:1.2px solid var(--ink);margin-right:1.4%;background:#ddd2ef}.bar i.y{background:linear-gradient(90deg,var(--mg),var(--go))}
.com{border:2px solid var(--ink);border-left:6px solid var(--mg);background:#fff;padding:1.5mm 2.4mm;margin:0 0 1.7mm;box-shadow:3px 3px 0 var(--ink);position:relative;padding-right:23mm}
.com .r{position:absolute;right:2mm;top:50%;transform:translateY(-50%);text-align:center;font:italic 900 14pt/1 "Arial Black",Arial;color:var(--mg)}.com .r small{display:block;font:700 7pt/1.2 Bahnschrift,Arial;color:var(--ink)}
.com .h{font:700 8.6pt/1.2 Bahnschrift,Arial;text-transform:uppercase;color:#7B2CBF;margin-bottom:2px}.com .c{font-size:8.4pt;margin-top:2px}
ol,ul{margin:0 0 2mm;padding-left:5mm}li{margin:.7mm 0}a{color:inherit}
.cap{font:700 7.8pt/1.2 Bahnschrift,Arial;text-transform:uppercase;letter-spacing:.4px}
"""


def picture(path, wide=None, jpg=False, cut=False):
    im = Image.open(path)
    if cut:
        im = im.crop(im.getbbox())
    if wide and im.width > wide:
        im = im.resize((wide, round(im.height * wide / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    if jpg:
        im.convert("RGB").save(b, "JPEG", quality=86)
    else:
        im.save(b, "PNG", optimize=True)
    return "data:image/%s;base64,%s" % ("jpeg" if jpg else "png", base64.b64encode(b.getvalue()).decode())


def art(name, wide=760):
    return picture(os.path.join(ART, name + ".png"), wide, cut=True)


def title(text, size=None):
    return '<h1 class="t" data-t="%s"%s><span>%s</span></h1>' % (html.escape(text), ' style="font-size:%spt"' % size if size else "", html.escape(text))


def keys(text):
    """'df+2, qcf+HP ~> (dash) ...' as buttons and arrows. Directions in small letters, sequences with dots (d.db.b), [f] = hold."""
    out = []
    for word in re.findall(r"\([^)]*\)|~>|>|,|/|[^\s,>/()]+", text):
        if word[0] == "(":
            out.append('<span class="wo">%s</span>' % html.escape(word[1:-1]))
        elif word == "~>":
            out.append('<span class="ca">~&gt;</span>')
        elif word == ">":
            out.append('<span class="lnk">,</span>')
        elif word in ",/":
            out.append('<span class="se">%s</span>' % {",": ",", "/": "or"}[word])
        else:
            bits = []
            if word[0] == ":":                                  # perfect input: the button after the colon
                out.append('<span class="pf">:</span>')
                word = word[1:]
            word, _, slide = word.partition("~")               # 2~b = slide on to back at once
            m = re.fullmatch(r"(f+|[udbf]{1,2}|qcf|qcb|dp)([1-4].*)", word)      # typed the short way: df2, fff2, qcf1
            if m:
                word = (".".join(m[1]) if set(m[1]) == {"f"} else m[1]) + "+" + m[2]
            elif word == "ff":
                word = "f.f"
            for part in word.split("+"):
                hold = part.startswith("[")
                part = part.strip("[]")
                part = " ".join(MOTION.get(x, x) for x in part.split(".")).replace(".", " ")
                if all(x in ARROW for x in part.split()):
                    a = "".join(ARROW[x] for x in part.split())
                    bits.append('<span class="%s">%s</span>' % (("ho", "HOLD " + a) if hold else ("ar", a)))
                elif part in COLOUR:
                    bits.append('<span class="bu %s%s">%s</span>' % (COLOUR[part], " w" if len(part) > 1 else "", part[0]if part == "Bb" else part))
                else:
                    raise SystemExit("unknown input %r in %r" % (part, text))
            out.append('<span class="pl">+</span>'.join(bits))
            if slide:
                out.append('<span class="ca">~</span><span class="ar">%s</span>' % ARROW[slide])
    return '<span class="in">%s</span>' % "".join(out)


def text(s):
    """Inputs inside running text stand in {braces}."""
    return re.sub(r"\{([^}]*)\}", lambda m: keys(m[1]), s)


def burst(words, size=26, style=""):
    pts = " ".join("%.1f,%.1f" % (50 + r * math.cos(math.pi * i / 16), 50 + r * math.sin(math.pi * i / 16)) for i in range(32) for r in [49 if i % 2 == 0 else 38])
    lines = words.split("|")
    t = "".join('<text x="50" y="%.1f" text-anchor="middle" font-family="Arial Black" font-weight="900" font-style="italic" font-size="%.1f" fill="#FF1E6E" stroke="#0B051D" stroke-width=".5">%s</text>'
                % (54 - 7 * (len(lines) - 1) + 14 * i, min(17, 100 / max(map(len, lines))), html.escape(x)) for i, x in enumerate(lines))
    return '<svg viewBox="0 0 100 100" style="position:absolute;width:%dmm;transform:rotate(-9deg);%s"><polygon points="%s" transform="translate(2.5 2.5)" fill="#0B051D"/><polygon points="%s" fill="#FFD600" stroke="#0B051D" stroke-width="1.6"/>%s</svg>' % (size, style, pts, pts, t)


def grid(horizon=55, sky=("#160B2E", "#7B2CBF", "#FF1E6E"), sun=True, height=142):
    """Sunset over a neon floor; horizon in % of the height."""
    h = height * horizon / 100
    s = ['<svg class="bg" viewBox="0 0 100 %d" preserveAspectRatio="none"><defs><linearGradient id="s%d" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/><stop offset=".6" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>'
         '<linearGradient id="q" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFD600"/><stop offset="1" stop-color="#FF1E6E"/></linearGradient></defs><rect width="100" height="%d" fill="#160B2E"/><rect width="100" height="%.1f" fill="url(#s%d)"/>' % (height, horizon, *sky, height, h, horizon)]
    if sun:
        s.append('<circle cx="50" cy="%.1f" r="27" fill="url(#q)"/>' % (h - 13))
        for i in range(4):
            y = h - 14 + 4 * i
            half = math.sqrt(27 ** 2 - (y + .4 - h + 13) ** 2)
            s.append('<rect x="%.1f" width="%.1f" y="%.1f" height="%.1f" fill="#a8267c"/>' % (50 - half, 2 * half, y, .5 + .35 * i))
    s.append('<rect y="%.1f" width="100" height="%.1f" fill="#1d0b45"/>' % (h, height - h))
    s += ['<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%d" stroke="#00E5FF" stroke-width=".28" opacity=".8"/>' % (50 + i * 3.2, h, 50 + i * 26, height) for i in range(-16, 17)]
    s += ['<line x1="0" x2="100" y1="%.1f" y2="%.1f" stroke="#FF1E6E" stroke-width=".32"/>' % ((h + (height - h) * (i / 9) ** 1.8,) * 2) for i in range(10)]
    return "".join(s) + "</svg>"


def tether(n=9, colour="#FFD600"):
    """The dotted glowing line between things."""
    return '<svg viewBox="0 0 %d 6" style="width:100%%;height:4mm;display:block">' % (n * 10) + "".join('<circle cx="%d" cy="%d" r="3" fill="%s" opacity=".3"/><circle cx="%d" cy="%d" r="1.6" fill="%s"/>' % ((5 + i * 10, 3 + (i % 2) * .6, c) * 2) for i in range(n) for c in [(colour, "#00E5FF")[i % 2]]) + "</svg>"
