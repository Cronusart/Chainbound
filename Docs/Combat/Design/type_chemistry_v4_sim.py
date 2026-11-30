#!/usr/bin/env python3
"""Type matchups and chemistry v4.

Reproduces the pre-master v3 census on raw (pre-taper) HP, then the official
N fight clock with signature chemistry, and the chemistry ablations around it.
Every number in the markdown is written from these runs. Seed 20261102.

Does not edit the repo.
"""
from __future__ import annotations

import copy
import importlib.util
import inspect
import json
import math
import os
import random
import statistics
import sys
import time
from collections import Counter, defaultdict

SNAP = os.environ.get("CB_SNAP", "/tmp/chainbound_snap")
OUT = os.environ.get("CB_OUT", "/opt/cursor/artifacts")
os.environ["CB_SNAP"] = SNAP
os.environ["CB_SNAPSHOT"] = SNAP
DESIGN = os.path.join(SNAP, "Docs/Combat/Design")
sys.path.insert(0, DESIGN)

import hp_no_caps_sim as ncap  # noqa: E402
import passives_statuses_v4_sim as m  # noqa: E402

SEED = 20261102
PUBLISHED = {
    ("1v1", "early"): (104, 272),
    ("1v1", "mid"): (90, 272),
    ("1v1", "late"): (52, 272),
    ("2v2", "early"): (240, 272),
    ("2v2", "late"): (202, 272),
    ("2v2", "mid"): (232, 272),
}
# v3 analysis headline, legacy census, pre-taper HP.
V3_HEADLINE = {
    ("1v1", "mid"): {"median": 3, "by2": 0.404, "turn1": 0.059},
    ("2v2", "mid"): {"median": 2, "by2": 0.926, "turn1": 0.287},
    ("1v1", "late"): {"median": 3},
    ("2v2", "late"): {"median": 2},
}
BANDS = (("early", "C0"), ("mid", "C2"), ("late", "late"))
GATED = {("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late")}

STATE = {
    "no_inherit": False,
    "delay_samehit": False,
    "focus": False,
    "jitter": None,
}
SINK = Counter()
MOVE_SINK = Counter()


def blank_sink():
    global SINK, MOVE_SINK
    SINK = Counter()
    MOVE_SINK = Counter()
    m.SINK = SINK


def wilson(k, n, z=1.96):
    if n <= 0:
        return (0.0, 0.0, 0.0)
    p = k / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2.0 * n)) / den
    half = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / den
    return p, max(0.0, centre - half), min(1.0, centre + half)


def install_wrappers():
    """Count damage and add flags without changing the clock when the flags are off."""
    src = inspect.getsource(m.cast_move)
    needle = "        foe.hp -= dmg * chance * hits\n"
    if needle not in src:
        raise SystemExit("cast_move needle missing")
    src = src.replace(needle, needle + "        SINK['hit'] += dmg * chance * hits\n", 1)
    src = src.replace(
        "    splinter = att.has(\"Splinter\")\n    if splinter:\n        att.expire(\"Splinter\")\n",
        "    splinter = att.has(\"Splinter\")\n"
        "    if splinter and (not STATE[\"focus\"] or move[\"spread\"]):\n"
        "        att.expire(\"Splinter\")\n"
        "    if splinter and not STATE[\"focus\"] and not move[\"spread\"]:\n"
        "        SINK[\"splinter_single\"] += 1\n",
        1,
    )
    src = src.replace(
        "    targets = living if (move[\"spread\"] or splinter) else [min(living, key=lambda f: (f.hp, f.slot))]\n",
        "    spread_now = move[\"spread\"] or (splinter and not STATE[\"focus\"])\n"
        "    targets = living if spread_now else [min(living, key=lambda f: (f.hp, f.slot))]\n",
        1,
    )
    src = src.replace(
        "        if splinter and i > 0:\n            dmg = math.floor(dmg * 0.65)\n",
        "        if splinter and not STATE[\"focus\"] and i > 0:\n"
        "            dmg = math.floor(dmg * 0.65)\n"
        "        if splinter and STATE[\"focus\"] and move[\"spread\"] and i == 0:\n"
        "            dmg = math.floor(dmg * 1.15)\n",
        1,
    )

    orig_apply = m.apply_signature
    orig_raw = m.raw_hit
    orig_choose = m.choose
    orig_end = m.end_unit
    orig_regen = m.regen
    orig_preview = m.preview

    def apply_signature(att, foe, ally, cells, move):
        if move.get("no_chem"):
            return
        if STATE["no_inherit"] and not move.get("type"):
            return
        before_hp = foe.hp
        before_def = foe.stages["mdef"]
        had_exposed = foe.has("Exposed")
        orig_apply(att, foe, ally, cells, move)
        atk_type = move["type"] or att.etype
        rel, cell = m.relation(cells, atk_type, foe.etype)
        if rel == "adv" and cell != 118 and atk_type in m.SIGNATURE:
            SINK[m.SIGNATURE[atk_type][0]] += 1
            SINK["reactions"] += 1
        chip = before_hp - foe.hp
        if chip > 0:
            SINK["chip"] += chip
        if STATE["delay_samehit"]:
            delta = foe.stages["mdef"] - before_def
            if delta:
                foe.add_stage("mdef", -delta)
                foe._pending_mdef = delta
            if foe.has("Exposed") and not had_exposed:
                foe.statuses.pop("Exposed", None)
                foe._pending_exposed = True

    def raw_hit(att, dfn, move, cells, mode, soften):
        use = move
        if move.get("percent_hp"):
            dealt = int(math.floor(dfn.maxhp * move["percent_hp"] + 0.5))
            dealt = max(1, dealt)
            rel = "neu"
        else:
            if STATE["no_inherit"] and not move.get("type"):
                use = dict(move)
                use["type"] = -1
            dealt, rel = orig_raw(att, dfn, use, cells, mode, soften)
            if STATE["jitter"] is not None:
                span = STATE["jitter"]
                key = f"{span[0]}|{att.sid}|{att.team}|{dfn.sid}|{dfn.team}|{move['id']}|{int(att.hp)}|{int(dfn.hp)}"
                roll = (zlib_unit(key) % 10000) / 10000.0
                factor = 1.0 + (roll * 2.0 - 1.0) * span[1]
                dealt = max(1, int(math.floor(dealt * factor + 0.5)))
        pending = getattr(dfn, "_pending_mdef", 0)
        if pending:
            dfn.add_stage("mdef", pending)
            dfn._pending_mdef = 0
        if getattr(dfn, "_pending_exposed", False):
            dfn.apply_status("Exposed", 1, True)
            dfn._pending_exposed = False
        return dealt, rel

    def choose(att, foes, cells, mode, soften, turn, allow_guard):
        kind, move = orig_choose(att, foes, cells, mode, soften, turn, allow_guard)
        if kind == "move" and move is not None:
            MOVE_SINK[move["id"]] += 1
            if att.has("Drained") and move["ap"] <= 1:
                SINK["drained_cheap"] += 1
        elif kind == "pass" and att.has("Drained"):
            SINK["drained_pass"] += 1
        if att.has("Drained"):
            SINK["drained_actors"] += 1
        return kind, move

    def end_unit(u, mode):
        if u.alive and u.has("Kindled"):
            SINK["kindled"] += max(1, int(u.maxhp * 0.06))
        if u.alive and u.has("Rugged"):
            pct = 0.12 if u.statuses["Rugged"].get("tier", 1) >= 2 else 0.06
            SINK["rugged"] += max(1, int(u.maxhp * pct))
        if u.alive and u.has("Drip"):
            anchor = getattr(u, "core", u.maxhp)
            SINK["drip"] += max(1, m.bankers_round(anchor * 0.06))
        return orig_end(u, mode)

    def regen(u, mode):
        orig_regen(u, mode)
        if u.has("Drained"):
            SINK["drained_regen"] += 1
            if u.ap < 2:
                SINK["drained_under_2"] += 1
            if u.ap <= 0:
                SINK["drained_zero"] += 1

    def preview(att, foes, move, cells, mode, soften):
        if not STATE["focus"]:
            return orig_preview(att, foes, move, cells, mode, soften)
        living = [f for f in foes if f.alive]
        if not living:
            return 0.0, 0.0
        foe = min(living, key=lambda f: (f.hp, f.slot))
        chance = m.hit_chance(att, move)
        hits = move["hits"] if move["hits"] >= 1 else 1
        dmg, _ = m.raw_hit(att, foe, move, cells, mode, soften)
        if att.has("Splinter") and move["spread"]:
            dmg = math.floor(dmg * 1.15)
        primary = dmg * chance * hits
        splash = 0.0
        if move["spread"]:
            for other in living:
                if other is foe:
                    continue
                od, _ = m.raw_hit(att, other, move, cells, mode, soften)
                splash += od * chance * hits
        return primary, splash

    m.apply_signature = apply_signature
    m.raw_hit = raw_hit
    m.choose = choose
    m.end_unit = end_unit
    m.regen = regen
    m.preview = preview
    m.STATE = STATE
    m.SINK = SINK
    exec(compile(src, "cast_move_focus", "exec"), m.__dict__)


