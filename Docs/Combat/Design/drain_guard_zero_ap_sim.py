#!/usr/bin/env python3
"""Drain-guard / zero-AP fight clock for the 2026-11-03 Chainbound snapshot.

Reuses the package-N body and expected-damage hit from the snapshot's
hp_no_caps_sim / passives_statuses_v4_sim. Does not modify the snapshot.

HP package N stays on for every arm (half taper, 3% HP picks, Core HP,
DUR retier). DUR is off on the C0 / C2 / late builds, matching the
published M6 grid.

This clock adds the parts that grid left out: one action per active,
speed order with a priority block, +2 AP regen, hostile drains, recharge,
and the proposal kits. Damage is still expected damage (roll 0.925, no
crit, STAB off). A fight ends on the first KO, same rule as that grid.
"""
from __future__ import annotations

import math
import os
import sys
from collections import Counter

SNAP = os.environ.get("CB_SNAP", "/tmp/chainbound_snapshot")
os.environ["CB_SNAP"] = SNAP
sys.path.insert(0, os.path.join(SNAP, "Docs/Combat/Design"))

import hp_no_caps_sim as hp  # noqa: E402
import passives_statuses_v4_sim as m  # noqa: E402

TURN_CAP = m.TURN_CAP
TRACE = None


def tlog(msg):
    if TRACE is not None:
        TRACE.append(msg)
BAND_BUILD = {"early": "C0", "mid": "C2", "late": "late"}
PUBLISHED_BY2 = {
    ("1v1", "early"): 0.382,
    ("1v1", "mid"): 0.331,
    ("1v1", "late"): 0.191,
    ("2v2", "early"): 0.882,
    ("2v2", "mid"): 0.853,
    ("2v2", "late"): 0.743,
}

# Hostile-drain tools that already exist in the snapshot.
DRAIN_IDS = {
    "memory_leak", "transaction_tax", "ember_wall", "fee_collector",
    "automated_pressure", "packet_skim", "ap_siphon", "mev_extract", "ap_drain",
}
# PROPOSAL tools. baseline_jab / lean_hit / rapid_strike are already live.
ANTI_IDS = {
    "double_spend_guard", "ledger_floor", "cold_wallet", "script_cap",
    "escrow_seal", "keepalive", "lossless_spark", "trickle_charge",
    "backtrace", "crystal_focus", "fume_refund", "reboot_ping",
    "packed_shot", "ember_flick", "splinter_shot", "stake_tap",
    "quick_shot", "twin_tap", "core_drill", "ore_tap", "toll_flick", "glitch_tap",
}

RARITY_RANK = {"Common": 0, "Uncommon": 1, "Rare": 2, "Epic": 3, "Legendary": 4, "Mythic": 5}


def move_dict(**kw):
    row = {
        "id": kw["id"],
        "type": kw.get("type", 0),
        "melee": kw.get("melee", True),
        "power": kw.get("power", 0),
        "ap": kw.get("ap", 1),
        "acc": kw.get("acc", 95),
        "hits": kw.get("hits", 1),
        "spread": kw.get("spread", False),
        "recharge": kw.get("recharge", 0),
        "hp_cost": 0.0,
        "stages": list(kw.get("stages") or []),
        "statuses": list(kw.get("statuses") or []),
        "prior": kw.get("prior", False),
        "pct": kw.get("pct", 0.0),
        "no_chem": kw.get("no_chem", False),
        "gate": kw.get("gate", False),
    }
    return row


def spark(mid, type_name, power, melee, rarity_note, hits=1, pct=0.0, prior=False, acc=95):
    return move_dict(
        id=mid,
        type=m.TYPE_ID[type_name] if type_name != "None" else 0,
        melee=melee,
        power=power,
        ap=1,
        acc=acc,
        hits=hits,
        prior=prior,
        pct=pct,
        no_chem=bool(pct),
    )


# PROPOSAL numbers. Typed commons sit on the ember_flick line (17).
# Typeless commons sit on Quick Jab (16). Uncommon typed stays at 19
# in the uncapped package and drops to 16 in the costed package.
def spark_roster(uncapped):
    uncommon = 19 if uncapped else 16
    common = 17 if uncapped else 16
    drill = 0.10 if uncapped else 0.08
    return {
        "packed_shot": spark("packed_shot", "Compressed", uncommon, False, "U"),
        "ember_flick": spark("ember_flick", "Burned", common, False, "C"),
        "splinter_shot": spark("splinter_shot", "Shard", uncommon, False, "U"),
        "stake_tap": spark("stake_tap", "Staked", common, True, "C"),
        "quick_shot": spark("quick_shot", "None", 16, False, "C"),
        "twin_tap": spark("twin_tap", "None", 8, True, "C", hits=2),
        "core_drill": spark("core_drill", "Mined", 0, True, "E", pct=drill),
        "ore_tap": spark("ore_tap", "Mined", common, True, "C"),
        "toll_flick": spark("toll_flick", "Gas", common, False, "C"),
        "glitch_tap": spark("glitch_tap", "Glitched", common, True, "C"),
    }


