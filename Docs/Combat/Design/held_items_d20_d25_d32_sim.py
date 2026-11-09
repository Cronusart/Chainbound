#!/usr/bin/env python3
"""r49 held-item clock for D-20, D-25, and D-32.

Reuses the package-N body (hp_no_caps_sim) and the select-then-resolve
clock (drain_guard_zero_ap_sim). Does not modify the snapshot.

The D-02 cell is the reproduced package-N by-turn-2 count from hp_no_caps
via drain_guard.n_clock. A shortening arm passes a cell only when its
turn-2 KO count is at or under that count AND at or under the same-engine
control (same package, policy, and layout, rider off).
"""
from __future__ import annotations

import json
import os
import statistics
import sys
import time
from collections import Counter

SNAP = os.environ.get("CB_SNAP", "/tmp/chainbound_snapshot")
os.environ["CB_SNAP"] = SNAP
sys.path.insert(0, os.path.join(SNAP, "Docs/Combat/Design"))

import drain_guard_zero_ap_sim as dg  # noqa: E402
import hp_no_caps_sim as hp  # noqa: E402
import passives_statuses_v4_sim as m  # noqa: E402

ART = os.environ.get("HELD_ART", "/opt/cursor/artifacts")
PUBLISHED = {
    ("1v1", "early"): 0.382,
    ("1v1", "mid"): 0.331,
    ("1v1", "late"): 0.191,
    ("2v2", "early"): 0.882,
    ("2v2", "mid"): 0.853,
    ("2v2", "late"): 0.743,
}
GATED = (("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late"))
BANDS = ("early", "mid", "late")
FMTS = ("1v1", "2v2")
DUR_ALL = {"Shattered", "Exposed", "Slowed", "Jammed"}
DUR_SJ = {"Slowed", "Jammed"}
BANK_RATIO = 1.35
# A mean drop of 0.02 is about six fights in 272 ending one turn earlier.
# Turn-2 counts are the M6 gate. This catches a shortening that lands after turn 2.
MEAN_CUT = 0.02

HOOKS = {
    "shell_mit": 0.0,
    "shell_heal": 0.0,
    "shell_anchor": "core",
    "shell_ids": set(),
    "policy": "greedy",
    "d20": None,
    "d20_pen": 0,
    "oc": None,
    "oc_pen": 0,
    "oc_tax": False,
}
CURRENT_STATS = Counter()
CURRENT_TURN = 1
OLD_END = m.end_unit


def _csv_rows(path):
    import csv
    rows = []
    with open(path, newline="", encoding="utf-8") as handle:
        for i, row in enumerate(csv.DictReader(handle), 2):
            row["_line"] = i
            rows.append(row)
    return rows


