"""Player's Guide of the King of Iron Fish Tournament: one HTML file with everything inside, and the PDF (A5) made from it.

    <Python with Pillow> 07_test/players_guide/build_guide.py <folder for the result>

Text: guide_text.py and this file. Look: layout.py. Pictures: 04_blender/renders/guide and portraits (made by 04_blender/tools/portrait.py), 07_test/stages/pictures; they stay on this PC.
Needs Google Chrome or Edge for the PDF.
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import copy_form  # noqa: E402
from guide_text import FIGHTERS, STAGES  # noqa: E402
from layout import ART, CSS, PORTRAITS, STAGES as SHOTS, art, burst, grid, keys, picture, tether, text, title  # noqa: E402

NEW = copy_form.load()                                              # the user's own words, see copy_form.py
FIGHTERS, STAGES = copy_form.fighters(FIGHTERS, STAGES, NEW)
REPO = "https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1"
LOGO = picture(os.path.join(ART, "logo.png"))
pages = []


def page(body, kind="l", number=True):
    n = len(pages) + 1
    foot = '<div class="no %s"><img src="%s"><span>%d</span><small>King of Iron Fish Tournament</small></div>' % ("e" if n % 2 == 0 else "o", LOGO, n) if number else ""
    pages.append('<section class="pg %s">%s%s</section>' % (kind, body, foot))


def band(t, sub="", size=22):
    return '<div class="band" aria-label="%s">%s%s</div><div class="trim"></div>' % (t, title(t, size), '<div class="e">%s</div>' % sub if sub else "")


def table(head, rows, first="b"):
    return "<table><tr>%s</tr>%s</table>" % ("".join("<th>%s</th>" % h for h in head), "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % (("<b>%s</b>" % c) if i == 0 and first == "b" else c) for i, c in enumerate(r)) for r in rows))


def tip(head, words):
    return '<div class="tip"><img src="%s"><b class="h">%s</b>%s</div>' % (LOGO, head, text(words))


def rows(pairs):
    return "".join("<p><b>%s.</b> %s</p>" % (a, text(b)) for a, b in pairs)


# ---------------------------------------------------------------- cover
crest = '<div style="position:absolute;left:50%%;top:%s;transform:translateX(-50%%);width:%dmm;height:%dmm;border-radius:50%%;background:radial-gradient(#3b1a86,#160B2E);border:1.4mm solid #FFD600;box-shadow:0 0 0 .8mm #0B051D,0 0 0 1.8mm #00E5FF,0 0 0 2.4mm #0B051D;display:flex;align-items:center;justify-content:center"><img src="%s" style="width:74%%;image-rendering:pixelated"></div>'
page(grid(58) + '<div class="on" style="text-align:center;margin-top:1mm">%s<br>%s<div style="font:700 12.5pt/1.3 Bahnschrift,Arial;color:#00E5FF;letter-spacing:2px;margin-top:2mm">SIX FIGHTERS &#9670; EIGHT STAGES &#9670; NO MERCY</div></div>' % (title("King of", 25), title("Iron Fish", 45))
     + '<div class="on" style="text-align:center;margin-top:1mm">%s</div>' % title("Tournament", 30)
     + "".join('<img src="%s" style="position:absolute;%s">' % (art(n), s) for n, s in (
         ("zaki_hero", "left:3mm;top:84mm;height:58mm"), ("akira_x", "right:4mm;top:82mm;height:58mm"), ("donald_hero", "left:41mm;top:88mm;height:56mm"),
         ("terry_hero", "left:3mm;top:114mm;height:64mm"), ("alice_hero", "left:43mm;top:125mm;height:51mm"), ("paul_hero", "right:3mm;top:118mm;height:61mm")))
     + '<div style="position:absolute;left:0;right:0;bottom:0;height:26mm;background:#160B2E"><div class="trim"></div><div style="text-align:center;padding-top:4mm">%s<div style="font:700 9pt/1.2 Bahnschrift,Arial;color:#fff;letter-spacing:1px;margin-top:1mm">FOR FIGHTINGENGINE 0.1.0 &#9670; TEST BUILD QA 3</div></div></div>' % title("Player's Guide", 27)
     + crest % ("70mm", 24, 24, LOGO) + burst("MAX|FLEX!", 27, "right:3mm;top:63mm"), "k", False)

# ---------------------------------------------------------------- welcome (contents filled in at the end)
page("@@CONTENTS@@")

page(band("Get in the ring", "From zero to first punch in ten minutes")
     + '<h3>Install</h3><ol><li>Install <b>FightingEngine 0.1.0</b> from fightingengine.com. It is not part of this package, and other versions may not work.</li><li>Copy the whole package to your hard disk, for example to Documents.</li><li>Double-click <b>Check files</b>. It should say "All complete".</li></ol>'
     + '<h3>Play</h3><ol><li>Start the FightingEngine editor.</li><li>Choose <b>File &gt; Play Match Pack&hellip;</b> and pick <b>roster.json</b> in the folder MatchPack.</li><li>Pick two fighters and a stage. Fight!</li></ol>'
     + '<h3>Practise against a dummy</h3><p>Press Ctrl+O and open a fighter from the folder Projects, for example <b>Projects\\Paul\\character.fedef</b>. Then choose <b>Emulator Settings &gt; Match Setup&hellip; &gt; 2P Opponent</b>, pick <b>Projects\\TekkenDummy\\character.fedef</b> and start the emulator. The dummy can guard, get up and hit back.</p>'
     + '<div class="box"><b>In the editor you also find</b> every fighter\'s complete Move List with all inputs. This guide shows the moves that matter; the list shows everything.</div>'
     + tip("Fish says", "First ten minutes: pick anybody, press everything, win one round. Then read on!"))

pad = '<svg viewBox="0 0 330 130" style="width:66%%;display:block;margin:0 auto 1mm">%s</svg>' % (
    '<rect x="3" y="3" width="324" height="124" rx="20" fill="#24104f" stroke="#0B051D" stroke-width="3"/><circle cx="78" cy="66" r="48" fill="#0B051D" stroke="#FFD600" stroke-width="2"/>'
    + "".join('<text x="%d" y="%d" fill="%s" font-size="17" font-family="Segoe UI Symbol,Arial" text-anchor="middle">%s</text><text x="%d" y="%d" fill="#fff" font-size="8.5" font-family="Consolas" text-anchor="middle">%s</text>' % (x, y, "#00E5FF", a, x, y + 10, n)
              for x, y, a, n in ((78, 32, "&#8593;", "u"), (78, 97, "&#8595;", "d"), (45, 65, "&#8592;", "b"), (111, 65, "&#8594;", "f"), (54, 40, "&#8598;", "ub"), (102, 40, "&#8599;", "uf"), (54, 89, "&#8601;", "db"), (102, 89, "&#8600;", "df")))
    + '<circle cx="78" cy="66" r="11" fill="#FF1E6E" stroke="#fff"/>'
    + "".join('<circle cx="%d" cy="%d" r="21" fill="%s" stroke="#0B051D" stroke-width="3"/><text x="%d" y="%d" text-anchor="middle" font-family="Arial Black" font-weight="900" font-size="15" fill="%s">%s</text>' % (x, y, c, x, y + 5, t, k)
              for x, y, c, t, k in ((185, 42, "#00E5FF", "#0B051D", "D"), (240, 34, "#FF1E6E", "#fff", "F"), (185, 92, "#39FF14", "#0B051D", "C"), (240, 84, "#9D4EDD", "#fff", "V"), (293, 60, "#FFD600", "#0B051D", "A"))))
K = lambda icon, key: '<span class="kc">%s<small>%s</small></span> ' % (icon, key)
W = lambda s, c="": '<span class="in"><span class="bu %s w">%s</span></span>' % (c, s)
page(band("The controls", "Same keys, six personalities") + pad
     + table(["Key", "Paul", "Alice", "Terry, Zaki, Akira", "Donald"], [
         ("D", keys("1") + " left punch", keys("P") + " punch", keys("LP") + " light punch", keys("X")), ("F", keys("2") + " right punch", keys("B") + " beast", keys("HP") + " heavy punch", keys("Y")),
         ("C", keys("3") + " left kick", keys("K") + " kick", keys("LK") + " light kick", keys("A")), ("V", keys("4") + " right kick", keys("G") + " guard", keys("HK") + " heavy kick", keys("Bb")),
         (K("&#8594;", "A") + K("&#8592;", "S"), "dash, backdash", keys("HB") + " Hyper Beast (&#8594;)", "dash, backdash*", "dash, backdash"), (K("&#8593;", "Z") + K("&#8595;", "X"), "sidestep", "sidestep", "sidestep*", "sidestep")])
     + '<p style="margin-top:2mm">* Zaki and Akira; Terry has moves of his own for that. The small letter is the key.</p>'
     + tip("Fish says: change your buttons", "Open a fighter in the editor, then <b>Test &gt; Controls&hellip;</b> Click the action, press the new key or pad button, save, restart practice. Gamepads: <b>Test &gt; Options&hellip;</b>") + '<h3>Moving</h3>'
     + rows([("Dash and run", "{f, f}, and hold to run. {b, b} to get out."), ("Jump", "{uf}, {u} or {ub}. A short tap can be a hop or a sidestep."), ("Sidestep", "Paul: tap {u} or {d}. Terry: {LP+LK}. All others: keys above."),
             ("Guard", "Hold {b}, low {db}. Paul and Alice also guard by simply standing still.")]), "l")

page(band("Read the moves", "Every sign in this guide")
     + table(["You see", "You do"], [(keys("f"), "Toward the other fighter. All inputs are written for facing right."), (keys("[b]"), "Hold the direction"), (keys("qcf+HP"), "Roll down, down-forward, forward, then press the button"), (keys("qcb+LK"), "The same toward the back"), (keys("dp+HP"), "Forward, down, down-forward, then the button"),
         (keys("1+2"), "Both buttons together"), (keys("LP, HP"), "One after the other: a string"), (keys("LP ~> qcf+LP"), "Cancel: enter the move while the first one is still touching"), (keys("df+2 > qcf+2"), "Link, the big purple comma: wait a moment, then the next move"), (keys("LP / HP"), "Either of them"), (keys("f.f+2, :1"), "Colon: a perfect input. The next button has to come at the exact moment"), (keys("(T!) (CH)"), "Tornado: the hit that spins them. Counter hit: they were attacking"), (keys("(rabbit) (air) (dash)"), "Condition or movement in between")], None)
     + '<h3>Numbers</h3>' + rows([("Dmg", "Damage out of 100 health, unblocked. Empty means we have no clean number for you yet."), ("Start", "Frames until the move can hit. 60 frames are one second; smaller is faster."), ("Hits and damage of combos", "Measured in the simulator against a standing opponent. Later hits of a combo count less, so a combo is always worth less than its parts."), ("Bars, Power", "What the move costs.")])
     + '<p><b>High</b> goes over crouching fighters. <b>Mid</b> hits crouching fighters who guard low. <b>Low</b> has to be guarded crouching.</p>'
     + tip("Fish says", "{qcf} is one smooth roll. Slow and clean beats fast and messy."))

page(band("House rules", "What all six fighters share")
     + rows([("Health", "Everybody has 100. The Fisharu Fairness System scales each game's damage so that a normal good combo costs a similar share of health."),
             ("Everything else stays original", "Speed, strings, meters and tricks come from the fighter's own game."),
             ("Counter hit", "Hit somebody while they attack. Many moves do more then."),
             ("Walls", "A fighter who is thrown against a wall sticks for a moment. By default that works twice per combo. In the Dojo and most new stages the walls break, and on the School Roof falling off loses the round."),
             ("On the floor", "Get up at once, roll, stay down or rise with a kick. Mix it up.")])
     + '<h3>Stop that jump!</h3><p>Everybody has an answer to jumps from the front. Press it early.</p>'
     + table(["Fighter", "Anti-air"], [("Paul", keys("df+2")), ("Alice", keys("df+P")), ("Terry", keys("d.u+LP") + " or " + keys("d+HP")), ("Zaki", keys("df+HP")), ("Powered Akira", keys("df+HP") + " or " + keys("b+HP")), ("Donald", keys("Bb"))])
     + '<h3>Break that throw!</h3>'
     + table(["You are caught by", "Press"], [("A normal throw", "D or F: one of the two punch keys, not both"), ("A command throw (a motion or special direction)", "D and F together"), ("A throw from behind, a super that grabs", "Too late!")]) + "<p style='margin-top:1.5mm'>The same keys for every fighter. You have 20 frames, a third of a second.</p>")

page(band("Know your meter", "Six fighters, five ways to get loud")
     + table(["Fighter", "What", "Start", "Fills by", "Buys"], [
         ("Paul", "Heat", "ready", "once per round", "15 seconds of stronger moves, Heat Dash, Heat Smash"), ("", "Rage", "&ndash;", "low health", "10% damage, one Rage Art"), ("Alice", "Beast gauge", "1 bar", "fighting", "Rabbit form, Beast Drive"),
         ("Terry", "Power", "0 of 3", "hitting, being hit", "Supers (1 to 3), guard cancels (1)"), ("", "Guard", "15", "5 s of rest", "Empty = guard break"), ("Zaki, Akira", "Power", "3 of 5", "hitting, missing, being hit", "Supers, 1 each"), ("Donald", "Power", "1 of 3", "hitting, being hit", "Supers, 1 or 2")])
     + tether() + '<h3>Who should I pick?</h3>'
     + "".join('<div style="display:flex;gap:3mm;align-items:center;margin-bottom:1.6mm"><div style="width:17mm;height:13.5mm;border:2px solid #0B051D;background:linear-gradient(#7B2CBF,#FF1E6E);overflow:hidden;flex:none"><img src="%s" style="width:125%%;margin-left:-12%%"></div><div><b>%s.</b> %s <span class="wo">%s</span></div></div>'
               % (picture(os.path.join(PORTRAITS, f["face"], "portrait_large.png")), f["name"], f["plan"], f["level"]) for f in FIGHTERS))

# ---------------------------------------------------------------- fighters
first = {}
for f in FIGHTERS:
    first[f["name"]] = len(pages) + 1
    names = ("Speed", "Power", "Technique", "Reach", "Defense")
    page('<div class="band" style="margin-bottom:0">%s<div class="e">%s</div></div><div class="trim" style="margin:0 -9mm"></div>' % (title(f["name"], 24), f["epithet"])
         + '<div style="position:relative;margin:0 -9mm;height:70mm;overflow:hidden;border-bottom:3px solid #0B051D">%s<img src="%s" style="position:absolute;height:65mm;left:50%%;transform:translateX(-50%%);bottom:1.5mm;filter:none">%s<span class="wo" style="position:absolute;left:4mm;bottom:3mm;font-size:8.5pt">%s</span></div>'
         % (grid(66, height=48), art(f["hero"], 900), burst(f["burst"], 29, "right:3mm;top:3mm"), f["game"])
         + '<div class="two" style="margin-top:3mm"><div>%s</div><div class="box" style="margin:0;align-self:start">%s<div class="cap" style="opacity:.65;margin-top:1.5mm">Our own rating, 1 to 10</div></div></div>'
         % (table(["Vital data", ""], f["facts"]).replace("<th>Vital data</th><th></th>", "<th colspan=2>Vital data</th>"), "".join('<div class="bar"><span>%s</span><span>%s</span></div>' % (n, "".join('<i class="%s"></i>' % ("y" if k < v else "") for k in range(10))) for n, v in zip(names, f["bars"])))
         + "<h3>Story</h3>" + "".join("<p>%s</p>" % s for s in f["story"]))
    small = len(f["moves"]) > 16
    page(band("The moves", f["name"], 20) + '<table style="font-size:%s"><tr>%s<th></th></tr>%s</table>' % ("7.7pt" if small else "8.5pt", "".join("<th>%s</th>" % c for c in f["cols"]),
         "".join('<tr><td><b>%s</b></td><td class="i"%s>%s</td><td class="n">%s</td><td class="n">%s</td><td>%s</td></tr>' % (n, ' style="min-width:35mm"' if keys(i).count('class="bu') > 4 else '', keys(i).replace('class="in"', 'class="in" style="flex-wrap:wrap"') if keys(i).count('class="bu') > 4 else keys(i), '<span class="fd">%s%s</span>' % ("i" if f["cols"][2] == "Start" else "", s) if s else "", '<span class="fd">%s</span>' % d if d else "", text(w)) for n, i, s, d, w in f["moves"]))
         + tip("Fish says", f["fish"]))
    page(band(f["system_title"], f["name"], 18) + rows(f["system"]) + tether() + "<h3>Notable strings</h3>"
         + "".join('<div class="com" style="border-left-color:#00E5FF;padding-right:2.4mm">%s<div class="c">%s</div></div>' % (" <b>or</b> ".join(keys(x) for x in a.split(" / ")), text(b)) for a, b in f["strings"]))
    page(band("Combo time", f["name"], 22)
         + "".join('<div class="com"><div class="h">%s</div>%s%s%s</div>' % (text(n), keys(r) if r else "", '<div class="c">%s</div>' % text(w) if w else "", "" if d is None else '<div class="r">%d<small>%s</small></div>' % (d, "%d hit%s" % (h, "s" if h != 1 else "") if h else "damage")) for n, r, d, h, w in f["combos"])
         + '<div style="display:grid;grid-template-columns:1fr 46mm;gap:3mm"><div><h3>Game plan</h3><p><b>%s</b></p><ul>%s</ul></div><div style="position:relative;height:%dmm;border:2.5px solid #0B051D;overflow:hidden;margin-top:3mm;box-shadow:4px 4px 0 #0B051D">%s<img src="%s" style="position:absolute;max-height:86%%;max-width:94%%;left:50%%;transform:translateX(-50%%);bottom:2mm"></div></div>'
         % (f["plan"], "".join("<li>%s</li>" % text(t) for t in f["tips"]), 48 if f.get("alt") or len(f["combos"]) > 4 else 62, grid(60, height=135), art(f["last"], 600))
         + ('<div class="box" style="display:flex;gap:3mm;align-items:center;margin-top:2.4mm;margin-bottom:0;padding:1mm 3mm"><img src="%s" style="height:10mm"><b>%s</b></div>' % (picture(os.path.join(PORTRAITS, f["alt"][0], "portrait_large.png")), f["alt"][1]) if f.get("alt") else ""))

# ---------------------------------------------------------------- stages
first["The stages"] = len(pages) + 1
shot = lambda n: picture(os.path.join(SHOTS, n + "_engine.jpg"), 900, True)
card = lambda s: '<div class="box" style="padding:0;margin-bottom:4mm"><img src="%s" style="width:100%%;height:41mm;object-fit:cover;display:block;border-bottom:2.5px solid #0B051D"><div style="padding:2mm 3mm"><b style="font:italic 900 12pt/1.2 Arial Black,Arial;color:#FF1E6E">%s</b> <span class="wo">in the spirit of %s</span><p style="margin-top:1mm">%s</p></div></div>' % (shot(s[0]), s[1], s[2], s[3])
page(band("The stages", "Five new places to get hurt") + "".join(card(s) for s in STAGES[:2]) + "<p>All five were built for this tournament. The floor is flat and the fighting line is free: nothing you see can trip you.</p>")
page('<div style="height:1mm"></div>' + "".join(card(s) for s in STAGES[2:]).replace("height:41mm", "height:36mm") + '<p><b>Also in the pack:</b> <b>Dojo</b> (walls that break), <b>Test Cage</b> (solid walls, best for wall combos) and <b>Trapped Under Ice</b>.</p>')

# ---------------------------------------------------------------- your own fighter
first["Bring your own fighter"] = len(pages) + 1
page(band("Bring your own", "Your game, your fighter, our tools", 23)
     + "<p>Everybody in this guide went through the same open pipeline, and yours can, too. You need <b>your own copy of the game</b>. By hand you copy commands into a window and fill in a table; with an AI assistant you tell it what you want.</p>"
     + '<h3>What you need</h3><ul><li>FightingEngine 0.1.0 (it brings its own Python)</li><li>Blender 4.4 or newer with FightingEngine\'s add-on "Rig &amp; Reactions"</li><li>The game\'s files and a tool that reads them</li><li>The project: <b>%s</b></li></ul>' % REPO.replace("https://", "")
     + "<h3>Can it work?</h3><p>Check these three before you spend an evening:</p><ol><li>Can you export the model <b>with its skeleton and weights</b>?</li><li>Can you read the <b>animations</b>? Test one.</li><li>Is the body human, between 1.2 and 2.6 metres tall?</li></ol><p><b>Bring documentation.</b> Move lists, frame data and above all <b>combo lists</b> bring your project to life much faster: every combo that has to work is a test the build can pass or fail.</p>"
     + "<h3>Start</h3>" + '<div class="box d" style="font:9pt/1.6 Consolas,monospace">.\\pipeline<br>.\\pipeline new alice bloody_roar_extreme<br>.\\pipeline status alice</div><p>The first line checks your programs. The second makes the fighter\'s folder. The third shows which steps are done and explains the next one. Repeat it until the list is full of crosses.</p>'
     + tip("Fish says", "First fighter? Take one from Tekken 8, Bloody Roar Extreme, KOF: Maximum Impact, Project Justice or MUGEN. We already read those games, so you can skip straight to the punching."))
page(band("From disc to ring", "The road, step by step", 23)
     + table(["Step", "What happens"], [("1 export", "Take model, textures, animations and sounds out of your game."), ("2 model", "The script builds one Blender file from them."), ("3 rig", "The add-on learns which bone is the elbow, and makes a pack."), ("4 import", "FightingEngine's editor reads the pack."), ("5 table", "You fill in the moves: input, speed, damage, high or low. A spreadsheet does it."), ("6 build", "One command makes the playable fighter and reports errors."), ("7 test", "Open it in the editor. Play. Change the table. Build again.")])
     + "<h3>Start small</h3><p>First bring in <b>one stance, one walk, one jab and one launcher</b>. Wrong sizes, twisted wrists and missing textures show up with four moves just as well as with two hundred. Moves you don't have yet are borrowed from Paul or from the engine's own fighter; a list tells you which.</p>"
     + "<h3>Make it fair</h3><p>The fairness tool works out the damage factor for your game. It plays combos against another fighter and says who hits too hard.</p>" + '<div class="box d" style="font:9pt/1.6 Consolas,monospace">.\\pipeline fairness check paul alice</div>'
     + "<h3>Where to read on</h3>" + table(["File", "For"], [("_shared/by_hand.md", "All steps as commands and clicks, no AI"), ("_shared/new_character.md", "The complete order of work"), ("_shared/2d_style_moves.md", "Fireballs, supers, thrown things"), ("KNOWLEDGE.md", "Something looks wrong? Symptom, cause, cure")])
     + "<p style='margin-top:2mm'><b>With Claude Code:</b> open the project folder and write \"I want to bring in a new fighter\". It reads the same files.</p>")

# ---------------------------------------------------------------- testing and helping
first["Test it with us"] = len(pages) + 1
page(band("Test it with us", "Break it. Then tell us how", 23)
     + "<p>The moves of this build were checked by a simulator, not yet by many human hands. It knows whether a punch connects. It doesn't know whether it <b>feels</b> right. You do.</p>"
     + "<h3>Tick the lists</h3><ol><li>Double-click <b>Open checklists</b> and choose a fighter.</li><li>Little time? Tick <b>Short round only</b>.</li><li>Play each line, mark it, write a note. Leave the black window open; it saves every mark at once.</li></ol>"
     + "<h3>What helps most</h3><ul><li>Does a win feel earned on both sides? Ten matches per pair, changing sides.</li><li>Sounds and voices: a wrong shout in the wrong moment. We chose many without hearing them in a match.</li><li>Looks: twisted hands, floating feet, effects in the wrong place.</li><li>The new stages: does the camera stay free, do walls stop you where you see them?</li></ul>"
     + '<h3>A report we can use</h3><div class="box"><p><b>Input:</b> what you pressed, in the signs of this guide.</p><p><b>Situation:</b> standing, crouching, in the air, at a wall; hit, counter hit or guard; near or far.</p><p><b>What happened</b>, what should have happened, and whether it happens every time.</p></div>'
     + "<h3>Send it</h3><p>With a GitHub account: <b>Send results.cmd</b>. It shows you first what goes out. Everybody can read it, so use a nickname if you like. No account? Press <b>Copy results</b> on the page and send the text to whoever gave you the package.</p>")
page(band("Lend us your Claude", "Open items looking for a brain", 21)
     + "<p>There is more to do than one person can finish. If you use Claude Code or another coding assistant, let yours take one item off the list. It runs on your own plan, and you decide what is sent.</p>"
     + '<h3>Three steps</h3><ol><li>Install Git and GitHub\'s program gh, then sign in once with <b>gh auth login</b>.</li><li>Open Claude Code in an empty folder and tell it:<div class="box d" style="margin:2mm 0;font:8.6pt/1.45 Consolas,monospace">Clone %s and open the folder. Read CONTRIBUTE_WITH_CLAUDE.md and follow the part "Claude". Show me the open items that fit what I have, and let me pick one.</div></li><li>Pick, let it work, look at the result, say yes. It goes out as a pull request.</li></ol>' % REPO
     + "<h3>What is on the list</h3>" + table(["Item", "You need"], [("<b>First: our six fighters, 100% good looking</b>", ""), ("Faces that move, starting with Paul's 157 bones", "their games"), ("Hands (Zaki, Akira, Alice), hair and clothes", "their games"), ("Everything they fight with can be seen, such as Zaki's fan", "Project Justice"), ("Then: combos that don't connect yet; Donald's apple", "the engine"), ("Rules of Virtua Fighter 4 Evolution, with sources", "nothing"), ("New: Wolf (VF4), Aoi (VF4), Lei-Fei (VF4), Steve (T7), Hugo (SF3), Skullomania (SFEX2)", "their games")])
     + "<p style='margin-top:2mm'>The full list: <b>.\\pipeline items</b> in the project folder, or the file _shared/open_items.json on GitHub.</p>"
     + '<h3>The rules</h3><ul><li><b>Never send game files</b>, models, sounds or pictures from a game. A pull request is public at once.</li><li>One item at a time, with a word on how it was tested.</li><li>A check looks at every file; the owner merges.</li></ul>')

page(band("Good to know", "Known, so no need to report")
     + table(["Fighter", "Not there yet"], [("Everybody", "Faces don't move yet."), ("Alice", "Fingers, hair and clothes stand still. The last hit of the two Triple Somersaults misses. Opponents can guard inside most of her strings: is that so in the original? Tell us!"), ("Terry", "The cap stays on. No slow motion after big hits. Size and speed of the flames are our choice."),
         ("Donald", "Hitting the apple doesn't set it off, and its explosion has no picture. No Donald Girl."), ("Zaki", "The fan can't be seen, and the heavy one can't be charged. Hands don't move."), ("Powered Akira", "Hands don't move. The air Skull Slice can't be aimed."), ("Zaki, Akira", "No team moves. Damage is provisional.")])
     + '<h3>Next in line</h3><p>First the six in this guide get faces, hands and hair that move. Skullomania (SFEX2) is being built. Then: Wolf (VF4), Aoi (VF4), Lei-Fei (VF4), Steve (T7), Hugo (SF3), another Bloody Roar fighter (BRE), somebody from Street Fighter 4 (SF4). No dates, no promises.</p>'
     + tip("Fish says", "Think somebody is missing? Page %d shows how to bring them in yourself!" % first["Bring your own fighter"]))

page(band("Credits", "Whose shoulders we stand on")
     + "<p><b>This is a fan project.</b> It is not made, approved or supported by the companies below. Characters, names and designs belong to their owners:</p>"
     + table(["Fighter", "Belongs to"], [("Paul Phoenix, Tekken", "Bandai Namco Entertainment"), ("Alice, Bloody Roar", "Hudson Soft, Eighting; today Konami"), ("Terry Bogard, The King of Fighters", "SNK"), ("Zaki, Powered Akira, Project Justice", "Capcom"), ("Donald", "Ronald McDonald: McDonald's. MUGEN character: kishio. Poses after JoJo's Bizarre Adventure's DIO")])
     + "<p style='margin-top:2mm'>FightingEngine: fightingengine.com. MUGEN: Elecbyte. Pipeline, fairness system, stages and tournament: Fisharu, built with Claude; stage parts made with Meshy.</p>"
     + "<h3>Where the facts come from</h3><p>Moves, speed and damage: the games' own data as built into this version, measured in FightingEngine's simulator. Move names and start-up of Paul: Wavu Wiki. Alice: Mizuumi Wiki. Terry's long combo: John Chung's guide. Profiles, retold in our own words: Bandai Namco's Tekken 8 pages, Wikipedia, StrategyWiki, Fighters Generation, the fan wikis of Tekken, Capcom and Bloody Roar, Know Your Meme.</p>"
     + "<p>Ratings, tips and jokes are ours. A line that says \"not on record\" means we found no source we trust.</p>")

page(grid(62) + '<div class="on" style="text-align:center;margin-top:10mm">%s<br>%s</div>' % (title("See you", 32), title("in the ring!", 32)) + crest % ("62mm", 62, 62, LOGO)
     + '<div style="position:absolute;left:12mm;right:12mm;bottom:14mm;text-align:center;font:700 10pt/1.5 Bahnschrift,Arial;color:#fff;background:#160B2Ecc;border:2px solid #00E5FF;padding:3mm">KING OF IRON FISH TOURNAMENT<br><span style="color:#FFD600">%s</span><br><span style="font-size:8pt">A free fan project. Not for sale.</span></div>' % REPO.replace("https://", ""), "k", False)

toc = [("Get in the ring", 3), ("The controls", 4), ("Read the moves", 5), ("House rules, meters", 6)] + sorted(first.items(), key=lambda t: t[1])
toc.insert(-1 + len(toc), ("Lend us your Claude", first["Test it with us"] + 1)) if False else toc.append(("Lend us your Claude", first["Test it with us"] + 1))
toc += [("Good to know, credits", first["Test it with us"] + 2)]
body = (band("Welcome, fighter!", "Six guests from five games. One ring. One very strong fish.")
        + "<p>Somewhere behind the harbour a fish has started lifting weights. Nobody knows who invited it. Then it invited everybody else: a judo biker, a girl who is sometimes a rabbit, a lone wolf in a red cap, two girls from the roughest schools in Japan, and a clown the internet will never forget.</p>"
          "<p>They come from different games, and they brought their own rules. This guide shows you how each of them works, what to press first, and what hurts most. Flip to a fighter, learn the bread and butter, and go hit something.</p>"
        + '<div class="two" style="grid-template-columns:1fr 44mm;margin-top:3mm"><div><h3 style="margin-top:0">Contents</h3><table>%s</table></div><div style="position:relative">%s<div style="margin-top:4mm">%s</div></div></div>'
        % ("".join('<tr><td><b>%s</b></td><td class="n"><span class="fd">%d</span></td></tr>' % t for t in toc), '<img src="%s" style="width:100%%;image-rendering:pixelated">' % LOGO, '<div class="box"><b>Who is the fish?</b><p>Your host. It interrupts with advice in the dark boxes. Do what it says; have you seen those arms?</p></div>'))
pages[1] = pages[1].replace("@@CONTENTS@@", body)

out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
os.makedirs(out, exist_ok=True)
own = {n for k, n in first.items() if k in [f["name"] for f in FIGHTERS]}
parts = copy_form.prose(pages, NEW, {n + i - 1 for n in own for i in range(4)})
with open(os.path.join(out, "copy_parts.json"), "w", encoding="utf-8") as f:
    json.dump(parts, f, ensure_ascii=False)
page_file = os.path.join(out, "Player's Guide.html")
with open(page_file, "w", encoding="utf-8", newline="\n") as f:
    f.write('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>King of Iron Fish Tournament: Player\'s Guide</title><style>%s</style></head><body>%s</body></html>' % (CSS, "".join(pages)))
browser = next(p for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe") if os.path.exists(p))
pdf = os.path.join(out, "Player's Guide.pdf")
subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--user-data-dir=" + os.path.join(os.environ["TEMP"], "guide_browser"), "--print-to-pdf=" + pdf, "file:///" + page_file.replace("\\", "/").replace("'", "%27").replace(" ", "%20")], check=True, capture_output=True, timeout=180)
print(len(pages), "pages,", round(os.path.getsize(pdf) / 1e6, 1), "MB:", pdf)