ZERO_MOVES = {
    "lossless_spark": move_dict(
        id="lossless_spark", type=m.TYPE_ID["Compressed"], melee=True,
        power=32, ap=0, acc=95, gate=True),
    "trickle_charge": move_dict(
        id="trickle_charge", type=m.TYPE_ID["Bot"], melee=False,
        power=0, ap=0, acc=0, gate=True),
    "backtrace": move_dict(
        id="backtrace", type=m.TYPE_ID["Encrypted"], melee=False,
        power=0, ap=0, acc=0, gate=True),
    "crystal_focus": move_dict(
        id="crystal_focus", type=m.TYPE_ID["Frozen"], melee=False,
        power=0, ap=0, acc=0, gate=True),
    "fume_refund": move_dict(
        id="fume_refund", type=m.TYPE_ID["Gas"], melee=False,
        power=0, ap=0, acc=0, gate=True),
    "reboot_ping": move_dict(
        id="reboot_ping", type=m.TYPE_ID["Bot"], melee=False,
        power=14, ap=0, acc=95, prior=True, gate=True),
}

# Pool replacements. Same rarity band as the move they replace.
# core_drill is NOT in this list: Minefolk can legally hold it as the
# one step-up (Epic on a Rare body, under a Legendary signature) but
# that is a separate package because it pulls baseline_shot.
POOL_SWAPS = {
    "cinislug": ("baseline_shot", "ember_flick"),
    "deghoul": ("baseline_striker", "toll_flick"),
    "balloom": ("baseline_slam", "toll_flick"),
    "kreechank": ("baseline_striker", "glitch_tap"),
    "rattlestake": ("baseline_thrust", "stake_tap"),
    "marrowhead": ("baseline_snipe", "splinter_shot"),
    "kodiax": ("baseline_slam", "ore_tap"),
    "hopoch": ("baseline_striker", "stake_tap"),
    "minefolk": ("baseline_shot", "ore_tap"),
}
POOL_DRILL = {"minefolk": ("baseline_shot", "core_drill")}


def round_half_up(x):
    return int(math.floor(float(x) + 0.5))


