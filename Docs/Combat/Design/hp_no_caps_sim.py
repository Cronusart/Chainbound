#!/usr/bin/env python3
"""PROPOSAL r40: cap-free HP scaling for Chainbound.

Owner constraint: no caps of any kind (hard caps, clamps, PvP max-HP limits, soft caps /
diminishing-return knees). r39 option F (D + stack cap on HP picks + DUR) is rejected; option D
(taper is a fixed bonus, Cycle/pick HP = 5% of the pre-taper base) stays.

Same goals as r39: tank:fragile HP ratio ~1.6, no wall + regen stall, longer short fights, and
value for unique builds. Levers modelled here (all cap-free):
  CORE    owner-scaled heals / regen / barriers key off Core HP = tapered base + IV + Cycle auto HP
          (what the player did not choose). HP picks and DUR add bulk, not sustain.
          %-max-HP damage (Burn/Rugged, Kindled, cascade, pings) still keys off full MaxHP.
  HP3     Cycle HP pick = 3% of pre-taper base (cyclePickHpPercent 0.05 -> 0.03); the build
          round robin shows a 5% HP pick out-earns a +1 stat pick, 3% brings them level.
  NOCLAMP DUR (8.1-a..e) keeps %-of-baseMaxHP but drops the 50% clamp
          (PassiveMaxHpUtility.cs:40) and is retiered to 3-4/4-6/6-9/9-12/12-16. The slot rules
          (2 passive moves, one Durability modifier per move) bound it like every modifier family.
  (PARITY, every stat pick = +X% of species base, is modelled as an alternative: D+pct5, N-pct3.)

Reuses the r38 expected-damage clock (passives_statuses_v4_sim.py, copied here) and r39 taper
helpers (hp_cycle_scaling_sim.py, copied here). Every number printed is computed here.

Run:  CB_SNAP=<extracted combat snapshot root> python3 hp_no_caps_sim.py
"""
from __future__ import annotations

import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import passives_statuses_v4_sim as m  # noqa: E402
import hp_cycle_scaling_sim as r39  # noqa: E402  (patches m.Unit.__init__; we re-patch below)

R = m.bankers_round
STATS = ("matk", "mdef", "ratk", "rdef", "spd")
# DUR tiers (8.1-a..e). Live: Modifier_8_1-*.asset effectMin/effectMax. Retier = PROPOSAL.
DUR_TIERS = {
    "live": {"a": (5, 8), "b": (8, 12), "c": (12, 18), "d": (18, 25), "e": (25, 33)},
    "retier": {"a": (3, 4), "b": (4, 6), "c": (6, 9), "d": (9, 12), "e": (12, 16)},
}


def titan(tiers, roll, count=2):
    lo_, hi_ = DUR_TIERS[tiers]["e"]
    v = hi_ if roll == "max" else (lo_ + hi_) / 2  # unlocked roll uses midpoint (PassiveMaxHpUtility.cs:72-78)
    return count * v / 100.0


LIVE_CLAMP = 0.50      # CombatConstants.MAX_PASSIVE_MAX_HP_BONUS_PERCENT
F_STACK = 0.50         # r39 option F stack cap

# ---------------------------------------------------------------- options
# hp: "live" (no taper, 5% of base) or "D" (half taper fixed bonus + 5% of pre-taper base)
# pick: "flat" (+1 per stat pick, live) or "pct" (+5% of species base per pick)
# anchor: "max" (heals off EffectiveMaxHP, live) or "core"
# dur: "clamp" (live 50% clamp), "stack" (F), "free" (no clamp); tiers: "live" or "retier"
OPTIONS = {
    "LIVE": dict(hp="live", hpp=0.05, pick="flat", anchor="max", dur="clamp", tiers="live"),
    "D": dict(hp="D", hpp=0.05, pick="flat", anchor="max", dur="clamp", tiers="live"),
    "F": dict(hp="D", hpp=0.05, pick="flat", anchor="max", dur="stack", tiers="live"),
    # ablations: one lever at a time on top of D, all cap-free (no clamp)
    "D+noclamp": dict(hp="D", hpp=0.05, pick="flat", anchor="max", dur="free", tiers="live"),
    "D+core": dict(hp="D", hpp=0.05, pick="flat", anchor="core", dur="free", tiers="live"),
    "D+retier": dict(hp="D", hpp=0.05, pick="flat", anchor="max", dur="free", tiers="retier"),
    "D+hp3": dict(hp="D", hpp=0.03, pick="flat", anchor="max", dur="free", tiers="live"),
    "D+pct5": dict(hp="D", hpp=0.05, pick=0.05, anchor="max", dur="free", tiers="live"),
    "N-pct3": dict(hp="D", hpp=0.03, pick=0.03, anchor="core", dur="free", tiers="retier"),
    "N-liveDUR": dict(hp="D", hpp=0.03, pick="flat", anchor="core", dur="free", tiers="live"),
    # PROPOSAL: D + HP pick 3% + Core-anchored sustain + DUR retier, no clamp anywhere
    "N": dict(hp="D", hpp=0.03, pick="flat", anchor="core", dur="free", tiers="retier"),
}