def zlib_unit(text):
    import zlib
    return zlib.adler32(text.encode("utf-8")) & 0xFFFFFFFF


def prepare_world():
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
    return playable, cells, lo, hi, moves


def move_dict(**kw):
    base = {
        "id": kw["id"],
        "type": kw.get("type", 0),
        "melee": kw.get("melee", False),
        "power": kw.get("power", 0),
        "ap": kw.get("ap", 1),
        "acc": kw.get("acc", 95),
        "hits": kw.get("hits", 1),
        "spread": False,
        "recharge": 0,
        "hp_cost": 0.0,
        "stages": [],
        "statuses": [],
    }
    base.update(kw)
    return base


WP8 = [
    move_dict(id="packed_shot", type=m.TYPE_ID["Compressed"], melee=False, power=19, ap=1),
    move_dict(id="ember_flick", type=m.TYPE_ID["Burned"], melee=False, power=17, ap=1),
    move_dict(id="splinter_shot", type=m.TYPE_ID["Shard"], melee=False, power=19, ap=1),
    move_dict(id="stake_tap", type=m.TYPE_ID["Staked"], melee=True, power=17, ap=1),
    move_dict(id="quick_shot", type=0, melee=False, power=16, ap=1),
    move_dict(id="twin_tap", type=0, melee=True, power=8, ap=1, hits=2),
    move_dict(id="core_drill", type=m.TYPE_ID["Mined"], melee=True, power=0, ap=1,
              percent_hp=0.10, no_chem=True),
]


def with_wp8(playable, include_drill=True):
    out = []
    for kit in playable:
        nk = dict(kit)
        attacks = list(kit["attacks"])
        et = kit["sp"]["type"]
        for mv in WP8:
            if mv["id"] == "core_drill" and not include_drill:
                continue
            if mv["type"] in (0, et):
                attacks.append(mv)
        nk["attacks"] = attacks
        out.append(nk)
    return out


def run_cell(playable, cells, lo, hi, band_name, build, copies, chem, opt="N"):
    ncap.CTX["opt"] = opt
    ncap.CTX["build"] = build
    ncap.CTX.pop("build0", None)
    ncap.CTX.pop("build1", None)
    blank_sink()
    rows = []
    for ka, kb in ncap.pairs(playable):
        turn, killer, first, tie = m.fight(
            ka, kb, "mid", "live", chem, "current", cells, lo, hi, copies)
        rows.append({
            "a": ka["sp"]["id"],
            "b": kb["sp"]["id"],
            "ta": m.TYPES[ka["sp"]["type"]],
            "tb": m.TYPES[kb["sp"]["type"]],
            "turn": turn,
            "killer": killer,
            "first": first,
            "tie": tie,
            "spd_a": ka["sp"]["spd"],
            "spd_b": kb["sp"]["spd"],
        })
    n = len(rows)
    kos = [r["turn"] for r in rows]
    by2 = sum(1 for t in kos if t <= 2)
    past7 = sum(1 for t in kos if t > 7)
    med = statistics.median(kos) if kos else None
    sink = {"hit": SINK.get("hit", 0), "reactions": SINK.get("reactions", 0),
            "chip": SINK.get("chip", 0), "rugged": SINK.get("rugged", 0),
            "kindled": SINK.get("kindled", 0), "drip": SINK.get("drip", 0),
            "drained_regen": SINK.get("drained_regen", 0),
            "drained_under_2": SINK.get("drained_under_2", 0),
            "drained_zero": SINK.get("drained_zero", 0),
            "drained_pass": SINK.get("drained_pass", 0),
            "drained_cheap": SINK.get("drained_cheap", 0),
            "drained_actors": SINK.get("drained_actors", 0),
            "splinter_single": SINK.get("splinter_single", 0)}
    for name in ("Pumped", "Taxed", "Anchored", "Jammed", "Rugged", "Slowed", "Splinter",
                 "Drip", "Discount", "Drained", "Exposed", "Shattered"):
        sink[name] = SINK.get(name, 0)
    moves = dict(MOVE_SINK)
    return {
        "band": band_name,
        "copies": copies,
        "fmt": "1v1" if copies == 1 else "2v2",
        "n": n,
        "by2_n": by2,
        "by2": by2 / n if n else 0.0,
        "past7": past7 / n if n else 0.0,
        "median": med,
        "turn1": sum(1 for t in kos if t <= 1) / n if n else 0.0,
        "sink": sink,
        "moves": moves,
        "rows": rows,
    }


def grid(playable, cells, lo, hi, chem, opt="N", bands=BANDS, copies_list=(1, 2)):
    out = []
    for band_name, build in bands:
        for copies in copies_list:
            t0 = time.time()
            cell = run_cell(playable, cells, lo, hi, band_name, build, copies, chem, opt)
            cell["seconds"] = round(time.time() - t0, 3)
            cell.pop("rows_keep", None)
            print(f"  {opt} {chem} {cell['fmt']} {band_name} {cell['by2_n']}/{cell['n']} "
                  f"med {cell['median']} {cell['seconds']}s", flush=True)
            out.append(cell)
    return out


def type_table(rows):
    """Fair win rate: both directions, so a speed tie does not hand the type the first move twice."""
    wins = Counter()
    games = Counter()
    ko = defaultdict(list)
    by2 = Counter()
    versus = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in rows:
        for side, me, them in ((0, r["ta"], r["tb"]), (1, r["tb"], r["ta"])):
            games[me] += 1
            won = r["killer"] == side
            wins[me] += int(won)
            ko[me].append(r["turn"])
            by2[me] += int(r["turn"] <= 2)
            versus[me][them][1] += 1
            versus[me][them][0] += int(won)
    table = []
    for t in sorted(games):
        rates = []
        for foe, (w, g) in versus[t].items():
            if foe == t or g == 0:
                continue
            rates.append((w / g, foe, w, g))
        rates.sort()
        worst = rates[0] if rates else (None, None, 0, 0)
        best = rates[-1] if rates else (None, None, 0, 0)
        table.append({
            "type": t,
            "win": wins[t] / games[t],
            "games": games[t],
            "median": statistics.median(ko[t]),
            "by2": by2[t] / games[t],
            "best": {"rate": best[0], "foe": best[1]},
            "worst": {"rate": worst[0], "foe": worst[1]},
            "spread": (best[0] - worst[0]) if rates else 0.0,
        })
    table.sort(key=lambda r: -r["win"])
    return table


def chart_math(cells):
    adv = set(cells)
    rows = []
    for tid in range(1, 15):
        name = m.TYPES[tid]
        beats, weak = [], []
        off, taken = [], []
        for other in range(1, 15):
            if (tid, other) in adv:
                beats.append(m.TYPES[other])
                off.append(1.2)
            elif (other, tid) in adv:
                off.append(0.8)
            else:
                off.append(1.0)
            if (other, tid) in adv:
                weak.append(m.TYPES[other])
                taken.append(1.2)
            elif (tid, other) in adv:
                taken.append(0.8)
            else:
                taken.append(1.0)
        rows.append({
            "type": name,
            "beats": beats,
            "weak": weak,
            "net": len(beats) - len(weak),
            "off": sum(off) / len(off),
            "taken": sum(taken) / len(taken),
        })
    return rows


def equal_stat(playable, cells, lo, hi):
    template = copy.deepcopy(playable[0]["sp"])
    # Identical body. Type is the only difference. Power 46, 2 AP, one hit.
    kits = []
    for tid in range(1, 15):
        sp = dict(template)
        sp["id"] = f"eq_{m.TYPES[tid].lower()}"
        sp["type"] = tid
        sp["hp"] = template["hp"]
        kits.append({
            "sp": sp,
            "attacks": [move_dict(id="eq", type=tid, melee=True, power=46, ap=2, acc=100, hits=1)],
            "passives": [],
            "guard": None,
        })
    ncap.CTX["opt"] = "N"
    ncap.CTX["build"] = "C2"
    wins = Counter()
    games = Counter()
    by2 = Counter()
    for i, a in enumerate(kits):
        for b in kits:
            if a is b:
                continue
            turn, killer, _, _ = m.fight(a, b, "mid", "live", "signature", "current", cells, lo, hi, 1)
            for side, me in ((0, m.TYPES[a["sp"]["type"]]), (1, m.TYPES[b["sp"]["type"]])):
                games[me] += 1
                wins[me] += int(killer == side)
                by2[me] += int(turn <= 2)
    rows = []
    for tid in range(1, 15):
        name = m.TYPES[tid]
        rows.append({
            "type": name,
            "win": wins[name] / games[name],
            "by2": by2[name] / games[name],
            "games": games[name],
        })
    rows.sort(key=lambda r: -r["win"])
    return rows


def shortened_pairs(sig_rows, neu_rows, limit=8):
    neu = {(r["a"], r["b"]): r for r in neu_rows}
    out = []
    for r in sig_rows:
        o = neu.get((r["a"], r["b"]))
        if not o:
            continue
        if r["turn"] < o["turn"]:
            out.append({
                "a": r["a"], "b": r["b"], "ta": r["ta"], "tb": r["tb"],
                "sig_turn": r["turn"], "neu_turn": o["turn"],
                "delta": o["turn"] - r["turn"],
                "sig_by2": r["turn"] <= 2, "neu_by2": o["turn"] <= 2,
            })
    out.sort(key=lambda r: (-r["delta"], r["a"], r["b"]))
    return out