def prepare_world():
    species = m.load_species()
    for sp in species.values():
        sp["hp"] = sp.get("raw_hp", sp["hp"])
    moves = m.load_moves()
    pools = {}
    flags = {}
    path = os.path.join(SNAP, "Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    import csv
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            sid = (row.get("SpeciesId") or "").strip()
            if not sid or sid.startswith("#"):
                continue
            ids = []
            for col in ("LearnableMoves", "ExclusiveMoves", "FlagshipMove"):
                for part in (row.get(col) or "").split("|"):
                    part = part.strip()
                    if part and part not in ids:
                        ids.append(part)
            pools[sid] = ids
            flags[sid] = (row.get("FlagshipMove") or "").strip()
    cells = m.load_matrix()
    kits = build_kits(species, moves, pools, flags)
    playable = [kits[s] for s in sorted(kits)]
    hps = sorted(k["sp"]["hp"] for k in playable)
    hp.CTX["lo"], hp.CTX["hi"] = hps[0], hps[-1]
    hp.CTX["opt"] = "N"
    return {
        "species": species,
        "moves": moves,
        "pools": pools,
        "flags": flags,
        "cells": cells,
        "kits": {k["sp"]["id"]: k for k in playable},
        "playable": playable,
        "lo": hps[0],
        "hi": hps[-1],
    }


def attack_from_row(row):
    power = int(float(row["Power"] or 0))
    cat = row["Category"]
    if cat not in ("DamagingMelee", "DamagingRanged") or power <= 0:
        return None
    return move_dict(
        id=row["MoveId"],
        type=m.TYPE_ID.get(row["BaseType"], 0),
        melee=cat == "DamagingMelee",
        power=power,
        ap=int(float(row["APCost"] or 0)),
        acc=int(float(row["Accuracy"] or 0)),
        hits=(float(row["HitMin"] or 1) + float(row["HitMax"] or 1)) / 2.0,
        spread=row["Targeting"] in ("AllEnemies", "Field"),
        recharge=int(float(row["RechargeTurns"] or 0)),
        stages=m.parse_stages(row.get("StageChanges") or ""),
        statuses=m.parse_statuses(row.get("StatusEffects") or ""),
        prior="PRIOR" in (row.get("Tags") or ""),
    )


def build_kits(species, moves, pools, flags):
    kits = {}
    for sid, sp in species.items():
        if sp["hp"] <= 0 or sid in ("cofi_lootwak", "ghost"):
            continue
        attacks = []
        passives = []
        utils = {}
        for mid in pools.get(sid, []):
            row = moves.get(mid)
            if not row:
                continue
            if row["Category"] == "Passive":
                passives.append(mid)
                continue
            atk = attack_from_row(row)
            if atk:
                attacks.append(atk)
            if mid in ("memory_leak", "transaction_tax", "ember_wall", "packet_skim"):
                utils[mid] = {
                    "id": mid,
                    "ap": int(float(row["APCost"] or 0)),
                    "recharge": int(float(row["RechargeTurns"] or 0)),
                    "prior": "PRIOR" in (row.get("Tags") or ""),
                }
        kits[sid] = {
            "sp": sp,
            "attacks": attacks,
            "passives": passives,
            "guard": None,
            "utils": utils,
            "zeros": [],
            "flagship": flags.get(sid, ""),
        }
    return kits


def clone_kit(kit):
    return {
        "sp": kit["sp"],
        "attacks": [dict(mv) for mv in kit["attacks"]],
        "passives": list(kit["passives"]),
        "guard": kit["guard"],
        "utils": {k: dict(v) for k, v in kit["utils"].items()},
        "zeros": [dict(mv) for mv in kit["zeros"]],
        "flagship": kit["flagship"],
    }


def clone_playable(playable):
    return [clone_kit(k) for k in playable]


def type_ok(sp, type_name):
    if type_name in ("None", 0):
        return True
    tid = type_name if isinstance(type_name, int) else m.TYPE_ID[type_name]
    if sp["type"] == tid or sp["type"] == m.TYPE_ID["Meme"]:
        return True
    return False


def add_passive(kit, pid):
    if pid in kit["passives"]:
        return True
    if len(kit["passives"]) >= 2:
        drop = None
        for cur in kit["passives"]:
            if cur != kit["flagship"]:
                drop = cur
                break
        if drop is None:
            return False
        kit["passives"].remove(drop)
    kit["passives"].append(pid)
    return True


def add_attack(kit, mv):
    if any(a["id"] == mv["id"] for a in kit["attacks"]):
        return
    kit["attacks"].append(dict(mv))


def add_zero(kit, mv):
    if any(z["id"] == mv["id"] for z in kit["zeros"]):
        return
    if not type_ok(kit["sp"], mv["type"]):
        return
    kit["zeros"].append(dict(mv))


def has_one_ap_hit(kit):
    return any(a["ap"] == 1 and (a["power"] > 0 or a.get("pct")) for a in kit["attacks"])


def apply_package(playable, name):
    """Return a new kit list for a named package. PROPOSAL kits are marked in the doc."""
    kits = clone_playable(playable)
    roster = spark_roster(uncapped=not name.endswith("_cost") and "cost" not in name)
    # sparks_cost and decided_cost use the cheaper roster. pool uses uncapped
    # commons so the band comparison is about placement, not a quiet nerf.
    if name in ("sparks_cost", "decided_cost"):
        roster = spark_roster(False)
    else:
        roster = spark_roster(True)

    def everyone_passive(pid):
        for kit in kits:
            add_passive(kit, pid)

    def typed_sparks(allow_typeless_always):
        for kit in kits:
            et = kit["sp"]["type"]
            for mv in roster.values():
                if mv["id"] in ("ore_tap", "toll_flick", "glitch_tap"):
                    continue
                if mv["type"] == 0:
                    if allow_typeless_always or not has_one_ap_hit(kit):
                        add_attack(kit, mv)
                elif mv["type"] == et or et == m.TYPE_ID["Meme"]:
                    add_attack(kit, mv)

    def zeros(extra):
        for kit in kits:
            for mid in ("lossless_spark", "trickle_charge", "backtrace", "crystal_focus"):
                add_zero(kit, ZERO_MOVES[mid])
            if extra:
                add_zero(kit, ZERO_MOVES["fume_refund"])
                add_zero(kit, ZERO_MOVES["reboot_ping"])

    def pool_swaps(table):
        by_id = {k["sp"]["id"]: k for k in kits}
        for sid, (drop, add) in table.items():
            kit = by_id[sid]
            kit["attacks"] = [a for a in kit["attacks"] if a["id"] != drop]
            add_attack(kit, roster[add])

    def denial():
        by_id = {k["sp"]["id"]: k for k in kits}
        for sid in ("deghoul", "balloom"):
            add_passive(by_id[sid], "fee_collector")
        kit = by_id["kitsauto"]
        add_passive(kit, "automated_pressure")
        kit["utils"]["packet_skim"] = {"id": "packet_skim", "ap": 1, "recharge": 0, "prior": False}

    def keepalive():
        for kit in kits:
            if kit["sp"]["type"] == m.TYPE_ID["Node"]:
                kit["utils"]["keepalive"] = {"id": "keepalive", "ap": 1, "recharge": 0, "prior": False}

    def escrow():
        for kit in kits:
            if kit["sp"]["type"] == m.TYPE_ID["Bot"]:
                kit["utils"]["escrow_seal"] = {"id": "escrow_seal", "ap": 1, "recharge": 0, "prior": False}

    def script_cap():
        for kit in kits:
            if kit["sp"]["type"] == m.TYPE_ID["Bot"]:
                add_passive(kit, "script_cap")

    if name == "baseline":
        pass
    elif name == "dsg":
        everyone_passive("double_spend_guard")
    elif name == "ledger2":
        everyone_passive("ledger_floor")
    elif name == "cold":
        everyone_passive("cold_wallet")
    elif name == "script_cap":
        script_cap()
    elif name == "escrow":
        escrow()
    elif name == "keepalive":
        keepalive()
    elif name == "zero":
        zeros(False)
    elif name == "zero_plus":
        zeros(True)
    elif name == "sparks":
        typed_sparks(True)
    elif name == "sparks_cost":
        typed_sparks(False)
    elif name == "pool":
        pool_swaps(POOL_SWAPS)
    elif name == "pool_drill":
        # Minefolk only: baseline_shot (Common typeless) -> core_drill (Epic).
        # Not combined with ore_tap. The band check is separate.
        pool_swaps(POOL_DRILL)
    elif name == "decided":
        everyone_passive("double_spend_guard")
        zeros(False)
        typed_sparks(True)
        keepalive()
    elif name == "decided_cost":
        everyone_passive("double_spend_guard")
        zeros(False)
        typed_sparks(False)
        keepalive()
    elif name == "denial":
        denial()
    elif name == "denial_counter":
        denial()
        everyone_passive("double_spend_guard")
        zeros(False)
        typed_sparks(True)
        keepalive()
    else:
        raise SystemExit(f"unknown package {name}")
    return kits


def archetype(kit):
    ids = set(kit["passives"])
    ids.update(a["id"] for a in kit["attacks"])
    ids.update(kit["utils"])
    ids.update(z["id"] for z in kit["zeros"])
    drain = bool(ids & DRAIN_IDS)
    anti = bool(ids & ANTI_IDS)
    if drain and anti:
        return "mixed"
    if drain:
        return "drain"
    if anti:
        return "anti"
    return "neutral"


def allowance_of(passives):
    if "cold_wallet" in passives:
        return 0
    if "double_spend_guard" in passives or "script_cap" in passives:
        return 1
    if "ledger_floor" in passives:
        return 2
    return None


def regen_base_of(passives):
    return 1 if "cold_wallet" in passives else 2


ORIG_RAW = m.raw_hit


def raw_hit(att, dfn, move, cells, mode, soften):
    dmg, rel = ORIG_RAW(att, dfn, move, cells, mode, soften)
    if move.get("melee") and getattr(dfn, "wall_left", 0) > 0:
        dmg *= 1.0 - dfn.wall_pct
    return dmg, rel


m.raw_hit = raw_hit


def hostile_drain(unit, amount, stats, source):
    if unit is None or not unit.alive or amount <= 0:
        return 0
    amount = int(amount)
    allowed = amount
    if unit.allowance is not None:
        allowed = min(amount, max(0, unit.allowance - unit.drain_taken))
        blocked = amount - allowed
        if blocked > 0:
            stats["guard_blocked_ap"] += blocked
            stats["guard_block_events"] += 1
    taken = min(int(unit.ap), allowed)
    unit.ap -= taken
    unit.drain_taken += taken
    if taken:
        stats["drained_ap"] += taken
        stats[f"drain_{source}"] += taken
    return taken


def living(group):
    return [u for u in group if u.alive]


def prepare_units(kit, team, copies):
    units = [m.Unit(kit, "mid", "live", hp.CTX["lo"], hp.CTX["hi"], team, s) for s in range(copies)]
    for u in units:
        u.utils = kit["utils"]
        u.zeros = kit["zeros"]
        u.allowance = allowance_of(kit["passives"])
        u.regen_base = regen_base_of(kit["passives"])
        u.fee = "fee_collector" in kit["passives"]
        u.pressure = "automated_pressure" in kit["passives"]
        u.leaks = []
        u.drain_taken = 0
        u.started_zero = False
        u.zero_run = 0
        u.trickle = False
        u.ka_immune = False
        u.escrow_left = 0
        u.wall_left = 0
        u.wall_pct = 0.0
        u.wall_ember = False
        u.wall_until = -1
        u.kit_flagship = kit["flagship"]
    return units


def turn_start(a, b, stats, turn):
    units = living(a) + living(b)
    for u in units:
        u.drain_taken = 0
        u.started_zero = False
        u.dealt = False
        u.took = False
        u.pressured = False
        if u.escrow_left > 0 and u.allowance is None:
            u.allowance = 1
            u.escrow_temp = True
        else:
            u.escrow_temp = False
    for team_units in (a, b):
        for u in sorted(living(team_units), key=lambda x: x.slot):
            cut = 1 if (u.has("Drained") or u.has("MEVExtracted")) else 0
            if u.ka_immune:
                cut = 0
                u.ka_immune = False
            gain = max(0, u.regen_base - cut)
            if u.trickle:
                gain += 1
                u.trickle = False
                stats["trickle_regen"] += 1
            if u.has("ThreadLock"):
                gain = 0
            u.ap = min(m.AP_CAP, u.ap + gain)
            u.ledger_used = False
    for team_units in (a, b):
        for u in sorted(living(team_units), key=lambda x: x.slot):
            while u.leaks:
                hostile_drain(u, u.leaks.pop(0), stats, "memory_leak")
                stats["leak_lands"] += 1
            if "low_ap_burst" in u.passives and u.ap <= 2:
                u.ap = min(m.AP_CAP, u.ap + 1)
                stats["low_ap_burst"] += 1
    for team_units, foes in ((a, b), (b, a)):
        for holder in sorted(living(team_units), key=lambda x: x.slot):
            if not holder.fee:
                continue
            opts = living(foes)
            if not opts:
                continue
            target = max(opts, key=lambda f: (f.ap, f.speed(), -f.slot))
            if target.ap > holder.ap:
                hostile_drain(target, 1, stats, "fee_collector")
                stats["fee"] += 1
    for u in living(a) + living(b):
        stats["entries"] += 1
        if u.ap == 0:
            u.started_zero = True
            u.zero_run += 1
            stats["zero_starts"] += 1
            stats["max_zero_run"] = max(stats["max_zero_run"], u.zero_run)
        else:
            u.zero_run = 0
        if not affordable_hit(u):
            stats["starved"] += 1
        tlog(f"T{turn} start {u.sid}#{u.slot} ap={u.ap} zero={int(u.started_zero)} hp={u.hp:.0f}")


def affordable_hit(u):
    for mv in u.attacks:
        if mv.get("power", 0) <= 0 and not mv.get("pct"):
            continue
        if u.cd.get(mv["id"], 0) > 0:
            continue
        if m.move_cost(u, mv, "current") <= u.ap:
            return True
    for mv in u.zeros:
        if mv.get("power", 0) > 0 or mv.get("pct"):
            return True
    return False


def lethal(u, foes, cells):
    kind, move = m.choose(u, foes, cells, "current", False, 1, False)
    if kind != "move" or move is None:
        return False
    foe = min(foes, key=lambda f: (f.hp, f.slot))
    primary, _ = m.preview(u, foes, move, cells, "current", False)
    return primary >= foe.hp - 0.51


def pct_score(u, foes, move):
    living_foes = [f for f in foes if f.alive]
    if not living_foes:
        return 0.0
    foe = min(living_foes, key=lambda f: (f.hp, f.slot))
    dealt = max(1, round_half_up(move["pct"] * foe.maxhp))
    return dealt * m.hit_chance(u, move)


def pick(u, foes, allies, cells, turn):
    if not foes:
        return {"kind": "pass"}
    if u.started_zero and u.zeros:
        damaging = [z for z in u.zeros if z.get("power", 0) > 0 or z.get("pct")]
        best_z = None
        best_s = -1.0
        for z in damaging:
            if z.get("pct"):
                score = pct_score(u, foes, z)
            else:
                score, _ = m.preview(u, foes, z, cells, "current", False)
            if score > best_s:
                best_s = score
                best_z = z
        normal_kind, normal = m.choose(u, foes, cells, "current", False, turn, False)
        normal_s = -1.0
        if normal_kind == "move" and normal is not None:
            normal_s, _ = m.preview(u, foes, normal, cells, "current", False)
        if best_z is not None and (normal is None or best_s >= normal_s):
            return {"kind": "zero", "move": best_z, "prior": best_z.get("prior", False)}
        if normal is None:
            for prefer in ("trickle_charge", "crystal_focus", "fume_refund", "backtrace"):
                for z in u.zeros:
                    if z["id"] == prefer:
                        if prefer == "fume_refund" and not u.has("Taxed"):
                            continue
                        if prefer == "crystal_focus" and u.hp > 0.85 * u.maxhp:
                            continue
                        return {"kind": "zero", "move": z, "prior": False}
    wall = u.utils.get("ember_wall")
    if wall and u.cd.get("ember_wall", 0) <= 0 and u.wall_left <= 0 and turn <= 2:
        if m.move_cost(u, {"ap": wall["ap"], "recharge": 0}, "current") <= u.ap and not lethal(u, foes, cells):
            return {"kind": "wall", "prior": True, "ap": wall["ap"]}
    leak = u.utils.get("memory_leak")
    if leak and u.cd.get("memory_leak", 0) <= 0 and not lethal(u, foes, cells):
        if m.move_cost(u, {"ap": leak["ap"], "recharge": 0}, "current") <= u.ap:
            if turn == 1 or any(f.ap >= 3 for f in foes):
                return {"kind": "leak", "prior": False, "ap": leak["ap"]}
    for uid in ("transaction_tax", "packet_skim"):
        tool = u.utils.get(uid)
        if not tool or u.cd.get(uid, 0) > 0:
            continue
        if lethal(u, foes, cells):
            continue
        if m.move_cost(u, {"ap": tool["ap"], "recharge": 0}, "current") > u.ap:
            continue
        if any(f.ap >= 2 for f in foes):
            return {"kind": "tax", "prior": False, "ap": tool["ap"], "id": uid}
    escrow = u.utils.get("escrow_seal")
    if escrow and u.escrow_left <= 0 and any(f.sid == "keyper" for f in foes):
        if u.ap >= 2 and not lethal(u, foes, cells):
            return {"kind": "escrow", "prior": False, "ap": 1}
    ka = u.utils.get("keepalive")
    if ka and u.ap >= 1:
        target = u if u.has("Drained") else None
        if target is None:
            for ally in allies:
                if ally.alive and ally.has("Drained") and not ally.ka_immune:
                    target = ally
                    break
        if target is not None and not lethal(u, foes, cells):
            kind, move = m.choose(u, foes, cells, "current", False, turn, False)
            score = 0.0
            if kind == "move" and move is not None:
                score, _ = m.preview(u, foes, move, cells, "current", False)
            if score < 18:
                return {"kind": "keepalive", "prior": False, "ap": 1, "target": target}
    # Percent hits are invisible to the power-based chooser.
    best_pct = None
    best_pct_s = -1.0
    for mv in u.attacks:
        if not mv.get("pct") or u.cd.get(mv["id"], 0) > 0:
            continue
        if m.move_cost(u, mv, "current") > u.ap:
            continue
        score = pct_score(u, foes, mv)
        if score > best_pct_s:
            best_pct_s = score
            best_pct = mv
    kind, move = m.choose(u, foes, cells, "current", False, turn, False)
    normal_s = -1.0
    if kind == "move" and move is not None:
        normal_s, _ = m.preview(u, foes, move, cells, "current", False)
    if best_pct is not None and best_pct_s > normal_s:
        return {"kind": "move", "move": best_pct, "prior": best_pct.get("prior", False)}
    if kind == "move" and move is not None:
        return {"kind": "move", "move": move, "prior": move.get("prior", False)}
    return {"kind": "pass"}


def pay(u, cost, stats):
    if cost > u.ap:
        stats["fizzle"] += 1
        return False
    u.ap -= cost
    if cost > 0 and u.has("Taxed"):
        u.expire("Taxed")
    u.dealt = True
    return True


def targets_of(att, foes, move):
    living_foes = [f for f in foes if f.alive]
    if not living_foes:
        return []
    if move.get("spread"):
        return living_foes
    return [min(living_foes, key=lambda f: (f.hp, f.slot))]


def note_pressure_and_wall(att, targets, move, stats, before_walls):
    for foe, had, ember, pct in before_walls:
        if not had or not move.get("melee"):
            continue
        foe.wall_left = 0
        if ember:
            hostile_drain(att, 1, stats, "ember_wall")
            stats["ember_retal"] += 1
    for foe in targets:
        if getattr(foe, "pressure", False) and not getattr(foe, "pressured", False):
            foe.pressured = True
            hostile_drain(att, 1, stats, "automated_pressure")
            stats["pressure"] += 1


def cast_damage(att, foes, ally, move, cells, stats, free=False):
    """free=True is a 0 AP gated move: Taxed does not raise the cost and is kept."""
    cost = 0 if free else m.move_cost(att, move, "current")
    if not free and cost > att.ap:
        stats["fizzle"] += 1
        return
    targets = targets_of(att, foes, move)
    before_walls = [(f, f.wall_left, f.wall_ember, f.wall_pct) for f in targets]
    ap_before = att.ap
    taxed = att.has("Taxed")
    if move.get("pct"):
        if not free:
            att.ap -= cost
            if cost > 0 and taxed:
                att.expire("Taxed")
        att.dealt = True
        chance = m.hit_chance(att, move)
        for foe in targets:
            survive = 1.0
            if move.get("melee") and foe.wall_left > 0:
                survive *= 1.0 - foe.wall_pct
            dealt = max(1, round_half_up(move["pct"] * foe.maxhp * survive))
            if not move.get("no_chem"):
                m.apply_signature(att, foe, ally, cells, move)
            foe.hp -= dealt * chance
            foe.took = True
            if foe.hp <= 0:
                foe.hp = 0
                foe.alive = False
    else:
        saved = move.get("recharge", 0)
        m.cast_move(att, foes, ally, move, cells, "current", False, True, chem_on=not move.get("no_chem"))
        if saved > 0:
            att.cd[move["id"]] = saved
        if free:
            att.ap = ap_before
            if taxed and not att.has("Taxed"):
                att.apply_status("Taxed", 1, True)
    note_pressure_and_wall(att, targets, move, stats, before_walls)
    stats[f"cast_{move['id']}"] += 1


def execute(u, act, foes, allies, cells, stats, turn):
    kind = act["kind"]
    tlog(f"  act {u.sid}#{u.slot} {kind} {act.get('id') or (act.get('move') or {}).get('id','')} ap={u.ap}")
    foes = [f for f in foes if f.alive]
    ally = next((a for a in allies if a.alive), None)
    if kind == "pass":
        stats["passes"] += 1
        if u.has("Taxed"):
            u.expire("Taxed")
            stats["rest_tax"] += 1
        # Most recent debuff, chemistry included. Drained is the one that matters here.
        if u.has("Drained"):
            u.expire("Drained")
            stats["rest_drained"] += 1
        return
    if kind == "wall":
        if not pay(u, m.move_cost(u, {"ap": act["ap"], "recharge": 0}, "current"), stats):
            return
        u.wall_left = 1
        u.wall_pct = 0.50
        u.wall_ember = True
        u.wall_until = turn + 1
        u.cd["ember_wall"] = 2
        stats["cast_ember_wall"] += 1
        return
    if kind == "leak":
        if not pay(u, m.move_cost(u, {"ap": act["ap"], "recharge": 0}, "current"), stats):
            return
        target = max(foes, key=lambda f: (f.ap, f.speed()))
        target.leaks.append(2)
        u.apply_status("LeakHaste", 1, True, "spd", 2)
        u.cd["memory_leak"] = 2
        stats["cast_memory_leak"] += 1
        # Pressure sees the target.
        if getattr(target, "pressure", False) and not getattr(target, "pressured", False):
            target.pressured = True
            hostile_drain(u, 1, stats, "automated_pressure")
            stats["pressure"] += 1
        return
    if kind == "tax":
        if not pay(u, m.move_cost(u, {"ap": act["ap"], "recharge": 0}, "current"), stats):
            return
        target = max(foes, key=lambda f: (f.ap, f.speed()))
        hostile_drain(target, 1, stats, act["id"])
        stats[f"cast_{act['id']}"] += 1
        if getattr(target, "pressure", False) and not getattr(target, "pressured", False):
            target.pressured = True
            hostile_drain(u, 1, stats, "automated_pressure")
            stats["pressure"] += 1
        return
    if kind == "escrow":
        if not pay(u, 1, stats):
            return
        u.escrow_left = 2
        if u.allowance is None:
            u.allowance = 1
            u.escrow_temp = True
        stats["cast_escrow_seal"] += 1
        return
    if kind == "keepalive":
        if not pay(u, 1, stats):
            return
        act["target"].ka_immune = True
        stats["cast_keepalive"] += 1
        return
    if kind == "zero":
        mv = act["move"]
        # 0 AP, ignores Taxed. Does not consume Taxed.
        u.dealt = True
        if u.started_zero:
            stats["zero_uptake"] += 1
        if mv.get("power", 0) > 0 or mv.get("pct"):
            cast_damage(u, foes, ally, mv, cells, stats, free=True)
            return
        stats[f"cast_{mv['id']}"] += 1
        if mv["id"] == "trickle_charge":
            u.trickle = True
            return
        if mv["id"] == "backtrace" and foes:
            target = max(foes, key=lambda f: (f.ap, f.speed()))
            hostile_drain(target, 1, stats, "backtrace")
            return
        if mv["id"] == "crystal_focus":
            heal = max(1, int(getattr(u, "core", u.maxhp) * 0.10))
            u.hp = min(u.maxhp, u.hp + heal)
            u.add_stage("spd", 1)
            stats["crystal_heal"] += heal
            return
        if mv["id"] == "fume_refund":
            if u.has("Taxed"):
                u.expire("Taxed")
            return
        return
    if kind == "move":
        cast_damage(u, foes, ally, act["move"], cells, stats)


def end_turn(a, b, stats, turn):
    for u in a + b:
        if not u.alive:
            continue
        if u.has("MEVExtracted"):
            hostile_drain(u, 1, stats, "mev_extract")
        if u.wall_left > 0 and turn >= u.wall_until:
            u.wall_left = 0
            u.wall_ember = False
        if u.escrow_left > 0:
            u.escrow_left -= 1
            if u.escrow_left <= 0 and getattr(u, "escrow_temp", False):
                u.allowance = allowance_of(u.passives)
                u.escrow_temp = False
        m.end_unit(u, "current")


def wiped(group):
    return any(not u.alive for u in group)


def fight(kit_a, kit_b, cells, copies, stats=None):
    if stats is None:
        stats = Counter()
    a = prepare_units(kit_a, 0, copies)
    b = prepare_units(kit_b, 1, copies)
    for turn in range(1, TURN_CAP + 1):
        turn_start(a, b, stats, turn)
        planned = []
        for u in living(a) + living(b):
            foes = b if u.team == 0 else a
            allies = [x for x in (a if u.team == 0 else b) if x is not u]
            act = pick(u, [f for f in foes if f.alive], allies, cells, turn)
            planned.append((u, act))
        planned.sort(key=lambda row: (
            0 if row[1].get("prior") else 1,
            -row[0].speed(),
            row[0].team,
            row[0].slot,
        ))
        for u, act in planned:
            if not u.alive:
                continue
            foes = b if u.team == 0 else a
            allies = [x for x in (a if u.team == 0 else b) if x is not u]
            if not living(foes) and act["kind"] not in ("pass", "keepalive", "escrow", "zero"):
                continue
            execute(u, act, foes, allies, cells, stats, turn)
            if wiped(a) or wiped(b):
                killer = 0 if wiped(b) and not wiped(a) else 1 if wiped(a) and not wiped(b) else u.team
                return turn, killer, stats
        end_turn(a, b, stats, turn)
        if wiped(a) or wiped(b):
            killer = 0 if wiped(b) and not wiped(a) else 1 if wiped(a) and not wiped(b) else None
            return turn, killer, stats
    return TURN_CAP + 1, None, stats


def n_clock(playable, cells):
    """The published package-N clock: m.fight, no scripted drains, no priority block."""
    out = {}
    lo, hi = hp.CTX["lo"], hp.CTX["hi"]
    for band, build in BAND_BUILD.items():
        hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            turns = []
            for ka, kb in hp.pairs(playable):
                turn, _killer, _first, _tie = m.fight(
                    ka, kb, "mid", "live", "signature", "current", cells, lo, hi, copies)
                turns.append(turn)
            k2 = sum(1 for t in turns if t <= 2)
            out[(fmt, band)] = {
                "n": len(turns),
                "by2": k2 / len(turns),
                "by2_n": k2,
                "mean": sum(turns) / len(turns),
                "median": sorted(turns)[len(turns) // 2],
            }
    return out


def run_package(playable, cells, name):
    kits = apply_package(playable, name)
    by_id = {k["sp"]["id"]: k for k in kits}
    arches = {sid: archetype(kit) for sid, kit in by_id.items()}
    grid = {}
    matchups = Counter()
    casts = Counter()
    for band, build in BAND_BUILD.items():
        hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            turns = []
            pair_rows = []
            stats = Counter()
            for ka0, kb0 in hp.pairs(playable):
                ka = by_id[ka0["sp"]["id"]]
                kb = by_id[kb0["sp"]["id"]]
                turn, killer, stats = fight(ka, kb, cells, copies, stats)
                turns.append(turn)
                aa, bb = arches[ka["sp"]["id"]], arches[kb["sp"]["id"]]
                matchups[(fmt, band, aa, bb, "n")] += 1
                if killer == 0:
                    matchups[(fmt, band, aa, bb, "w")] += 1
                pair_rows.append((ka["sp"]["id"], kb["sp"]["id"], turn, killer))
            k2 = sum(1 for t in turns if t <= 2)
            grid[(fmt, band)] = {
                "n": len(turns),
                "by2": k2 / len(turns),
                "by2_n": k2,
                "mean": sum(turns) / len(turns),
                "median": sorted(turns)[len(turns) // 2],
                "zero_starts": stats["zero_starts"],
                "entries": stats["entries"],
                "starved": stats["starved"],
                "fizzle": stats["fizzle"],
                "guard_blocked_ap": stats["guard_blocked_ap"],
                "drained_ap": stats["drained_ap"],
                "max_zero_run": stats["max_zero_run"],
                "passes": stats["passes"],
            }
            for key, val in stats.items():
                if key.startswith("cast_") or key.startswith("drain_"):
                    casts[(fmt, band, key)] += val
            grid[(fmt, band)]["pairs"] = pair_rows
    return {"name": name, "grid": grid, "arches": arches, "casts": casts, "matchups": matchups, "kits": by_id}


def summarize_delta(pkg, base):
    rows = []
    for key in pkg["grid"]:
        if key == "pairs":
            continue
        a = pkg["grid"][key]
        b = base["grid"][key]
        # paired mean on the same pair order
        pa = a["pairs"]
        pb = b["pairs"]
        deltas = [x[2] - y[2] for x, y in zip(pa, pb)]
        mean_delta = sum(deltas) / len(deltas)
        rows.append({
            "fmt": key[0],
            "band": key[1],
            "mean": a["mean"],
            "base_mean": b["mean"],
            "mean_delta": mean_delta,
            "by2": a["by2"],
            "base_by2": b["by2"],
            "by2_delta": a["by2"] - b["by2"],
            "median": a["median"],
            "zero_rate": a["zero_starts"] / a["entries"] if a["entries"] else 0.0,
            "starve_rate": a["starved"] / a["entries"] if a["entries"] else 0.0,
            "fizzle": a["fizzle"],
            "guard_blocked_ap": a["guard_blocked_ap"],
            "drained_ap": a["drained_ap"],
            "passes": a["passes"],
            "max_zero_run": a["max_zero_run"],
        })
    return rows


def matchup_table(pkg, fmt, band):
    """Win rate of the row archetype. wins / pairs, plus mean turns."""
    # Recompute from stored pairs and arches.
    arches = pkg["arches"]
    rows = pkg["grid"][(fmt, band)]["pairs"]
    bucket = {}
    for sa, sb, turn, killer in rows:
        key = (arches[sa], arches[sb])
        rec = bucket.setdefault(key, {"n": 0, "w": 0, "turns": 0})
        rec["n"] += 1
        rec["turns"] += turn
        if killer == 0:
            rec["w"] += 1
    out = []
    for key in sorted(bucket):
        rec = bucket[key]
        out.append({
            "a": key[0], "b": key[1], "n": rec["n"],
            "win_a": rec["w"] / rec["n"],
            "mean": rec["turns"] / rec["n"],
        })
    return out


def band_legal(world, swaps):
    """Return per-species band notes after the proposed swaps. Wild rule only."""
    moves = world["moves"]
    notes = []
    for sid, (drop, add) in swaps.items():
        sp = world["species"][sid]
        ids = list(world["pools"][sid])
        if drop not in ids:
            notes.append((sid, False, f"{drop} not in pool"))
            continue
        ids = [add if i == drop else i for i in ids]
        # added sparks are not in Moves.csv. Rank them here.
        proposed_rank = {
            "ember_flick": 0, "stake_tap": 0, "toll_flick": 0, "glitch_tap": 0,
            "ore_tap": 0, "splinter_shot": 1, "packed_shot": 1, "core_drill": 3,
        }
        flag = world["flags"][sid]
        body = sp["rarity"]
        ranks = []
        for mid in ids:
            if mid in proposed_rank and mid not in moves:
                ranks.append((proposed_rank[mid], mid))
            elif mid in proposed_rank and mid == add:
                ranks.append((proposed_rank[mid], mid))
            else:
                ranks.append((RARITY_RANK[moves[mid]["Rarity"]], mid))
        sig = [r for r, m_ in ranks if m_ == flag][0]
        nonsig = [(r, m_) for r, m_ in ranks if m_ != flag]
        sig_ok = sig > max(r for r, _ in nonsig)
        low = [m_ for r, m_ in nonsig if r <= body]
        step = [m_ for r, m_ in nonsig if r == body + 1]
        high = [m_ for r, m_ in nonsig if r > body + 1]
        ok = sig_ok and not high and len(low) >= 3 and len(step) <= 1 and len(nonsig) == 4
        notes.append((sid, ok, f"sig_ok={sig_ok} low={len(low)} step={len(step)} high={high}"))
    return notes