# Builds: (cycle, iv, picks{hp, atk, def, def2, spd}, dur roll of 2x Titan Heart or None, regen_pct_eot)
# atk = higher attack stat, def = matching defense, def2 = other defense.
def B(n, iv, hp=0, atk=0, d=0, d2=0, spd=0, dur=None, regen=0.0):
    return (n, iv, dict(hp=hp, atk=atk, d=d, d2=d2, spd=spd), dur, regen)


BUILDS = {
    "C0": B(0, 0),
    "C2": B(2, 0),
    "C5": B(5, 0),
    "late": B(5, 5, hp=2, atk=2, d=1),
    "wall": B(5, 5, hp=5),
    "wallDUR": B(5, 5, hp=5, dur="max"),
    "wallDURregen": B(5, 5, hp=5, dur="max", regen=0.06),
    "lateDURregen": B(5, 5, hp=2, atk=2, d=1, dur="mid", regen=0.06),
    # diversity set, all C5 IV5, 5 points
    "bal": B(5, 5, hp=2, atk=2, d=1),
    "hp5": B(5, 5, hp=5),
    "atk5": B(5, 5, atk=5),
    "def5": B(5, 5, d=3, d2=2),
    "spd5": B(5, 5, spd=5),
}
DIVERSITY = ("bal", "hp5", "atk5", "def5", "spd5")

CTX = {"opt": "N", "build": "C2", "lo": 102, "hi": 168, "dur_all": 0.0}


def dur_flat(o, b, dur, hp_picks):
    """DUR flat bonus. DUR keys off chainling.baseMaxHP (PassiveMaxHpUtility.cs:41); under D that
    stays the pre-taper base b."""
    if not dur:
        return 0
    pct = titan(o["tiers"], dur)
    mode = o["dur"]
    if mode == "clamp":
        return R(b * min(pct, LIVE_CLAMP))
    if mode == "stack":
        pick = R(b * o["hpp"] * hp_picks)
        d = R(b * min(pct, LIVE_CLAMP))
        return max(0, min(d + pick, R(b * F_STACK)) - min(pick, R(b * F_STACK)))
    return R(b * pct)


def body(o, sp, build, lo, hi):
    """Return (maxhp, core_hp, stats dict) for species sp under option o and build."""
    n, iv, p, dur, _ = build
    b = sp["hp"]
    if o["hp"] == "live":
        T = b
    else:
        T = r39.tapered(b, lo, hi, 18)
    core = T + iv + R(b * 0.05 * n)
    hp = core + R(b * o["hpp"] * p["hp"]) + dur_flat(o, b, dur, p["hp"])
    hi_atk = "matk" if sp["matk"] >= sp["ratk"] else "ratk"
    d1 = "mdef" if hi_atk == "matk" else "rdef"
    d2 = "rdef" if d1 == "mdef" else "mdef"
    pts = {hi_atk: p["atk"], d1: p["d"], d2: p["d2"], "spd": p["spd"]}
    st = {}
    for s in STATS:
        k = pts.get(s, 0)
        pick = k if o["pick"] == "flat" else R(sp[s] * o["pick"] * k)
        st[s] = sp[s] + iv + n + pick
    return hp, core, st


_orig_init = r39._orig_init


