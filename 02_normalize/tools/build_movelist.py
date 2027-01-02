"""Build Paul's full move list (game moves + anims + frames) from a hand-checked spec."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "games", "tekken8", "adapter"))
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "games", "tekken8", "adapter"))
import tk8movelist_map as T
from stance_follow import follow

mp = T.Mapper(sys.argv[1], sys.argv[2])
IDX = {n: i for i, n in reversed(list(enumerate(mp.names)))}

def nxt(cur, btn):
    """Own follow-up of `cur` for a plain button press (no direction)."""
    for r in follow(mp, IDX[cur]):
        c = r["cmd"]; lo, hi = c & 0xFFFFFFFF, c >> 32
        if hi & 0x40000000 and (hi & 0xF) == btn and lo in (0, 0x20):
            return r["move"]
    return None

B = {"1": 1, "2": 2, "3": 4, "4": 8, "1+2": 3, "3+4": 12}
# (section, English name, input (Wavu notation), wavu startup, [game moves] or (start, [follow buttons]))
S = [
 ("Stance & movement", "Stance", "-", "", ["Pl_sKAM00_"]),
 ("Stance & movement", "Walk forward", "f", "", ["sWALK_00F", "sWALK_00FLp"]),
 ("Stance & movement", "Walk back", "b", "", ["sWALK_00B", "sWALK_00BLp"]),
 ("Stance & movement", "Dash", "f,f", "", ["Pl_sDASHF"]),
 ("Stance & movement", "Run", "f,f,f", "", ["sRUN__00F"]),
 ("Stance & movement", "Backdash", "b,b", "", ["sDASH_00B"]),
 ("Stance & movement", "Crouch", "d", "", ["Pl_st2cr00_", "Pl_cKAM00_", "Pl_cr2st00_"]),
 ("Stance & movement", "Sidestep", "u / d", "", ["sSIDEL00Rv", "sSIDEL01Rv", "sSIDER00Rv", "sSIDER01Rv"]),
 ("Stance & movement", "Sidewalk", "hold u / d", "", ["sWALK_00L", "sWALK_01L", "sWALK_00R", "sWALK_01R"]),
 ("Stance & movement", "Jump", "u", "", ["Pl_sJUMP_"]),
 ("Stance & movement", "Guard high / low", "b / d+b", "", ["sGrd_hM00", "cGrd_lR00"]),
 ("Stance & movement", "Ki Charge", "1+2+3+4", "", ["Pl_SUPER_0"]),
 ("Cormorant Step (CS)", "Cormorant Step", "qcf (d,df,f)", "", ["Pl_hadoh00", "Pl_hadoh02"]),
 ("Cormorant Step (CS)", "Cormorant Step (from f+3+4)", "f+3+4", "", ["Pl_6WK"]),
 ("Cormorant Step (CS)", "Thruster", "CS.1", "i16", ["Pl_hizilu"]),
 ("Cormorant Step (CS)", "Phoenix Smasher (Deathfist)", "CS.2", "i13", ["Pl_hadoh03"]),
 ("Cormorant Step (CS)", "Gengetsu", "CS.3", "i18", ["Pl_hadohLK"]),
 ("Cormorant Step (CS)", "Gunba", "CS.1+2", "i32", ["Pl_namatekki"]),
 ("Cormorant Step (CS)", "Mountain Raze", "CS.3+4", "i19", ["Pl_megahiza"]),
 ("Deep Dive (DPD)", "Deep Dive", "df+3+4 / CS hold df", "", ["Pl_3WK", "Pl_hadoh_3"]),
 ("Deep Dive (DPD)", "Deep Dive punch", "DPD.df+1", "i17", ["Pl_hadoh_3LP"]),
 ("Deep Dive (DPD)", "Quick Pedal Strike", "DPD.df+2,1", "i14,i18", ["Pl_hadoh_3RP", "Pl_hadoh_3RPLP"]),
 ("Deep Dive (DPD)", "Quick Lightning Breaker", "DPD.df+2,3", "i14,i25", ["Pl_hadoh_3RP", "Pl_hadoh_3RPLK"]),
 ("Deep Dive (DPD)", "Eigetsu", "DPD.df+4", "i17", ["Pl_hadoh_3RK"]),
 ("Deep Dive (DPD)", "Incomplete Somersault", "DPD.df+3+4", "i18", ["Pl_hadoh_3WK"]),
 ("Sway / backsway (SWA)", "Sway", "qcb (d,db,b) / b+3+4", "", ["Pl_sway00B", "Pl_4WK"]),
 ("Sway / backsway (SWA)", "God Hammer Punch", "SWA.1", "i21", ["Pl_Swkawara"]),
 ("Sway / backsway (SWA)", "Rubber Band Attack", "SWA.2", "i15", ["Pl_Swpong"]),
 ("Sway / backsway (SWA)", "Rapid Fire", "SWA.3", "i18", ["Pl_Swlk"]),
 ("Sway / backsway (SWA)", "Kawaragoma", "SWA.4", "i15", ["Pl_Swrk"]),
 ("Sway / backsway (SWA)", "Unseen Gust", "SWA.1+2", "i16", ["Pl_SwWP"]),
 ("Basic attacks", "Jab", "1", "i10", ["Pl_lp00F"]),
 ("Basic attacks", "Left Right Combo", "1,2", "i10", ["Pl_lp00F", "Pl_lprpF"]),
 ("Basic attacks", "Reverse PDK Combo", "1,4", "i23", ["Pl_lp00F", "Ni_lprkd"]),
 ("Basic attacks", "Right punch", "2", "i10", ["Pl_rp00"]),
 ("Basic attacks", "PK Combo", "2,3", "i19", ["Pl_rp00", "Pl_RPLK"]),
 ("Basic attacks", "Left kick", "3", "i15", ["Pl_lk00"]),
 ("Basic attacks", "Left Right Combo > kick (10-hit start)", "1,2,3", "i16", ["Pl_lp00F", "Pl_lprpF", "SPPlA_rplk"]),
 ("Basic attacks", "Piston Fire", "3,2", "i23", ["Pl_lk00", "Pl_lkrp"]),
 ("Basic attacks", "Right high kick", "4", "i12", ["Pl_rk00"]),
 ("Basic attacks", "Half-step Phoenix Smasher", "1+2 (tap / hold)", "i28 / i46", ["Pl_lrp", "Pl_lrp1", "Pl_lrp2"]),
 ("Basic attacks", "Burning Fist", "1+2 (max hold)", "i71", ["Pl_lrp"]),
 ("Forward", "Phoenix Hook, Tiger Claw", "f+2", "i13", ["Pl_rp00F"]),
 ("Forward", "Lion's Tempest", "f+3,1", "i16,i17", ["Pl_lk00F", "Pl_lk00F_hizi"]),
 ("Forward", "Lion's Tempest (2 ender)", "f+3,2", "i16,i18", ["Pl_lk00F", "Pl_6LKRP"]),
 ("Forward", "Stone Lion", "f+4", "i22", ["Pl_rk00F"]),
 ("Forward", "Hammer of the Gods", "f+1+2", "i20", ["Pl_midlp"]),
 ("Forward", "Hammer of the Gods (held)", "f+1+2*", "i29", ["Pl_midlp", "Pl_midlp_hold"]),
 ("Forward", "Shoulder Tackle", "f+1+4", "i21", ["Pl_sdtetsu", "Pl_sdtetsuE"]),
 ("Down-forward", "Lion's Roar", "df+1,1,2", "i14,i20,i22", ["Pl_t_slpF", "Pl_t_slpF2", "Pl_t_slpF3"]),
 ("Down-forward", "Kurenai", "df+2", "i15", ["Pl_t_srpF"]),
 ("Down-forward", "Phoenix Wings", "df+3,4", "i16,i21", ["Co_t_slkF", "Pl_3lkrk"]),
 ("Down-forward", "Tiger Claw", "df+4", "i17", ["Pl_t_srkF"]),
 ("Down", "Hammer Punch", "d+1", "i14", ["pol_kawara"]),
 ("Down", "Hammer Punch > Phoenix Smasher", "d+1,2", "i29", ["pol_kawara", "pol_kawapo"]),
 ("Down", "Hang Over", "d+1,4,2", "i19,i21", ["pol_kawara", "kawa_rak", "kawa_rakG"]),
 ("Down", "Crouch punch", "d+2", "i11", ["Pl_t_srp00"]),
 ("Down", "Bone Breaker", "d+4,2", "i15,i21", ["pol_sk00", "rakuyo2JST"]),
 ("Down", "Demolition Man", "d+4,2,1+2", "i26", ["pol_sk00", "rakuyo2JST", "Pl_raklpW"]),
 ("Down", "Shoulder Smash", "d+1+2", "i12", ["Pl_Tetsuzan"]),
 ("Down-back", "Crouch jab", "db+1", "i10", ["Co_t_slp00"]),
 ("Down-back", "Shoot the Moon", "db+2", "i19", ["Pl_t_srp00B"]),
 ("Down-back", "Low kick", "db+3", "i15", ["Co_t_slk00B"]),
 ("Down-back", "Crouch low kick", "db+4", "i12", ["Co_t_srk00_"]),
 ("Down-back", "Chain Breaker", "db+1+2", "i20", ["Pl_6rplk"]),
 ("Back", "Double Wing", "b+1,2", "i12,i20", ["Pl_4lp", "Pl_4lprp_Polaris"]),
 ("Back", "Crushing Wind (hold for Hold version)", "b+2,1", "i18,i36", ["Pl_4rp", "Pl_4rplps", "Pl_4rplp"]),
 ("Back", "Lights Out", "b+3", "i14", ["Pl_agohiza"]),
 ("Back", "Leg Sweep", "b+4", "i20", ["Pl_rk00B"]),
 ("Back", "Hassou Strike", "b+1+2", "i24", ["Pl_hibiki"]),
 ("Up", "Wrecking Ball", "ub+2", "i18", ["Pl_spfk"]),
 ("Up", "Jumping punch", "uf+1", "i28", ["Pl_Fvlbo00"]),
 ("Up", "Moonfall", "uf+2", "i22", ["Pl_9rp"]),
 ("Up", "Shredder", "uf+3", "i15", ["pol_sjk00F"]),
 ("Up", "Rising Toe Kick", "uf+4", "i15", ["Co_jprk00F"]),
 ("Up", "Delayed Rising Toe Kick", "uf,n,4", "i23", ["Pl_sJUMP_", "pol_sjk10F"]),
 ("Dash & run", "Juggernaut", "f,F+2,1", "i15,i26", ["Pl_harp01", "Pl_harp01Err01"]),
 ("Dash & run", "Phoenix Bone Breaker", "f,F+2:1 (just frame)", "i15", ["Pl_harp01", "Pl_hazlpJST"]),
 ("Dash & run", "Bulldozer", "f,F+2,2", "i36", ["Pl_harp01", "Pl_hz_01"]),
 ("Dash & run", "Double Hop Kick High", "f,F+3,4,4", "i15,i13,i23", ["pol_ki00", "pol_ki01", "pol_ki02H"]),
 ("Dash & run", "Double Hop Kick Low", "f,F+3,4,d+4", "i27", ["pol_ki00", "pol_ki01", "pol_ki02L"]),
 ("Dash & run", "Triple Kick Combo", "f,F+3,4,f+4", "i27", ["pol_ki00", "pol_ki01", "pol_ki02M"]),
 ("Dash & run", "Neutron Bomb", "f,F+4", "i27", ["Pl_abise"]),
 ("Dash & run", "Juggernaut (Heat 1+2 ender)", "f,F+2,H.1+2", "i29", ["Pl_harp01", "Pl_harp01_reserve_WP", "Pl_66RPWP_heat"]),
 ("Dash & run", "Turbulent Hammer", "f,f,F+2", "i18", ["Pl_666rp"]),
 ("Crouch & rising", "Enfolding Dragon", "ws1", "i15", ["Co_s_tlp00"]),
 ("Crouch & rising", "Thunder Palm", "ws2", "i15", ["Pl_sidrp"]),
 ("Crouch & rising", "Shioh", "ws3", "i13", ["Co_s_tlk00"]),
 ("Crouch & rising", "Toe Smash", "ws4", "i11", ["Pl_s_trk00"]),
 ("Crouch & rising", "Somersault Kick", "FC.d,u+4", "i13", ["Pl_smrk00"]),
 ("Sidestep", "Turn Thruster", "SS.1", "i20", ["Pl_sdhzlp00"]),
 ("Sidestep", "Pump in Pedal", "SS.3", "i19", ["Pl_shiranui"]),
 ("Heat & Rage", "Heat Burst", "2+3", "i16", ["Pl_ZoneBurst00"]),
 ("Heat & Rage", "Demolition Ball (Heat Smash)", "H.2+3", "i18", ["Pl_2wk_EX"]),
 ("Heat & Rage", "Hammer of the Gods (Heat, held)", "H.f+1+2*", "i29", ["Pl_midlp_hold"]),
 ("Heat & Rage", "Big Bang Phoenix Smasher (Rage Art)", "R.df+1+2", "i20", ["Pl_RageArts00", "Pl_RageArts_n"]),
 ("Throws", "Over the Shoulder", "1+3", "i12", ["ThrmvLB2_00", "V_pljn_n"]),
 ("Throws", "Shoulder Pop", "2+4", "i12", ["ThrmvRB2_00", "asagao_n"]),
 ("Throws", "Chest Crusher", "2+4~b", "i12", ["ThrmvRB2_00", "Pl_8kyo9_n"]),
 ("Throws", "Left side throw (Dragon Screw)", "Left Throw", "i12", ["ThrmvLB2_00", "H_armscr_n"]),
 ("Throws", "Right side throw (Fall Away)", "Right Throw", "i12", ["ThrmvLB2_00", "J_oosoto_n"]),
 ("Throws", "Back throw 1+3 (Reverse Neck Throw)", "Back Throw.1+3", "i12", ["ThrmvLB2_00", "usiro_n"]),
 ("Throws", "Back throw 2+4 (Piggyback Throw)", "Back Throw.2+4", "i12", ["ThrmvRB2_00", "Pl_Rusiro_n"]),
 ("Throws", "Kongo Blast", "df+1+3", "i12", ["Pl_body_tukami", "Pl_body_n"]),
 ("Throws", "Kongo Blast > Phoenix Smasher", "df+1+3,qcf+2", "i13", ["Pl_body_tukami", "Pl_body_n", "Pl_hadoh03n"]),
 ("Throws", "Ultimate Tackle (takedown)", "hFC.1+2", "i26", ["tac02xk", "Co_tacF_n"]),
 ("Throws", "Arm Breaker (from takedown)", "Takedown.1+2,1+2", "i26", ["tac02xk", "Co_tacF_n", "Ul_tacUdeh_n"]),
 ("Throws", "Ultimate Punch (from takedown)", "Takedown.1+2,2,1,2,1", "i26", ["tac02xk", "Co_tacF_n", "Co_tp_Rxxxxn", "Co_tp_RLxxxn", "Co_tp_xLRxn", "Co_tp_FinRLn"]),
 ("Throws", "Ultimate Punishment (from takedown)", "Takedown.1+2,2,d+1,1,1+2", "i26", ["tac02xk", "Co_tacF_n", "Co_tp_Rxxxxn", "Pl_tp_RLxxxn", "Pl_tp_RLLxxn", "Ul_tacArml_n"]),
 ("Defensive", "Attack Reversal", "b+1+3", "-", ["AteN_move_0"]),
 ("Down opponent", "Down Strike", "OTG.d+2", "i18", ["po_dowp"]),
 ("Throws", "Foot Launch", "b+1+4", "i11", ["PlThrmvB1R0"]),
 ("Throws", "Twist and Shout", "uf+1+2", "i12", ["Thrmv_B2_01"]),
 ("Throws", "Push Away", "f,F+1+2", "i12", ["Thrmv_B2_00"]),
 ("Reactions", "Hit reactions (face, body, legs, crouching)", "-", "", ["sDm_KAO00MG", "sDm_HAR00M", "sDm_ASI00R", "cDm_KAO00M"]),
 ("Reactions", "Knockdown and lying", "-", "", ["sDm_PNG00_", "dwDWN_00U", "dwDWN_00D"]),
 ("Reactions", "Back roll (wake-up)", "b while down", "", ["Co_BRollk00"]),
 ("Reactions", "KO", "-", "", ["dDm_death00", "dDm_death00E"]),
]
SEQ_FIX = {"Rapid Fire": ("Pl_Swlk", ["2", "1"]), }
out = []
for sec, name, inp, wsu, moves in S:
    parts = []
    for n in moves:
        i = IDX[n]; x = mp.moves[i]
        parts.append(dict(move=n, idx=i, anim=mp.anim_for(i), frames=x["anim_len"], startup=x["startup"],
                          damage=mp.m.hit_damage(x["hitcond_idx"])))
    out.append(dict(section=sec, name=name, input=inp, wavu_startup=wsu, parts=parts))
for label, inp, chain in (("Rapid Fire > Petal Strike", "SWA.3,2,1", ["Pl_Swlk", "Pl_Swlkrp00", "Pl_senoulp"]),
                          ("Rapid Fire > Lightning Breaker", "SWA.3,2,3", ["Pl_Swlk", "Pl_Swlkrp00", "Pl_senoulk"])):
    parts = [dict(move=n, idx=IDX[n], anim=mp.anim_for(IDX[n]), frames=mp.moves[IDX[n]]["anim_len"],
                  startup=mp.moves[IDX[n]]["startup"], damage=mp.m.hit_damage(mp.moves[IDX[n]]["hitcond_idx"])) for n in chain]
    out.insert(next(k for k, e in enumerate(out) if e["name"] == "Kawaragoma"),
               dict(section="Sway / backsway (SWA)", name=label, input=inp, wavu_startup="", parts=parts))
json.dump(out, open(sys.argv[3], "w"), indent=1)
anims = sorted({p["anim"] for e in out for p in e["parts"] if p["anim"] is not None})
print(len(out), "moves,", len(anims), "unique animations")
for e in out:
    if any(p["anim"] is None for p in e["parts"]): print("NO ANIM", e["name"])
