#!/usr/bin/env python3
"""PROPOSAL r39: HP taper x Cycle (rebirth) HP growth.

Question: the planned species HP taper (D-01) stacks with the live Cycle MaxHP rule
(ChainlingProgressionUtility.GetCycleAutoFlat / GetCyclePickFlat, ProgressionConfig_Default:
cycleAutoHpPercent 0.05, cyclePickHpPercent 0.05, combat stats +1 flat per Cycle and per pick).
Does that let tanks run away with HP, and which Cycle HP rule should ship with the taper?

Reuses the r38 expected-damage clock (passives_statuses_v4_sim.py, same folder) and only
overrides how a Unit's MaxHP and combat stats are built. Every number printed is computed here.

Run:  CB_SNAP=<extracted combat snapshot root> python3 hp_cycle_scaling_sim.py
"""
from __future__ import annotations

import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, "/workspace/balance/r38/out")
import passives_statuses_v4_sim as m  # noqa: E402

R = m.bankers_round
STATS = ("matk", "mdef", "ratk", "rdef", "spd")

# ---------------------------------------------------------------- taper (D-01)
def taper_pct(b, lo, hi, top):
    """top=36 full (36->28), top=18 half (18->14). Linear on base HP, bosses excluded."""
    span = top * 8 / 36
    return (top - span * (b - lo) / (hi - lo)) / 100.0


def tapered(b, lo, hi, top):
    return R(b * (1 + taper_pct(b, lo, hi, top))) if top else b


# ---------------------------------------------------------------- Cycle HP options
# Each returns final MaxHP before passives/ruleset for: raw base b, tapered base T,
# Cycle n (auto), HP picks p, IV iv. lo/hi = playable base HP range.
FLAT_K = None  # set in main: round(median tapered base * 0.05)


def opt_live(b, T, n, p, iv, lo, hi):
    """Today: no taper. 5% of species base per Cycle and per HP pick."""
    return b + iv + R(b * 0.05 * n) + R(b * 0.05 * p)


def opt_A(b, T, n, p, iv, lo, hi):
    """A: taper written into baseMaxHP, live 5% Cycle rule on top (what r30-r38 simulated)."""
    return T + iv + R(T * 0.05 * n) + R(T * 0.05 * p)


def opt_B1(b, T, n, p, iv, lo, hi):
    """B1: taper earned through Cycles. C0 = raw base, C5 = raw base x (1 + taper + 25%)."""
    t = (T - b) / b
    return b + iv + R(b * (0.05 + t / 5) * n) + R(b * 0.05 * p)


def opt_B2(b, T, n, p, iv, lo, hi):
    """B2: taper at C0 and a tapered Cycle %: 6% at lowest base down to 4% at highest."""
    g = 0.06 - 0.02 * (b - lo) / (hi - lo)
    return T + iv + R(T * g * n) + R(T * g * p)


def opt_C(b, T, n, p, iv, lo, hi):
    """C: flat HP per Cycle and per pick (cycleAutoHpFlat=K, percent 0). Config only."""
    return T + iv + FLAT_K * n + FLAT_K * p


def opt_D(b, T, n, p, iv, lo, hi):
    """D: taper is a fixed bonus; 5% Cycle/pick growth keys off the pre-taper base."""
    return T + iv + R(b * 0.05 * n) + R(b * 0.05 * p)


def opt_E1(b, T, n, p, iv, lo, hi):
    """E1: diminishing Cycle % on T: 6,5,4,3,2 (C5 = +20% instead of +25%). Picks 5%."""
    steps = [0.06, 0.05, 0.04, 0.03, 0.02]
    return T + iv + R(T * sum(steps[:n])) + R(T * 0.05 * p)


SOFT_KNEE = 220


def opt_E2(b, T, n, p, iv, lo, hi):
    """E2: option A, then MaxHP above a 220 knee counts at 50%."""
    hp = opt_A(b, T, n, p, iv, lo, hi)
    return hp if hp <= SOFT_KNEE else SOFT_KNEE + R((hp - SOFT_KNEE) * 0.5)


STACK_CAP = 0.50


def opt_F(b, T, n, p, iv, lo, hi):
    """F (recommended): D's growth (5% of pre-taper base per Cycle) plus a stack cap:
    Cycle-pick HP + passive DUR together may add at most STACK_CAP of pre-taper base.
    Picks alone top out at +25%, so the cap only bites when DUR is stacked on picks
    (applied in the EXPLOIT section)."""
    return T + iv + R(b * 0.05 * n) + min(R(b * 0.05 * p), R(b * STACK_CAP))