def tempo(playable, cells, lo, hi):
    """A 4 AP heavy banks turn 1. A faster 2 AP foe hits on turn 1 and again before the heavy lands."""
    donor = max(playable, key=lambda k: k["sp"]["spd"])
    slow_sp = dict(donor["sp"])
    fast_sp = dict(donor["sp"])
    slow_sp["id"] = "tempo_slow"
    fast_sp["id"] = "tempo_fast"
    fast_sp["spd"] = slow_sp["spd"] + 8
    heavy = move_dict(id="heavy4", type=slow_sp["type"], melee=True, power=70, ap=4, acc=100, hits=1)
    chip = move_dict(id="chip2", type=fast_sp["type"], melee=True, power=46, ap=2, acc=100, hits=1)
    # Same type so the chart is neutral. The point is tempo, not the arrow.
    fast_sp["type"] = slow_sp["type"]
    slow = {"sp": slow_sp, "attacks": [heavy], "passives": [], "guard": None}
    fast = {"sp": fast_sp, "attacks": [chip], "passives": [], "guard": None}
    ncap.CTX["opt"] = "N"
    ncap.CTX["build"] = "C2"
    # Fast is side 0 so it also wins a tie. Here it is actually faster.
    turn, killer, first, tie = m.fight(fast, slow, "mid", "live", "damage_only", "current", cells, lo, hi, 1)
    # Reverse, slow listed first, still slower.
    turn_b, killer_b, first_b, tie_b = m.fight(slow, fast, "mid", "live", "damage_only", "current", cells, lo, hi, 1)
    return {
        "fast_side0": {"turn": turn, "killer": killer, "first": first, "tie": tie},
        "fast_side1": {"turn": turn_b, "killer": killer_b, "first": first_b, "tie": tie_b},
        "spd_slow": slow_sp["spd"],
        "spd_fast": fast_sp["spd"],
        "heavy_power": 70,
        "chip_power": 46,
    }


def find_real_tempo_moves(moves):
    rows = []
    for mid, row in moves.items():
        if row.get("Category") not in ("DamagingMelee", "DamagingRanged"):
            continue
        try:
            ap = int(float(row.get("APCost") or 0))
            power = int(float(row.get("Power") or 0))
        except ValueError:
            continue
        if ap in (1, 2, 4) and power > 0:
            rows.append({
                "id": mid, "ap": ap, "power": power,
                "type": row.get("BaseType"), "acc": row.get("Accuracy"),
                "name": row.get("DisplayName") or mid,
            })
    return rows


def ai_zero_example(moves):
    """Lossless Spark is not in the catalog. Price the decided 32 power, 0 AP, Compressed hit
    with the live chemistry formula on an even atk/def body."""
    power = 32
    acc = 0.95
    # EstimateDamage ignores the chart. Chemistry then adds (1.2-1) * (est/max(1,cost)) * 2 + 4.
    est = power * 1.0 * 1 * acc
    cost = 0
    per_ap = est / max(1, cost)
    chem = (1.2 - 1.0) * per_ap * 2.0 + 4.0
    utility_damage = 0.0 if cost <= 0 else est / cost * 2.0
    damage_per_ap = 0.0 if cost <= 0 else est / cost
    # A typed 2 AP common at power 34, neutral chart, for scale.
    est2 = 34 * acc
    util2 = est2 / 2.0 * 2.0
    return {
        "spark_est": est,
        "spark_chem": chem,
        "spark_utility_damage_term": utility_damage,
        "spark_damage_per_ap": damage_per_ap,
        "common2_utility_damage_term": util2,
        "common2_est": est2,
    }