def _init(self, kit, band, hp_mode, hp_min, hp_max, team, slot):
    _orig_init(self, kit, "mid", "live", hp_min, hp_max, team, slot)
    o = OPTIONS[CTX.get(f"opt{team}", CTX["opt"])]
    build = BUILDS[CTX.get(f"build{team}", CTX["build"])]
    hp, core, st = body(o, kit["sp"], build, CTX["lo"], CTX["hi"])
    self.maxhp = float(hp)
    self.hp = self.maxhp
    self.core = float(core) if o["anchor"] == "core" else self.maxhp
    self.regen_pct = build[4]
    self.base.update(st)


m.Unit.__init__ = _init


def end_unit(u, mode):
    """r38 end_unit with owner-scaled heals keyed off u.core (== maxhp unless anchor core).
    Damage-to-self (Kindled, Rugged) stays on u.maxhp. Adds optional EOT regen (deep_sustain 6%)."""
    if not u.alive:
        return
    anchor = u.core
    if mode != "no_passive" and "patience_passive" in u.passives:
        if u.stages["mdef"] < 6:
            u.add_stage("mdef", 1)
        if not u.dealt:
            u.hp = min(u.maxhp, u.hp + max(1, int(anchor * 0.05)))
    if u.has("Kindled"):
        u.hp -= max(1, int(u.maxhp * 0.06))
    if u.has("Rugged"):
        pct = 0.12 if u.statuses["Rugged"].get("tier", 1) >= 2 else 0.06
        u.hp -= max(1, int(u.maxhp * pct))
    if u.has("Drip"):
        u.hp = min(u.maxhp, u.hp + max(1, R(anchor * 0.06)))
    if u.regen_pct > 0 and u.hp > 0:
        u.hp = min(u.maxhp, u.hp + max(1, int(anchor * u.regen_pct)))
    if u.has("Pumped") or u.has("Yield"):
        u.ap = min(m.AP_CAP, u.ap + 1)
    if u.has("HODLed") and u.stages["mdef"] < 6:
        applied = u.add_stage("mdef", 1)
        u.statuses["HODLed"]["owned"]["mdef"] = u.statuses["HODLed"]["owned"].get("mdef", 0) + applied
    if u.hp <= 0:
        u.hp = 0
        u.alive = False
        return
    gone = []
    for sid, st in u.statuses.items():
        if st["hold"]:
            st["hold"] = False
            continue
        st["turns"] -= 1
        if st["turns"] <= 0:
            gone.append(sid)
    for sid in gone:
        u.expire(sid)
    for mid in list(u.cd):
        u.cd[mid] -= 1
        if u.cd[mid] <= 0:
            del u.cd[mid]


m.end_unit = end_unit


def pairs(playable):
    for ka in playable:
        for kb in playable:
            if ka is not kb:
                yield ka, kb


def clock(playable, cells, copies):
    lo, hi = CTX["lo"], CTX["hi"]
    rows = []
    for ka, kb in pairs(playable):
        t, killer, first, _ = m.fight(ka, kb, "mid", "live", "signature", "current", cells, lo, hi, copies)
        ua = m.Unit(ka, "mid", "live", lo, hi, 0, 0)
        ub = m.Unit(kb, "mid", "live", lo, hi, 1, 0)
        rows.append((t, killer, first, abs(ua.speed() - ub.speed()) < 1e-6))
    return m.summarize(rows)


def head_to_head(playable, cells, b0, b1, copies=1):
    """team0 build b0 vs team1 build b1 over all ordered species pairs incl. mirrors.
    Returns (win0, loss0, unfinished, over7, median turn). Unfinished counts as half a win."""
    lo, hi = CTX["lo"], CTX["hi"]
    CTX["build0"], CTX["build1"] = b0, b1
    w = l = u = o7 = 0
    turns = []
    for ka in playable:
        for kb in playable:
            t, killer, *_ = m.fight(ka, kb, "mid", "live", "signature", "current", cells, lo, hi, copies)
            turns.append(t)
            if killer == 0:
                w += 1
            elif killer == 1:
                l += 1
            else:
                u += 1
            o7 += t > 7
    CTX.pop("build0"); CTX.pop("build1")
    n = len(turns)
    return w / n, l / n, u / n, o7 / n, statistics.median(turns)


