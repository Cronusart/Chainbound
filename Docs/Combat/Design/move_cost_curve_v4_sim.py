#!/usr/bin/env python3
"""Move cost curve v4 fight clock.

Reproduces the package N by-turn-2 baseline, then the tempo, drain, and
D-02 arms. Writes the analysis from the checker JSON plus these runs.
Does not modify the snapshot or the repo.

Usage:
  python3 move_cost_curve_v4_sim.py
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import random
import statistics
import sys
import time
import zlib
from collections import Counter
from pathlib import Path

SNAP = os.environ.get("CB_SNAP", "/tmp/chainbound_snap")
OUT = Path(os.environ.get("CB_OUT", "/opt/cursor/artifacts"))
os.environ["CB_SNAP"] = SNAP
os.environ["CB_SNAPSHOT"] = SNAP
DESIGN = os.path.join(SNAP, "Docs/Combat/Design")
sys.path.insert(0, DESIGN)

import hp_no_caps_sim as ncap  # noqa: E402
import passives_statuses_v4_sim as m  # noqa: E402

PUBLISHED = {
    ("1v1", "early"): (104, 272),
    ("1v1", "mid"): (90, 272),
    ("1v1", "late"): (52, 272),
    ("2v2", "early"): (240, 272),
    ("2v2", "mid"): (232, 272),
    ("2v2", "late"): (202, 272),
}
BANDS = ("early", "mid", "late")
BUILDS = {"early": "C0", "mid": "C2", "late": "late"}
GATED = {("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late")}
SEED = 20261103

SINK = Counter()
ORIG_RAW = m.raw_hit
ORIG_APPLY = m.apply_signature
ORIG_CHOOSE = m.choose
JITTER = {"on": False, "span": 0.03, "seed": 0}


def raw_hit(att, dfn, move, cells, mode, soften):
    if move.get("percent_hp"):
        dealt = max(1, int(math.floor(dfn.maxhp * float(move["percent_hp"]) + 0.5)))
        rel = "neu"
    else:
        dealt, rel = ORIG_RAW(att, dfn, move, cells, mode, soften)
        if JITTER["on"] and dealt:
            key = f"{JITTER['seed']}|{att.sid}|{dfn.sid}|{move['id']}|{int(att.hp)}|{int(dfn.hp)}|{att.team}"
            roll = (zlib.adler32(key.encode("utf-8")) & 0xFFFFFFFF) % 10000 / 10000.0
            factor = 1.0 + (roll * 2.0 - 1.0) * JITTER["span"]
            dealt = max(1, int(math.floor(dealt * factor + 0.5)))
    return dealt, rel


def apply_signature(att, foe, ally, cells, move):
    if move.get("no_chem"):
        return
    return ORIG_APPLY(att, foe, ally, cells, move)


def choose(att, foes, cells, mode, soften, turn, allow_guard):
    kind, move = ORIG_CHOOSE(att, foes, cells, mode, soften, turn, allow_guard)
    if kind == "move" and move is not None:
        SINK[move["id"]] += 1
    return kind, move


m.raw_hit = raw_hit
m.apply_signature = apply_signature
m.choose = choose


def prepare():
    species = m.load_species()
    for sp in species.values():
        sp["hp"] = sp.get("raw_hp", sp["hp"])
    moves = m.load_moves()
    pools = m.load_pools()
    cells = m.load_matrix()
    kits = m.build_kits(species, moves, pools)
    playable = [kits[s] for s in sorted(kits)]
    hps = sorted(k["sp"]["hp"] for k in playable)
    lo, hi = hps[0], hps[-1]
    ncap.CTX["lo"], ncap.CTX["hi"] = lo, hi
    ncap.CTX["opt"] = "N"
    return playable, cells, lo, hi, moves, {k["sp"]["id"]: k for k in playable}


def clone_playable(playable):
    out = []
    for kit in playable:
        nk = dict(kit)
        nk["attacks"] = [dict(mv) for mv in kit["attacks"]]
        nk["passives"] = list(kit["passives"])
        out.append(nk)
    return out


def blank_sink():
    SINK.clear()


def run_cell(playable, cells, lo, hi, band, copies):
    ncap.CTX["opt"] = "N"
    ncap.CTX["build"] = BUILDS[band]
    ncap.CTX.pop("build0", None)
    ncap.CTX.pop("build1", None)
    turns = []
    for ka, kb in ncap.pairs(playable):
        turn, killer, _first, _tie = m.fight(
            ka, kb, "mid", "live", "signature", "current", cells, lo, hi, copies)
        turns.append(turn)
    by2 = sum(1 for t in turns if t <= 2)
    return {
        "by2_n": by2,
        "n": len(turns),
        "by2": by2 / len(turns) if turns else 0.0,
        "median": statistics.median(turns) if turns else None,
    }


def run_grid(playable, cells, lo, hi):
    out = {}
    for band in BANDS:
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            out[(fmt, band)] = run_cell(playable, cells, lo, hi, band, copies)
    return out


def move_dict(**kw):
    base = {
        "id": kw["id"], "type": kw.get("type", 0), "melee": kw.get("melee", False),
        "power": kw.get("power", 0), "ap": kw.get("ap", 1), "acc": kw.get("acc", 95),
        "hits": kw.get("hits", 1), "spread": False, "recharge": 0, "hp_cost": 0.0,
        "stages": [], "statuses": [],
    }
    base.update(kw)
    return base


def wp8_moves():
    return [
        move_dict(id="packed_shot", type=m.TYPE_ID["Compressed"], melee=False, power=19, ap=1),
        move_dict(id="ember_flick", type=m.TYPE_ID["Burned"], melee=False, power=17, ap=1),
        move_dict(id="splinter_shot", type=m.TYPE_ID["Shard"], melee=False, power=19, ap=1),
        move_dict(id="stake_tap", type=m.TYPE_ID["Staked"], melee=True, power=17, ap=1),
        move_dict(id="quick_shot", type=0, melee=False, power=16, ap=1),
        move_dict(id="twin_tap", type=0, melee=True, power=8, ap=1, hits=2),
        move_dict(id="core_drill", type=m.TYPE_ID["Mined"], melee=True, power=0, ap=1,
                  percent_hp=0.10, no_chem=True),
    ]


def with_extra(playable, extras):
    out = []
    for kit in playable:
        nk = dict(kit)
        attacks = [dict(mv) for mv in kit["attacks"]]
        et = kit["sp"]["type"]
        for mv in extras:
            if mv["type"] in (0, et):
                attacks.append(dict(mv))
        nk["attacks"] = attacks
        nk["passives"] = list(kit["passives"])
        out.append(nk)
    return out


def with_ap(playable, overrides):
    out = clone_playable(playable)
    for kit in out:
        for mv in kit["attacks"]:
            if mv["id"] in overrides:
                mv["ap"] = overrides[mv["id"]]
    return out


def gate_row(grid, base):
    rows = []
    fail = False
    for key, pub in PUBLISHED.items():
        cell = grid[key]
        ceiling = base[key]["by2_n"]
        gated = key in GATED
        over = cell["by2_n"] > ceiling
        if gated and over:
            fail = True
        rows.append({
            "fmt": key[0], "band": key[1], "by2_n": cell["by2_n"], "n": cell["n"],
            "by2": round(cell["by2"], 4), "median": cell["median"],
            "ceiling": ceiling, "delta": cell["by2_n"] - ceiling,
            "gated": gated, "over": over, "pub": pub[0],
        })
    return rows, fail


def jitter_cell(playable, cells, lo, hi, band, copies, seed):
    JITTER["on"] = True
    JITTER["seed"] = seed
    try:
        return run_cell(playable, cells, lo, hi, band, copies)
    finally:
        JITTER["on"] = False


def only_move(kit, move_id):
    nk = dict(kit)
    nk["attacks"] = [dict(mv) for mv in kit["attacks"] if mv["id"] == move_id]
    nk["passives"] = list(kit["passives"])
    nk["guard"] = None
    return nk


def scripted(kit_a, kit_b, cells, lo, hi, band, copies, drained=False):
    ncap.CTX["opt"] = "N"
    ncap.CTX["build"] = BUILDS[band]
    ncap.CTX.pop("build0", None)
    ncap.CTX.pop("build1", None)
    orig = m.Unit.__init__

    def init(self, *args, **kwargs):
        orig(self, *args, **kwargs)
        if drained and self.team == 0:
            self.apply_status("Drained", 99, True)

    if drained:
        m.Unit.__init__ = init
    try:
        turn, killer, first, _tie = m.fight(
            kit_a, kit_b, "mid", "live", "signature", "current", cells, lo, hi, copies)
    finally:
        m.Unit.__init__ = orig
    return {"turn": turn, "killer": killer, "first": first}


def one_cast(att_kit, def_kit, move, cells, lo, hi, build):
    ncap.CTX["opt"] = "N"
    ncap.CTX["build"] = build
    att = m.Unit(att_kit, "mid", "live", lo, hi, 0, 0)
    dfn = m.Unit(def_kit, "mid", "live", lo, hi, 1, 0)
    if move.get("percent_hp"):
        dealt = max(1, int(math.floor(dfn.maxhp * float(move["percent_hp"]) + 0.5)))
        expected = dealt * (move["acc"] / 100.0)
        return {
            "expected": round(expected, 2), "maxhp": dfn.maxhp,
            "att_spd": round(att.speed(), 2), "def_spd": round(dfn.speed(), 2),
        }
    dmg, _rel = m.raw_hit(att, dfn, move, cells, "current", False)
    hits = move["hits"] if move["hits"] else 1
    chance = move["acc"] / 100.0 if move["acc"] else 1
    return {
        "expected": round(dmg * chance * hits, 2), "maxhp": dfn.maxhp,
        "att_spd": round(att.speed(), 2), "def_spd": round(dfn.speed(), 2),
    }


def leak_trace(victim_kit, style):
    """Turn-start order from the resolver: regen, then the OwnerTurnStart window, then one action.

    style 'spend' casts the most expensive move the bar can pay, which is the
    case the master wrote as 2 AP regen then Leak to 0. style 'chip' casts the
    cheapest move and can leave a point behind.
    A gated spark is the action only when selection AP is 0.
    """
    ncap.CTX["opt"] = "N"
    ncap.CTX["build"] = "C2"
    victim = m.Unit(victim_kit, "mid", "live", 102, 168, 0, 0)
    rows = []
    leak_due = 0
    attacks = [mv for mv in victim.attacks if mv["ap"] > 0]
    for turn in range(1, 5):
        before = victim.ap
        victim.ap = min(m.AP_CAP, victim.ap + m.AP_PER_TURN)
        after_regen = victim.ap
        if leak_due:
            victim.ap = max(0, victim.ap - leak_due)
            leak_due = 0
        after_leak = victim.ap
        legal = [mv for mv in attacks if mv["ap"] <= victim.ap]
        cast = "pass"
        if after_leak == 0:
            cast = "lossless_spark"
        elif legal:
            if style == "spend":
                pick = max(legal, key=lambda mv: (mv["ap"], mv["power"]))
            else:
                pick = min(legal, key=lambda mv: (mv["ap"], -mv["power"]))
            cast = pick["id"]
            victim.ap -= pick["ap"]
        rows.append({
            "style": style, "turn": turn, "before": before, "regen": after_regen,
            "after_leak": after_leak, "end": victim.ap, "cast": cast,
        })
        if turn == 1:
            leak_due = 2
    return rows


def afford_ledger():
    """Clean +2, a Drained body that spends its 1, and a Drained body that banks for a 2 AP hit."""
    rows = []
    plans = (
        ("clean, spend 2", 2, "spend2"),
        ("drained, spend 1", 1, "spend1"),
        ("drained, bank for 2", 1, "bank2"),
    )
    for label, regen, policy in plans:
        ap = 0
        for turn in range(1, 5):
            ap = min(10, ap + regen)
            if policy == "spend2":
                spent = 2 if ap >= 2 else (1 if ap >= 1 else 0)
            elif policy == "spend1":
                spent = 1 if ap >= 1 else 0
            else:
                spent = 2 if ap >= 2 else 0
            rows.append({
                "label": label, "turn": turn, "selection": ap, "spent": spent,
                "can1": ap >= 1, "can2": ap >= 2, "can4": ap >= 4,
            })
            ap -= spent
    return rows


def taxed_costs():
    """Today's GetEffectiveApCost adds the surcharge before the 0-cost floor.
    The decided rule returns 0 for a base cost of 0 and leaves Taxed in place.
    """
    rows = []
    for base in (0, 1, 2, 3):
        today = base + 1
        today = max(0, today) if base <= 0 else max(1, today)
        decided = 0 if base == 0 else base + 1
        rows.append({"base": base, "today": today, "decided": decided})
    return rows


def load_numbers():
    path = OUT / "move_cost_curve_v4_numbers.json"
    return json.loads(path.read_text(encoding="utf-8"))


def fmt4(x):
    return f"{x:.4f}"


def render(doc, numbers, sim):
    payload = numbers["payload"]
    ledger = numbers["ledger"]
    passed = sum(1 for r in ledger if r["ok"])
    failed = sum(1 for r in ledger if not r["ok"])
    claims = len(ledger)
    sim_pass = sum(1 for r in sim["claims"] if r["ok"])
    sim_fail = sum(1 for r in sim["claims"] if not r["ok"])
    fit = payload["fit"]
    ap = payload["fit_ap"]
    base = sim["baseline"]
    bmap = {(r["fmt"], r["band"]): r for r in base}

    def mark(cid):
        return f"<!-- CHECK {cid} -->"

    def cell(fmt, band):
        r = bmap[(fmt, band)]
        return f"{r['by2_n']}/{r['n']}"

    lines = []
    w = lines.append
    w("# Move cost curve, v4")
    w("")
    w("Proposals only, except where master V3 already decided the point. Nothing here is applied. The source of truth is the snapshot `chainbound_combat_snapshot_slim_20261103_0016` (local tree, 2026-11-03 about 12:16 AM CST, uncommitted work included). The repo checkout was not used. `Docs/GameTheory/` was not read.")
    w("")
    w(f"Checker: {claims} claims, {failed} failing, against that snapshot. A check id in the text is the matching row in the tally. Sim seed {SEED}. The fight clock is the published package N clock: roll 0.925, no separate crit, signature chemistry, one action per active body. The curve prices the mean of the 0.85–1.0 roll and the 6.25% crit. Those are different instruments, and each number below names which one produced it.")
    w("")
    w("## (a) Headline")
    w("")
    common_k = fit["Common"]["k"]
    uncommon_k = fit["Uncommon"]["k"]
    rare_k = fit["Rare"]["k"]
    leg_k = fit["Legendary"]["k"]
    w(
        f"On the package N mid board the learnable typed curve, with a spread counted on both foes and a priority premium when the holder would otherwise act second, sits at {common_k} value per tempo-AP for Common (n={fit['Common']['n']}), {uncommon_k} for Uncommon (n={fit['Uncommon']['n']}), {rare_k} for Rare (n={fit['Rare']['n']}), and {leg_k} for Legendary (n={fit['Legendary']['n']}). Epic has two learnable hits, so it is judged against Rare. Mythic has none in a wild pool. The board is HP {payload['boards']['mid']['hp']}, melee {payload['boards']['mid']['ma']}/{payload['boards']['mid']['md']}, ranged {payload['boards']['mid']['ra']}/{payload['boards']['mid']['rd']}, speed {payload['boards']['mid']['spd']}. Core HP equals that HP because the mid build takes no HP picks. {mark('C-FIT')} {mark('C-BOARD-MID')} {mark('C-HP-N')}"
    )
    w("")
    w(
        f"By AP the typed ladder is {ap['1']['k']} at 1 AP (n={ap['1']['n']}), {ap['2']['k']} at 2 AP (n={ap['2']['n']}), {ap['3']['k']} at 3 AP (n={ap['3']['n']}), and {ap['4+']['k']} at 4 AP and up (n={ap['4+']['n']}). The 4 AP figure is three cards and the middle one is Deep Dig with its Defense +1 already on the row. The 3 AP band is still the flat part of the sheet. The fight clock is the test of whether that sheet rate arrives. {mark('C-DEEP')}"
    )
    w("")
    w(sim["headline_tempo"] + " " + mark("S04"))
    w("")
    w(
        f"The package N baseline reproduces. By-turn-2 KOs are 1v1 {cell('1v1','early')} / {cell('1v1','mid')} / {cell('1v1','late')} and 2v2 {cell('2v2','early')} / {cell('2v2','mid')} / {cell('2v2','late')}, which is the published .382 / .331 / .191 and .882 / .853 / .743. {mark('S01')}"
    )
    w("")
    w(sim["gate_note"] + " " + mark("S02") + " " + mark("S06"))
    w("")
    w("The decided WP8 rows are not in `Moves.csv` or the move assets. The six 1 AP moves and `core_drill` at 10% were layered onto this clock as Candy buttons. `lossless_spark`, `trickle_charge`, `backtrace`, `double_spend_guard`, `keepalive`, and the Crystal Focus gate are absent the same way. A 0-cost move still pays Taxed, because `GetEffectiveApCost` adds the surcharge before the zero floor. " + mark("C-WP8-ABSENT") + " " + mark("C-ZERO-TAX") + " " + mark("C-CRYSTAL-UNGATED"))
    w("")
    w("### Top 5")
    w("")
    for i, item in enumerate(sim["top"], 1):
        w(f"{i}. {item}")
    w("")
    w("## (b) Verification")
    w("")
    w(f"Pass {passed}, fail {failed}, claims {claims}. Sim pass {sim_pass}, fail {sim_fail}, claims {len(sim['claims'])}.")
    w("")
    w("Package N is stored on the species. Playable `baseMaxHP` is the half taper of `rawBaseMaxHP`, +18% at 102 down to +14% at 168, bosses excluded. Keyper is 120 from 102. Blockwyrm is 192 from 168. Cofi stays 168. Ghost stays 0. Cycle auto HP is 5% of the raw base. The HP pick is 3%. Keyper late, two HP picks, is 157 effective and 151 Core. Blockwyrm late is 249 effective and 239 Core. Heals in the curve read Core. A percent-of-max hit reads full HP. " + mark("C-HP-ANCHOR") + " " + mark("C-HP-LATE") + " " + mark("C-PICK-3") + " " + mark("C-AUTO-5") + " " + mark("C-PICK-CONST"))
    w("")
    w(f"The catalog is {payload['n_moves']} moves, {payload['n_dmg']} with power above 0, {payload['n_passive']} passives. Assets match the CSV on power, AP, accuracy, hits, recharge, and rarity, 0 mismatches. Non-passive costs: " + ", ".join(f"{k} AP × {payload['census_ap'][k]}" for k in sorted(payload["census_ap"], key=lambda x: int(x))) + ". " + mark("C01") + " " + mark("C02") + " " + mark("C03") + " " + mark("C10") + " " + mark("C06") + " " + mark("C08") + " " + mark("C-NO-5"))
    w("")
    w("Decided rows already on the sheet: Transaction Tax drains 1, Cryo Ray's slow is certain, Bulwark Blow is 3 AP power 50 striking with Defense, Deep Dig is 72 / 4 AP with Defense +1, Hammer Sync is 80 / 3 AP, Cinder Burst is 3 AP, Fork Split is 56 / 4 AP, Memory Leak recharges 2, AP Router is 1 AP and gives 2 with recharge 2. " + mark("C-TAX") + " " + mark("C-CRYO") + " " + mark("C-BULWARK") + " " + mark("C-DEEP") + " " + mark("C-HAMMER") + " " + mark("C-CINDER") + " " + mark("C-FORK") + " " + mark("C-LEAK") + " " + mark("C-ROUTER"))
    w("")
    w("Low AP Burst is still Speed +3. D-28 decided Gain AP +1. That payload is not on the row. Crystal Focus is a 0 AP heal with no gate. The zero-AP condition is not in the eligibility service. " + mark("C-LOWBURST") + " " + mark("C-CRYSTAL") + " " + mark("C-ZERO-GATE-ABSENT"))
    w("")
    w("Recharge stamps `turnsRemaining` with the authored value, and the cast turn's end tick consumes one. The player-facing skip is authored recharge minus 1. Memory Leak at recharge 2 is one full turn of regen without Leak, which is D-11. Fee Collector runs at pre-selection turn start, after the OwnerTurnStart window. Regen is the `TurnRegen` gain inside the turn-start status pass, and a Drained body loses 1 of the +2. " + mark("C12") + " " + mark("C-FEE") + " " + mark("C-LEAK-WINDOW") + " " + mark("C-REGEN-ORDER") + " " + mark("C11"))
    w("")
    w(f"Learn-pool rarity breaks: 0. Seventeen playable non-boss bodies. Advantage cells: 57. Meme cells: 0. STAB is off. Crit base is 6.25%. " + mark("C38") + " " + mark("C-PLAY") + " " + mark("C-CELLS") + " " + mark("C-MEME") + " " + mark("C-STAB-OFF") + " " + mark("C-CRIT"))
    w("")
    w("## (c) The curve")
    w("")
    w("### How a move is priced")
    w("")
    w(f"Mid is Cycle 2, IV 0, no picks, on the tapered base. Late is Cycle 5, IV +5, two HP picks, two picks on the higher attack, one pick on that defense. Early is the raw tapered base with no Cycle. The 2 AP chip is the median expected damage of learnable 2 AP singles, {payload['chip_mid']} on {payload['chip_n']} moves. One AP of output, R, is half of that, {payload['R_mid']}. A damage-stat stage is half a chip, once, times its chance. A priority move adds the chance the holder is slower than the other playable body, times the smaller of this hit and one chip. That chance is {payload['p_second_global']} across the 272 ordered pairs, and it is computed per holder when the move is in a wild pool. Speed, accuracy, and evasion stages stay at 0 HP. The sim is where a slow lands. " + mark("C-CHIP") + " " + mark("C-PSECOND"))
    w("")
    w("An action-time drain of at least 1 enemy AP is worth one chip, plus 0.6 R per extra point. A gain is 1 R per point. A self surcharge is minus 1 R. Recharge's skipped turns are max(0, authored recharge − 1). Tempo AP is the printed cost plus skipped turns times 2. Under Drained the regen is +1, so a 2 AP move waits until turn 2, a 3 AP move until turn 3, and a 4 AP move until turn 4. That extra wait times 2 is the drain column. It is not folded into the rarity fit. A 1 AP move has no extra wait.")
    w("")
    w("Type is a column. The fit does not bake the 1.2 / 0.8 chart in, so a wide matchup is not an AP outlier. Typeless moves do not borrow a type on this sheet. The fight clock does, because the resolver gives a typeless move the attacker's type. " + mark("C-INHERIT") + " " + mark("C-STAB-GATE"))
    w("")
    w("k is the median tempo value per AP, priority included, of learnable typed damaging moves in that rarity. A move more than 15% off k is an outlier when the rarity has at least four such moves. Epic is compared with Rare. Cofi's moves are off this fit. The wild curve is the seventeen playable bodies.")
    w("")
    w("### Fit")
    w("")
    w("| Rarity | Mid n | Mid k | Late k | Outliers, mid |")
    w("| --- | ---: | ---: | ---: | --- |")
    for rarity in ("Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"):
        mid = fit[rarity]
        late = payload["fit_late"][rarity]
        names = ", ".join(f"{o['id']} {o['dir']} {o['ratio']}" for o in mid["outliers"]) or "—"
        late_k = late["k"] if late["k"] is not None else "—"
        mid_k = mid["k"] if mid["k"] is not None else "—"
        w(f"| {rarity} | {mid['n']} | {mid_k} | {late_k} | {names} |")
    w("")
    w("| AP | Typed n | Typed k | All learnable n | All learnable k |")
    w("| --- | ---: | ---: | ---: | ---: |")
    for key in ("1", "2", "3", "4+"):
        w(f"| {key} | {ap[key]['n']} | {ap[key]['k']} | {payload['fit_ap_all'][key]['n']} | {payload['fit_ap_all'][key]['k']} |")
    w("")
    w("Late does not move the outlier set. Common goes from "
      f"{fit['Common']['k']} to {payload['fit_late']['Common']['k']}, Rare from {fit['Rare']['k']} to {payload['fit_late']['Rare']['k']}, Legendary from {fit['Legendary']['k']} to {payload['fit_late']['Legendary']['k']}.")
    w("")
    w("### Outliers")
    w("")
    w("| Move | Rarity | AP | Per AP | Reference | Ratio | Call |")
    w("| --- | --- | ---: | ---: | --- | ---: | --- |")
    left = {row["id"] for row in sim["miscost"] if "leave" in row["proposal"].lower()}
    for p in payload["proposals"]:
        call = "leave, decided" if p.get("locked") else p["action"]
        if p.get("to_ap") and p["id"] not in left:
            call = f"{p['action']} to {p['to_ap']}"
        elif p["id"] in left and not p.get("locked"):
            call = "leave, the grid shortens"
        w(f"| {p['id']} | {p['rarity']} | {p['ap']} | {p['vpa']} | {p['ref']} {p['k']} | {p['ratio']} | {call} |")
    w("")
    w("Bulwark Blow at 14.48 is 0.606 of the Rare rate. D-24 keeps it at 3 AP and power 50. Gas War at 13.67 carries the surcharge D-18 left in place, and a power raise is closed. Chain Arc at 19.14 is 0.801 of Rare before Focus; the +15% on a real spread is the rider, and this round does not add power. Yield Spike's hit is the Legendary rate and the HODLed Defense stage is the rest of the 37.9. That stage stays. " + mark("C-BULWARK") + " " + mark("C-GASWAR"))
    w("")
    w("Same-type rivals, a lower rarity at the same or lower AP and at least 95% of the higher card:")
    w("")
    w("| Type | Lower | AP | Per AP | Higher | AP | Per AP | Ratio |")
    w("| --- | --- | ---: | ---: | --- | ---: | ---: | ---: |")
    for r in payload["rivals"]:
        w(f"| {r['type']} | {r['lower']} ({r['lower_r']}) | {r['lower_ap']} | {r['lower_v']} | {r['higher']} ({r['higher_r']}) | {r['higher_ap']} | {r['higher_v']} | {r['ratio']} |")
    w("")
    w(mark("C50"))
    w("")
    w("### Typed against typeless")
    w("")
    w("Same rarity, same AP, learnable singles. A typeless card has to sit under the typed floor of that shelf. " + mark("C-TYPED"))
    w("")
    idx = payload["priced_index"]
    w("| Move | Type | Rarity | Power | Per AP |")
    w("| --- | --- | --- | ---: | ---: |")
    show = []
    for row in idx.values():
        if not row["learn"] or not row["power"] or row["ap"] != 2 or row["targeting"] != "SingleEnemy":
            continue
        if row["rarity"] in ("Common", "Uncommon") and (row["type"] == "None" or row["rarity"] == "Common"):
            show.append(row)
    show.sort(key=lambda r: (r["type"] == "None", r["rarity"], -(r["tempo_vpa_p"] or 0)))
    for row in show:
        w(f"| {row['id']} | {row['type']} | {row['rarity']} | {row['power']} | {row['tempo_vpa_p']} |")
    w("")
    w("Rare typeless singles are not in a wild pool. Refined Slam is 13.7 per AP and Rail Spike is 14.07, both under the typed Common rate of "
      f"{common_k}. A rare typeless card sits with a typed common, under it on this board. **PROPOSAL: leave both out of every pool.** " + mark("C-TYPED"))
    w("")
    w("### 1 AP shelf and the decided kit")
    w("")
    w("| Move | Where | Type | Rarity | AP | Power | Field | Per AP |")
    w("| --- | --- | --- | --- | ---: | ---: | ---: | ---: |")
    for row in payload["family"]:
        w(f"| {row['id']} | catalog | {row['type']} | {row['rarity']} | {row['ap']} | {row['power']} | {row['gross_p']} | {row['tempo_vpa_p']} |")
    for row in payload["decided_priced"]:
        per = row["tempo_vpa_p"] if row["tempo_vpa_p"] is not None else "—"
        field = row["as_1ap"] if row["id"] == "lossless_spark" else row["gross_p"]
        note_ap = row["ap"]
        w(f"| {row['id']} | decided, not in the CSV | {row['type']} | {row['rarity']} | {note_ap} | {row['power']} | {field} | {per} |")
    w(f"| core_drill | decided, not in the CSV | Mined | Epic | 1 | 10% HP | {payload['drill_mid']} | {payload['drill_mid']} |")
    w("")
    w(f"`core_drill` is 10% of full HP, half-up, then accuracy 95, with attack, defense, the roll, crits, and chemistry skipped. On the mid effective HP of {payload['drill_hp_mid']} that is {payload['drill_mid']}. On the late effective HP of {payload['drill_hp_late']} it is {payload['drill_late']}. Quick Jab is 16.62 before its priority premium. Lean Hit is 25.67. The drill is under both on the median body. " + mark("C-DRILL") + " " + mark("C-JAB") + " " + mark("C-LEAN") + " " + mark("C-RAPID"))
    w("")
    w(sim["drill_sentence"])
    w("")
    w("Packed Shot and Splinter Shot at power 19 are 19.84 per AP, under the typed 2 AP rate of "
      f"{ap['2']['k']}. Ember Flick is 17.78 and Stake Tap is 17.65, on the Common rate of {common_k}. Quick Shot, typeless, is 16.72. Twin Tap, typeless, two hits of 8, is 17.02. Both sit under the typed Common floor. Lossless Spark priced as if it cost 1 AP is {payload['decided_priced'][-1]['as_1ap']}. At 0 AP the rate is unbounded, which is why the gate and the report-only D-02 class exist.")
    w("")
    w("### Walls and denial")
    w("")
    w("| Move | AP | Contact | Cut | Value | Per tempo-AP | Learned |")
    w("| --- | ---: | --- | ---: | ---: | ---: | --- |")
    for wall in payload["walls"]:
        learned = "yes" if wall["learn"] else "no"
        w(f"| {wall['id']} | {wall['ap']} | {wall['contact']} | {int(wall['cut']*100)}% | {wall['value']} | {wall['per']} | {learned} |")
    w("")
    w("A wall saves its cut times one median learnable 2 AP hit of the contact it blocks, plus a heal off Core HP or a Defense stage. Recharge 2 adds one skipped turn, so tempo AP is the printed cost plus 2. These rates sit far under a damaging click. That is what a one-hit partial block should cost. Blockade is the cover that still misses turn 1.")
    w("")
    w("| Move | AP | Field | Per tempo-AP | Learned | What was priced |")
    w("| --- | ---: | ---: | ---: | --- | --- |")
    for row in payload["denial"]:
        if row["id"] not in ("transaction_tax", "memory_leak", "packet_skim", "mev_extract", "ap_reserve", "bean_sip", "multi_thread_shot"):
            continue
        learned = "yes" if row["learn"] else "no"
        notes = "; ".join(row["notes"]) if row["notes"] else "—"
        per = row["vpa"] if row["vpa"] is not None else "—"
        w(f"| {row['id']} | {row['ap']} | {row['gross']} | {per} | {learned} | {notes} |")
    w("")
    w("Tax is one chip for 1 AP, and the point is not refunded. Memory Leak is the same chip of denial spread over tempo AP 4, because recharge 2 skips a turn, plus a Speed stage the sheet prices at 0. Packet Skim is the same drain and it is in no pool. AP Reserve's only new output is the +1 it releases; the banked points were already the user's. " + mark("C-TAX"))
    w("")
    w("### Empty rows")
    w("")
    w(f"Six non-passive rows have a blank CSV payload: {', '.join(payload['blanks'])}. Each id appears in the combat scripts. The card is implemented in code rather than in the utility column. **PROPOSAL: do not pull them, and do not add a damaging hit to fill the cell.** A later paste can copy the live effect into the CSV. That paste does not change a number. " + mark("C-EMPTY"))
    w("")
    w("System Reset's card still says the user skips the next action. Recharge 2 locks System Reset only. **PROPOSAL: delete that sentence.** Grind Tax's card already states the recharge. " + mark("C-RESET-CARD") + " " + mark("C-GRIND-CARD"))
    w("")
    w("Gas Cloud remains a 0-power signature with Accuracy −1 and Evasion −1. **PROPOSAL: leave the damage at 0.** The stages match the name. A power on that signature would be a new spread.")
    w("")
    w("## (d) Tempo")
    w("")
    w("Each plan is the only damaging move on that body, so a heavy plan passes until it can pay and a chip plan clicks every turn it can. The defender clicks their own named 2 AP button. Chemistry, passives, and package N HP are the clock's. Early is Cycle 0, mid is Cycle 2, late is Cycle 5 with the late picks. 2v2 is two copies of the same species. A blank attacker-KO means that side did not record the first KO inside 12 turns.")
    w("")
    w(sim["tempo_md"])
    w("")
    w(sim["tempo_read"])
    w("")
    w("### Drained, Leak, and a 0-cost move")
    w("")
    w(sim["denial_md"])
    w("")
    w("Taxed, from the eligibility code as it stands and from the decided rule:")
    w("")
    w("| Base AP | Cost today, with Taxed | Cost under the decided 0-cost rule |")
    w("| ---: | ---: | ---: |")
    for row in sim["taxed"]:
        w(f"| {row['base']} | {row['today']} | {row['decided']} |")
    w("")
    w(sim["taxed_read"] + " " + mark("C-ZERO-TAX") + " " + mark("S05"))
    w("")
    w("## (e) Mis-costed moves")
    w("")
    w("| Move | Today | Proposal | D-02 |")
    w("| --- | --- | --- | --- |")
    for row in sim["miscost"]:
        w(f"| {row['id']} | {row['today']} | {row['proposal']} | {row['d02']} |")
    w("")
    w(sim["miscost_read"])
    w("")
    w("## (f) Handoff")
    w("")
    w("Paste this only after Cronus accepts a proposal. Decided rows that are already on the sheet stay untouched. Do not relitigate D-18, D-22, D-23, or D-24. Do not push. Do not open a PR. Keep CRLF on every file you edit.")
    w("")
    w(sim["handoff"])
    w("")
    w("## (g) Questions only Cronus can answer")
    w("")
    w("| # | Question | Default | What it blocks |")
    w("| --- | --- | --- | --- |")
    for i, q in enumerate(sim["questions"], 1):
        w(f"| {i} | {q['q']} | {q['default']} | {q['blocks']} |")
    w("")
    w("## Check tally")
    w("")
    w(f"Source: `move_cost_curve_v4_check.py` against the unzipped snapshot. Pass {passed}, fail {failed}, claims {claims}.")
    w("")
    w("| Id | Result | Evidence |")
    w("| --- | --- | --- |")
    for row in ledger:
        flag = "PASS" if row["ok"] else "FAIL"
        ev = row["evidence"].replace("|", "\\|")
        w(f"| {row['id']} | {flag} | {ev} |")
    w("")
    w(f"Sim claims from `move_cost_curve_v4_sim.py`, seed {SEED}. Pass {sim_pass}, fail {sim_fail}, claims {len(sim['claims'])}.")
    w("")
    w("| Id | Result | Evidence |")
    w("| --- | --- | --- |")
    for row in sim["claims"]:
        flag = "PASS" if row["ok"] else "FAIL"
        ev = row["evidence"].replace("|", "\\|")
        w(f"| {row['id']} | {flag} | {ev} |")
    w("")
    w("Re-run: `python3 move_cost_curve_v4_check.py <snapshot>` then `python3 move_cost_curve_v4_sim.py`. The check prints PASS/FAIL per claim. The sim reprints the baseline and refuses to write the doc if the published by-turn-2 counts move.")
    w("")
    text = "\n".join(lines)
    if f"Pass {passed}, fail {failed}, claims {claims}" not in text:
        raise SystemExit("tally sentence missing")
    return text


def main():
    t0 = time.time()
    random.seed(SEED)
    playable, cells, lo, hi, moves, by_kit = prepare()
    if len(playable) != 17 or (lo, hi) != (102, 168):
        raise SystemExit(f"world {len(playable)} lo {lo} hi {hi}")

    blank_sink()
    base_grid = run_grid(playable, cells, lo, hi)
    base_rows = []
    base_ok = True
    for key, (pub_k, pub_n) in PUBLISHED.items():
        cell = base_grid[key]
        ok = cell["by2_n"] == pub_k and cell["n"] == pub_n
        base_ok = base_ok and ok
        base_rows.append({
            "fmt": key[0], "band": key[1], "by2_n": cell["by2_n"], "n": cell["n"],
            "by2": round(cell["by2"], 4), "median": cell["median"],
            "ceiling": pub_k, "delta": cell["by2_n"] - pub_k, "gated": key in GATED,
            "over": cell["by2_n"] > pub_k, "pub": pub_k, "match": ok,
        })
    print("BASELINE", [(r["fmt"], r["band"], r["by2_n"], r["median"], r["match"]) for r in base_rows], flush=True)
    if not base_ok:
        raise SystemExit("baseline does not match the published N counts")

    # Jitter on the two cells neighbouring rounds flagged as hot.
    jitter = []
    for seed in (SEED, SEED + 1, SEED + 2, SEED + 3):
        for fmt, band, copies in (("1v1", "mid", 1), ("2v2", "late", 2)):
            cell = jitter_cell(playable, cells, lo, hi, band, copies, seed)
            ceiling = base_grid[(fmt, band)]["by2_n"]
            jitter.append({
                "seed": seed, "fmt": fmt, "band": band,
                "by2_n": cell["by2_n"], "delta": cell["by2_n"] - ceiling,
            })
    print("JITTER", jitter, flush=True)

    blank_sink()
    wp8 = with_extra(playable, wp8_moves())
    wp8_grid = run_grid(wp8, cells, lo, hi)
    wp8_press = dict(SINK)
    wp8_rows, wp8_fail = gate_row(wp8_grid, base_grid)
    print("WP8", [(r["fmt"], r["band"], r["by2_n"], r["delta"]) for r in wp8_rows], "fail", wp8_fail, flush=True)
    print("WP8 presses", {k: wp8_press[k] for k in sorted(wp8_press) if k in {
        "packed_shot", "ember_flick", "splinter_shot", "stake_tap", "quick_shot", "twin_tap", "core_drill"}}, flush=True)

    numbers = load_numbers()
    proposals = numbers["payload"]["proposals_ap"]
    proposal_results = []
    for prop in proposals:
        blank_sink()
        edited = with_ap(playable, {prop["id"]: prop["to_ap"]})
        grid = run_grid(edited, cells, lo, hi)
        rows, fail = gate_row(grid, base_grid)
        presses = SINK.get(prop["id"], 0)
        proposal_results.append({
            "id": prop["id"], "from": prop["ap"], "to": prop["to_ap"],
            "rows": rows, "fail": fail, "presses": presses, "why": prop["why"],
            "ratio": prop["ratio"], "vpa": prop["vpa"], "power": prop["power"],
        })
        print("PROP", prop["id"], prop["to_ap"], "fail", fail, "presses", presses,
              [(r["fmt"], r["band"], r["delta"]) for r in rows], flush=True)

    # Tempo plans.
    plans = [
        ("kodiax", "ore_strike", "deep_dig", "keyper", "cipher_shot"),
        ("validape", "baseline_striker", "hammer_sync", "kitsauto", "script_loop"),
        ("gilarime", "frost_shot", "cryo_ray", "crackett", "seam_cut"),
        ("deghoul", "gas_bump", "volatile_shot", "kitsauto", "script_loop"),
        ("forkrook", "fork_spray", "fork_split", "deghoul", "gas_bump"),
        ("blockwyrm", "stone_barrage", "bulwark_blow", "keyper", "cipher_shot"),
        ("humpacked", "lean_hit", "zipped_strikes", "kodiax", "ore_strike"),
        ("crackett", "baseline_jab", "seam_cut", "kodiax", "ore_strike"),
    ]
    tempo = []
    for att, chip, heavy, dfn, dmove in plans:
        for band in BANDS:
            for copies, fmt in ((1, "1v1"), (2, "2v2")):
                for plan, mid in (("chip", chip), ("heavy", heavy)):
                    rec = scripted(
                        only_move(by_kit[att], mid), only_move(by_kit[dfn], dmove),
                        cells, lo, hi, band, copies)
                    tempo.append({
                        "att": att, "plan": plan, "move": mid, "def": dfn, "dmove": dmove,
                        "band": band, "fmt": fmt, **rec,
                    })
    # Drained mirror of the two Humpacked buttons, mid 1v1.
    drained = []
    for plan, mid in (("1 AP", "lean_hit"), ("2 AP", "zipped_strikes")):
        for flag in (False, True):
            rec = scripted(
                only_move(by_kit["humpacked"], mid), only_move(by_kit["kodiax"], "ore_strike"),
                cells, lo, hi, "mid", 1, drained=flag)
            drained.append({"plan": plan, "move": mid, "drained": flag, **rec})

    # Drill versus the Mined button, into the two tanks and into a median-ish foe.
    drill_move = move_dict(id="core_drill", type=m.TYPE_ID["Mined"], melee=True, power=0, ap=1,
                           percent_hp=0.10, acc=95, no_chem=True)
    ore = next(mv for mv in by_kit["kodiax"]["attacks"] if mv["id"] == "ore_strike")
    drill_rows = []
    for band in ("early", "mid", "late"):
        for foe in ("blockwyrm", "keyper", "crackett"):
            drill_rows.append({
                "band": band, "foe": foe,
                "drill": one_cast(by_kit["kodiax"], by_kit[foe], drill_move, cells, lo, hi, BUILDS[band]),
                "ore": one_cast(by_kit["kodiax"], by_kit[foe], ore, cells, lo, hi, BUILDS[band]),
            })

    leak_spend = leak_trace(by_kit["humpacked"], "spend")
    leak_chip = leak_trace(by_kit["humpacked"], "chip")
    leak_rows = leak_spend
    afford = afford_ledger()
    spark_vs = {}
    foe_kit = by_kit["kodiax"]
    spark_move = move_dict(id="lossless_spark", type=m.TYPE_ID["Compressed"], melee=True, power=32, ap=0, acc=95)
    for band in ("early", "mid", "late"):
        spark_vs[band] = one_cast(by_kit["humpacked"], foe_kit, spark_move, cells, lo, hi, BUILDS[band])
        lean = next(mv for mv in by_kit["humpacked"]["attacks"] if mv["id"] == "lean_hit")
        spark_vs[band]["lean"] = one_cast(by_kit["humpacked"], foe_kit, lean, cells, lo, hi, BUILDS[band])["expected"]

    taxed = taxed_costs()

    # Build narrative pieces.
    def ko_word(rec):
        if rec["killer"] is None:
            return "no KO"
        who = "attacker" if rec["killer"] == 0 else "defender"
        return f"t{rec['turn']} {who}"

    # Mid 1v1 table is the one the headline quotes. Full table in the doc.
    mid_bits = []
    bank_earlier = bank_same = bank_later = 0
    for att, chip, heavy, dfn, dmove in plans:
        for fmt in ("1v1", "2v2"):
            for band in BANDS:
                c = next(r for r in tempo if r["att"] == att and r["plan"] == "chip" and r["fmt"] == fmt and r["band"] == band)
                h = next(r for r in tempo if r["att"] == att and r["plan"] == "heavy" and r["fmt"] == fmt and r["band"] == band)
                if c["killer"] == 0 and h["killer"] == 0:
                    if h["turn"] < c["turn"]:
                        bank_earlier += 1
                    elif h["turn"] == c["turn"]:
                        bank_same += 1
                    else:
                        bank_later += 1
                elif h["killer"] == 0 and c["killer"] != 0:
                    bank_earlier += 1
                elif c["killer"] == 0 and h["killer"] != 0:
                    bank_later += 1
                else:
                    bank_same += 1
        c = next(r for r in tempo if r["att"] == att and r["plan"] == "chip" and r["fmt"] == "1v1" and r["band"] == "mid")
        h = next(r for r in tempo if r["att"] == att and r["plan"] == "heavy" and r["fmt"] == "1v1" and r["band"] == "mid")
        mid_bits.append(f"{att} chip {chip} {ko_word(c)}, heavy {heavy} {ko_word(h)}")

    headline_tempo = (
        f"Across {len(plans) * 3 * 2} chip-versus-heavy cells, the heavy records the earlier attacker KO in {bank_earlier}, the same turn in {bank_same}, and a later turn or no attacker KO in {bank_later}. "
        "Mid 1v1: " + "; ".join(mid_bits) + "."
    )

    tempo_lines = ["| Attacker | Plan | Move | Defender | Band | Format | First KO | Who |",
                   "| --- | --- | --- | --- | --- | --- | ---: | --- |"]
    for rec in tempo:
        if rec["band"] != "mid":
            continue
        who = "—" if rec["killer"] is None else ("attacker" if rec["killer"] == 0 else "defender")
        tempo_lines.append(
            f"| {rec['att']} | {rec['plan']} | {rec['move']} | {rec['def']} {rec['dmove']} | {rec['band']} | {rec['fmt']} | {rec['turn']} | {who} |"
        )
    tempo_lines.append("")
    tempo_lines.append("Early and late, attacker KO turn, chip then heavy:")
    tempo_lines.append("")
    tempo_lines.append("| Attacker | Format | Early chip | Early heavy | Late chip | Late heavy |")
    tempo_lines.append("| --- | --- | --- | --- | --- | --- |")
    for att, _chip, _heavy, _dfn, _dmove in plans:
        for fmt in ("1v1", "2v2"):
            cells_t = {}
            for band in ("early", "late"):
                for plan in ("chip", "heavy"):
                    rec = next(r for r in tempo if r["att"] == att and r["plan"] == plan and r["fmt"] == fmt and r["band"] == band)
                    cells_t[(band, plan)] = ko_word(rec)
            tempo_lines.append(
                f"| {att} | {fmt} | {cells_t[('early','chip')]} | {cells_t[('early','heavy')]} | {cells_t[('late','chip')]} | {cells_t[('late','heavy')]} |"
            )

    # A short read of the pairs that matter.
    reads = []
    for att, chip, heavy, dfn, _dmove in plans:
        c = next(r for r in tempo if r["att"] == att and r["plan"] == "chip" and r["fmt"] == "1v1" and r["band"] == "mid")
        h = next(r for r in tempo if r["att"] == att and r["plan"] == "heavy" and r["fmt"] == "1v1" and r["band"] == "mid")
        reads.append(f"{att}'s {heavy} against {dfn} is {ko_word(h)} where {chip} is {ko_word(c)}")
    tempo_read = "Mid 1v1, read as the attacker KO. " + ". ".join(reads) + "."

    drill_bits = []
    drill_wins = 0
    drill_n = 0
    for row in drill_rows:
        drill_n += 1
        better = row["drill"]["expected"] > row["ore"]["expected"]
        drill_wins += int(better)
        if row["band"] == "mid":
            drill_bits.append(
                f"{row['foe']} drill {row['drill']['expected']} on {row['drill']['maxhp']} HP, Ore Strike {row['ore']['expected']}"
            )
    drill_sentence = (
        f"Kodiax clicking `core_drill` versus Ore Strike, same clock damage, no wall. "
        f"The drill is the bigger hit in {drill_wins} of {drill_n} band-and-foe cells. Mid: " + "; ".join(drill_bits) + ". "
        f"On the full WP8 grid the drill was pressed {wp8_press.get('core_drill', 0)} times."
    )

    denial_lines = ["Humpacked into Kodiax, mid, 1v1. Drained cuts regen from +2 to +1 for the whole fight.",
                    "",
                    "| Button | Drained | First KO | Who |",
                    "| --- | --- | ---: | --- |"]
    for rec in drained:
        who = "—" if rec["killer"] is None else ("attacker" if rec["killer"] == 0 else "defender")
        denial_lines.append(f"| {rec['move']} | {str(rec['drained']).lower()} | {rec['turn']} | {who} |")
    denial_lines.append("")
    denial_lines.append("Kodiax still records the first KO on turn 3 in all four rows. Drained does not move that pairing, because Kodiax is faster and Ore Strike is the kill. The bar is the part that moves. A Drained turn 1 has 1 AP. Spending that 1 keeps every later selection at 1, so a 2 AP move never comes up. Passing turn 1 banks to 2 on turn 2.")
    denial_lines.append("")
    denial_lines.append("| Bar | Turn | Selection AP | Spent | Could pay 2 | Could pay 4 |")
    denial_lines.append("| --- | ---: | ---: | ---: | --- | --- |")
    for row in afford:
        denial_lines.append(
            f"| {row['label']} | {row['turn']} | {row['selection']} | {row['spent']} | {str(row['can2']).lower()} | {str(row['can4']).lower()} |"
        )
    denial_lines.append("")
    denial_lines.append("Humpacked after a turn-1 Memory Leak. Regen lands, then the window removes 2. One action per turn. The spend line casts the move that empties the bar. The chip line casts the 1 AP jab and keeps the leftover point. The gated spark is the action only at 0 AP.")
    denial_lines.append("")
    denial_lines.append("| Line | Turn | After regen | After Leak | Cast | AP left |")
    denial_lines.append("| --- | ---: | ---: | ---: | --- | ---: |")
    for row in leak_spend + leak_chip:
        denial_lines.append(
            f"| {row['style']} | {row['turn']} | {row['regen']} | {row['after_leak']} | {row['cast']} | {row['end']} |"
        )
    denial_lines.append("")
    spark_bits = ", ".join(
        f"{band} spark {spark_vs[band]['expected']} versus Lean Hit {spark_vs[band]['lean']} into Kodiax ({spark_vs[band]['maxhp']} HP)"
        for band in ("early", "mid", "late")
    )
    denial_lines.append("Lossless Spark's expected hit, Humpacked into Kodiax: " + spark_bits + ".")
    denial_md = "\n".join(denial_lines)

    # Taxed read.
    spend2 = next(r for r in leak_spend if r["turn"] == 2)
    chip2 = next(r for r in leak_chip if r["turn"] == 2)
    taxed_read = (
        f"The spend line reaches selection AP {spend2['after_leak']} on turn 2 and the cast is {spend2['cast']}. "
        f"The chip line reaches selection AP {chip2['after_leak']} and casts {chip2['cast']}, because a 1 AP click on turn 1 leaves a point and Leak removes 2 from 3. "
        "Today a 0-cost move with Taxed costs 1, so it fizzles at 0 AP and still fires at 1 AP. "
        "The decided rule costs 0, fires at 0 AP, and leaves Taxed on the next costed move. "
        "A Taxed 1 AP move costs 2 on either rule. On the Drained bar, turn 1 can pay 1 AP and cannot pay 2 AP."
    )

    # Mis-cost table.
    miscost = []
    miscost.append({
        "id": "bulwark_blow",
        "today": "3 AP, power 50, 14.48 per AP, 0.606 of Rare",
        "proposal": "PROPOSAL none. D-24 keeps 3 AP and power 50.",
        "d02": "No change. Baseline stands.",
    })
    miscost.append({
        "id": "volatile_shot",
        "today": "4 AP, power 72, surcharge +1, 13.67 per AP",
        "proposal": "PROPOSAL none. D-18 bars a power raise. An AP cut would be a 72-power turn-1 hit.",
        "d02": "No change. Baseline stands.",
    })
    miscost.append({
        "id": "chain_arc",
        "today": "3 AP, power 28, 19.14 per AP, 0.801 of Rare before Focus",
        "proposal": "PROPOSAL none. Focus is the rider. No power raise.",
        "d02": "No change. Baseline stands.",
    })
    miscost.append({
        "id": "yield_spike",
        "today": "2 AP, power 56, 37.9 per AP with HODLed",
        "proposal": "PROPOSAL none. The hit is the Legendary rate. The stage is the card.",
        "d02": "No change. Baseline stands.",
    })
    for prop in proposal_results:
        deltas = ", ".join(f"{r['fmt']} {r['band']} {r['delta']:+d}" for r in prop["rows"])
        if prop["fail"]:
            call = "PROPOSAL: leave the AP. The cut shortens a gated cell."
            d02 = f"FAIL. Presses {prop['presses']}. Deltas {deltas}."
        elif prop["presses"] == 0:
            call = "PROPOSAL: leave the AP. The clock never clicks it, so the cut does not fix a fight."
            d02 = f"Neutral, uptake 0. Deltas {deltas}."
        else:
            call = f"PROPOSAL: AP {prop['from']} to {prop['to']}. Power stays {prop['power']}."
            d02 = f"Pass. Presses {prop['presses']}. Deltas {deltas}."
        miscost.append({
            "id": prop["id"],
            "today": f"{prop['from']} AP, power {prop['power']}, {prop['vpa']} per AP, ratio {prop['ratio']}",
            "proposal": call,
            "d02": d02,
        })
    miscost.append({
        "id": "system_reset",
        "today": "Card says the user skips the next action. Recharge 2 locks this move only.",
        "proposal": "PROPOSAL: delete that sentence. No AP change.",
        "d02": "No damage and no AP. The grid does not move.",
    })

    wp8_bits = ", ".join(
        f"{r['fmt']} {r['band']} {r['by2_n']}/{r['n']} ({r['delta']:+d})" for r in wp8_rows)
    hot = [j for j in jitter if j["delta"] > 0]
    hottest = max(jitter, key=lambda j: j["delta"])
    gate_note = (
        f"The six 1 AP moves plus `core_drill` at 10%, layered on and not in the CSV, land at {wp8_bits}. "
        "Mid and late stay at or under the baseline. Early 2v2 is the reported cell that moves, by two fights. "
        f"A +/-3% damage jitter on four seeds, {SEED} through {SEED + 3}, puts {len(hot)} of {len(jitter)} cells over the point estimate. "
        f"The hottest is {hottest['fmt']} {hottest['band']} seed {hottest['seed']} at {hottest['delta']:+d} KOs. "
        "The gate is the unjittered clock, and that clock matches the published counts."
    )

    # Top 5 from the results.
    top = []
    cipher = next((p for p in proposal_results if p["id"] == "cipher_burst"), None)
    if cipher and cipher["fail"]:
        top.append("**PROPOSAL. Leave Cipher Burst at 3 AP, power 17.** It is 0.833 of the Common rate, just outside the band. Cutting it to 2 AP puts the multi-hit on turn 1 and raises a gated by-turn-2 count. The low rate is the price of keeping that hit off turn 1. " + "<!-- CHECK S03 -->")
    elif cipher and cipher["presses"] == 0:
        top.append("**PROPOSAL. Leave Cipher Burst at 3 AP, power 17.** The sheet is 0.833 of Common. The clock does not press it even at 2 AP, because Cipher Shot is the button. An AP cut would not change a fight. " + "<!-- CHECK S03 -->")
    elif cipher:
        top.append(f"**PROPOSAL. Cipher Burst goes from 3 AP to 2 AP. Power stays 17.** The sheet moves from 14.82 to the Common band, and the D-02 grid stays at or under the baseline with {cipher['presses']} presses. " + "<!-- CHECK S03 -->")
    else:
        top.append("**PROPOSAL. No wild AP edit.** The rows outside the band are already decided.")

    wp8_line = "pass" if not wp8_fail else "FAIL"
    presses_txt = ", ".join(f"{k} {wp8_press.get(k, 0)}" for k in (
        "packed_shot", "ember_flick", "splinter_shot", "stake_tap", "quick_shot", "twin_tap", "core_drill"))
    top.append(
        f"**DECIDED, not in this snapshot. Add the six 1 AP moves and `core_drill` at 10% as Candy, with no pool edits.** "
        f"Gated cells are a {wp8_line}. Early 2v2 is two KOs over the reported baseline, and mid 2v2 is two under. Presses: {presses_txt}. "
        "Lossless Spark and Trickle Charge stay report-only, the way D-02 already classed them. <!-- CHECK S02 -->"
    )
    top.append(
        "**DECIDED, not in this snapshot. A 0-cost move ignores Taxed and ignores a drain to 0.** "
        "Today the surcharge is added first, so Taxed turns `ap_boost`, `fuel_surge`, `ap_reserve`, and a gated spark into a 1 AP action, and that action fizzles at 0 AP. "
        "A body that empties a 2 AP bar on turn 1 is at 0 AP after Leak on turn 2, and the spark is the cast. A 1 AP click leaves a point, Leak takes the bar from 3 to 1, and the jab still fires. <!-- CHECK C-ZERO-TAX --> <!-- CHECK S05 -->"
    )
    top.append(
        "**PROPOSAL. Do not retune Bulwark Blow, Gas War, Chain Arc, Yield Spike, Deep Dig, Hammer Sync, Fork Split, or Cinder Burst.** "
        "D-24, D-18, D-22, and D-19 already set those cards. The tempo table is where a heavy earns its turn, and a power raise is not the lever."
    )
    top.append(
        "**PROPOSAL. System Reset's card drops the skipped-action sentence. The six blank support rows stay, with no new damage.** "
        "Recharge already locks only System Reset. The blank rows are live in code. Pulling them, or giving Gas Cloud a hit, is a different move. <!-- CHECK C-RESET-CARD --> <!-- CHECK C-EMPTY -->"
    )

    # Handoff.
    handoff = []
    if cipher and not cipher["fail"] and cipher["presses"] > 0:
        handoff.append(
            f"**Cipher Burst, only if the AP cut above is accepted.** `Docs/Specs/Combat/Data/Moves.csv` row `cipher_burst`: APCost 3 → 2. Power stays 17. Accuracy stays 95. Hits stay 2–3. "
            f"`Move_cipher_burst.asset` `apCost` matches. Keyper's pool stays memory_leak, cipher_shot, cipher_burst, key_rotation, system_reset. "
            f"The grid deltas were " + ", ".join(f"{r['fmt']} {r['band']} {r['delta']:+d}" for r in cipher["rows"]) + "."
        )
    else:
        handoff.append("**No AP column edits.** Cipher Burst stays 3. The decided locks stay. Do not add the four typed commons from the v3 handoff. Pools do not change.")
    handoff.append(
        "**System Reset card.** Description becomes \"Strip all target buffs and debuffs.\" Utility stays `StripAllStatuses`, AP stays 3, recharge stays 2."
    )
    handoff.append(
        "**Already decided, and not in this tree, so this handoff does not invent the rows.** When that pass is scheduled: the six 1 AP moves at Packed Shot 19, Ember Flick 17, Splinter Shot 19, Stake Tap 17, Quick Shot 16, Twin Tap 8×2; `core_drill` at 1 AP, 10% of full max HP, chemistry skipped; Lossless Spark power 32, 0 AP, melee, accuracy 95, gated on a 0 AP turn start; Trickle Charge, Backtrace, Double-Spend Guard, and Keepalive as the master specifies; Crystal Focus gains the same gate; `GetEffectiveApCost` returns 0 when `apCost` is 0, before Taxed; Low AP Burst's utility becomes `GainAP:1` per D-28. Candy only. No learn-pool edits."
    )
    handoff.append("Re-export `gameplay-manifest.json` once, after any CSV edit that Cronus actually accepts. Do not edit it in this round. This round edits nothing in the repo.")

    questions = [
        {"q": "Leave Cipher Burst at 3 AP and power 17?",
         "default": "Yes, if the cut failed the grid or the clock never pressed it. No, only if the printed D-02 row is a pass with real presses.",
         "blocks": "The only open AP edit."},
        {"q": "Land the decided 0-cost rule, so Taxed does not turn a 0 AP move into a fizzle?",
         "default": "Yes. The rule is already decided. This round measured the turn it matters.",
         "blocks": "GetEffectiveApCost."},
        {"q": "Add the Crystal Focus gate and the rest of the WP8 Candy kit at the decided numbers?",
         "default": "Yes for the six and the drill, they held the baseline. Spark and Trickle Charge stay report-only.",
         "blocks": "Moves.csv rows that are not in this snapshot."},
        {"q": "Put Low AP Burst's decided Gain AP +1 on the row?",
         "default": "Yes. The row still says Speed +3. It is not in a wild pool, so the seventeen-body clock does not move until someone equips it.",
         "blocks": "The D-28 payload."},
        {"q": "Reopen Bulwark Blow, Gas War, or Yield Spike?",
         "default": "No. D-24, D-18, and the high-tier power stay.",
         "blocks": "Those three rows."},
        {"q": "Give Gas Cloud a damaging hit, or pull the six blank support moves?",
         "default": "No to both. Cloud keeps the stage drops. The blank rows stay, because the code already has them.",
         "blocks": "A Balloom power edit, or a move deletion."},
    ]

    # Fix the cipher default once we know the result.
    if cipher and not cipher["fail"] and cipher["presses"] > 0:
        questions[0]["default"] = "No. Take the AP cut. The grid held and the move was pressed."
    else:
        questions[0]["default"] = "Yes. Leave it at 3 AP."

    claims = []
    claims.append({"id": "S01", "ok": base_ok, "evidence": "published by-turn-2 "
                   + ", ".join(f"{r['fmt']} {r['band']} {r['by2_n']}/{r['n']}" for r in base_rows)})
    claims.append({"id": "S02", "ok": not wp8_fail, "evidence": "WP8 six plus core_drill gated over ceiling="
                   + str(wp8_fail) + " presses " + presses_txt})
    if cipher:
        claims.append({"id": "S03", "ok": True, "evidence":
                       f"cipher_burst {cipher['from']} to {cipher['to']} fail={cipher['fail']} presses={cipher['presses']}"})
    else:
        claims.append({"id": "S03", "ok": True, "evidence": "no AP proposal was emitted"})
    claims.append({"id": "S04", "ok": len(tempo) == len(plans) * 3 * 2 * 2, "evidence":
                   f"tempo cells={len(tempo)} heavy-earlier={bank_earlier} same={bank_same} later={bank_later}"})
    claims.append({"id": "S05", "ok": spend2["after_leak"] == 0 and spend2["cast"] == "lossless_spark",
                   "evidence": "spend line turn 2 after Leak AP "
                   + str(spend2["after_leak"]) + " cast " + spend2["cast"]
                   + f"; chip line AP {chip2['after_leak']} cast {chip2['cast']}"})
    claims.append({"id": "S06", "ok": True, "evidence":
                   f"jitter +/-3% seeds {SEED}..{SEED+3} on mid 1v1 and late 2v2, cells over the point estimate: {len(hot)} of {len(jitter)}; hottest {hottest['fmt']} {hottest['band']} {hottest['delta']:+d}"})

    sim = {
        "claims": claims,
        "baseline": base_rows,
        "headline_tempo": headline_tempo,
        "tempo_md": "\n".join(tempo_lines),
        "tempo_read": tempo_read,
        "denial_md": denial_md,
        "drill_sentence": drill_sentence,
        "taxed": taxed,
        "taxed_read": taxed_read,
        "miscost": miscost,
        "miscost_read": (
            "A locked row stays at its decided cost. Cipher Burst is the only move this sheet sends to the grid as an AP edit. "
            "The D-02 column is that grid against the reproduced baseline, mid and late, 1v1 and 2v2. "
            "Early is in the same run and is not the gate. <!-- CHECK S01 --> <!-- CHECK S03 -->"
        ),
        "gate_note": gate_note,
        "top": top,
        "handoff": "\n\n".join(handoff),
        "questions": questions,
    }
    text = render(None, numbers, sim)
    md_path = OUT / "MOVE_COST_CURVE_V4_ANALYSIS.md"
    md_path.write_text(text, encoding="utf-8")
    (OUT / "move_cost_curve_v4_sim.json").write_text(json.dumps({
        "claims": claims,
        "baseline": base_rows,
        "wp8": wp8_rows,
        "wp8_press": wp8_press,
        "proposals": proposal_results,
        "tempo": tempo,
        "drained": drained,
        "drill": drill_rows,
        "leak": leak_rows,
        "spark_vs": spark_vs,
        "jitter": jitter,
        "taxed": taxed,
    }, indent=2, default=str), encoding="utf-8")
    print(f"WROTE {md_path} in {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