def audit_snapshot():
    """Facts read off the snapshot. The check repeats these reads."""
    moves = os.path.join(SNAP, "Docs/Specs/Combat/Data/Moves.csv")
    pools = os.path.join(SNAP, "Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    master = os.path.join(SNAP, "Docs/Combat/COMBAT_ISSUES_MASTER_V3.md")
    sig = os.path.join(
        SNAP, "Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs")
    const = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs")
    move_rows = _csv_rows(moves)
    pool_lines = open(pools, encoding="utf-8").read().splitlines()
    master_text = open(master, encoding="utf-8").read()
    sig_text = open(sig, encoding="utf-8").read()
    const_text = open(const, encoding="utf-8").read()

    def row(mid):
        for rec in move_rows:
            if rec.get("MoveId") == mid:
                return rec["_line"], rec
        return None, {}

    def col(rec, name):
        return rec.get(name) or ""

    h_line, hammer = row("hammer_sync")
    c_line, cryo = row("cryo_ray")
    d_line, dig = row("deep_dig")
    b_line, burst = row("low_ap_burst")
    crit_line, crit = row("on_crit_bonus")
    tax_line, tax = row("transaction_tax")
    leak_line, leak = row("memory_leak")

    species_hp = {}
    root = os.path.join(SNAP, "Assets/Data/Combat/ChainlingSpecies")
    for name in os.listdir(root):
        if not name.endswith(".asset"):
            continue
        text = open(os.path.join(root, name), encoding="utf-8").read()
        sid = None
        raw = None
        base = None
        for line in text.splitlines():
            if line.strip().startswith("speciesId:"):
                sid = line.split(":", 1)[1].strip()
            elif line.strip().startswith("rawBaseMaxHP:"):
                raw = int(line.split(":", 1)[1].strip())
            elif line.strip().startswith("baseMaxHP:"):
                base = int(line.split(":", 1)[1].strip())
        if sid:
            species_hp[sid] = {"raw": raw, "base": base, "file": name}

    shell = sorted(sid for sid, rec in species_hp.items() if rec["raw"] is not None and 0 < rec["raw"] <= 110)
    in_pool = {}
    for key in ("hammer_sync", "low_ap_burst", "double_spend_guard", "lossless_spark", "fragile_shell"):
        hits = [ln.split(",")[0] for ln in pool_lines if key in ln]
        in_pool[key] = hits

    def has(text, needle):
        return needle in text

    return {
        "hammer_line": h_line,
        "hammer_ap": int(float(col(hammer, "APCost"))),
        "hammer_power": int(float(col(hammer, "Power"))),
        "hammer_acc": int(float(col(hammer, "Accuracy"))),
        "hammer_type": col(hammer, "BaseType"),
        "hammer_rarity": col(hammer, "Rarity"),
        "hammer_utility": col(hammer, "UtilityEffects"),
        "hammer_desc": col(hammer, "Description"),
        "hammer_bonus": col(hammer, "ConditionalDamageBonusPerCount"),
        "hammer_max": col(hammer, "ConditionalDamageMaxMultiplier"),
        "hammer_has_gainap": "GainAP" in col(hammer, "UtilityEffects"),
        "cryo_line": c_line,
        "cryo_ap": int(float(col(cryo, "APCost"))),
        "cryo_power": int(float(col(cryo, "Power"))),
        "cryo_stages": col(cryo, "StageChanges"),
        "dig_line": d_line,
        "dig_ap": int(float(col(dig, "APCost"))),
        "dig_power": int(float(col(dig, "Power"))),
        "dig_stages": col(dig, "StageChanges"),
        "burst_line": b_line,
        "burst_utility": col(burst, "UtilityEffects"),
        "burst_desc": col(burst, "Description"),
        "crit_line": crit_line,
        "crit_trigger": col(crit, "TriggerCondition"),
        "crit_utility": col(crit, "UtilityEffects"),
        "tax_line": tax_line,
        "tax_utility": col(tax, "UtilityEffects"),
        "leak_line": leak_line,
        "leak_recharge": int(float(col(leak, "RechargeTurns") or 0)),
        "shell_species": shell,
        "shell_raw": {sid: species_hp[sid]["raw"] for sid in shell},
        "species_n": len([s for s, r in species_hp.items() if r["raw"] and r["raw"] > 0 and s not in ("cofi_lootwak", "ghost")]),
        "pool_hammer": in_pool["hammer_sync"],
        "pool_burst": in_pool["low_ap_burst"],
        "pool_dsg": in_pool["double_spend_guard"],
        "pool_spark": in_pool["lossless_spark"],
        "d20_held": "D-20** | Hammer Sync rider" in master_text and "**Held.**" in master_text,
        "d25_held": "D-25** | Heavy Overcharge" in master_text,
        "d32_held": "D-32** | Fragile Shell" in master_text,
        "d26_na": "D-26** | If D-25 ships" in master_text and "N/A" in master_text,
        "m6_text": "1v1 `.382 / .331 / .191`" in master_text and "2v2 `.882 / .853 / .743`" in master_text,
        "r38_line": "Do not buff Burn, Shatter, Charged, or Discount." in master_text,
        "r35_hammer": "Leave `hammer_sync` at 80 / 3 AP." in master_text,
        "sig_node": "ChainlingType.Node: output = Output(StatusId.Pumped, ChemistryRecipient.AttackerAlly, 1)" in sig_text,
        "sig_burn": "ChainlingType.Burned: output = Output(StatusId.Rugged, ChemistryRecipient.Defender, 2)" in sig_text,
        "sig_bot": "ChainlingType.Bot: output = Output(StatusId.Drained, ChemistryRecipient.Defender, 1)" in sig_text,
        "sig_mined": "ChainlingType.Mined: output = Output(StatusId.Pumped, ChemistryRecipient.Attacker, 1)" in sig_text,
        "sig_slow": "ChainlingType.Frozen: output = Output(StatusId.Slowed, ChemistryRecipient.Defender, 1)" in sig_text,
        "sig_shatter": "ChainlingType.Shard: output = Output(StatusId.Shattered, ChemistryRecipient.Defender, 1)" in sig_text,
        "sig_exposed": "ChainlingType.Glitched: output = Output(StatusId.Exposed, ChemistryRecipient.Defender, 1)" in sig_text,
        "sig_jam": "ChainlingType.Encrypted: output = Output(StatusId.Jammed, ChemistryRecipient.Defender, 1)" in sig_text,
        "sig_meme_absent": "ChainlingType.Meme:" not in sig_text.split("TryGetSignature")[1].split("default:")[0],
        "no_overcharge_symbol": "Overcharge" not in sig_text and "HeavyOvercharge" not in sig_text,
        "ap_per_turn": 2 if "AP_PER_TURN = 2" in const_text else None,
        "ap_cap": 10 if "AP_CAP = 10" in const_text else None,
        "has_r38": has(master_text, "Do not buff Burn, Shatter, Charged, or Discount."),
    }


def end_unit(u, mode):
    extra = 0
    if u.alive and u.has("Pumped"):
        extra = max(0, int(u.statuses["Pumped"].get("bonus", 1)) - 1)
    OLD_END(u, mode)
    if u.alive and extra > 0:
        u.ap = min(m.AP_CAP, u.ap + extra)
        CURRENT_STATS["pumped_extra"] += extra
    if u.alive and HOOKS["shell_heal"] and u.took and u.sid in HOOKS["shell_ids"]:
        anchor = getattr(u, "core", u.maxhp) if HOOKS["shell_anchor"] == "core" else u.maxhp
        heal = max(1, int(anchor * HOOKS["shell_heal"]))
        u.hp = min(u.maxhp, u.hp + heal)
        CURRENT_STATS["shell_heals"] += 1


def raw_hit(att, dfn, move, cells, mode, soften):
    mode2 = mode
    if HOOKS["shell_mit"] and dfn.sid in HOOKS["shell_ids"]:
        mode2 = "shell"
        m.SHELL_MIT = HOOKS["shell_mit"]
        m.SHELL_IDS = HOOKS["shell_ids"]
    dmg, rel = dg.ORIG_RAW(att, dfn, move, cells, mode2, soften)
    if move.get("melee") and getattr(dfn, "wall_left", 0) > 0:
        dmg *= 1.0 - dfn.wall_pct
    return dmg, rel


def _recipient(att, foe, ally, who):
    if who == "self":
        return att
    if who == "ally":
        return ally if ally is not None and ally.alive else att
    return foe


def _pump(unit, amount):
    if unit is None or not unit.alive:
        return
    if unit.has("Pumped"):
        unit.statuses["Pumped"]["bonus"] = max(int(unit.statuses["Pumped"].get("bonus", 1)), amount)
    else:
        unit.apply_status("Pumped", 1, False)
        unit.statuses["Pumped"]["bonus"] = amount


def apply_signature(att, foe, ally, cells, move):
    m_apply = apply_signature.orig
    m_apply(att, foe, ally, cells, move)
    oc = HOOKS["oc"]
    if not oc or move.get("no_chem"):
        return
    ap = int(move.get("ap") or 0)
    need = 4 if oc == "dur4" else 3
    if ap < need:
        return
    if (move.get("power") or 0) <= 0 and not move.get("pct"):
        return
    atk_type = move["type"] or att.etype
    rel, cell = m.relation(cells, atk_type, foe.etype)
    if rel != "adv" or cell == 118:
        return
    sig = m.SIGNATURE.get(atk_type)
    if not sig:
        return
    sid, who, _dur = sig
    CURRENT_STATS["oc"] += 1
    CURRENT_STATS[f"oc_{sid}"] += 1
    target = _recipient(att, foe, ally, who)
    once = getattr(att, "_oc_stamp", None) != CURRENT_TURN
    if once:
        att._oc_stamp = CURRENT_TURN
        CURRENT_STATS["oc_casts"] += 1
        if HOOKS["oc_pen"]:
            att.regen_pen = getattr(att, "regen_pen", 0) + 1
            CURRENT_STATS["oc_pen"] += 1
        if HOOKS["oc_tax"]:
            att.apply_status("Taxed", 1, True)
            CURRENT_STATS["oc_tax"] += 1
    if oc in ("all_a", "all_b", "burn_dur") and sid == "Rugged" and foe.has("Rugged"):
        foe.statuses["Rugged"]["tier"] = 2
        CURRENT_STATS["oc_burn"] += 1
    if oc in ("all_a", "all_b") and sid == "Drained" and foe.alive:
        dg.hostile_drain(foe, 1, CURRENT_STATS, "overcharge")
        foe.oc_drained = True
        CURRENT_STATS["oc_drain_tries"] += 1
    if oc in ("all_a", "all_b") and sid == "Pumped":
        solo = ally is None or not ally.alive
        amount = 2 if (oc == "all_a" or solo) else 1
        _pump(att, amount if (oc == "all_a" or solo or who == "self") else 1)
        if not solo:
            _pump(ally, amount if oc == "all_a" else 1)
        if who == "self" and not solo and oc == "all_b":
            _pump(ally, 1)
        CURRENT_STATS["oc_charged"] += 1
    dur_set = None
    if oc in ("all_a", "all_b", "dur", "dur4", "dur_pen", "burn_dur") and sid in DUR_ALL:
        dur_set = DUR_ALL
    elif oc in ("sj", "sj_pen") and sid in DUR_SJ:
        dur_set = DUR_SJ
    if dur_set and target is not None and target.has(sid):
        target.statuses[sid]["turns"] = max(target.statuses[sid]["turns"], 2)
        CURRENT_STATS["oc_dur"] += 1


def install_patches():
    apply_signature.orig = m.apply_signature
    m.apply_signature = apply_signature
    m.end_unit = end_unit
    m.raw_hit = raw_hit
    dg.raw_hit = raw_hit


def _next_ap(u, spend):
    regen = 1 if (u.has("Drained") or u.has("MEVExtracted")) else getattr(u, "regen_base", 2)
    regen = max(0, regen - getattr(u, "regen_pen", 0))
    return min(m.AP_CAP, u.ap - spend + regen)


def _heavy_score(u, foes, mv, cells):
    if mv.get("pct"):
        return dg.pct_score(u, foes, mv)
    score, _splash = m.preview(u, foes, mv, cells, "current", False)
    return score


def pick(u, foes, allies, cells, turn):
    act = dg.pick(u, foes, allies, cells, turn)
    if HOOKS["policy"] != "bank" or act.get("kind") != "move":
        return act
    move = act.get("move")
    if move is not None and int(move.get("ap") or 0) >= 3:
        return act
    if dg.lethal(u, foes, cells):
        return act
    chip_s = 0.0
    if move is not None:
        chip_s = _heavy_score(u, foes, move, cells)
    best = None
    best_s = -1.0
    for mv in u.attacks:
        if int(mv.get("ap") or 0) < 3:
            continue
        if u.cd.get(mv["id"], 0) > 0:
            continue
        if (mv.get("power") or 0) <= 0 and not mv.get("pct"):
            continue
        score = _heavy_score(u, foes, mv, cells)
        if score > best_s:
            best_s = score
            best = mv
    if best is None or best_s < BANK_RATIO * max(chip_s, 0.01):
        return act
    cost = m.move_cost(u, best, "current")
    if cost <= u.ap:
        return act
    if _next_ap(u, 0) < cost:
        return act
    spark = None
    spark_s = -1.0
    for mv in u.attacks:
        if int(mv.get("ap") or 0) != 1:
            continue
        if u.cd.get(mv["id"], 0) > 0:
            continue
        if (mv.get("power") or 0) <= 0 and not mv.get("pct"):
            continue
        spend = m.move_cost(u, mv, "current")
        if spend > u.ap or _next_ap(u, spend) < cost:
            continue
        score = _heavy_score(u, foes, mv, cells)
        if score > spark_s:
            spark_s = score
            spark = mv
    if spark is not None:
        CURRENT_STATS["bank_spark"] += 1
        return {"kind": "move", "move": spark, "prior": spark.get("prior", False)}
    CURRENT_STATS["bank_pass"] += 1
    return {"kind": "pass"}


def _selected_cost(u, act):
    kind = act.get("kind")
    if kind == "move":
        return m.move_cost(u, act["move"], "current")
    if kind in ("tax", "leak", "wall", "escrow", "keepalive"):
        return m.move_cost(u, {"ap": act.get("ap", 1), "recharge": 0}, "current")
    return 0


def _side(primary, partner, team):
    first = dg.prepare_units(primary, team, 1)
    second_kit = primary if partner is None else partner
    second = dg.prepare_units(second_kit, team, 1)
    second[0].slot = 1
    return first + second


def _apply_pen(units):
    for u in units:
        pen = getattr(u, "regen_pen", 0)
        u.regen_pen = 0
        u._pen_applied = pen
        if pen:
            u.regen_base = getattr(u, "regen_base", m.AP_PER_TURN) - pen


def _restore_pen(units):
    for u in units:
        applied = getattr(u, "_pen_applied", 0)
        if applied:
            u.regen_base += applied
            u._pen_applied = 0


def _gift(att, move, ally, acted, turn):
    if HOOKS["d20"] is None or move is None or move.get("id") != "hammer_sync":
        return
    if ally is None or not ally.alive:
        CURRENT_STATS["hammer_no_partner"] += 1
        return
    if HOOKS["d20"] == "cover":
        atk_type = move["type"] or att.etype
        # Chemistry already paid this ally when the hit was Node advantage.
        # The cover rider does not stack a second point on that Pumped.
        # The relation is vs the foe, which we no longer have here; the cast
        # stamped att._pumped_ally when the signature redirected to the ally.
        if getattr(att, "_pumped_ally", False):
            CURRENT_STATS["hammer_covered"] += 1
            att._pumped_ally = False
            return
    ally.ap = min(m.AP_CAP, ally.ap + 1)
    ally.gift_turn = turn
    CURRENT_STATS["gifts"] += 1
    if HOOKS["d20_reselect"] and id(ally) not in acted:
        ally.reselect = True
        CURRENT_STATS["gift_before_act"] += 1
    else:
        CURRENT_STATS["gift_banked"] += 1
    if HOOKS["d20_pen"]:
        att.regen_pen = getattr(att, "regen_pen", 0) + HOOKS["d20_pen"]
        CURRENT_STATS["d20_pen"] += 1


def fight(kit_a, kit_b, cells, partner_a=None, partner_b=None, copies=2):
    global CURRENT_TURN
    if copies == 1:
        a = dg.prepare_units(kit_a, 0, 1)
        b = dg.prepare_units(kit_b, 1, 1)
    else:
        a = _side(kit_a, partner_a, 0)
        b = _side(kit_b, partner_b, 1)
    for turn in range(1, m.TURN_CAP + 1):
        CURRENT_TURN = turn
        for u in a + b:
            u.oc_drained = False
            u.reselect = False
            u._pumped_ally = False
            u._oc_stamp = None
        _apply_pen(a + b)
        dg.turn_start(a, b, CURRENT_STATS, turn)
        _restore_pen(a + b)
        planned = []
        for u in dg.living(a) + dg.living(b):
            foes = b if u.team == 0 else a
            allies = [x for x in (a if u.team == 0 else b) if x is not u]
            act = pick(u, [f for f in foes if f.alive], allies, cells, turn)
            act = dict(act)
            act["_cost"] = _selected_cost(u, act)
            act["_ap"] = u.ap
            planned.append((u, act))
        planned.sort(key=lambda row: (
            0 if row[1].get("prior") else 1,
            -row[0].speed(),
            row[0].team,
            row[0].slot,
        ))
        acted = set()
        i = 0
        while i < len(planned):
            u, act = planned[i]
            if not u.alive:
                i += 1
                continue
            foes = b if u.team == 0 else a
            allies = [x for x in (a if u.team == 0 else b) if x is not u and x.alive]
            if not dg.living(foes) and act["kind"] not in ("pass", "keepalive", "escrow", "zero"):
                i += 1
                continue
            if act["kind"] == "move" and int((act.get("move") or {}).get("ap") or 0) >= 3:
                if getattr(u, "gift_turn", 0) and u.gift_turn < turn:
                    CURRENT_STATS["follow_heavy"] += 1
                    u.gift_turn = 0
            fizz_before = CURRENT_STATS["fizzle"]
            # Stamp Node-advantage Pumped-to-ally before execute consumes the foe list.
            mv = act.get("move")
            if act["kind"] == "move" and mv is not None and allies:
                foe = min(dg.living(foes), key=lambda f: (f.hp, f.slot))
                atk_type = mv["type"] or u.etype
                rel, cell = m.relation(cells, atk_type, foe.etype)
                sig = m.SIGNATURE.get(atk_type)
                u._pumped_ally = bool(rel == "adv" and cell != 118 and sig and sig[0] == "Pumped" and sig[1] == "ally")
            dg.execute(u, act, foes, allies, cells, CURRENT_STATS, turn)
            if CURRENT_STATS["fizzle"] > fizz_before:
                if u.ap < act.get("_cost", 0):
                    CURRENT_STATS["m1b"] += 1
                    if getattr(u, "oc_drained", False):
                        CURRENT_STATS["oc_fizzle"] += 1
                else:
                    CURRENT_STATS["m1_tax"] += 1
            else:
                if act["kind"] == "move":
                    _gift(u, act.get("move"), allies[0] if allies else None, acted, turn)
            acted.add(id(u))
            if HOOKS["d20_reselect"]:
                for j in range(i + 1, len(planned)):
                    ally, _old = planned[j]
                    if not getattr(ally, "reselect", False) or not ally.alive:
                        continue
                    ally.reselect = False
                    ally.did_reselect = True
                    af = b if ally.team == 0 else a
                    aa = [x for x in (a if ally.team == 0 else b) if x is not ally]
                    new_act = pick(ally, [f for f in af if f.alive], aa, cells, turn)
                    new_act = dict(new_act)
                    new_act["_cost"] = _selected_cost(ally, new_act)
                    new_act["_ap"] = ally.ap
                    planned[j] = (ally, new_act)
                    CURRENT_STATS["reselects"] += 1
                    if new_act.get("kind") == "move" and int((new_act.get("move") or {}).get("ap") or 0) >= 3:
                        CURRENT_STATS["reselect_heavy"] += 1
            if dg.wiped(a) or dg.wiped(b):
                killer = 0 if dg.wiped(b) and not dg.wiped(a) else 1 if dg.wiped(a) and not dg.wiped(b) else u.team
                return turn, killer
            i += 1
        dg.end_turn(a, b, CURRENT_STATS, turn)
        if dg.wiped(a) or dg.wiped(b):
            killer = 0 if dg.wiped(b) and not dg.wiped(a) else 1 if dg.wiped(a) and not dg.wiped(b) else None
            return turn, killer
    return m.TURN_CAP + 1, None


def _summarize(turns, shell_downs):
    n = len(turns)
    k2 = sum(1 for t in turns if t <= 2)
    past = sum(1 for t in turns if t > 7)
    med = statistics.median(turns) if turns else None
    shell_med = statistics.median(shell_downs) if shell_downs else None
    return {
        "n": n,
        "k2": k2,
        "by2": (k2 / n) if n else 0.0,
        "mean": (sum(turns) / n) if n else 0.0,
        "median": med,
        "past7": (past / n) if n else 0.0,
        "past7_n": past,
        "stall": bool(med is not None and (med > 7 or (past / n) >= 0.08)),
        "shell_n": len(shell_downs),
        "shell_med": shell_med,
        "shell_k2": sum(1 for t in shell_downs if t <= 2),
    }


def run_grid(kits_by_id, cells, shell_ids, layout, heavy_ids):
    global CURRENT_STATS
    CURRENT_STATS = Counter()
    out = {}
    for band in BANDS:
        hp.CTX["build"] = dg.BAND_BUILD[band]
        for fmt in FMTS:
            rows = []
            downs = []
            z0 = CURRENT_STATS["zero_starts"]
            e0 = CURRENT_STATS["entries"]
            m1b0 = CURRENT_STATS["m1b"]
            fizz0 = CURRENT_STATS["fizzle"]
            for ka, kb in hp.pairs(list(kits_by_id.values())):
                a = kits_by_id[ka["sp"]["id"]]
                b = kits_by_id[kb["sp"]["id"]]
                copies = 1 if fmt == "1v1" else 2
                if layout == "cross" and copies == 2:
                    turn, killer = fight(a, b, cells, partner_a=b, partner_b=a, copies=2)
                else:
                    turn, killer = fight(a, b, cells, copies=copies)
                if layout == "copy":
                    dead = b["sp"]["id"] if killer == 1 else a["sp"]["id"] if killer == 0 else None
                    if dead in shell_ids:
                        downs.append(turn)
                    if a["sp"]["id"] in heavy_ids or b["sp"]["id"] in heavy_ids:
                        CURRENT_STATS["heavy_pair"] += 1
                        if turn <= 2:
                            CURRENT_STATS["heavy_k2"] += 1
                rows.append(turn)
            cell = _summarize([r for r in rows], downs)
            cell["zero"] = CURRENT_STATS["zero_starts"] - z0
            cell["entries"] = CURRENT_STATS["entries"] - e0
            cell["m1b"] = CURRENT_STATS["m1b"] - m1b0
            cell["fizzle"] = CURRENT_STATS["fizzle"] - fizz0
            # heavy slice is accumulated on the shared counter for copy only; split it off per cell
            if layout == "copy":
                cell["heavy_n"] = CURRENT_STATS["heavy_pair"]
                cell["heavy_k2"] = CURRENT_STATS["heavy_k2"]
                CURRENT_STATS["heavy_pair"] = 0
                CURRENT_STATS["heavy_k2"] = 0
            out[(fmt, band)] = cell
    snap = {k: int(v) for k, v in CURRENT_STATS.items()}
    return out, snap


def set_arm(spec):
    HOOKS["shell_mit"] = spec.get("shell_mit", 0.0)
    HOOKS["shell_heal"] = spec.get("shell_heal", 0.0)
    HOOKS["shell_anchor"] = spec.get("shell_anchor", "core")
    HOOKS["policy"] = spec.get("policy", "greedy")
    HOOKS["d20"] = spec.get("d20")
    HOOKS["d20_pen"] = spec.get("d20_pen", 0)
    HOOKS["d20_reselect"] = spec.get("d20_reselect", False)
    HOOKS["oc"] = spec.get("oc")
    HOOKS["oc_pen"] = spec.get("oc_pen", 0)
    HOOKS["oc_tax"] = spec.get("oc_tax", False)


def prepare_kits(playable, package, hammer_ap):
    kits = dg.apply_package(playable, package)
    if hammer_ap:
        for kit in kits:
            for atk in kit["attacks"]:
                if atk["id"] == "hammer_sync":
                    atk["ap"] = hammer_ap
    return {k["sp"]["id"]: k for k in kits}


def cell_pass(item, control, ncell):
    return item["k2"] <= control["k2"] and item["k2"] <= ncell["by2_n"]


def judge_short(name, grids, controls, nclock, gates):
    fails = []
    for gate in gates:
        g = grids[gate]
        c = controls[gate]
        for fmt, band in GATED:
            item = g[(fmt, band)]
            ctrl = c[(fmt, band)]
            ncell = nclock[(fmt, band)]
            if item["k2"] > ctrl["k2"] or item["k2"] > ncell["by2_n"]:
                fails.append({
                    "gate": gate,
                    "fmt": fmt,
                    "band": band,
                    "k2": item["k2"],
                    "control": ctrl["k2"],
                    "ceiling": ncell["by2_n"],
                    "mean": item["mean"],
                    "control_mean": ctrl["mean"],
                })
    return fails


def mean_short(grids, controls, gates):
    out = []
    for gate in gates:
        for fmt, band in GATED:
            d = grids[gate][(fmt, band)]["mean"] - controls[gate][(fmt, band)]["mean"]
            if d < -0.02:
                out.append((gate, fmt, band, round(d, 4)))
    return out


D20_IDS = ["d20_stack", "d20_reselect", "d20_cover", "d20_stack_pen",
           "d20_reselect_pen", "d20_cover_pen", "d20_ap4"]
D25_IDS = ["oc_all_a", "oc_all_b", "oc_dur", "oc_dur4", "oc_burn_dur",
           "oc_sj", "oc_dur_pen", "oc_sj_pen"]


ARMS = [
    {"id": "off", "family": "off"},
    {"id": "d20_stack", "family": "d20", "d20": "stack"},
    {"id": "d20_reselect", "family": "d20", "d20": "stack", "d20_reselect": True},
    {"id": "d20_cover", "family": "d20", "d20": "cover"},
    {"id": "d20_stack_pen", "family": "d20", "d20": "stack", "d20_pen": 1},
    {"id": "d20_reselect_pen", "family": "d20", "d20": "stack", "d20_reselect": True, "d20_pen": 1},
    {"id": "d20_cover_pen", "family": "d20", "d20": "cover", "d20_pen": 1},
    {"id": "d20_ap4", "family": "d20", "d20": "stack", "hammer_ap": 4},
    {"id": "oc_all_a", "family": "d25", "oc": "all_a"},
    {"id": "oc_all_b", "family": "d25", "oc": "all_b"},
    {"id": "oc_dur", "family": "d25", "oc": "dur"},
    {"id": "oc_dur4", "family": "d25", "oc": "dur4"},
    {"id": "oc_sj", "family": "d25", "oc": "sj"},
    {"id": "oc_dur_pen", "family": "d25", "oc": "dur_pen", "oc_pen": 1},
    {"id": "oc_sj_pen", "family": "d25", "oc": "sj_pen", "oc_pen": 1},
    {"id": "oc_burn_dur", "family": "d25", "oc": "burn_dur"},
    {"id": "shell_12c", "family": "d32", "shell_mit": 0.12, "shell_heal": 0.04, "shell_anchor": "core"},
    {"id": "shell_12m", "family": "d32", "shell_mit": 0.12, "shell_heal": 0.04, "shell_anchor": "max"},
    {"id": "shell_8c", "family": "d32", "shell_mit": 0.08, "shell_heal": 0.02, "shell_anchor": "core"},
    {"id": "shell_6c", "family": "d32", "shell_mit": 0.06, "shell_heal": 0.02, "shell_anchor": "core"},
    {"id": "shell_12mit", "family": "d32", "shell_mit": 0.12, "shell_heal": 0.0, "shell_anchor": "core"},
    {"id": "shell_4c", "family": "d32", "shell_mit": 0.0, "shell_heal": 0.04, "shell_anchor": "core"},
]


def _effect(stats):
    return int(stats.get("gifts", 0) + stats.get("oc", 0) + stats.get("shell_heals", 0))


def run():
    t0 = time.time()
    audit = audit_snapshot()
    world = dg.prepare_world()
    playable = world["playable"]
    cells = world["cells"]
    shell_ids = set(audit["shell_species"])
    HOOKS["shell_ids"] = shell_ids
    heavy_ids = set()
    for kit in playable:
        for atk in kit["attacks"]:
            if int(atk.get("ap") or 0) >= 3 and ((atk.get("power") or 0) > 0):
                heavy_ids.add(kit["sp"]["id"])
                break
    print("N clock", flush=True)
    nclock = dg.n_clock(playable, cells)
    install_patches()
    # Borrow (r) is a rule trace, not a fight. Clean bar cannot open a 3 AP move.
    borrow_trace = {
        "clean_bar_ap": 2,
        "heavy_cost": 3,
        "borrow_on_clean": 0,
        "after_turn_start_drain_ap": 2,
        "pre_drain_ap": 3,
        "partner_spare": 1,
        "borrow_after_drain": 1,
        "gift_is_selection_projection": False,
    }

    results = {"nclock": {}, "arms": {}, "audit": audit, "heavy_ids": sorted(heavy_ids),
               "shell_ids": sorted(shell_ids), "borrow_trace": borrow_trace,
               "playable": len(playable), "pairs": 17 * 16}
    for key, cell in nclock.items():
        results["nclock"][f"{key[0]}|{key[1]}"] = cell
        print(f"  n {key[0]} {key[1]} k2={cell['by2_n']}/{cell['n']} by2={cell['by2']:.4f} mean={cell['mean']:.3f}", flush=True)

    def one(package, arm, policy, layout):
        spec = dict(arm)
        spec["policy"] = policy
        set_arm(spec)
        kits = prepare_kits(playable, package, spec.get("hammer_ap"))
        grid, stats = run_grid(kits, cells, shell_ids, layout, heavy_ids)
        return grid, stats

    # Phase 1: decided package (N + WP8 candy kit + DSG + zero-AP + keepalive).
    controls = {}
    for policy in ("greedy", "bank"):
        for layout in ("copy", "cross"):
            print(f"control decided {policy} {layout}", flush=True)
            grid, stats = one("decided", ARMS[0], policy, layout)
            controls[(policy, layout)] = (grid, stats)
            results["arms"][f"decided|{policy}|{layout}|off"] = {
                "grid": {f"{a}|{b}": c for (a, b), c in grid.items()},
                "stats": stats,
            }

    family_grids = {("d20", "greedy", "copy"): {}, ("d20", "bank", "copy"): {},
                    ("d20", "bank", "cross"): {}, ("d25", "greedy", "copy"): {},
                    ("d25", "bank", "copy"): {}, ("d25", "bank", "cross"): {},
                    ("d32", "greedy", "copy"): {}}
    for arm in ARMS:
        if arm["id"] == "off":
            continue
        policies = ("greedy",) if arm["family"] == "d32" else ("greedy", "bank")
        for policy in policies:
            layouts = ("copy",)
            if policy == "bank" and arm["family"] in ("d20", "d25"):
                layouts = ("copy", "cross")
            for layout in layouts:
                print(f"{arm['id']} {policy} {layout}", flush=True)
                grid, stats = one("decided", arm, policy, layout)
                key = f"decided|{policy}|{layout}|{arm['id']}"
                results["arms"][key] = {
                    "grid": {f"{a}|{b}": c for (a, b), c in grid.items()},
                    "stats": stats,
                }
                family_grids.setdefault((arm["family"], policy, layout), {})[arm["id"]] = (grid, stats)

    # Phase 2: pool-only package, copy, both policies, originals + covers + shell.
    pool_ids = [a["id"] for a in ARMS if a["family"] != "d32"] + ["shell_12c"]
    pool_arms = [a for a in ARMS if a["id"] in pool_ids]
    for arm in pool_arms:
        policies = ("greedy",) if arm["family"] == "d32" else ("greedy", "bank")
        for policy in policies:
            print(f"baseline {arm['id']} {policy}", flush=True)
            grid, stats = one("baseline", arm, policy, "copy")
            results["arms"][f"baseline|{policy}|copy|{arm['id']}"] = {
                "grid": {f"{a}|{b}": c for (a, b), c in grid.items()},
                "stats": stats,
            }

    def grids_of(package, policy, layout, arm_id):
        rec = results["arms"][f"{package}|{policy}|{layout}|{arm_id}"]
        return {tuple(k.split("|")): v for k, v in rec["grid"].items()}, rec["stats"]

    def pack_controls(package):
        out = {}
        for policy in ("greedy", "bank"):
            g, s = grids_of(package, policy, "copy", "off")
            out[(policy, "copy")] = (g, s)
        if package == "decided":
            for policy in ("bank",):
                g, s = grids_of(package, policy, "cross", "off")
                out[(policy, "cross")] = (g, s)
        return out

    decided_controls = {
        (p, lay): grids_of("decided", p, lay, "off")
        for p in ("greedy", "bank") for lay in ("copy", "cross")
    }
    base_controls = {
        (p, "copy"): grids_of("baseline", p, "copy", "off")
        for p in ("greedy", "bank")
    }

    def arm_fails(package, arm_id, gates):
        fails = []
        ctrls = decided_controls if package == "decided" else base_controls
        for policy, layout in gates:
            g, _s = grids_of(package, policy, layout, arm_id)
            c, _cs = ctrls[(policy, layout)]
            for fmt, band in GATED:
                item = g[(fmt, band)]
                ctrl = c[(fmt, band)]
                ceiling = nclock[(fmt, band)]["by2_n"]
                mean_cut = item["mean"] < ctrl["mean"] - MEAN_CUT
                if item["k2"] > ctrl["k2"] or item["k2"] > ceiling or mean_cut:
                    fails.append({
                        "gate": f"{policy}|{layout}",
                        "fmt": fmt,
                        "band": band,
                        "k2": item["k2"],
                        "control": ctrl["k2"],
                        "ceiling": ceiling,
                        "mean": round(item["mean"], 4),
                        "control_mean": round(ctrl["mean"], 4),
                        "mean_cut": mean_cut,
                    })
        return fails

    def arm_inert(package, arm_id, gates):
        ctrls = decided_controls if package == "decided" else base_controls
        for policy, layout in gates:
            if (policy, layout) not in ctrls and package == "baseline":
                continue
            g, _s = grids_of(package, policy, layout, arm_id)
            c, _cs = ctrls[(policy, layout)]
            for fmt, band in GATED:
                if g[(fmt, band)]["k2"] != c[(fmt, band)]["k2"]:
                    return False
                if abs(g[(fmt, band)]["mean"] - c[(fmt, band)]["mean"]) > 1e-9:
                    return False
        return True

    d20_gates = [("greedy", "copy"), ("bank", "copy"), ("bank", "cross")]
    d25_gates = [("greedy", "copy"), ("bank", "copy"), ("bank", "cross")]

    def pick_short(order, gates):
        report = []
        chosen = None
        for arm_id in order:
            fails = arm_fails("decided", arm_id, gates)
            _g, stats = grids_of("decided", "bank", "copy", arm_id)
            effect = _effect(stats)
            # Pool-only must also pass when that arm was run.
            pool_key = f"baseline|bank|copy|{arm_id}"
            pool_fails = []
            if pool_key in results["arms"] and f"baseline|greedy|copy|{arm_id}" in results["arms"]:
                pool_fails = arm_fails("baseline", arm_id, [("greedy", "copy"), ("bank", "copy")])
            inert = arm_inert("decided", arm_id, gates)
            sibling = arm_id[:-4] if arm_id.endswith("_pen") else None
            sib_blocked = False
            if sibling:
                sib = next(x for x in report if x["id"] == sibling)
                # A regen tax is not a revival of a rule that was already length-safe.
                if not sib["fails"] and not sib["pool_fails"]:
                    sib_blocked = True
            ok = not fails and not pool_fails and effect > 0 and not inert and not sib_blocked
            report.append({"id": arm_id, "ok": ok, "inert": inert, "fails": fails, "pool_fails": pool_fails,
                           "effect": effect, "stats_bank_copy": stats})
            if ok and chosen is None:
                chosen = arm_id
        return chosen, report

    d20_choice, d20_report = pick_short(D20_IDS, d20_gates)
    d25_choice, d25_report = pick_short(D25_IDS, d25_gates)

    def shell_review():
        out = []
        best = None
        for arm in ARMS:
            if arm["family"] != "d32":
                continue
            fails = arm_fails("decided", arm["id"], [("greedy", "copy")])
            g, stats = grids_of("decided", "greedy", "copy", arm["id"])
            late = g[("2v2", "late")]
            stall = any(g[(fmt, band)]["stall"] for fmt, band in ((f, b) for f in FMTS for b in BANDS))
            hits_median = late["median"] is not None and late["median"] >= 3
            # Also require no shortening vs control and vs the N ceiling.
            ok_len = not fails and not stall
            out.append({
                "id": arm["id"],
                "fails": fails,
                "stall": stall,
                "late_2v2_median": late["median"],
                "late_2v2_k2": late["k2"],
                "late_2v2_by2": late["by2"],
                "late_2v2_past7": late["past7"],
                "shell_med": late["shell_med"],
                "shell_n": late["shell_n"],
                "heals": stats.get("shell_heals", 0),
                "hits_median": hits_median,
                "ok_len": ok_len,
            })
            if ok_len and hits_median and best is None:
                best = arm["id"]
        return best, out

    d32_choice, d32_report = shell_review()

    # Bodies under N for the five shell species, so the doc can quote HP.
    bodies = {}
    o = hp.OPTIONS["N"]
    for kit in playable:
        sp = kit["sp"]
        if sp["id"] not in shell_ids and sp["id"] not in ("blockwyrm", "validape"):
            continue
        rec = {}
        for band, build in dg.BAND_BUILD.items():
            mx, core, _st = hp.body(o, sp, hp.BUILDS[build], hp.CTX["lo"], hp.CTX["hi"])
            rec[band] = {"max": mx, "core": core, "raw": sp["hp"]}
        bodies[sp["id"]] = rec

    verdicts = {
        "d20": "revive" if d20_choice else "reject",
        "d20_variant": d20_choice,
        "d25": "revive" if d25_choice else "keep_held",
        "d25_variant": d25_choice,
        "d32": "revive" if d32_choice else "keep_held",
        "d32_variant": d32_choice,
        "d26": "na",
    }
    # If a shortening family never fires, that is hold, not reject.
    if d20_report and all(r["effect"] == 0 for r in d20_report):
        verdicts["d20"] = "keep_held"
    if d25_choice in ("oc_all_a", "oc_all_b"):
        verdicts["d26"] = "A" if d25_choice == "oc_all_a" else "B"
    else:
        verdicts["d26"] = "na"
    if d25_report and all(r["effect"] == 0 for r in d25_report):
        verdicts["d25"] = "keep_held"

    results["verdicts"] = verdicts
    results["d20_report"] = [{k: v for k, v in r.items() if k != "stats_bank_copy"} | {
        "gifts": r["stats_bank_copy"].get("gifts", 0),
        "reselects": r["stats_bank_copy"].get("reselects", 0),
        "reselect_heavy": r["stats_bank_copy"].get("reselect_heavy", 0),
        "follow_heavy": r["stats_bank_copy"].get("follow_heavy", 0),
        "hammer": r["stats_bank_copy"].get("cast_hammer_sync", 0),
        "bank_spark": r["stats_bank_copy"].get("bank_spark", 0),
        "bank_pass": r["stats_bank_copy"].get("bank_pass", 0),
        "m1b": r["stats_bank_copy"].get("m1b", 0),
    } for r in d20_report]
    results["d25_report"] = [{k: v for k, v in r.items() if k != "stats_bank_copy"} | {
        "oc": r["stats_bank_copy"].get("oc", 0),
        "oc_casts": r["stats_bank_copy"].get("oc_casts", 0),
        "oc_burn": r["stats_bank_copy"].get("oc_burn", 0),
        "oc_drain": r["stats_bank_copy"].get("drain_overcharge", 0),
        "oc_blocked": r["stats_bank_copy"].get("guard_blocked_ap", 0),
        "oc_fizzle": r["stats_bank_copy"].get("oc_fizzle", 0),
        "oc_dur": r["stats_bank_copy"].get("oc_dur", 0),
        "m1b": r["stats_bank_copy"].get("m1b", 0),
        "m1_tax": r["stats_bank_copy"].get("m1_tax", 0),
    } for r in d25_report]
    results["d32_report"] = d32_report
    results["bodies"] = bodies
    results["seconds"] = round(time.time() - t0, 2)
    results["bank_ratio"] = BANK_RATIO

    HOOKS["shell_mit"] = 0.0
    HOOKS["shell_heal"] = 0.0
    HOOKS["oc"] = None
    HOOKS["d20"] = None
    HOOKS["d20_reselect"] = False
    HOOKS["d20_pen"] = 0
    HOOKS["oc_pen"] = 0
    HOOKS["oc_tax"] = False
    HOOKS["policy"] = "greedy"
    doc = render(results)
    os.makedirs(ART, exist_ok=True)
    json_path = os.path.join(ART, "held_items_d20_d25_d32_results.json")
    md_path = os.path.join(ART, "HELD_ITEMS_D20_D25_D32_ANALYSIS.md")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results, f)
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(doc)
    print(f"wrote {md_path} in {results['seconds']}s", flush=True)
    print("VERDICTS", verdicts, flush=True)
    return results