OPTIONS = [
    ("LIVE", opt_live, "no taper, live 5%"),
    ("A", opt_A, "taper + flat 5% on tapered base"),
    ("B1", opt_B1, "taper earned via Cycles"),
    ("B2", opt_B2, "taper + tapered Cycle % 6->4"),
    ("C", opt_C, "taper + flat +K HP/Cycle"),
    ("D", opt_D, "taper fixed, 5% of pre-taper base"),
    ("E1", opt_E1, "taper + diminishing 6/5/4/3/2"),
    ("E2", opt_E2, "A then 50% above 220"),
    ("F", opt_F, "D + pick/DUR stack cap 30%"),
]

# ---------------------------------------------------------------- profiles
# (cycle, iv, hp_picks, atk_picks, def_picks)
PROFILES = {
    "C0": (0, 0, 0, 0, 0),
    "C2": (2, 0, 0, 0, 0),        # r30-r38 "mid"
    "C5": (5, 0, 0, 0, 0),        # auto only
    "late": (5, 5, 2, 2, 1),      # r30-r38 "late"
    "wall": (5, 5, 5, 0, 0),      # all 5 picks into HP (exploit body)
}

CTX = {"opt": opt_A, "top": 18, "prof": "C2", "lo": 0, "hi": 0}
_orig_init = m.Unit.__init__


def _init(self, kit, band, hp_mode, hp_min, hp_max, team, slot):
    _orig_init(self, kit, "mid", "live", hp_min, hp_max, team, slot)
    sp = kit["sp"]
    prof = CTX.get(f"prof{team}", CTX["prof"])
    opt = CTX.get(f"opt{team}", CTX["opt"])
    n, iv, hp_p, atk_p, def_p = PROFILES[prof]
    b = sp["hp"]
    T = tapered(b, CTX["lo"], CTX["hi"], CTX["top"])
    self.maxhp = float(opt(b, T, n, hp_p, iv, CTX["lo"], CTX["hi"]))
    self.hp = self.maxhp
    hi_atk = "matk" if sp["matk"] >= sp["ratk"] else "ratk"
    hi_def = "mdef" if hi_atk == "matk" else "rdef"
    for s in STATS:
        v = sp[s] + iv + n
        if s == hi_atk:
            v += atk_p
        if s == hi_def:
            v += def_p
        self.base[s] = v


m.Unit.__init__ = _init


def run_fights(playable, cells, lo, hi, copies, passive="current"):
    spd = {}
    rows = []
    for ka in playable:
        for kb in playable:
            if ka["sp"]["id"] == kb["sp"]["id"]:
                continue
            turn, killer, first, _ = m.fight(ka, kb, "mid", "live", "signature", passive, cells, lo, hi, copies)
            ua = m.Unit(ka, "mid", "live", lo, hi, 0, 0)
            ub = m.Unit(kb, "mid", "live", lo, hi, 1, 0)
            tie = abs(ua.speed() - ub.speed()) < 1e-6
            rows.append((turn, killer, first, tie))
    return m.summarize(rows)


def hits_to_ko(playable, cells, lo, hi, def_id):
    """Median over attackers of ceil(defender MaxHP / attacker's best single expected hit)."""
    dk = next(k for k in playable if k["sp"]["id"] == def_id)
    out = []
    for ak in playable:
        if ak is dk:
            continue
        a = m.Unit(ak, "mid", "live", lo, hi, 0, 0)
        d = m.Unit(dk, "mid", "live", lo, hi, 1, 0)
        best = 0.0
        for mv in a.attacks:
            dmg, _ = m.raw_hit(a, d, mv, cells, "current", False)
            hits = mv["hits"] if mv["hits"] >= 1 else 1
            best = max(best, dmg * m.hit_chance(a, mv) * hits)
        if best > 0:
            out.append(math.ceil(d.maxhp / best))
    return statistics.median(out)