def main():
    P = print
    species = m.load_species()
    # Option N serializes the tapered combat HP in baseMaxHP and preserves the
    # model/input baseline in rawBaseMaxHP. This model applies each candidate
    # taper itself, so it must start from the preserved raw value.
    for sp in species.values():
        sp["hp"] = sp.get("raw_hp", sp["hp"])
    moves = m.load_moves()
    pools = m.load_pools()
    cells = m.load_matrix()
    kits = m.build_kits(species, moves, pools)
    playable = [kits[s] for s in sorted(kits)]
    hps = sorted(k["sp"]["hp"] for k in playable)
    lo, hi = hps[0], hps[-1]
    CTX["lo"], CTX["hi"] = lo, hi
    r39.CTX["lo"], r39.CTX["hi"] = lo, hi
    frag = min(playable, key=lambda k: k["sp"]["hp"])["sp"]
    tank = max(playable, key=lambda k: k["sp"]["hp"])["sp"]
    P(f"PLAYABLE n={len(playable)} fragile={frag['id']} {lo} tank={tank['id']} {hi}")
    P("OPTIONS " + "; ".join(f"{k}={v}" for k, v in OPTIONS.items()))

    # 1. HP / Core / ratio / EHP for fragile and tank
    P("\n## BODIES fragile vs tank. EHP = MaxHP x avg(mdef,rdef)/100")
    P("option build frag_hp tank_hp ratio frag_core tank_core frag_ehp tank_ehp ehp_ratio")
    for on, o in OPTIONS.items():
        for bn in ("C0", "C2", "C5", "late", "wall", "wallDUR"):
            fh, fc, fs = body(o, frag, BUILDS[bn], lo, hi)
            th, tc, ts = body(o, tank, BUILDS[bn], lo, hi)
            fe = fh * (fs["mdef"] + fs["rdef"]) / 200
            te = th * (ts["mdef"] + ts["rdef"]) / 200
            P(f"{on} {bn} {fh} {th} {th / fh:.3f} {fc} {tc} {fe:.0f} {te:.0f} {te / fe:.2f}")

    # 2. Per-species table at C5 under N (and live) for the doc
    P("\n## SPECIES N option: C0 / C5 / late / wall / wallDUR MaxHP, Core at C5 IV5, pick gain per point")
    P("species base | C0 C5 late wall wallDUR | core_C5iv5 | hp_pick_N(3%) hp_pick_live(5%)")
    o = OPTIONS["N"]
    for k in sorted(playable, key=lambda k: k["sp"]["hp"]):
        sp = k["sp"]
        row = [body(o, sp, BUILDS[b], lo, hi)[0] for b in ("C0", "C5", "late", "wall", "wallDUR")]
        core = body(o, sp, BUILDS["wall"], lo, hi)[1]
        gains = [R(sp["hp"] * 0.03), R(sp["hp"] * 0.05)]
        P(f"{sp['id']} {sp['hp']} | {' '.join(map(str, row))} | {core} | {' '.join(map(str, gains))}")

    # 3. Per-tick sustain on the maxed Blockwyrm (wall + 2x Titan Heart max roll)
    P("\n## SUSTAIN maxed tank body (C5 IV5 5 HP picks + 2x Titan Heart max roll) per-tick values")
    P("option maxhp vs_fresh_frag anchor patience5 drip6 deep_sustain6 patchkit8 barrier15 | as_%_of_own_maxhp(drip) | burn6_taken cascade25_taken")
    fresh = body(OPTIONS["D"], frag, BUILDS["C0"], lo, hi)[0]
    for on, o in OPTIONS.items():
        hp, core, _ = body(o, tank, BUILDS["wallDUR"], lo, hi)
        a = core if o["anchor"] == "core" else hp
        ff = frag["hp"] if on == "LIVE" else fresh
        P(f"{on} {hp} {hp / ff:.2f}x {a} {int(a * .05)} {R(a * .06)} {int(a * .06)} {R(a * .08)} {int(a * .15)} | "
          f"{R(a * .06) / hp * 100:.1f}% | {int(hp * .06)} {int(hp * .25)}")

    # 4. Clock: everyone same option & build
    P("\n## CLOCK all units same option+build. n median by2 over7 unfinished stall")
    for on in ("LIVE", "D", "F", "D+noclamp", "N"):
        CTX["opt"] = on
        for bn in ("C0", "C2", "late", "wallDUR", "lateDURregen", "wallDURregen"):
            CTX["build"] = bn
            for fmt, cp in (("1v1", 1), ("2v2", 2)):
                n, med, by2, o7, unf, ff, ties, stall = clock(playable, cells, cp)
                P(f"{on} {bn} {fmt} n={n} med={med:.1f} by2={by2:.3f} over7={o7:.3f} unf={unf:.3f} stall={stall}")

    # 5. Stall stress: regen wall vs late field and vs itself (1v1)
    P("\n## STALL wall+DUR+regen6 (team0) vs late field (team1); and regen-wall mirror. win0 loss0 unfinished over7 median")
    for on in ("LIVE", "D", "F", "D+noclamp", "D+core", "D+retier", "N-liveDUR", "N"):
        CTX["opt"] = on
        a = head_to_head(playable, cells, "wallDURregen", "late")
        b = head_to_head(playable, cells, "wallDURregen", "wallDURregen")
        c = head_to_head(playable, cells, "wallDUR", "late")
        P(f"{on} vsLate win={a[0]:.3f} loss={a[1]:.3f} unf={a[2]:.3f} over7={a[3]:.3f} med={a[4]} | "
          f"mirror unf={b[2]:.3f} over7={b[3]:.3f} med={b[4]} | noRegenWall vsLate win={c[0]:.3f} over7={c[3]:.3f}")

    # 5b. Regen-value sweep: whole field carries an EOT regen of X% (sustain_regen is 3%, deep_sustain 6%)
    P("\n## REGEN_SWEEP 1v1 clock, every unit carries EOT regen X%. over7 stall")
    keep = dict(BUILDS)
    for rg in (0.03, 0.04, 0.06):
        BUILDS["wallDURregen"] = B(5, 5, hp=5, dur="max", regen=rg)
        BUILDS["lateDURregen"] = B(5, 5, hp=2, atk=2, d=1, dur="mid", regen=rg)
        for on in ("LIVE", "D", "F", "N"):
            CTX["opt"] = on
            out = []
            for bn in ("lateDURregen", "wallDURregen"):
                CTX["build"] = bn
                r = clock(playable, cells, 1)
                out.append(f"{bn} over7={r[3]:.3f} stall={r[7]}")
            P(f"regen{int(rg * 100)} {on} " + " ".join(out))
    BUILDS.clear(); BUILDS.update(keep)

    # 6. Build diversity: round robin of 5 pick builds at C5 IV5, all species pairs incl mirrors, 1v1.
    P("\n## DIVERSITY 1v1 round robin, C5 IV5, 5 pick points. score = win + unfinished/2, averaged vs the other 4 builds")
    P("also 'withDUR': both sides add 2x Titan Heart mid-roll, as every C5 body can")
    for on in ("LIVE", "D", "F", "D+noclamp", "D+hp3", "D+pct5", "N-pct3", "N"):
        CTX["opt"] = on
        for durtag in ("noDUR", "withDUR"):
            saved = {}
            if durtag == "withDUR":
                for bn in DIVERSITY:
                    saved[bn] = BUILDS[bn]
                    n_, iv_, p_, _, rg = BUILDS[bn]
                    BUILDS[bn] = (n_, iv_, p_, "mid", rg)
            scores = {}
            for b0 in DIVERSITY:
                s = []
                for b1 in DIVERSITY:
                    if b0 == b1:
                        continue
                    w, l, u, *_ = head_to_head(playable, cells, b0, b1)
                    s.append(w + u / 2)
                scores[b0] = sum(s) / len(s)
            BUILDS.update(saved)
            spread = max(scores.values()) - min(scores.values())
            best = max(scores, key=scores.get)
            P(f"{on} {durtag} " + " ".join(f"{b}={scores[b]:.3f}" for b in DIVERSITY) + f" | spread={spread:.3f} best={best}")

    # 7. Cross-Cycle: late (C5) vs fresh C0, and wallDUR vs C0
    P("\n## CROSS team0 build vs team1 C0 (1v1). win0")
    for on in ("LIVE", "D", "F", "N"):
        CTX["opt"] = on
        out = []
        for bn in ("C5", "late", "wall", "wallDUR", "atk5"):
            out.append(f"{bn}={head_to_head(playable, cells, bn, 'C0')[0]:.3f}")
        P(f"{on} " + " ".join(out))


if __name__ == "__main__":
    main()