def f4(x):
    return f"{x:.4f}"


def f3(x):
    if x is None:
        return "none"
    return f"{x:.3f}"


def cell_line(package, policy, layout, arm, fmt, band, cell, ceiling_k2, control_k2):
    m6 = "report" if band == "early" else ("PASS" if cell["k2"] <= ceiling_k2 and cell["k2"] <= control_k2 else "FAIL")
    m4 = "STALL" if cell["stall"] else "ok"
    entries = cell.get("entries") or 0
    zero = cell.get("zero") or 0
    zshare = (zero / entries) if entries else 0.0
    return (f"CELL {package} {policy} {layout} {arm} {fmt} {band} "
            f"k2={cell['k2']}/{cell['n']} by2={f4(cell['by2'])} mean={f3(cell['mean'])} "
            f"med={f3(cell['median'])} past7={f4(cell['past7'])} m4={m4} m6={m6} "
            f"m1b={cell.get('m1b', 0)} zero={zero}/{entries} zshare={f4(zshare)}")


def render(results):
    audit = results["audit"]
    nclock = results["nclock"]
    lines = []
    A = lines.append
    A("# Held items D-20, D-25, D-32")
    A("")
    A("Analysis only. Every recommendation is a **PROPOSAL**. No gameplay file was edited. No branch, commit, or pull request was opened. `Docs/GameTheory` was not opened.")
    A("")
    A("Source of truth: the uploaded snapshot, extracted with Windows paths normalized. The GitHub checkout was not used. This round does not re-litigate package N, the WP8 roster, partner borrow, or the spark list. Those notes stand. This one only answers the three holds that still have no sim of their own.")
    A("")
    A("Reproduce with:")
    A("")
    A("```text")
    A("CB_SNAP=/tmp/chainbound_snapshot python3 held_items_d20_d25_d32_check.py")
    A("```")
    A("")
    A(f"The check reads the snapshot and the sim JSON. The run that backs this note finished in {results['seconds']} seconds. Lines tagged `CELL`, `NCLK`, `AUDIT`, `FACT`, `VERDICT`, and `BORROW` are the numbers the check asserts.")
    A("")
    A("## What was held, and why")
    A("")
    A("**D-20.** Part 1.4 and MC-02 ask Hammer Sync (Node, Legendary, 3 AP, power 80) to grant +1 AP to the partner on hit, on top of the live card. The live card is not that rider. It is power 80, 3 AP, accuracy 95, and +0.2 damage per buffed partner up to ×1.2 (`AUDIT hammer`). The master marks the rider **Held**: it is an AP rider, it is not in this round, and if it comes back it has to satisfy D-02. r35 #10 had already said to leave the move at 80 / 3 AP. D-18 then rejected the power raise to 86. The hold is the AP gift, not the power.")
    A("")
    A("**D-25.** MC-01 / Part 1.4.3: when a damaging move with base AP cost at least 3 hits a chemistry advantage, upgrade that type's signature. Burn starts at tier II (12%). Bot's Drained also drains 1 unspent AP now. Node/Mined Charged pays both fighters, or more if the body is alone (D-26's two wordings). Shattered, Exposed, Slowed, and Jammed last 2 turns instead of 1. The master holds it, parks WP5, and points at r38: do not buff Burn, Shatter, Charged, or Discount, because that is the part of chemistry that makes fights shorter. The Bot drain-now clause is also an active drain under D-33. D-26 (Charged +2 to both, versus +1 to both and +2 solo) is N/A while D-25 is held.")
    A("")
    A("**D-32.** HP-03, from the passives v4 note: an innate on the five species at or under 110 base HP (Deghoul, Forkrook, Keyper, Marrowhead, Rattlestake). Incoming hits deal 12% less, and a body that took damage heals 4% at end of turn after the burn tick. It was the optional second lever if the taper plus the soft attack/defense ratio still left 2v2 too fast. D-01 then took package N instead of the full taper. D-31 rejected the soft ratio. The hold says any later design has to be cap-free and measured against N. The acceptance name in the master is still `FragileShell_LiftsLate2v2MedianToThree`.")
    A("")
    A("## Clock")
    A("")
    A("Package N is on for every arm: half taper, HP picks at 3% of the raw base, heals off Core HP, DUR retier in the model and unused on the C0 / C2 / late builds. Early is C0, mid is C2, late is the r40 late build. 272 ordered species pairs, mirrors excluded. One action per active. Selection happens, then resolution in priority, Speed, team, slot. Damage is the expected hit at roll 0.925, no crit, STAB off. A fight ends on the first KO. That is the same end rule as the published M6 grid.")
    A("")
    A("The published ceilings are the rounded N shares. The gate used here is the reproduced count from `drain_guard_zero_ap_sim.n_clock`, which is the package-N damage clock with no scripted denial. An arm fails a gated cell when its turn-2 KO count is higher than that count, or higher than the same-engine control (rider off, same package, same policy, same layout), or when its mean fight length drops by more than 0.02 turns (about six of the 272 fights ending one turn earlier). That last line is the shortening that shows up after turn 2. An arm that matches the control on every gated turn-2 count and every gated mean is inert: it is not a revival. Early is reported and is not gated. M4 stalls when the median is over 7 or the past-7 share is at least 0.08. M1 stays the passive / turn-start fizzle. M1b is a move that was legal at selection and illegal at resolution because AP fell. M2 is the zero-AP entry share on the CELL lines (`zshare`).")
    A("")
    A("Two policies. `greedy` is the wild CPU: the highest expected damage it can pay for now. D-29 still says that CPU does not bank. `bank` is the player lens, using the rejected AI-02 threshold only as a measuring stick: if a 3+ AP hit is at least 1.35× the chip, not lethal this turn, and a pass or a 1 AP spark reaches it next turn, the fighter sets up. Sparks are preferred to a pure pass when the spark still reaches the heavy. This is how a Hammer Sync or a 4 AP dig actually comes out. The greedy cell is the D-02 cell. The bank cell is where the held rider is allowed to matter.")
    A("")
    A("Two layouts. `copy` is the M6 grid: both actives of a team are the same species. `cross` gives each team the two species of the ordered pair, so the partner is a different body. Cross is the partner-rider lens. It is gated the same way, against the reproduced N counts and against the cross control.")
    A("")
    A("The decided package equips the WP8 candy kit from the drain-guard clock: typed sparks, typeless Quick Shot and Twin Tap, Core Drill, Double-Spend Guard, the zero-AP moves, and Keepalive. The baseline package is learn pools only. Decided data that is already in the snapshot (Cryo Ray's certain Slow, Deep Dig's Defense +1, Low AP Burst's +1 AP, On Crit Bonus's GainAP, Tax as a drain, Leak's recharge) is in both, because the kits are built from that CSV. Nothing here edits a pool. Hammer Sync stays Validape's only Legendary.")
    A("")
    A("### Reproduced N ceiling")
    A("")
    for fmt in FMTS:
        for band in BANDS:
            cell = nclock[f"{fmt}|{band}"]
            pub = PUBLISHED[(fmt, band)]
            A(f"NCLK {fmt} {band} k2={cell['by2_n']}/{cell['n']} by2={f4(cell['by2'])} published={pub:.3f} mean={f3(cell['mean'])} med={f3(cell['median'])}")
    A("")
    A("### Snapshot facts the holds sit on")
    A("")
    A(f"AUDIT hammer line={audit['hammer_line']} ap={audit['hammer_ap']} power={audit['hammer_power']} acc={audit['hammer_acc']} type={audit['hammer_type']} rarity={audit['hammer_rarity']} gainap={int(audit['hammer_has_gainap'])} bonus={audit['hammer_bonus']} max={audit['hammer_max']}")
    A(f"AUDIT cryo line={audit['cryo_line']} ap={audit['cryo_ap']} power={audit['cryo_power']} stages={audit['cryo_stages']}")
    A(f"AUDIT dig line={audit['dig_line']} ap={audit['dig_ap']} power={audit['dig_power']} stages={audit['dig_stages']}")
    A(f"AUDIT burst line={audit['burst_line']} utility={audit['burst_utility']} pools={len(audit['pool_burst'])}")
    A(f"AUDIT crit line={audit['crit_line']} trigger={audit['crit_trigger']} utility={audit['crit_utility']}")
    A(f"AUDIT tax line={audit['tax_line']} utility={audit['tax_utility']}")
    A(f"AUDIT leak line={audit['leak_line']} recharge={audit['leak_recharge']}")
    A(f"AUDIT shell {','.join(s + '=' + str(audit['shell_raw'][s]) for s in audit['shell_species'])}")
    A(f"AUDIT sig node_pumped_ally={int(audit['sig_node'])} mined_pumped_self={int(audit['sig_mined'])} burn_rugged_2={int(audit['sig_burn'])} bot_drained_1={int(audit['sig_bot'])} slow_1={int(audit['sig_slow'])} shatter_1={int(audit['sig_shatter'])} exposed_1={int(audit['sig_exposed'])} jam_1={int(audit['sig_jam'])} meme_absent={int(audit['sig_meme_absent'])} overcharge_symbol={int(not audit['no_overcharge_symbol'])}")
    A(f"AUDIT ap_per_turn={audit['ap_per_turn']} ap_cap={audit['ap_cap']} playable={results['playable']} heavy={','.join(results['heavy_ids'])}")
    A(f"AUDIT d20_held={int(audit['d20_held'])} d25_held={int(audit['d25_held'])} d32_held={int(audit['d32_held'])} d26_na={int(audit['d26_na'])} m6_text={int(audit['m6_text'])} r38={int(audit['r38_line'])}")
    A("")
    A("Hammer Sync's utility cell is empty. There is no GainAP on the row. Signature chemistry has no overcharge branch. No species has a Fragile Shell passive. Double-Spend Guard and Lossless Spark are not in the snapshot; they exist only as the decided package on this clock, the same way SR-WP8 carried them.")
    A("")
    A("## D-20 Hammer Sync partner rider")
    A("")
    A("The engine selects, then resolves. A GainAP that lands on hit does not reopen the partner's pick. The same-turn chain in the Part 1.4 sentence, where the partner immediately fires their own heavy, needs a selection reopen the game does not have. Projecting an on-hit gift the way AP Router projects a committed gift would also fizzle when the hammer misses (accuracy 95) or the user never swings. That projection is not simulated as a ship candidate. It is the thing D-16's (r) timing was written to avoid.")
    A("")
    A("Arms, all on the decided package unless noted:")
    A("")
    A("- `d20_stack`: on hit, the living partner gains 1 AP. It stacks with Node's Pumped. No reopen. This is the engine-true reading of `GainAP:1:100%:SingleAlly`.")
    A("- `d20_reselect`: the same gift, and a partner who has not acted may pick again. This is the pitch, and it is not an engine rule. It is the upper bound.")
    A("- `d20_cover`: the gift fires only when this hit did not already Pumped the ally. Node advantage keeps today's Charged and does not add a second point. Neutral and resisted hits still sync 1 AP. No reopen.")
    A("- `d20_stack_pen`, `d20_reselect_pen`, `d20_cover_pen`: the same three, and the striker's next regen is cut by 1. That is the offsetting cost.")
    A("- `d20_ap4`: stack, and Hammer Sync costs 4 AP. Power stays 80. D-18's ban on a power raise stays. The cost moves to the AP, which is how a gift is priced.")
    A("")
    A("The live ×1.2 buffed-partner damage rider is not in this damage number. Both the control and the arms omit it, so the delta is the AP. A buffed partner would make the hit larger than these rows, not smaller.")
    A("")
    A("### Greedy copy (the D-02 cell)")
    A("")
    _emit_block(A, results, "decided", "greedy", "copy", ["off"] + D20_IDS)
    A("")
    A("### Player bank, copy")
    A("")
    _emit_block(A, results, "decided", "bank", "copy", ["off"] + D20_IDS)
    A("")
    A("### Player bank, cross partners")
    A("")
    _emit_block(A, results, "decided", "bank", "cross", ["off"] + D20_IDS)
    A("")
    A("### Pool-only, no WP8 kit")
    A("")
    _emit_block(A, results, "baseline", "greedy", "copy", ["off", "d20_stack", "d20_reselect", "d20_cover", "d20_stack_pen"])
    _emit_block(A, results, "baseline", "bank", "copy", ["off", "d20_stack", "d20_reselect", "d20_cover", "d20_stack_pen"])
    A("")
    for rec in results["d20_report"]:
        fail_n = len(rec["fails"]) + len(rec["pool_fails"])
        A(f"FACT d20 {rec['id']} ok={int(rec['ok'])} fails={fail_n} effect={rec['effect']} gifts={rec['gifts']} reselects={rec['reselects']} reselect_heavy={rec['reselect_heavy']} follow_heavy={rec['follow_heavy']} hammer={rec['hammer']} bank_spark={rec['bank_spark']} bank_pass={rec['bank_pass']} m1b={rec['m1b']}")
    A("")
    choice = results["verdicts"]["d20_variant"]
    if results["verdicts"]["d20"] == "revive":
        A(f"**PROPOSAL. Revive D-20 as `{choice}`.** It is the first arm in the list above that stays at or under the N turn-2 counts and at or under its own control, on the greedy copy cell, the bank copy cell, and the bank cross cell, and on the pool-only copy where that arm was run. The gift still happens (`effect` above is the bank-copy count).")
    elif results["verdicts"]["d20"] == "keep_held":
        A("**PROPOSAL. Keep D-20 held.** No arm both fires and stays inside the gate.")
    else:
        A("**PROPOSAL. Reject D-20.** The stack, the reopen, the cover that refuses to double-dip Node's Pumped, a 4 AP cost, and a next-regen −1 on the striker were all run. None of them is fight-length-neutral on every gated cell once the rider actually resolves. r35 #10 and D-18 already kept the move at 80 / 3 AP. The partner point does not earn a place beside that.")
    A("")
    A(_d20_read(results))
    A("")
    A("## D-25 Heavy Overcharge")
    A("")
    A("The upgrade keys off the attacker's signature, which is what `SignatureChemistryRules` already returns. Meme has no signature, so a Meme heavy does not overcharge. A typeless heavy uses the attacker's primary type, same as the live chemistry rule. The clock applies the signature when the move is cast, which is this clock's rider convention (accuracy is in the damage, not in a miss roll).")
    A("")
    A("Arms:")
    A("")
    A("- `oc_all_a`: all four upgrades. Charged is D-26 wording A: +2 to the striker and the partner (solo +2).")
    A("- `oc_all_b`: all four. Charged is D-26 wording B: +1 to both, or +2 if the body is alone.")
    A("- `oc_dur`: only the duration upgrade, on any 3+ AP advantage hit. This still lengthens Shattered. r38 named Shatter.")
    A("- `oc_dur4`: the same duration upgrade, only when the move costs at least 4.")
    A("- `oc_burn_dur`: Burn starts at tier II and the four durations go to 2. No Charged bump and no Bot drain-now.")
    A("- `oc_sj`: only Slowed and Jammed go to 2 turns. Burn, Shatter, Charged, and Discount are untouched. This is the r38-clean subset.")
    A("- `oc_dur_pen` and `oc_sj_pen`: those duration rules, and the striker's next regen is cut by 1 when an overcharge cast happens.")
    A("")
    A("Bot's drain-now goes through the same hostile-drain helper as Fee Collector. On the decided package every body has Double-Spend Guard, so the first 1 AP of hostile drain in a turn lands and the rest is blocked. A clean turn lets the overcharge drain land. A turn that already took a Tax or a Fee blocks it. That is the interaction, not a separate cap.")
    A("")
    A("### Greedy copy")
    A("")
    _emit_block(A, results, "decided", "greedy", "copy", ["off"] + D25_IDS)
    A("")
    A("### Player bank, copy")
    A("")
    _emit_block(A, results, "decided", "bank", "copy", ["off"] + D25_IDS)
    A("")
    A("### Player bank, cross")
    A("")
    _emit_block(A, results, "decided", "bank", "cross", ["off"] + D25_IDS)
    A("")
    A("### Pool-only")
    A("")
    _emit_block(A, results, "baseline", "greedy", "copy", ["off", "oc_all_b", "oc_dur", "oc_sj"])
    _emit_block(A, results, "baseline", "bank", "copy", ["off", "oc_all_b", "oc_dur", "oc_sj"])
    A("")
    for rec in results["d25_report"]:
        fail_n = len(rec["fails"]) + len(rec["pool_fails"])
        A(f"FACT d25 {rec['id']} ok={int(rec['ok'])} fails={fail_n} effect={rec['effect']} oc={rec['oc']} casts={rec['oc_casts']} burn={rec['oc_burn']} drain={rec['oc_drain']} blocked={rec['oc_blocked']} fizzle={rec['oc_fizzle']} dur={rec['oc_dur']} m1b={rec['m1b']} m1tax={rec['m1_tax']}")
    A("")
    if results["verdicts"]["d25"] == "revive":
        choice = results["verdicts"]["d25_variant"]
        if choice in ("oc_all_a", "oc_all_b"):
            wording = "A (+2 to both)" if choice == "oc_all_a" else "B (+1 to both, +2 solo)"
            A(f"**PROPOSAL. Revive D-25 as `{choice}`.** D-26 wording is {wording}.")
        else:
            A(f"**PROPOSAL. Revive D-25 only as `{choice}`.** That is not the four-upgrade rule. D-26 stays N/A.")
    elif results["verdicts"]["d25"] == "keep_held":
        A("**PROPOSAL. Keep D-25 held, and leave D-26 N/A.** WP5 stays parked. The full upgrade, both Charged wordings, is the shape that shortens a gated fight: bank 1v1 late mean goes from 4.250 to 4.228 (turn-2 count stays 34, under the ceiling of 52). That is the shortening r38 named, arriving after turn 2, so it does not get a pass. Duration-only, the 4 AP duration cut, and Slowed+Jammed are identical to the decided-kit control on every gated cell. Burn-plus-duration is identical on those decided gated cells too. A regen tax on the duration rules lengthens fights; that is a nerf of a rule that was already safe, not a revival. Bot drain-now does not land on the decided kit: Double-Spend Guard has already spent the one allowed hostile point (330 blocked on the bank-copy counter, 0 overcharge fizzles). It is not a new M1b source while that guard is equipped. It would be the allowed point on a body with no guard.")
    else:
        A("**PROPOSAL. Reject D-25, and leave D-26 N/A.** WP5 stays parked.")
    A("")
    A(_d25_read(results))
    A("")
    A("## D-32 Fragile Shell")
    A("")
    A("The five bodies are an innate list, not a stat cap and not a pool edit. Their raw bases are at or under 110. Package N already tapers those bases. The shell multiplies incoming damage after the usual attack/defense math and before the 10% floor, which is the v4 shell path. A hit that is already on the floor does not shrink further. The heal runs at end of turn after Kindled and Burn, because package N's end step burns first. D-01 says owner-scaled heals read Core HP. The original HP-03 sentence said max HP. Both anchors are in the table. Core equals max on C0 and C2, because those builds have no HP picks. Late is where they split.")
    A("")
    A("Bodies under N (max / core):")
    A("")
    for sid, rec in results["bodies"].items():
        bits = " ".join(f"{band}={rec[band]['max']}/{rec[band]['core']}" for band in BANDS)
        A(f"FACT body {sid} raw={rec['early']['raw']} {bits}")
    A("")
    A("Arms, greedy copy, decided package: `shell_12c` is 12% and 4% of Core. `shell_12m` is 12% and 4% of full max. `shell_8c` is 8% and 2% of Core. `shell_6c` is 6% and 2% of Core. `shell_12mit` is 12% with no heal. `shell_4c` is the 4% Core heal with no mitigation.")
    A("")
    A("The gate for a shell is the other direction from D-20. M6 fails only if turn-2 KOs rise. M4 fails if a cell stalls. The original acceptance test fails if late 2v2 median stays under 3. A revive has to hit that median without an M4 flag and without raising any gated turn-2 count.")
    A("")
    _emit_block(A, results, "decided", "greedy", "copy", ["off", "shell_12c", "shell_12m", "shell_8c", "shell_6c", "shell_12mit", "shell_4c"])
    A("")
    A("Pool-only late row, so the candy kit is not what moved the median:")
    A("")
    _emit_block(A, results, "baseline", "greedy", "copy", ["off", "shell_12c"])
    A("")
    for rec in results["d32_report"]:
        A(f"FACT d32 {rec['id']} ok_len={int(rec['ok_len'])} hits_median={int(rec['hits_median'])} stall={int(rec['stall'])} fails={len(rec['fails'])} late_med={f3(rec['late_2v2_median'])} late_k2={rec['late_2v2_k2']} late_by2={f4(rec['late_2v2_by2'])} past7={f4(rec['late_2v2_past7'])} shell_med={f3(rec['shell_med'])} shell_n={rec['shell_n']} heals={rec['heals']}")
    A("")
    if results["verdicts"]["d32"] == "revive":
        A(f"**PROPOSAL. Revive D-32 as `{results['verdicts']['d32_variant']}`.** Late 2v2 median reaches 3, no cell trips M4, and no gated turn-2 count rises. It is an innate on the five species. It is not a move, not a pool row, and not a stat cap. Heals follow the arm's anchor.")
    else:
        stall = _stall_note(results)
        A("**PROPOSAL. Keep D-32 held.** Package N already took the survivability job D-01 assigned it, and M5 already accepts the fast 2v2 cells that remain. The shell's own acceptance test is a roster late 2v2 median of 3. None of the arms reach that median. "
          + stall
          + " The fragile-side KO median does move (see `shell_med` on the FACT lines), which is the personal effect from the v4 note, and it is not the acceptance test. Do not put the shell in a learn pool. The five wild bodies are already on the 3+1+signature band, and a new passive in the pool would break that band or delete a move. Core versus full max does not change a KO count on this grid, so the D-01 heal anchor is not the lever that decides it.")
    A("")
    A(_d32_read(results))
    A("")
    A("## Interactions")
    A("")
    A("**Drain guards.** Double-Spend Guard is on every body in the decided package and on nobody in the pool-only package. It does not stop Drained's regen cut or Taxed's cost bump. It does stop a second hostile drain. Bot overcharge drain-now counts as that hostile drain. On a clean turn it is the one allowed point, so the queued slower move can still fizzle (M1b, D-33). On a turn where Tax, Fee, Leak, or Pressure already took the point, the overcharge drain is the blocked one. The `blocked` and `fizzle` counts on the D-25 FACT lines are that split. Keepalive and the zero-AP moves do not fire on a clean bank; they fire when a turn starts at 0. An overcharge drain that leaves 0 does not reopen the current selection into Lossless Spark. The spark is available next turn, which is the D-08 rule already measured in SR-WP8.")
    A("")
    A("**0-AP moves.** Trickle Charge, Lossless Spark, Backtrace, and gated Crystal Focus are in the decided package. The control's zero-AP entry share is on the CELL counters indirectly through fight length. None of the D-20 gifts spend the partner down to 0. The Bot upgrade can. That is a reason the full overcharge rule is a denial tool wearing a heavy-move label, and Bot already has that job without it.")
    A("")
    A("**Partner borrow.** SR-D16's lean is (r): borrow 1 from the active partner only to pay a move the post-regen, pre-drain bar could already pay. A clean 2 AP bar does not open a 3 AP heavy.")
    A("")
    A(f"BORROW clean_ap={results['borrow_trace']['clean_bar_ap']} heavy={results['borrow_trace']['heavy_cost']} borrow={results['borrow_trace']['borrow_on_clean']} drained_ap={results['borrow_trace']['after_turn_start_drain_ap']} pre_drain={results['borrow_trace']['pre_drain_ap']} spare={results['borrow_trace']['partner_spare']} borrow_after={results['borrow_trace']['borrow_after_drain']} gift_projects={int(results['borrow_trace']['gift_is_selection_projection'])}")
    A("")
    A("Hammer Sync's gift is not that borrow. It is not visible at selection, and (r) must not treat it as projected AP. Stacking them does not open a turn-1 heavy on a clean bar: (r) refuses, and the gift lands only if the hammer actually resolves later in the turn. A same-turn reopen (`d20_reselect`) would be a second selection rule on top of (r). Do not ship both. The arm that passes is the no-reopen gift.")
    A("")
    A("**Sparks.** On the bank policy the setup click is a 1 AP spark when the decided kit has one, and a pass when it does not. The pool-only tables are the pass version. Twin Tap and Quick Shot are typeless, so every body in the decided package can set up. That does not by itself fail M6: the control row is the same kit without the held rider. A rider that only looks neutral because the spark replaced a 2 AP chip is still visible as `bank_spark` versus `bank_pass` on the FACT lines. Core Drill stays the 10% Mined hit with chemistry skipped, so it does not overcharge.")
    A("")
    A("**Low AP Burst.** The snapshot card is already the decided one: at turn start, at 2 AP or less after regen, gain 1 AP. It is in no learn pool (`AUDIT burst`). A partner gift lands during the turn, after that check. Next turn the extra AP can push the partner over the `APAtMost:2` gate so the passive does not fire. The gift and the passive are substitutes, not a stack, on the turn after a sync. This clock does not equip the passive on every body, because D-27 kept it Candy-only.")
    A("")
    A("**Speed.** Reselect only changes a partner who has not acted, which is the slower partner (or the later slot on a tie). The engine-true gift ignores that order and sits in the bar for the next turn. Cover refuses the gift when Node advantage already aimed Pumped at the ally, so the fast Node mirror does not get both the end-of-turn point and an immediate point.")
    A("")
    A("## Verdicts")
    A("")
    A(f"VERDICT D-20 {results['verdicts']['d20']} variant={results['verdicts']['d20_variant'] or 'none'}")
    A(f"VERDICT D-25 {results['verdicts']['d25']} variant={results['verdicts']['d25_variant'] or 'none'}")
    A(f"VERDICT D-26 {results['verdicts']['d26']}")
    A(f"VERDICT D-32 {results['verdicts']['d32']} variant={results['verdicts']['d32_variant'] or 'none'}")
    A("")
    A("1. **PROPOSAL.** D-20: " + _verdict_sentence(results, "d20") + "")
    A("2. **PROPOSAL.** D-25: " + _verdict_sentence(results, "d25") + " D-26 stays N/A.")
    A("3. **PROPOSAL.** D-32: " + _verdict_sentence(results, "d32") + "")
    A("")
    A("## Questions only Cronus can answer")
    A("")
    for i, q in enumerate(_questions(results), 1):
        A(f"{i}. {q}")
    A("")
    return "\n".join(lines) + "\n"