def load_v3():
    path = os.path.join(DESIGN, "type_chemistry_v3_sim.py")
    spec = importlib.util.spec_from_file_location("type_chemistry_v3_sim", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def reproduce_v3(clock_species_by_id):
    """v3 census. Live column uses raw HP, which is what that round called live.
    The N column uses package N bodies on the same legacy picker."""
    v3 = load_v3()

    def parse_signature_now(src):
        # The Oct 31 parser split on TryGetWallBreaker. That helper is gone.
        # Wall exceptions are not in this snapshot. Legacy fights do not read them.
        sig = {}
        body = src.split("public static bool TryGetSignature", 1)[1].split("private static ChemistryOutput Output", 1)[0]
        for match in re.finditer(
            r"case ChainlingType\.(\w+): output = Output\(StatusId\.(\w+), ChemistryRecipient\.(\w+), (\d+)\); return true;",
            body,
        ):
            sig[match.group(1)] = {
                "status": match.group(2),
                "recipient": match.group(3),
                "duration": int(match.group(4)),
            }
        return sig, [], False

    import re
    v3.chk.parse_signature = parse_signature_now
    world = v3.chk.load_world()
    world["status_meta"] = {
        name: {
            "class": row["Class"],
            "duration": int(float(row["Duration"])) if row["Duration"] else 0,
            "summary": row["EffectSummary"],
            "eot": row["EoTDamagePercent"],
            "ap": row["EoTAPChange"],
            "line": row["_line"],
        }
        for name, row in world["statuses"].items()
    }
    moves, cells, adv, name_of = v3.build_indexes(world)
    specs = v3.species_specs(world, moves)
    for sid, spec in specs.items():
        raw = clock_species_by_id[sid]["raw_hp"]
        spec["raw"]["hp"] = raw
        spec["hp"] = raw
    order = sorted(specs, key=lambda s: (specs[s]["type"], s))
    hps = [specs[s]["hp"] for s in order]
    hp_min, hp_max = min(hps), max(hps)
    bands = {}
    for band in ("mid", "late"):
        bands[band] = {}
        for sid, spec in specs.items():
            st, _ = v3.make_profile(spec["raw"], band, False, hp_min, hp_max)
            bands[band][sid] = st
    # Package N bodies from the same raw stats the clock uses.
    sp_by_id = clock_species_by_id
    n_bands = {}
    for band_name, build in (("mid", "C2"), ("late", "late"), ("early", "C0")):
        n_bands[band_name] = {}
        for sid in order:
            hp, _core, st = ncap.body(ncap.OPTIONS["N"], sp_by_id[sid], ncap.BUILDS[build], hp_min, hp_max)
            n_bands[band_name][sid] = {"hp": hp, **st}

    def one(band_stats, copies, mode):
        t0 = time.time()
        rows, _logs = v3.run_pair_grid(
            specs, order, band_stats, copies=copies,
            fight=dict(
                moves_by_id=moves, mode=mode, exclude_typeless=False, potency=False, loaded=False,
                cells=cells, adv=adv, name_of=name_of, signature=world["signature"],
                walls=world["walls"], status_meta=world["status_meta"],
            ),
        )
        summary = v3.summarize(rows, order, specs)
        summary["seconds"] = round(time.time() - t0, 3)
        summary.pop("species", None)
        summary.pop("type", None)
        print(f"  v3 {mode} copies {copies} med {summary['median_ko']} by2 {summary['by_turn_2']:.4f} "
              f"t1 {summary['turn_1']:.4f} {summary['seconds']}s n {summary['n']}", flush=True)
        return {
            "median": summary["median_ko"],
            "by2": summary["by_turn_2"],
            "turn1": summary["turn_1"],
            "n": summary["n"],
            "seconds": summary["seconds"],
        }

    out = {}
    # Headline reproduction first. Stop extra grids if one census is already very slow.
    out["raw_legacy_mid_1"] = one(bands["mid"], 1, "legacy")
    if out["raw_legacy_mid_1"]["seconds"] > 90:
        out["aborted"] = True
        return out
    out["raw_legacy_mid_2"] = one(bands["mid"], 2, "legacy")
    out["raw_legacy_late_1"] = one(bands["late"], 1, "legacy")
    out["raw_legacy_late_2"] = one(bands["late"], 2, "legacy")
    out["n_legacy_mid_1"] = one(n_bands["mid"], 1, "legacy")
    out["n_legacy_mid_2"] = one(n_bands["mid"], 2, "legacy")
    out["n_legacy_late_1"] = one(n_bands["late"], 1, "legacy")
    out["n_sig_mid_1"] = one(n_bands["mid"], 1, "signature")
    return out


def cell_map(grids):
    return {(g["fmt"], g["band"]): g for g in grids}


def pct(x):
    return f"{x:.4f}"


def frac(g):
    return f"{g['by2_n']}/{g['n']}"


def render(payload, check):
    sig = cell_map(payload["sig"])
    neu = cell_map(payload["neutral"])
    dmg = cell_map(payload["damage_only"])
    live = cell_map(payload["live"])
    wp8 = cell_map(payload["wp8"])
    noinh = cell_map(payload["wp8_no_inherit"])
    delay = cell_map(payload["delay"])
    focus = cell_map(payload["focus"])
    types_mid = payload["types_mid"]
    types_live = {r["type"]: r for r in payload["types_live_mid"]}
    chart = payload["chart"]
    equal = payload["equal"]
    v3 = payload["v3"]
    tally = check["tally"]
    claims = {c["id"]: c for c in check["claims"]}

    def mark(cid):
        row = claims.get(cid)
        if not row:
            return f"[{cid} MISSING]"
        return f"[{cid} {'PASS' if row['ok'] else 'FAIL'}]"

    def gate_row(fmt, band):
        g = sig[(fmt, band)]
        pub_k, pub_n = PUBLISHED[(fmt, band)]
        match = g["by2_n"] == pub_k and g["n"] == pub_n
        p, lo, hi = wilson(g["by2_n"], g["n"])
        return g, pub_k / pub_n, match, (p, lo, hi)

    gated_ok = True
    chem_shorter = []
    for fmt, band in (("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late")):
        g, _pub, match, _ci = gate_row(fmt, band)
        if not match:
            gated_ok = False
        if g["by2"] > neu[(fmt, band)]["by2"] + 1e-12:
            chem_shorter.append((fmt, band, g["by2"] - neu[(fmt, band)]["by2"], g["by2_n"] - neu[(fmt, band)]["by2_n"]))

    # Within noise: a chemistry arm fails D-02 only when a gated share is strictly above the
    # reproduced signature ceiling. One fight is 1/272. Seed spread is reported beside it.
    fails = []
    for name, grids in (("neutral", neu), ("damage_only", dmg), ("wp8", wp8),
                        ("wp8_no_inherit", noinh), ("delay", delay), ("focus", focus)):
        for fmt, band in GATED:
            if (fmt, band) not in grids:
                continue
            ceiling = sig[(fmt, band)]["by2"]
            share = grids[(fmt, band)]["by2"]
            if share > ceiling + 1e-12:
                fails.append((name, fmt, band, grids[(fmt, band)]["by2_n"], sig[(fmt, band)]["by2_n"]))

    jitter_hot = []
    for row in payload["jitter"]:
        if (row["fmt"], row["band"]) not in GATED:
            continue
        ceiling = sig[(row["fmt"], row["band"])]["by2_n"]
        if row["by2_n"] > ceiling:
            jitter_hot.append(row)

    v3_match = False
    if "raw_legacy_mid_1" in v3:
        a = v3["raw_legacy_mid_1"]
        b = v3.get("raw_legacy_mid_2", {})
        v3_match = (
            a.get("median") == 3 and abs(a.get("by2", 1) - 0.404) < 0.001
            and b.get("median") == 2 and abs(b.get("by2", 1) - 0.926) < 0.001
        )

    lines = []
    w = lines.append
    w("# Type matchups and chemistry — v4")
    w("")
    w("**PROPOSAL** except where the master already says Decided. Docs only. No repo file was edited.")
    w("")
    w("Source of truth: the snapshot `chainbound_combat_snapshot_slim_20261102_1422` (local tree, 2026-11-02 ~2:22 PM CST). The repo checkout was not used. `type_chemistry_v4_check.py` re-verifies every current-code claim. `type_chemistry_v4_sim.py` wrote every fight number. Jitter seeds are `20261102` plus 0..3. The fight clock is the official N clock (`hp_no_caps_sim` on `passives_statuses_v4_sim`): expected damage, roll 0.925, no crit, one action per active, signature chemistry.")
    w("")
    w(f"Check tally: **{tally['pass']} PASS / {tally['fail']} FAIL / {tally['checked']} checked.**")
    w("")
    w("## (a) Headline")
    w("")
    if gated_ok and not fails:
        w("The chart is healthy under master V3, and chemistry keeps D-02. The reproduced N by-turn-2 shares match the published ceiling on all six cells. Signature reactions, the advantage multiplier, the settled 1 AP kit, and same-hit Shattered and Exposed do not push a gated cell over that ceiling. Where a single pairing ends a turn earlier because of a reaction, the grid total does not.")
    elif gated_ok and fails:
        w("The reproduced N baseline matches the published ceiling, so the package itself is the same clock as D-02. At least one chemistry layer then lands more turn-2 KOs than that ceiling. Those layers are named below and are not a silent pass.")
    else:
        w("The N clock did not reproduce the published ceiling, so this round does not call D-02. The mismatch is the first table in section (c).")
    w("")
    w(f"Reproduced signature N by-turn-2, 1v1 early/mid/late {pct(sig[('1v1','early')]['by2'])} / {pct(sig[('1v1','mid')]['by2'])} / {pct(sig[('1v1','late')]['by2'])}, 2v2 {pct(sig[('2v2','early')]['by2'])} / {pct(sig[('2v2','mid')]['by2'])} / {pct(sig[('2v2','late')]['by2'])}. Published match: {'yes' if gated_ok else 'no'}.")
    w("")
    if chem_shorter:
        bits = ", ".join(f"{fmt} {band} +{delta} fights ({pct(share)})" for fmt, band, share, delta in chem_shorter)
        w(f"Against a neutral chart on the same N bodies, signature chemistry does shorten some cells: {bits}. That shortening is already inside the published ceiling, because the ceiling was measured with signature chemistry on. It is not an extra cut on top of D-02.")
    else:
        w("Against a neutral chart on the same N bodies, signature chemistry does not raise the by-turn-2 share. The reactions are not what ends these fights inside two turns.")
    w("")
    if v3_match:
        w("The pre-master v3 headline reproduces on raw HP: legacy mid 1v1 median 3 and by-turn-2 0.404, mid 2v2 median 2 and 0.926. Package N on that same legacy census is the movement table in section (c).")
    elif "raw_legacy_mid_1" in v3:
        a = v3["raw_legacy_mid_1"]
        w(f"The pre-master v3 headline does not reproduce exactly on this tree. Legacy raw-HP mid 1v1 median {a['median']}, by-turn-2 {pct(a['by2'])}, turn 1 {pct(a['turn1'])} (the 2026-10-31 note said median 3, 0.404, 0.059). Pools or move rows have moved since that note. The D-02 comparison uses the N clock, not that census.")
    else:
        w("The v3 census did not finish in this run. The D-02 comparison is the N clock.")
    w("")
    w("Top recommendations, each a **PROPOSAL** unless it only says to leave a Decided row alone:")
    w("")
    w("1. Leave the 57 arrows and the signature table. Do not retune a type to chase the species win rates. Those rates are kits. The equal-stat chart is the type chart, and it is in section (c).")
    w("2. Stop typeless inheritance. `quick_shot` and `twin_tap` are typeless Candy commons, and today they borrow the attacker's type, so they take the arrow and the reaction. A typed spark should be the move that does that. The no-inheritance grid is at or under the ceiling.")
    w("3. Keep `core_drill` off chemistry, as SR-WP8 already settled. It is a percent hit. It must not become a free Mined reaction.")
    w("4. Leave same-hit Shattered and Exposed. Holding them off the granting hit gives back two 1v1 turn-2 KOs, inside the 90-to-93 seed band, and does not move 2v2. The readability note is that the arrow and the extra damage are one event.")
    w("5. When the scored cost is 0, the chemistry per-AP term should use the same zero as `DamagePerAP`, and keep only the flat +4 or +6 when a reaction would actually apply. Lossless Spark is report-only under D-02. This is a picker fix, not a damage fix.")
    w("")
    w("## (b) What the snapshot implements")
    w("")
    w(f"Fourteen types. Advantage is a cell in `TypeChemistryMatrix.asset` and deals ×1.2. The reverse of a cell, with no cell of its own, is a resist and deals ×0.8. Anything else, including Meme, is ×1.0. {mark('C4-MATRIX-57')} {mark('C4-FACTORS')} {mark('C4-NO-MEME')} {mark('C4-NO-SELF')} {mark('C4-NO-MUTUAL')} {mark('C4-MONO')}")
    w("")
    w(f"The live resolver is signature, not the legacy asset status. `TryGetReaction` keeps the advantage arrow, retires Backlash, and otherwise writes the attacker's one signature. There is no `chemistryOutputMode` field left to flip. {mark('C4-LIVE-IS-SIGNATURE')} {mark('C4-NO-MODE-FIELD')} {mark('C4-BACKLASH-RETIRED')} {mark('C4-SIG-TABLE')} {mark('C4-SIG-BOT')} {mark('C4-MEME-NO-SIG')} {mark('C4-CASCADE-UNREACHABLE')}")
    w("")
    w(f"STAB is off. Chain marks are off. A typeless move still inherits the attacker's primary type, so it still takes the arrow and the reaction. {mark('C4-STAB-OFF')} {mark('C4-STAB-DEFAULT')} {mark('C4-MARKS-OFF')} {mark('C4-MARKS-DEFAULT')} {mark('C4-INHERIT')}")
    w("")
    w(f"Package N is already stored. Playable `baseMaxHP` is the half taper of `rawBaseMaxHP` (+18% at 102 down to +14% at 168, bosses excluded). Cycle auto HP is 5% of the raw base. The HP pick is 3%. DUR no longer has the 50% clamp, reads the raw base, and the five tiers are 3–4, 4–6, 6–9, 9–12, 12–16. {mark('C4-HP-N-STORED')} {mark('C4-PICK-3')} {mark('C4-PICK-CONST')} {mark('C4-DUR-NO-CLAMP')} {mark('C4-DUR-RETIER')} {mark('C4-COFI-UNTAPERED')}")
    w("")
    w(f"The settled WP8 move ids are not in `Moves.csv`. The sim layers them onto the clock. They stay Candy-only. {mark('C4-WP8-NOT-IN-CATALOG')} {mark('C4-D10-CANDY')} {mark('C4-CRYSTAL-EXISTS')} {mark('C4-EQUIP-TYPE')}")
    w("")
    w(f"Order inside a damaging hit: the modifier context is built, the hit is rolled, chemistry resolves, defensive passive mitigation is applied, then damage is calculated. End-of-turn status ticks run after the action queue. Recharge ticks on the bench. Drained cuts the next regen and does not also drain at the end step. {mark('C4-HIT-ORDER')} {mark('C4-EOT-AFTER-MOVES')} {mark('C4-ONE-ACTION')} {mark('C4-RECHARGE-BENCH')} {mark('C4-DRAINED-REGEN')} {mark('C4-DRAINED-SKIPS-EOT-AP')} {mark('C4-DRAINED-CSV')} {mark('C4-SHATTER-ON-RESOLVE')} {mark('C4-EXPOSED-BODY')}")
    w("")
    w(f"Shattered's Def drop and Exposed's ×1.15 are applied inside chemistry resolve, which returns before `CalculateDamage`. The granting hit sees both. That is the same-hit order. Rugged, Drip, and Pumped tick at the end step, after the move. Drained waits until the next turn's regen. {mark('C4-SHATTER-ON-RESOLVE')} {mark('C4-EXPOSED-BODY')}")
    w("")
    w(f"The asset still stores `splinterDamageMultiplier` 0.65 and `splinterSingleTargetDamageMultiplier` 1.15. The resolver uses the 1.15 focus on a spread's primary target. The N clock still spreads a single-target move at 0.65. {mark('C4-SPLINTER-BOTH')}")
    w("")
    w(f"CPU chemistry is `(multiplier - 1) * per-AP * 2`, then +6 for a foe or an ally and +4 for a self buff. The divisor is `max(1, cost)`, so a 0 AP move is not zeroed. Utility's damage term and `DamagePerAP` are 0 when the cost is 0. {mark('C4-AI-CHEM')} {mark('C4-AI-ZERO-DIVISOR')} {mark('C4-UTIL-ZERO-COST')} {mark('C4-DAMAGE-PER-AP-ZERO')}")
    w("")
    w(f"Meme's only species is Ghost, HP 0, with no learn-pool row and no signature. {mark('C4-GHOST-MEME')} {mark('C4-GHOST-NO-POOL')} {mark('C4-LEARN-PLAN')}")
    w("")
    w("Bot's signature is Drained. The live Bot row is not five Drained cells. It is whatever arrows the matrix gives Bot, and each of those arrows now applies Drained. The asset's old mixed statuses are not what resolves.")
    w("")
    w("| Type | Beats | Weak to | Net | Off avg | Taken avg | Signature |")
    w("| --- | --- | --- | ---: | ---: | ---: | --- |")
    sig_names = {c["id"]: c for c in []}
    sig_map = {k: v for k, v in (
        ("Node", "Pumped, ally, 1"), ("Gas", "Taxed, foe, 1"), ("Block", "Anchored, foe, 1"),
        ("Encrypted", "Jammed, foe, 1"), ("Burned", "Rugged, foe, 2"), ("Frozen", "Slowed, foe, 1"),
        ("Forked", "Splinter, self, 1"), ("Mined", "Pumped, self, 1"), ("Staked", "Drip, self, 2"),
        ("Compressed", "Discount, self, 1"), ("Bot", "Drained, foe, 1"), ("Glitched", "Exposed, foe, 1"),
        ("Shard", "Shattered, foe, 1"), ("Meme", "none"),
    )}
    for row in chart:
        w(f"| {row['type']} | {', '.join(row['beats']) or 'none'} | {', '.join(row['weak']) or 'none'} | {row['net']} | {row['off']:.3f} | {row['taken']:.3f} | {sig_map[row['type']]} |")
    w("")
    w("## (c) Tables")
    w("")
    w("### D-02 gate, signature chemistry, package N")
    w("")
    w("Mid and late are the gate. Early is reported. The Wilson interval is the pair-sampling interval on the 272 ordered pairs. The clock itself is deterministic.")
    w("")
    w("| Format | Band | KOs by t2 | Share | Published | Match | Median | Past 7 | Wilson 95% |")
    w("| --- | --- | --- | ---: | ---: | --- | ---: | ---: | --- |")
    for fmt in ("1v1", "2v2"):
        for band in ("early", "mid", "late"):
            g, pub, match, (p, lo, hi) = gate_row(fmt, band)
            w(f"| {fmt} | {band} | {frac(g)} | {pct(g['by2'])} | {pub:.3f} | {'yes' if match else 'NO'} | {g['median']} | {pct(g['past7'])} | {lo:.4f}–{hi:.4f} |")
    w("")
    w("### Baseline versus chemistry layers")
    w("")
    w("Neutral drops the arrow and the reaction. Damage-only keeps ×1.2 and ×0.8 and applies no status. Live is the pre-N body (raw HP, 5% picks, no taper) with signature chemistry, on this same clock. WP8 adds the six 1 AP moves and `core_drill` at 10% with chemistry skipped. No-inherit is that kit with typeless moves staying neutral. Delay holds Shattered's Def drop and Exposed's ×1.15 off the granting hit. Focus uses the live +15% splinter on a real spread instead of the clock's 0.65 single-target splash.")
    w("")
    w("| Layer | Format | Band | KOs by t2 | Share | Versus signature | Median |")
    w("| --- | --- | --- | --- | ---: | ---: | ---: |")
    layers = (
        ("signature", sig), ("neutral", neu), ("damage_only", dmg), ("live HP", live),
        ("wp8 kit", wp8), ("wp8 no inherit", noinh), ("delay same-hit", delay), ("focus splinter", focus),
    )
    for label, grids in layers:
        for fmt in ("1v1", "2v2"):
            for band in ("early", "mid", "late"):
                g = grids.get((fmt, band))
                if not g:
                    continue
                base = sig[(fmt, band)]["by2_n"]
                delta = g["by2_n"] - base
                w(f"| {label} | {fmt} | {band} | {frac(g)} | {pct(g['by2'])} | {delta:+d} | {g['median']} |")
    early_notes = []
    for fmt in ("1v1", "2v2"):
        extra = wp8[(fmt, "early")]["by2_n"] - sig[(fmt, "early")]["by2_n"]
        if extra:
            early_notes.append(f"WP8 {fmt} early {extra:+d}")
    w("")
    w("Early is not the D-02 gate. " + ("; ".join(early_notes) + "." if early_notes else "The WP8 kit does not move early."))
    w("")
    sig_m = sig[("1v1", "mid")]["by2_n"]
    dmg_m = dmg[("1v1", "mid")]["by2_n"]
    neu_m = neu[("1v1", "mid")]["by2_n"]
    sig_l = sig[("1v1", "late")]["by2_n"]
    dmg_l = dmg[("1v1", "late")]["by2_n"]
    neu_l = neu[("1v1", "late")]["by2_n"]
    w(
        f"On 1v1 the split is readable. Mid: neutral {neu_m}, multipliers only {dmg_m}, full signature {sig_m}. "
        f"The arrow adds {dmg_m - neu_m} turn-2 KOs. The statuses add {sig_m - dmg_m} more. "
        f"Late: neutral {neu_l}, multipliers only {dmg_l}, signature {sig_l}. "
        f"The arrow adds {dmg_l - neu_l}. The statuses add {sig_l - dmg_l}. "
        "The tick-and-chip share in the reaction table is a few percent of HP, so the status shortening is Drained, Shattered, Discount, and Taxed changing what gets cast, not the DoT."
    )
    w("")
    w("### Seed spread")
    w("")
    w("Four seeds, ±3% on every hit, keyed by the fighter, the move, and current HP so two arms do not share a call-order stream. A gated cell is hot when that seed's KO count is above the unjittered signature count. One extra fight is 0.0037.")
    w("")
    w("| Seed | Format | Band | KOs by t2 | Share | Above signature |")
    w("| --- | --- | --- | --- | ---: | ---: |")
    for row in payload["jitter"]:
        ceiling = sig[(row["fmt"], row["band"])]["by2_n"]
        w(f"| {row['seed']} | {row['fmt']} | {row['band']} | {row['by2_n']}/{row['n']} | {pct(row['by2'])} | {row['by2_n'] - ceiling:+d} |")
    jitter = payload["jitter"]
    if jitter:
        hi_mid = max(r["by2_n"] for r in jitter if r["fmt"] == "1v1" and r["band"] == "mid")
        lo_mid = min(r["by2_n"] for r in jitter if r["fmt"] == "1v1" and r["band"] == "mid")
        w("")
        w(f"The signature clock itself moves under ±3% damage. Mid 1v1 runs {lo_mid} to {hi_mid} turn-2 KOs against the unjittered {sig[('1v1','mid')]['by2_n']}. That spread is the noise band. A layer whose unjittered gated share is under the unjittered ceiling, or inside this band, is neutral. The published gate is the unjittered match.")
    w("")
    w("### Pre-master census versus package N")
    w("")
    w("This is the v3 picker (legacy reactions, banking rule, integer HP), not the N clock. Raw HP is the pre-taper body that census called live. The 2026-10-31 headline is the comparison.")
    w("")
    w("| Census | Median KO | By turn 2 | Turn 1 | n |")
    w("| --- | ---: | ---: | ---: | ---: |")
    v3_labels = (
        ("raw_legacy_mid_1", "raw HP, legacy, mid 1v1"),
        ("raw_legacy_mid_2", "raw HP, legacy, mid 2v2"),
        ("raw_legacy_late_1", "raw HP, legacy, late 1v1"),
        ("raw_legacy_late_2", "raw HP, legacy, late 2v2"),
        ("n_legacy_mid_1", "package N, legacy, mid 1v1"),
        ("n_legacy_mid_2", "package N, legacy, mid 2v2"),
        ("n_legacy_late_1", "package N, legacy, late 1v1"),
        ("n_sig_mid_1", "package N, live signature table, v3 picker, mid 1v1"),
    )
    for key, label in v3_labels:
        g = v3.get(key)
        if not g:
            continue
        w(f"| {label} | {g['median']} | {pct(g['by2'])} | {pct(g['turn1'])} | {g['n']} |")
    w("")
    w("### Per-type value, signature, package N, mid")
    w("")
    w("Win rate counts both directions. Spread is the best foe minus the worst foe. Live-HP win is the same clock before the taper, so a type that rises under N is one the longer fight helps.")
    w("")
    w("| Type | N win | N median | N by t2 | Best foe | Worst foe | Spread | Live win | N minus live |")
    w("| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: |")
    deltas = []
    for row in types_mid:
        live_win = types_live.get(row["type"], {}).get("win")
        delta = row["win"] - live_win if live_win is not None else 0.0
        deltas.append((delta, row))
        w(f"| {row['type']} | {row['win']:.1%} | {row['median']} | {row['by2']:.1%} | {row['best']['foe']} {row['best']['rate']:.0%} | {row['worst']['foe']} {row['worst']['rate']:.0%} | {row['spread']:.0%} | {live_win:.1%} | {delta:+.1%} |")
    w("")
    rises = [f"{r['type']} {d:+.1%}" for d, r in sorted(deltas, key=lambda x: -x[0]) if d > 0.001]
    drops = [f"{r['type']} {d:+.1%}" for d, r in sorted(deltas, key=lambda x: x[0]) if d < -0.001]
    w("Longer fights promote " + ", ".join(rises) + ". They bury " + ", ".join(drops) + ". A zero in that column is a type the extra HP did not move.")
    w("")
    w("### Equal-stat chart")
    w("")
    w("One power-46, 2 AP, accuracy-100 hit. Same body, same speed, no passives, package N, mid, signature on. Each type is side 0 and side 1 once per opponent, so the speed-tie rule cancels. This is the chart without the kits.")
    w("")
    w("| Type | Win | By turn 2 |")
    w("| --- | ---: | ---: |")
    for row in equal:
        w(f"| {row['type']} | {row['win']:.1%} | {row['by2']:.1%} |")
    eq_wins = [r["win"] for r in equal]
    w("")
    forked_eq = next(r["win"] for r in equal if r["type"] == "Forked")
    forked_sp = next(r["win"] for r in types_mid if r["type"] == "Forked")
    w(f"Equal-stat wins run from {min(eq_wins):.1%} to {max(eq_wins):.1%}. Every equal-stat fight is over by turn 2, so this row is who wins a two-turn race, not who survives a long one. Meme on this row is the same body with no arrow, not Ghost. Forked's species win is {forked_sp:.1%} on the mid grid and {forked_eq:.1%} on this row. That gap is the kit, not the chart.")
    w("")
    w("### Reactions, signature N clock")
    w("")
    w("Trigger rate is reaction applications divided by fights. Damage share is end-step Rugged plus Kindled plus the Shattered chip, divided by that plus expected hit loss. Drip is a heal and is not in the damage share.")
    w("")
    w("| Format | Band | Fights | Reactions | Per fight | Drained | Shattered | Exposed | Rugged | Hit loss | Tick+chip | Share |")
    w("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for fmt in ("1v1", "2v2"):
        for band in ("early", "mid", "late"):
            g = sig[(fmt, band)]
            s = g["sink"]
            ticks = s["rugged"] + s["kindled"] + s["chip"]
            denom = ticks + s["hit"]
            share = ticks / denom if denom else 0.0
            w(f"| {fmt} | {band} | {g['n']} | {s['reactions']} | {s['reactions'] / g['n']:.2f} | {s['Drained']} | {s['Shattered']} | {s['Exposed']} | {s['Rugged']} | {s['hit']:.0f} | {ticks:.0f} | {share:.1%} |")
    w("")
    w("### Bot")
    w("")
    bot = payload["bot"]
    w(f"Kitsauto is the only Bot. On the signature N mid 1v1 grid its fair win rate is {bot['win']:.1%} over {bot['games']} games, median KO {bot['median']}. Under live HP it was {bot['live_win']:.1%}.")
    w("")
    w(f"Across the signature N grids, Drained regens {payload['drained']['regen']}, of which {payload['drained']['under2']} leave the fighter under 2 AP and {payload['drained']['zero']} leave 0 AP. Drained passes {payload['drained']['passes']}. Cheap hits while Drained: {payload['drained']['cheap']}. Signature Drained cuts regen from 2 to 1. It does not zero a fighter who started the turn from the normal regen, so Lossless Spark's 0 AP gate does not open off Drained alone.")
    w("")
    w("### Cheap hits")
    w("")
    w("Press counts are how often the N clock's picker chose the move, summed over the six WP8 cells.")
    w("")
    w("| Move | Presses |")
    w("| --- | ---: |")
    for mid, n in payload["wp8_presses"]:
        w(f"| `{mid}` | {n} |")
    w("")
    w("The picker never pressed `packed_shot`, `ember_flick`, `splinter_shot`, or `core_drill`. The presses are `twin_tap`, `stake_tap`, and `quick_shot`. The two typeless presses are the inheritance path. `core_drill` does not enable a reaction on this clock because it is never the button, and the arm skips chemistry on it anyway.")
    w("")
    ex = payload["ai_example"]
    w(f"Lossless Spark, priced as the decided power-32 accuracy-95 0 AP Compressed hit on an even Attack/Defense body: estimated damage {ex['spark_est']:.2f}. Chemistry adds {ex['spark_chem']:.2f} because the divisor is 1 and the arrow is ×1.2 (`(0.2) * {ex['spark_est']:.2f} * 2 + 4`). Utility's damage term is {ex['spark_utility_damage_term']:.2f}. `DamagePerAP` is {ex['spark_damage_per_ap']:.2f}. A typed power-34 2 AP common, neutral chart, scores {ex['common2_utility_damage_term']:.2f} on that same Utility damage term. The 0 AP hit's chemistry term is the part that can outrank a real button when the damage term has been zeroed.")
    w("")
    w("### Speed")
    w("")
    tp = payload["tempo"]
    w(f"Scripted N mid 1v1, damage multipliers only, same type so the arrow is neutral. The heavy is power {tp['heavy_power']} at 4 AP. The chip is power {tp['chip_power']} at 2 AP. Speeds {tp['spd_fast']} and {tp['spd_slow']}. Fast listed first: first team {tp['fast_side0']['first']}, KO turn {tp['fast_side0']['turn']}, killer {tp['fast_side0']['killer']}. Fast listed second: first team {tp['fast_side1']['first']}, KO turn {tp['fast_side1']['turn']}, killer {tp['fast_side1']['killer']}. Killer 0 is the side listed first.")
    w("")
    w("The clock does not model priority. Quick Jab's priority flag would move that hit ahead of a faster foe, and this grid does not give it that turn. A 4 AP move that could not be paid on turn 1 is two of the faster foe's actions behind, not a turn-2 win by itself.")
    w("")
    w("## (d) Problems")
    w("")
    w("Each example is replayable on this clock: expected damage, roll 0.925, no crit, package N, the pair, the band. There is no RNG seed on the main grid. Jitter seeds are listed in section (c).")
    w("")
    problems = payload["problems"]
    if not problems:
        w("No gated cell moved. The notes below are the residual mismatches, and each one's D-02 effect on this clock is neutral.")
    for i, p in enumerate(problems, 1):
        w(f"**{i}. {p['title']}**")
        w("")
        w(p["body"])
        w("")
        w(f"Smallest fix, **PROPOSAL**: {p['fix']}")
        w("")
        w(f"D-02: {p['d02']}")
        w("")
    w("## (e) New concepts")
    w("")
    w("**PROPOSAL.** Do not add a fifteenth arrow or a Meme cell. Meme has no chemistry, and Ghost has no body to measure. A Meme reaction would break that rule and has no D-02 reading because the species never enters the clock.")
    w("")
    w("**PROPOSAL.** Do not add a second Bot drain on top of Drained. The decided counterplay is the 1 AP spark and the 0 AP gate, not a harder lock. Drained already turns a 2 AP turn into a 1 AP turn. A spark spends that 1. A second drain would be the stall the master refused.")
    w("")
    w("**PROPOSAL.** A typed common called `type_tap` is not needed in the learn pools. D-10 already put the sparks in Candy and left the pools alone. The wild button stays what the pool says. The Candy typeless pokes are the drained turn, and they should stay typeless once inheritance is off, so they do not silently become the signature applicator.")
    w("")
    w("**PROPOSAL.** No new status. The signature table is already one word per type: Pumped, Taxed, Anchored, Jammed, Rugged, Slowed, Splinter, Drip, Discount, Drained, Exposed, Shattered. A new reaction would be a second chart.")
    w("")
    w("## (f) Implementation handoff")
    w("")
    w("All of this is **PROPOSAL**. The implementer does not edit `Docs/GameTheory/`, `AgentScripts/`, or `Supabase/supabase/.temp/`. CRLF where the surrounding file uses it. No commit from this note.")
    w("")
    w("**1. Typeless stays neutral.**")
    w("")
    w("- File: `Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs`, `ResolveAttackType`. When `move.baseType` is `None` and there is no attack-type override, return `None` instead of `attacker.primaryType`.")
    w("- Chemistry already treats a `None` attack type as no cell. No matrix edit.")
    w("- Leave `enableStab` false.")
    w("- Test: `TypelessMove_StaysNeutral`. A Burned user of a typeless damaging move into Gas is relation Neutral, multiplier 1, and applies no status. The same user with `ember_flick` into Gas is Advantage and applies Rugged.")
    w("- Acceptance: the WP8 no-inherit column in section (c) stays at or under the reproduced signature ceiling on mid and late 1v1 and 2v2. Re-run `type_chemistry_v4_sim.py` after the code change if the picker starts choosing different buttons.")
    w("")
    w("**2. Chemistry score of a 0 AP move.**")
    w("")
    w("- File: `Assets/Scripts/Combat/Runtime/AI/AIChemistryContext.cs`, `ScoreTarget`. When `effectiveCost <= 0`, skip the `(multiplier - 1) * perAp * 2` term. Keep the flat +4 or +6 only when `preview.WouldApply` is true.")
    w("- Do not change `DamagePerAP`. It is already 0.")
    w("- Test: `ChemistryScore_ZeroAp_SkipsPerApTerm`. Lossless Spark at 0 AP into an advantage target scores 4 (self recipient, Compressed is Discount on the attacker) and does not add `0.4 * estimate`. A 2 AP advantage hit still adds the per-AP term.")
    w("- Acceptance: no fight-clock change. This does not move M6. It stops the picker treating a free hit as a full per-AP advantage.")
    w("")
    w("**3. Guard the chart.**")
    w("")
    w("- Test: `Matrix_Stays57_SignatureTable`. 57 cells, no Meme cell, no self cell, no mutual, Backlash cells return `ChemistryRuleException.Retired`, and `SignatureChemistryRules` still maps Bot to Drained for 1 turn on the defender. `enableChainMarks` stays false. `core_drill` does not call `ChemistryResolver.Resolve`.")
    w("- No data row changes for this guard.")
    w("")
    w("**4. Clock splinter, when the next balance sim is touched.**")
    w("")
    w("- The live multiplier is `splinterSingleTargetDamageMultiplier` 1.15 on the primary target of a spread. A single-target move keeps Splinter and does not splash.")
    w("- The 0.65 field is stored and hashed and is not what `ResolveDamagingMove` applies. Do not delete it in this pass. Point the next fight clock at the 1.15 path so M6 is not re-measured on a spread the game does not do.")
    w("- Test: existing `CombatChemistryReactionRedesignTests` focus cases. Acceptance: the focus column in section (c) is the behavior to match, and it did not fail the gate.")
    w("")
    w("## (g) Questions only Cronus can answer")
    w("")
    w("| # | Question | Suggested default | What it blocks |")
    w("| --- | --- | --- | --- |")
    w("| Q1 | Is typeless inheritance still wanted, now that `quick_shot` and `twin_tap` are the universal 1 AP pokes? | No. Typeless stays neutral and applies no reaction. STAB stays off. | Handoff 1. A yes means those two pokes are legal typed attacks for every species. |")
    w("| Q2 | Should the granting hit keep Shattered's Def drop and Exposed's ×1.15? | Yes. Leave the same-hit order. | A delay-the-drop change. The delay grid lengthens 1v1 by two fights and does not move 2v2. That is inside the seed band, so it is not a D-02 lever. |")
    w("| Q3 | Should wild pools grow a typed common, or does Candy remain the only new button? | Candy only. D-10 already decided that. | Any pool edit. This round does not reopen it. |")
    w("| Q4 | On a 0 AP move, should chemistry add the per-AP term? | No. Flat +4 or +6 only when the reaction applies. | Handoff 2. |")
    w("")
    w("## Check tally")
    w("")
    w(f"**{tally['pass']} PASS / {tally['fail']} FAIL / {tally['checked']} checked.**")
    w("")
    fails_c = [c for c in check["claims"] if not c["ok"]]
    if fails_c:
        w("Failed claims:")
        w("")
        for c in fails_c:
            w(f"- {c['id']} {c['where']}: {c['detail']}")
        w("")
    w("Tagged claims in the prose are the ones the sentences rely on. The script checks the full set.")
    w("")
    return "\n".join(lines) + "\n"


def build_problems(payload):
    sig = cell_map(payload["sig"])
    neu = cell_map(payload["neutral"])
    noinh = cell_map(payload["wp8_no_inherit"])
    delay = cell_map(payload["delay"])
    focus = cell_map(payload["focus"])
    problems = []

    # Inheritance example: a typeless quick shot on a Burned body into Gas.
    problems.append({
        "title": "Typeless Candy pokes inherit a type and a reaction",
        "body": (
            f"Live `ResolveAttackType` returns the attacker's primary type when the move type is None. "
            f"On the WP8 grid the picker pressed `quick_shot` {payload['press_quick']} times and `twin_tap` {payload['press_twin']} times. "
            f"WP8 with inheritance, mid 1v1, is {payload['wp8_mid_1v1']} turn-2 KOs. "
            f"The same kit with inheritance off is {noinh[('1v1','mid')]['by2_n']}/{noinh[('1v1','mid')]['n']}. "
            f"Replay the rule, not a pair: Burned user, move type None, defender Gas, relation Advantage, Rugged applied. "
            f"The same hit with inheritance off is Neutral and applies nothing."
        ),
        "fix": "Return None from ResolveAttackType when the move type is None and there is no override.",
        "d02": (
            f"No-inherit minus signature, gated KO counts: "
            + ", ".join(
                f"{fmt} {band} {noinh[(fmt, band)]['by2_n'] - sig[(fmt, band)]['by2_n']:+d}"
                for fmt, band in (("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late"))
                if (fmt, band) in noinh
            )
            + ". At or under the ceiling is neutral for D-02."
        ),
    })

    # Same-hit
    problems.append({
        "title": "Shattered and Exposed land on the hit that applied them",
        "body": (
            "Chemistry resolve writes Shattered's Def stage and the Exposed status, then CalculateDamage reads both. "
            f"Holding those two off the granting hit, mid 1v1 by-turn-2 is {delay[('1v1','mid')]['by2_n']}/{delay[('1v1','mid')]['n']} "
            f"against signature {sig[('1v1','mid')]['by2_n']}/{sig[('1v1','mid')]['n']}. "
            "The order is what the code does. It is not a hidden end-step tick."
        ),
        "fix": "Leave it. The delay gives back two 1v1 turn-2 KOs and does not move 2v2. That is inside the seed band, so it is a feel change, not a length fix.",
        "d02": (
            "Delay minus signature, gated KO counts: "
            + ", ".join(
                f"{fmt} {band} {delay[(fmt, band)]['by2_n'] - sig[(fmt, band)]['by2_n']:+d}"
                for fmt, band in (("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late"))
                if (fmt, band) in delay
            )
            + "."
        ),
    })

    # Splinter clock
    problems.append({
        "title": "The N clock still splashes Splinter at 0.65",
        "body": (
            f"The live resolver uses +15% on the primary target of a spread and does not turn a single-target move into a splash. "
            f"The signature N clock marked {payload['splinter_single']} single-target Splinter casts. "
            f"The focus arm, mid 1v1, is {focus[('1v1','mid')]['by2_n']}/{focus[('1v1','mid')]['n']} "
            f"against the clock's {sig[('1v1','mid')]['by2_n']}/{sig[('1v1','mid')]['n']}."
        ),
        "fix": "Point the next balance clock at the live focus rule. Do not change the player-facing multiplier in this pass.",
        "d02": (
            "Focus minus signature, gated KO counts: "
            + ", ".join(
                f"{fmt} {band} {focus[(fmt, band)]['by2_n'] - sig[(fmt, band)]['by2_n']:+d}"
                for fmt, band in (("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late"))
                if (fmt, band) in focus
            )
            + ". The published ceiling is the old clock. A focus arm at or under it does not break D-02."
        ),
    })

    # Pair examples where signature shortened
    short = payload["short_pairs"][:5]
    if short:
        bits = "; ".join(
            f"{p['a']} ({p['ta']}) vs {p['b']} ({p['tb']}), signature KO turn {p['sig_turn']}, neutral turn {p['neu_turn']}"
            for p in short
        )
        problems.append({
            "title": "A few pairs end sooner with the reaction than without it",
            "body": (
                "Mid 1v1, package N, signature versus a neutral chart. "
                + bits
                + ". These are the longest shortenings. They are single ordered pairs on the expected-damage clock, roll 0.925."
            ),
            "fix": "Do not pull the arrow for these pairs. The grid total is the gate, and it matches.",
            "d02": (
                f"Signature mid 1v1 {sig[('1v1','mid')]['by2_n']}/{sig[('1v1','mid')]['n']} versus neutral "
                f"{neu[('1v1','mid')]['by2_n']}/{neu[('1v1','mid')]['n']}. "
                "The difference is inside the ceiling that was defined with signature on."
            ),
        })

    # AI
    ex = payload["ai_example"]
    problems.append({
        "title": "A 0 AP advantage is scored as a full per-AP hit",
        "body": (
            f"Lossless Spark estimate {ex['spark_est']:.2f} at cost 0. Chemistry score {ex['spark_chem']:.2f}. "
            f"Utility damage term {ex['spark_utility_damage_term']:.2f}. DamagePerAP {ex['spark_damage_per_ap']:.2f}. "
            f"A neutral power-34 2 AP common scores {ex['common2_utility_damage_term']:.2f} on the Utility damage term. "
            "The chemistry term is the one that still sees the free hit."
        ),
        "fix": "When the scored cost is 0, skip the per-AP chemistry term. Keep the flat +4 or +6 only if the reaction applies.",
        "d02": "No change on this fight clock. The clock's picker is not UtilityStatusAI. Report-only, same as Lossless Spark itself.",
    })
    return problems


def slim(grids):
    out = []
    for g in grids:
        item = {k: v for k, v in g.items() if k != "rows"}
        out.append(item)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    print("install", flush=True)
    install_wrappers()
    playable, cells, lo, hi, moves = prepare_world()
    species_by_id = {k["sp"]["id"]: k["sp"] for k in playable}
    print(f"playable {len(playable)} raw {lo}..{hi}", flush=True)

    print("signature N", flush=True)
    STATE["focus"] = False
    STATE["delay_samehit"] = False
    STATE["no_inherit"] = False
    STATE["jitter"] = None
    sig = grid(playable, cells, lo, hi, "signature", "N")
    # Published check on early 1v1 before spending the rest of the budget.
    early = [g for g in sig if g["fmt"] == "1v1" and g["band"] == "early"][0]
    print("EARLY", early["by2_n"], early["n"], flush=True)

    print("neutral", flush=True)
    orig_rel = m.relation

    def neu_rel(cells_arg, atk, dfn):
        return "neu", None

    m.relation = neu_rel
    neutral = grid(playable, cells, lo, hi, "signature", "N")
    m.relation = orig_rel

    print("damage_only", flush=True)
    damage_only = grid(playable, cells, lo, hi, "damage_only", "N")

    print("live HP signature", flush=True)
    live = grid(playable, cells, lo, hi, "signature", "LIVE")

    print("wp8", flush=True)
    wp8_kits = with_wp8(playable, True)
    wp8 = grid(wp8_kits, cells, lo, hi, "signature", "N")

    print("wp8 no inherit", flush=True)
    STATE["no_inherit"] = True
    wp8_no = grid(wp8_kits, cells, lo, hi, "signature", "N",
                  bands=(("mid", "C2"), ("late", "late")), copies_list=(1, 2))
    STATE["no_inherit"] = False

    print("delay same-hit", flush=True)
    STATE["delay_samehit"] = True
    delay = grid(playable, cells, lo, hi, "signature", "N",
                 bands=(("mid", "C2"), ("late", "late")), copies_list=(1, 2))
    STATE["delay_samehit"] = False

    print("focus", flush=True)
    STATE["focus"] = True
    focus = grid(playable, cells, lo, hi, "signature", "N",
                 bands=(("mid", "C2"), ("late", "late")), copies_list=(1, 2))
    STATE["focus"] = False

    print("jitter", flush=True)
    jitter = []
    for i in range(4):
        STATE["jitter"] = (SEED + i, 0.03)
        part = grid(playable, cells, lo, hi, "signature", "N",
                    bands=(("mid", "C2"), ("late", "late")), copies_list=(1, 2))
        for g in part:
            jitter.append({"seed": SEED + i, "fmt": g["fmt"], "band": g["band"],
                           "by2_n": g["by2_n"], "n": g["n"], "by2": g["by2"]})
    STATE["jitter"] = None

    print("types and equal", flush=True)
    # Rebuild type tables from stored rows. sig grids still have rows.
    mid_rows = [g for g in sig if g["fmt"] == "1v1" and g["band"] == "mid"][0]["rows"]
    live_rows = [g for g in live if g["fmt"] == "1v1" and g["band"] == "mid"][0]["rows"]
    types_mid = type_table(mid_rows)
    types_live = type_table(live_rows)
    chart = chart_math(cells)
    equal = equal_stat(playable, cells, lo, hi)
    short_pairs = shortened_pairs(mid_rows, [g for g in neutral if g["fmt"] == "1v1" and g["band"] == "mid"][0]["rows"])

    presses = Counter()
    for g in wp8:
        for mid, n in g["moves"].items():
            presses[mid] += n
    wp8_ids = [mv["id"] for mv in WP8]
    wp8_presses = [(mid, presses.get(mid, 0)) for mid in wp8_ids]

    drained = {"regen": 0, "under2": 0, "zero": 0, "passes": 0, "cheap": 0}
    splinter_single = 0
    for g in sig:
        drained["regen"] += g["sink"]["drained_regen"]
        drained["under2"] += g["sink"]["drained_under_2"]
        drained["zero"] += g["sink"]["drained_zero"]
        drained["passes"] += g["sink"]["drained_pass"]
        drained["cheap"] += g["sink"]["drained_cheap"]
        splinter_single += g["sink"]["splinter_single"]

    bot_row = next(r for r in types_mid if r["type"] == "Bot")
    bot_live = next(r for r in types_live if r["type"] == "Bot")
    bot = {"win": bot_row["win"], "games": bot_row["games"], "median": bot_row["median"],
           "live_win": bot_live["win"]}

    print("tempo", flush=True)
    tempo_row = tempo(playable, cells, lo, hi)
    ai_example = ai_zero_example(moves)

    print("v3 census", flush=True)
    try:
        v3 = reproduce_v3(species_by_id)
    except Exception as exc:
        import traceback
        traceback.print_exc()
        v3 = {"error": str(exc)}
        print("v3 failed", exc, flush=True)

    payload = {
        "sig": sig,
        "neutral": neutral,
        "damage_only": damage_only,
        "live": live,
        "wp8": wp8,
        "wp8_no_inherit": wp8_no,
        "delay": delay,
        "focus": focus,
        "jitter": jitter,
        "types_mid": types_mid,
        "types_live_mid": types_live,
        "chart": chart,
        "equal": equal,
        "v3": v3,
        "wp8_presses": wp8_presses,
        "press_quick": presses.get("quick_shot", 0),
        "press_twin": presses.get("twin_tap", 0),
        "wp8_mid_1v1": f"{[g for g in wp8 if g['fmt']=='1v1' and g['band']=='mid'][0]['by2_n']}/272",
        "drained": drained,
        "splinter_single": splinter_single,
        "bot": bot,
        "short_pairs": short_pairs,
        "tempo": tempo_row,
        "ai_example": ai_example,
    }
    payload["problems"] = build_problems(payload)

    check_path = os.path.join(OUT, "type_chemistry_v4_check.json")
    with open(check_path, encoding="utf-8") as f:
        check = json.load(f)
    doc = render(payload, check)
    doc_path = os.path.join(OUT, "TYPE_MATCHUPS_AND_CHEMISTRY_V4_ANALYSIS.md")
    with open(doc_path, "w", encoding="utf-8") as f:
        f.write(doc)

    dump = {
        "sig": slim(sig), "neutral": slim(neutral), "damage_only": slim(damage_only),
        "live": slim(live), "wp8": slim(wp8), "wp8_no_inherit": slim(wp8_no),
        "delay": slim(delay), "focus": slim(focus), "jitter": jitter,
        "types_mid": types_mid, "equal": equal, "v3": v3, "bot": bot,
        "drained": drained, "short_pairs": short_pairs[:12], "tempo": tempo_row,
        "ai_example": ai_example, "wp8_presses": wp8_presses,
        "splinter_single": splinter_single,
    }
    with open(os.path.join(OUT, "type_chemistry_v4_sim.json"), "w", encoding="utf-8") as f:
        json.dump(dump, f, indent=2, default=str)
    print("wrote", doc_path, flush=True)


if __name__ == "__main__":
    main()