def main():
    global FLAT_K
    species = m.load_species()
    moves = m.load_moves()
    pools = m.load_pools()
    cells = m.load_matrix()
    kits = m.build_kits(species, moves, pools)
    playable = [kits[s] for s in sorted(kits)]
    hps = sorted(k["sp"]["hp"] for k in playable)
    lo, hi = hps[0], hps[-1]
    CTX["lo"], CTX["hi"] = lo, hi
    frag = min(playable, key=lambda k: k["sp"]["hp"])["sp"]
    tank = max(playable, key=lambda k: k["sp"]["hp"])["sp"]
    FLAT_K = R(statistics.median(tapered(h, lo, hi, 18) for h in hps) * 0.05)
    P = print
    P(f"PLAYABLE n={len(playable)} hp_min={lo} ({frag['id']}) hp_max={hi} ({tank['id']}) flat_K={FLAT_K}")

    # 1. Per-species table
    P("\n## SPECIES base, taper full/half, per-Cycle HP gain (half taper) per option")
    P("species base full half | " + " ".join(f"{o}/C" for o, _, _ in OPTIONS))
    for k in sorted(playable, key=lambda k: k["sp"]["hp"]):
        b = k["sp"]["hp"]
        Tf, Th = tapered(b, lo, hi, 36), tapered(b, lo, hi, 18)
        gains = []
        for name, fn, _ in OPTIONS:
            T = b if name == "LIVE" else Th
            gains.append(f"{(fn(b, T, 5, 0, 0, lo, hi) - fn(b, T, 0, 0, 0, lo, hi)) / 5:.1f}")
        P(f"{k['sp']['id']} {b} {Tf} {Th} | " + " ".join(gains))

    # 2. Tank vs fragile gap
    for top in (18, 36):
        P(f"\n## GAP taper_top={top} ({'half' if top == 18 else 'full'}) fragile={frag['id']} tank={tank['id']}")
        P("option prof frag_hp tank_hp gap ratio")
        for name, fn, _ in OPTIONS:
            for prof in ("C0", "C2", "C5", "late", "wall"):
                n, iv, hp_p, *_ = PROFILES[prof]
                fb, tb = frag["hp"], tank["hp"]
                fT = fb if name == "LIVE" else tapered(fb, lo, hi, top)
                tT = tb if name == "LIVE" else tapered(tb, lo, hi, top)
                f = fn(fb, fT, n, hp_p, iv, lo, hi)
                t = fn(tb, tT, n, hp_p, iv, lo, hi)
                P(f"{name} {prof} {f} {t} {t - f} {t / f:.3f}")

    # 3. EHP (HP x avg def) and hits-to-KO, half taper
    CTX["top"] = 18
    P("\n## EHP_HTK half taper: EHP = MaxHP x avg(mdef,rdef)/100; HTK = median hits to KO")
    P("option prof frag_ehp tank_ehp ehp_ratio frag_htk tank_htk")
    for name, fn, _ in OPTIONS:
        CTX["opt"] = fn
        CTX["top"] = 0 if name == "LIVE" else 18
        for prof in ("C0", "C2", "C5", "late", "wall"):
            CTX["prof"] = prof
            fu = m.Unit(next(k for k in playable if k["sp"]["id"] == frag["id"]), "mid", "live", lo, hi, 0, 0)
            tu = m.Unit(next(k for k in playable if k["sp"]["id"] == tank["id"]), "mid", "live", lo, hi, 0, 0)
            fe = fu.maxhp * (fu.base["mdef"] + fu.base["rdef"]) / 200
            te = tu.maxhp * (tu.base["mdef"] + tu.base["rdef"]) / 200
            fh = hits_to_ko(playable, cells, lo, hi, frag["id"])
            th = hits_to_ko(playable, cells, lo, hi, tank["id"])
            P(f"{name} {prof} {fe:.0f} {te:.0f} {te / fe:.2f} {fh} {th}")
    CTX["top"] = 18

    # 4. Fight clock (r38 resolver clock), both sides same option and profile
    P("\n## CLOCK half taper, signature chem, current passives. median first-KO turn, by2, over7, stall")
    P("option prof fmt median by2 over7 stall")
    clock_opts = ["LIVE", "A", "B1", "C", "D", "E1", "E2", "F"]
    for name, fn, _ in OPTIONS:
        if name not in clock_opts:
            continue
        CTX["opt"] = fn
        CTX["top"] = 0 if name == "LIVE" else 18
        for prof in ("C0", "C2", "C5", "late"):
            CTX["prof"] = prof
            for fmt, copies in (("1v1", 1), ("2v2", 2)):
                n_, med, by2, over7, unf, ff, ties, stall = run_fights(playable, cells, lo, hi, copies)
                P(f"{name} {prof} {fmt} {med:.2f} {by2:.4f} {over7:.4f} {stall}")
    # full taper reference for A and D
    for name in ("A", "D"):
        fn = dict((o, f) for o, f, _ in OPTIONS)[name]
        CTX["opt"], CTX["top"] = fn, 36
        for prof in ("C2", "late"):
            CTX["prof"] = prof
            n_, med, by2, over7, *_ , stall = run_fights(playable, cells, lo, hi, 1)
            P(f"{name}_full {prof} 1v1 {med:.2f} {by2:.4f} {over7:.4f} {stall}")
    CTX["top"] = 18

    # 5. Cross-Cycle PvP (no Cycle matchmaking found): team0 at prof X vs team1 at C0
    P("\n## CROSS team0 profile vs team1 C0, 1v1, half taper. win share of team0, median turn")
    for name in ("LIVE", "A", "D", "F"):
        fn = dict((o, f) for o, f, _ in OPTIONS)[name]
        CTX["opt"] = CTX["opt0"] = CTX["opt1"] = fn
        CTX["top"] = 0 if name == "LIVE" else 18
        for prof in ("C5", "late", "wall"):
            CTX["prof0"], CTX["prof1"] = prof, "C0"
            wins = turns = 0
            rows = 0
            for ka in playable:
                for kb in playable:
                    if ka is kb:
                        continue
                    t, killer, *_ = m.fight(ka, kb, "mid", "live", "signature", "current", cells, lo, hi, 1)
                    rows += 1
                    wins += 1 if killer == 0 else 0
                    turns += t
            P(f"{name} {prof}_vs_C0 win0={wins / rows:.3f} mean_turn={turns / rows:.2f}")
        CTX.pop("prof0"); CTX.pop("prof1")
    for k in ("opt0", "opt1"):
        CTX.pop(k, None)

    # 6. Exploit stack: max HP and per-tick %maxHP values (wall + DUR 50% of baseMaxHP)
    P("\n## EXPLOIT wall body (C5, IV5, 5 HP picks) + passive DUR at cap. DUR keys off chainling.baseMaxHP")
    P("option species maxhp_noDUR maxhp_DUR50 vs_frag_C0 regen5 drip6 barrier15 leak10")
    fb0 = tapered(frag["hp"], lo, hi, 18)
    for name, fn, _ in OPTIONS:
        for sp in (frag, tank):
            b = sp["hp"]
            T = b if name == "LIVE" else tapered(b, lo, hi, 18)
            hp = fn(b, T, 5, 5, 5, lo, hi)
            # Under A/B2/C/E the taper lives in baseMaxHP, so DUR keys off T; under D/F off raw b.
            dur_base = b if name in ("LIVE", "D", "F", "B1") else T
            dur = R(dur_base * 0.50)
            if name == "F":
                pick = R(b * 0.05 * 5)
                dur = max(0, min(dur + pick, R(b * STACK_CAP)) - min(pick, R(b * STACK_CAP)))
            if name == "E2":
                pre = hp
                hp_d = opt_A(b, T, 5, 5, 5, lo, hi) + dur
                hpd = hp_d if hp_d <= SOFT_KNEE else SOFT_KNEE + R((hp_d - SOFT_KNEE) * 0.5)
            else:
                hpd = hp + dur
            base_frag = frag["hp"] if name == "LIVE" else fb0
            P(f"{name} {sp['id']} {hp} {hpd} {hpd / base_frag:.2f}x {int(hpd * 0.05)} {R(hpd * 0.06)} {int(hpd * 0.15)} {int(hpd * 0.10)}")


def stack_cap_table():
    P = print
    species = m.load_species()
    hps = sorted(v["hp"] for k, v in species.items() if v["hp"] > 0 and k != "cofi_lootwak")
    lo, hi = hps[0], hps[-1]
    P("\n## STACK_CAP option F wall body + DUR 50%: cap on (HP picks + DUR) as share of pre-taper base")
    P("cap keyper_hp blockwyrm_hp blockwyrm_vs_fresh_keyper_half")
    for cap in (0.30, 0.40, 0.50, 0.75):
        out = []
        for b in (lo, hi):
            T = tapered(b, lo, hi, 18)
            stack = min(R(b * 0.05 * 5) + R(b * 0.50), R(b * cap))
            out.append(T + 5 + R(b * 0.05 * 5) + stack)
        P(f"{cap:.2f} {out[0]} {out[1]} {out[1] / tapered(lo, lo, hi, 18):.2f}x")


if __name__ == "__main__":
    stack_cap_table()
    main()