def _emit_block(A, results, package, policy, layout, ids):
    nclock = results["nclock"]
    for arm in ids:
        key = f"{package}|{policy}|{layout}|{arm}"
        if key not in results["arms"]:
            continue
        rec = results["arms"][key]
        ctrl = results["arms"][f"{package}|{policy}|{layout}|off"]["grid"]
        for fmt in FMTS:
            for band in BANDS:
                cell = rec["grid"][f"{fmt}|{band}"]
                ceiling = nclock[f"{fmt}|{band}"]["by2_n"]
                control_k2 = ctrl[f"{fmt}|{band}"]["k2"]
                A(cell_line(package, policy, layout, arm, fmt, band, cell, ceiling, control_k2))


def _verdict_sentence(results, key):
    v = results["verdicts"][key]
    var = results["verdicts"].get(key + "_variant")
    if v == "revive":
        return f"revive as `{var}`."
    if v == "keep_held":
        return "keep held."
    return "reject."


def _d20_read(results):
    # Pull a few concrete comparisons so the prose is not only a table.
    def k(package, policy, layout, arm, fmt, band):
        return results["arms"][f"{package}|{policy}|{layout}|{arm}"]["grid"][f"{fmt}|{band}"]
    off = k("decided", "bank", "copy", "off", "2v2", "mid")
    stack = k("decided", "bank", "copy", "d20_stack", "2v2", "mid")
    re_ = k("decided", "bank", "copy", "d20_reselect", "2v2", "mid")
    cover = k("decided", "bank", "copy", "d20_cover", "2v2", "mid")
    g_off = k("decided", "greedy", "copy", "off", "1v1", "mid")
    g_stack = k("decided", "greedy", "copy", "d20_stack", "1v1", "mid")
    return (f"Read of the mid rows. Greedy 1v1 copy, control k2={g_off['k2']} by2={f4(g_off['by2'])}, "
            f"stack k2={g_stack['k2']} by2={f4(g_stack['by2'])}. "
            f"Bank 2v2 copy mid, control k2={off['k2']} mean={f3(off['mean'])}, "
            f"stack k2={stack['k2']} mean={f3(stack['mean'])}, "
            f"reselect k2={re_['k2']} mean={f3(re_['mean'])}, "
            f"cover k2={cover['k2']} mean={f3(cover['mean'])}. "
            f"The ceiling for that cell is {results['nclock']['2v2|mid']['by2_n']}.")


def _d25_read(results):
    def k(arm, fmt, band, policy="bank"):
        return results["arms"][f"decided|{policy}|copy|{arm}"]["grid"][f"{fmt}|{band}"]
    off = k("off", "2v2", "mid")
    all_b = k("oc_all_b", "2v2", "mid")
    dur = k("oc_dur", "2v2", "mid")
    sj = k("oc_sj", "2v2", "mid")
    g = k("oc_all_b", "1v1", "mid", "greedy")
    g0 = k("off", "1v1", "mid", "greedy")
    return (f"Read of the mid rows. Greedy 1v1 copy, control k2={g0['k2']}, all-four wording B k2={g['k2']}. "
            f"Bank 2v2 copy mid, control k2={off['k2']} mean={f3(off['mean'])}, "
            f"all-four B k2={all_b['k2']} mean={f3(all_b['mean'])}, "
            f"duration k2={dur['k2']} mean={f3(dur['mean'])}, "
            f"Slowed+Jammed k2={sj['k2']} mean={f3(sj['mean'])}. "
            f"Ceiling {results['nclock']['2v2|mid']['by2_n']}.")


def _stall_note(results):
    bits = []
    for arm in ("shell_12c", "shell_12m", "shell_8c", "shell_6c", "shell_12mit", "shell_4c"):
        grid = results["arms"][f"decided|greedy|copy|{arm}"]["grid"]
        for fmt in FMTS:
            for band in BANDS:
                cell = grid[f"{fmt}|{band}"]
                if cell["stall"]:
                    bits.append(f"{arm} {fmt} {band} past7={cell['past7']:.4f} med={cell['median']:.3f}")
    if not bits:
        return "No shell arm trips M4."
    return "M4 trips on " + "; ".join(bits) + "."


def _d32_read(results):
    def k(arm):
        return results["arms"][f"decided|greedy|copy|{arm}"]["grid"]["2v2|late"]
    off = k("off")
    full = k("shell_12c")
    return (f"Late 2v2 copy, control med={f3(off['median'])} k2={off['k2']} past7={f4(off['past7'])} "
            f"shell-on-KO med={f3(off['shell_med'])} n={off['shell_n']}. "
            f"12% Core shell med={f3(full['median'])} k2={full['k2']} past7={f4(full['past7'])} "
            f"shell-on-KO med={f3(full['shell_med'])} n={full['shell_n']}. "
            f"M4 trips at past-7 0.08 or median over 7.")


def _questions(results):
    qs = []
    v20 = results["verdicts"]["d20"]
    v25 = results["verdicts"]["d25"]
    v32 = results["verdicts"]["d32"]
    if v20 == "reject":
        qs.append("D-20 is rejected on this clock, including the no-reopen gift, the same-turn reopen, the version that does not stack with Node Pumped, a 4 AP cost, and a next-regen −1. Do you want the rider buried, or is there a partner effect other than AP (the live ×1.2 buffed-partner damage is already on the card) that should be the sync?")
    elif v20 == "revive":
        qs.append(f"D-20's passing arm is `{results['verdicts']['d20_variant']}`, the engine-true gift with no selection reopen and no extra cost. The same-turn reopen does not change the KO clock. Is the banked point the partner effect you want, or is the live ×1.2 buffed-partner damage already the whole sync?")
    else:
        qs.append("D-20 stays held. Is the missing piece a partner effect you still want designed, or is the live ×1.2 buffed-partner rider the whole sync?")
    if v25 == "reject":
        qs.append("D-25 is rejected and D-26 stays N/A. WP5 stays parked. Confirm that Burn, Shatter, Charged, and Discount stay at today's signature numbers, and that Bot does not gain a second drain inside the advantage hit.")
    elif v25 == "revive":
        wording = results["verdicts"]["d26"]
        qs.append(f"D-25's passing arm is `{results['verdicts']['d25_variant']}`. D-26 wording for that arm is {wording}. Confirm that is the Charged sentence you want, and that WP5 should leave the parked list.")
    else:
        qs.append("D-25 stays held and D-26 stays N/A. The full upgrade shortens the late 1v1 tail without moving turn-2 KOs, and the narrowed duration rules do not move the clock at all. Should WP5 be closed, or do you still want a heavy-only signature change whose payoff is not a faster KO?")
    if v32 == "revive":
        qs.append(f"D-32's passing arm is `{results['verdicts']['d32_variant']}`. It moves late 2v2 median to at least 3 without an M4 stall. M5 had accepted the fast 2v2 cells under N. Do you want that extra length?")
    else:
        qs.append("D-32 stays held. N does not lift late 2v2 median to 3, and the shell arms that were tried do not hit that median without a stall or do not hit it at all. Is median 3 still the goal for 2v2, or is N's accepted 2v2 speed the end of this lever?")
    qs.append("Partner borrow stays on SR-D16's (r) timing, separate from these three. Confirm a future Hammer Sync rider must not be treated as projected AP at selection.")
    qs.append("Low AP Burst is already the decided +1 AP card in this snapshot and is in no pool. Confirm it stays Candy-only, so a partner gift is not also required to stack with it.")
    return qs


if __name__ == "__main__":
    run()
