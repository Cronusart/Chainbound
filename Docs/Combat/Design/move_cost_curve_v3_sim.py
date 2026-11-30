#!/usr/bin/env python3
"""Bounded turn-order sim for the v3 AP cost curve.

Usage:
  python3 move_cost_curve_v3_sim.py /path/to/snapshot

One deterministic fight per cell. Damage is the expected hit at the mean roll,
so the time-to-kill is the soak, not a sample. Does not modify the snapshot.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TYPES = ["None", "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked",
         "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme"]
SIG = {
    "Node": ("Pumped", "ally"),
    "Gas": ("Taxed", "foe"),
    "Block": ("Anchored", "foe"),
    "Encrypted": ("Jammed", "foe"),
    "Burned": ("Rugged", "foe"),
    "Frozen": ("Slowed", "foe"),
    "Forked": ("Splinter", "self"),
    "Mined": ("Pumped", "self"),
    "Staked": ("Drip", "self"),
    "Compressed": ("Discount", "self"),
    "Bot": ("Drained", "foe"),
    "Glitched": ("Exposed", "foe"),
    "Shard": ("Shattered", "foe"),
}
# Legacy asset status ids worth a body in this sim. Anything else is damage-factor only.
LEGACY_BODY = {
    128: "Shattered", 127: "Slowed", 108: "Jammed", 101: "Drained", 102: "Rugged",
    129: "Drip", 100: "Pumped", 114: "Anchored", 130: "Splinter", 126: "Firewall",
    104: "Leaked", 132: "Taxed", 131: "Exposed", 133: "Discount",
}


def stage_mult(stage):
    stage = max(-6, min(6, int(stage)))
    return (2 + stage) / 2.0 if stage >= 0 else 2.0 / (2 + abs(stage))


def one_hit(power, atk, defn, chem=1.0, extra=1.0):
    pwr = max(0, int(round(power)))
    if pwr <= 0:
        return 0
    defn = 1.0 if defn < 1 else float(defn)
    roll = 0.925
    base = pwr * (float(atk) / defn) * roll + 1.0
    base *= chem * extra
    base *= 1.03125  # expected crit 0.0625 * 1.5 mixed in as a flat, then floored once
    floor_dmg = pwr * (float(atk) / defn) * 0.10
    if floor_dmg > base:
        base = floor_dmg
    return max(1, math.floor(base))


def load_species(root: Path):
    out = {}
    for path in (root / "Assets/Data/Combat/ChainlingSpecies").glob("*.asset"):
        text = path.read_text(encoding="utf-8", errors="replace")
        def grab(key, default="0"):
            m = re.search(rf"^\s*{key}: (.+)$", text, re.M)
            return m.group(1).strip().strip("'\"") if m else default
        sid = grab("speciesId", "")
        if not sid:
            continue
        out[sid] = {
            "id": sid, "type": TYPES[int(grab("primaryType"))],
            "hp": int(grab("baseMaxHP")), "ma": int(grab("baseMeleeAtk")),
            "md": int(grab("baseMeleeDef")), "ra": int(grab("baseRangedAtk")),
            "rd": int(grab("baseRangedDef")), "spd": int(grab("baseSpeed")),
            "starter": grab("isStarter") == "1",
        }
    return out


def load_moves(root: Path):
    import csv
    path = root / "Docs/Specs/Combat/Data/Moves.csv"
    lines = [ln for ln in path.read_text(encoding="utf-8-sig").splitlines() if not ln.startswith("#")]
    rows = list(csv.DictReader(lines))
    moves = {}
    for r in rows:
        moves[r["MoveId"]] = {
            "id": r["MoveId"], "name": r["DisplayName"], "cat": r["Category"],
            "type": r["BaseType"], "ap": int(float(r["APCost"] or 0)),
            "power": int(float(r["Power"] or 0)), "acc": int(float(r["Accuracy"] or 0)),
            "hmin": int(float(r["HitMin"] or 1)), "hmax": int(float(r["HitMax"] or 1)),
            "recharge": int(float(r["RechargeTurns"] or 0)),
            "targeting": r["Targeting"], "contact": r["ContactType"],
            "utility": r.get("UtilityEffects") or "",
            "melee": r["Category"] == "DamagingMelee",
            "damaging": r["Category"] in ("DamagingMelee", "DamagingRanged") and int(float(r["Power"] or 0)) > 0,
        }
    return moves


def load_pools(root: Path):
    import csv
    path = root / "Docs/Specs/Combat/Data/SpeciesMovePools.csv"
    lines = [ln for ln in path.read_text(encoding="utf-8-sig").splitlines() if not ln.startswith("#")]
    pools = {}
    for r in csv.DictReader(lines):
        def spl(k):
            return [x for x in (r.get(k) or "").split("|") if x]
        pools[r["SpeciesId"]] = spl("LearnableMoves") + spl("ExclusiveMoves")
    return pools


def load_cells(root: Path):
    text = (root / "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset").read_text(encoding="utf-8", errors="replace")
    cells = {}
    for a, d, st in re.findall(r"attackerType: (\d+)\s+defenderType: (\d+)\s+output:\s+statusId: (\d+)", text):
        cells[(TYPES[int(a)], TYPES[int(d)])] = int(st)
    return cells


def progressed(sp, band, taper, hp_min, hp_max):
    hp = sp["hp"]
    if taper:
        bonus = 36 - 8 * (hp - hp_min) / (hp_max - hp_min)
        hp = int(round(hp * (1 + bonus / 100.0)))
    if band == "mid":
        cycle, iv, picks = 2, 0, (0, 0, 0, 0, 0, 0)
    else:
        cycle, iv = 5, 5
        picks = (2, 2, 1, 0, 0, 0) if sp["ma"] >= sp["ra"] else (2, 0, 0, 2, 1, 0)
    def stat(base, pick, is_hp=False):
        if is_hp:
            return max(1, hp + (iv if band == "late" else 0) + int(round(hp * 0.05 * cycle)) + int(round(hp * 0.05 * pick)))
        return max(1, base + (iv if band == "late" else 0) + cycle + pick)
    # HP uses the tapered base; the closure above captured hp. Rebuild cleanly.
    base_hp = hp
    iv_hp = iv if band == "late" else 0
    maxhp = max(1, base_hp + iv_hp + int(round(base_hp * 0.05 * cycle)) + int(round(base_hp * 0.05 * picks[0])))
    return {
        "hp": maxhp,
        "ma": stat(sp["ma"], picks[1]), "md": stat(sp["md"], picks[2]),
        "ra": stat(sp["ra"], picks[3]), "rd": stat(sp["rd"], picks[4]),
        "spd": stat(sp["spd"], picks[5]),
    }


class Unit:
    def __init__(self, sid, stats, type_name, side):
        self.sid = sid
        self.stats = stats
        self.type = type_name
        self.side = side
        self.hp = stats["hp"]
        self.maxhp = stats["hp"]
        self.ap = 0
        self.alive = True
        self.spd_stage = 0
        self.acc_stage = 0
        self.md_stage = 0
        self.rd_stage = 0
        self.surcharge = 0
        self.discount = 0
        self.regen_cut = 0
        self.exposed = 0
        self.rugged = 0
        self.drip = 0
        self.pumped = 0
        self.lock = {}  # move id -> turn it becomes legal
        self.splinter = False

    def speed(self):
        return self.stats["spd"] * stage_mult(self.spd_stage)


def relate(cells, atk, dfn):
    if atk in ("None", None) or dfn in ("None", None):
        return 0, None
    if (atk, dfn) in cells:
        return 1, cells[(atk, dfn)]
    if (dfn, atk) in cells:
        return -1, None
    return 0, None


def apply_status(name, actor, foe, ally, move):
    who = foe
    if name == "Pumped":
        who = ally if SIG.get(actor.type, ("", ""))[1] == "ally" or name == "Pumped" else actor
    if name == "Drip":
        actor.drip = max(actor.drip, 2)
        return
    if name == "Discount":
        actor.discount = max(actor.discount, 1)
        return
    if name == "Splinter":
        actor.splinter = True
        return
    if name == "Pumped":
        # Mined pumps the attacker. Node pumps the ally. Caller passes the right unit.
        return
    if name == "Taxed":
        foe.surcharge = max(foe.surcharge, 1)
    elif name == "Drained":
        foe.regen_cut = max(foe.regen_cut, 1)
    elif name == "Slowed":
        foe.spd_stage = max(-6, foe.spd_stage - 2)
    elif name == "Jammed":
        foe.acc_stage = max(-6, foe.acc_stage - 1)
    elif name == "Shattered":
        chip = max(1, int(foe.hp * 0.08))
        foe.hp = max(0, foe.hp - min(chip, foe.hp - 1 if foe.hp > 1 else chip))
        foe.md_stage = max(-6, foe.md_stage - 1)
    elif name == "Exposed":
        foe.exposed = max(foe.exposed, 1)
    elif name == "Rugged":
        foe.rugged = max(foe.rugged, 2)
    elif name == "Anchored":
        foe.anchored = True
    elif name == "Leaked":
        foe.leaked = True
    elif name == "Firewall":
        foe.firewall = True


def cast_damage(actor, foes, move, cells, mode):
    """Return list of (foe, damage) for this cast. Applies chemistry before the hit."""
    if not foes:
        return []
    atk_type = actor.type if move["type"] in ("None", "SPECIES") else move["type"]
    targets = list(foes)
    spread = move["targeting"] == "AllEnemies" and len(targets) > 1
    # Anchored, if we stored it, collapses a spread. Not tracked on the attacker.
    hits = (move["hmin"] + move["hmax"]) / 2.0
    acc = 1.0 if move["acc"] <= 0 else move["acc"] / 100.0
    acc *= stage_mult(actor.acc_stage)
    acc = max(0.05, min(1.0, acc))
    out = []
    primary = targets[0]
    for i, foe in enumerate(targets):
        rel, status_id = relate(cells, atk_type, foe.type)
        chem = 1.2 if rel > 0 else (0.8 if rel < 0 else 1.0)
        extra = 1.0
        if rel > 0 and mode != "neutral":
            if mode == "live":
                if status_id == 118:
                    name = None  # Backlash: advantage, no status
                else:
                    name = SIG.get(atk_type, (None, None))[0]
            else:
                name = LEGACY_BODY.get(status_id)
            if name == "Pumped":
                who = None
                # applied by caller via a flag on actor
                actor.pumped = max(actor.pumped, 1)
            elif name == "Splinter":
                actor.splinter = True
                if mode == "legacy" and spread:
                    extra *= 0.65
            elif name == "Shattered":
                apply_status("Shattered", actor, foe, None, move)
            elif name == "Exposed":
                apply_status("Exposed", actor, foe, None, move)
            elif name:
                apply_status(name, actor, foe, None, move)
        if foe.exposed:
            extra *= 1.15
        if actor.splinter and spread and i == 0 and mode == "live":
            extra *= 1.15
            actor.splinter = False
        if getattr(foe, "firewall", False) and move["contact"] == "Projectile":
            extra *= 0.70
            foe.firewall = False
        if move.get("flat"):
            dmg = int(round(move["flat"] * chem * extra * acc))
        else:
            atk = actor.stats["ma"] if move["melee"] else actor.stats["ra"]
            if move["id"] == "bulwark_blow":
                atk = actor.stats["md"]
            defn = foe.stats["md"] * stage_mult(foe.md_stage) if move["melee"] else foe.stats["rd"] * stage_mult(foe.rd_stage)
            dmg = one_hit(move["power"], atk, defn, chem, extra)
            dmg = int(round(dmg * hits * acc))
        out.append((foe, max(0, dmg)))
    return out


def fight(specs, moves, cells, band, setup, chem, taper, hp_min, hp_max, max_turns=12):
    """setup: list of dicts side, sid, move_id, policy ('always' or 'bank')."""
    units = []
    plans = []
    for s in setup:
        st = progressed(specs[s["sid"]], band, taper, hp_min, hp_max)
        u = Unit(s["sid"], st, specs[s["sid"]]["type"], s["side"])
        units.append(u)
        plans.append(s)
    first_ko = None
    ko_by = {}
    log = []
    for turn in range(1, max_turns + 1):
        for u in units:
            if not u.alive:
                continue
            regen = 2 - (1 if u.regen_cut else 0)
            u.regen_cut = 0
            u.ap = min(10, u.ap + max(0, regen))
        order = sorted([u for u in units if u.alive], key=lambda u: -u.speed())
        for u in order:
            if not u.alive:
                continue
            plan = plans[units.index(u)]
            mv = moves[plan["move"]]
            cost = mv["ap"] + u.surcharge - u.discount
            u.surcharge = 0
            u.discount = 0
            cost = max(0, cost)
            ready = u.lock.get(mv["id"], 1) <= turn
            if plan["policy"] == "bank" and cost > u.ap:
                log.append(f"t{turn} {u.sid} pass {u.ap}ap need {cost}")
                continue
            if not ready or u.ap < cost:
                log.append(f"t{turn} {u.sid} wait {u.ap}ap")
                continue
            u.ap -= cost
            if mv["recharge"] > 1:
                u.lock[mv["id"]] = turn + mv["recharge"]
            foes = [o for o in units if o.side != u.side and o.alive]
            # Self surcharge on gas war
            if "NextMoveAPSurcharge" in mv["utility"]:
                u.surcharge = max(u.surcharge, 1)
            packets = cast_damage(u, foes, mv, cells, chem)
            for foe, dmg in packets:
                foe.hp -= dmg
                log.append(f"t{turn} {u.sid} {mv['id']} -> {foe.sid} {dmg} ({foe.hp})")
                if foe.hp <= 0 and foe.alive:
                    foe.alive = False
                    foe.hp = 0
                    if first_ko is None:
                        first_ko = turn
                    ko_by.setdefault(u.side, turn)
        # end step
        for u in units:
            if not u.alive:
                continue
            if u.rugged:
                tick = 0.12 if u.rugged == 1 else 0.06
                u.hp -= max(1, int(u.maxhp * tick))
                u.rugged -= 1
            if u.drip:
                u.hp = min(u.maxhp, u.hp + int(u.maxhp * 0.06))
                u.drip -= 1
            if u.pumped:
                u.ap = min(10, u.ap + 1)
                u.pumped = 0
            if u.exposed:
                u.exposed -= 1
            if u.hp <= 0:
                u.alive = False
                if first_ko is None:
                    first_ko = turn
        sides = {0: False, 1: False}
        for u in units:
            if u.alive:
                sides[u.side] = True
        if not sides[0] or not sides[1]:
            winner = 0 if sides[0] else 1
            return {
                "turns": turn, "winner": winner, "first_ko": first_ko or turn,
                "atk_ko": ko_by.get(0), "def_ko": ko_by.get(1),
                "hp": {u.sid + str(u.side): u.hp for u in units},
                "log": log,
            }
    return {"turns": max_turns, "winner": None, "first_ko": first_ko, "atk_ko": ko_by.get(0),
            "def_ko": ko_by.get(1), "hp": {u.sid + str(u.side): u.hp for u in units}, "log": log}


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/chainbound_snap")
    specs = load_species(root)
    moves = load_moves(root)
    cells = load_cells(root)
    playable = [s for s in specs.values() if s["id"] not in ("ghost", "cofi_lootwak") and s["hp"] > 0]
    hp_min = min(s["hp"] for s in playable)
    hp_max = max(s["hp"] for s in playable)

    # Canonical band moves: typed, learnable, closest to the measured typed-band center.
    # Ids are fixed from the check's typed AP centers so this file stays readable.
    # Median per-target expected damage of learnable typed moves on the mid board.
    # The band fight deals that chip, typed as the species, so the table is the AP cost
    # and not Crackett swinging Hammer Sync.
    bands = {1: 26, 2: 40, 3: 44, 4: 73}
    for ap, flat in bands.items():
        moves[f"band{ap}"] = {
            "id": f"band{ap}", "name": f"{ap} AP band", "cat": "DamagingMelee",
            "type": "SPECIES", "ap": ap, "power": 0, "acc": 100, "hmin": 1, "hmax": 1,
            "recharge": 0, "targeting": "SingleEnemy", "contact": "Contact",
            "utility": "", "melee": True, "damaging": True, "flat": flat,
        }
    races = [
        ("kodiax", "ore_strike", "deep_dig", "keyper", "cipher_shot"),
        ("validape", "baseline_striker", "hammer_sync", "kitsauto", "script_loop"),
        ("gilarime", "frost_shot", "cryo_ray", "crackett", "seam_cut"),
        ("deghoul", "gas_bump", "volatile_shot", "kitsauto", "script_loop"),
        ("forkrook", "fork_spray", "fork_split", "deghoul", "gas_bump"),
    ]
    results = []

    def add(row, res):
        row = dict(row)
        row.update({k: res[k] for k in ("turns", "winner", "first_ko", "atk_ko", "def_ko")})
        results.append(row)

    for ap, flat in bands.items():
        for fmt in ("1v1", "2v2"):
            for chem in ("live", "legacy"):
                for taper in (False, True):
                    mid = f"band{ap}"
                    if fmt == "1v1":
                        setup = [
                            {"side": 0, "sid": "crackett", "move": mid, "policy": "always"},
                            {"side": 1, "sid": "kodiax", "move": mid, "policy": "always"},
                        ]
                    else:
                        setup = [
                            {"side": 0, "sid": "crackett", "move": mid, "policy": "always"},
                            {"side": 0, "sid": "kitsauto", "move": mid, "policy": "always"},
                            {"side": 1, "sid": "kodiax", "move": mid, "policy": "always"},
                            {"side": 1, "sid": "blockwyrm", "move": mid, "policy": "always"},
                        ]
                    res = fight(specs, moves, cells, "mid", setup, chem, taper, hp_min, hp_max)
                    add({"kind": "band", "ap": ap, "move": mid, "flat": flat, "fmt": fmt, "chem": chem,
                         "hp": "taper" if taper else "base", "fast": "crackett", "slow": "kodiax"}, res)

    for atk, chip, heavy, dfn, dmove in races:
        for policy, move in (("chip", chip), ("bank", heavy)):
            for chem in ("live", "legacy"):
                for taper in (False, True):
                    setup = [
                        {"side": 0, "sid": atk, "move": move, "policy": "always" if policy == "chip" else "bank"},
                        {"side": 1, "sid": dfn, "move": dmove, "policy": "always"},
                    ]
                    res = fight(specs, moves, cells, "mid", setup, chem, taper, hp_min, hp_max)
                    add({"kind": "race", "attacker": atk, "defender": dfn, "policy": policy,
                         "move": move, "vs": dmove, "chem": chem, "hp": "taper" if taper else "base"}, res)

    # One worked trace: Validape banking Hammer into Kitsauto's Script Loop, live, base HP.
    trace = fight(specs, moves, cells, "mid", [
        {"side": 0, "sid": "validape", "move": "hammer_sync", "policy": "bank"},
        {"side": 1, "sid": "kitsauto", "move": "script_loop", "policy": "always"},
    ], "live", False, hp_min, hp_max, max_turns=8)
    trace_chip = fight(specs, moves, cells, "mid", [
        {"side": 0, "sid": "validape", "move": "baseline_striker", "move": "baseline_striker", "policy": "always"},
        {"side": 1, "sid": "kitsauto", "move": "script_loop", "policy": "always"},
    ], "live", False, hp_min, hp_max, max_turns=8)

    out = {
        "bands": bands,
        "races": [{"attacker": a, "chip": c, "heavy": h, "defender": d, "defender_move": m} for a, c, h, d, m in races],
        "results": results,
        "trace_bank": trace,
        "trace_chip": trace_chip,
        "note": "Deterministic expected damage. Live chemistry is Signature with no overrides, which is the engine in this snapshot. Legacy replays the matrix asset's status id. The taper is +36% at the lowest playable HP down to +28% at the highest.",
    }
    dest = Path(os.environ.get("MCC_OUT", str(HERE))) / "move_cost_curve_v3_sim.json"
    dest.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"cells {len(results)} wrote {dest}")
    # compact table
    print(f"{'kind':6} {'label':28} {'chem':7} {'hp':5} {'ko':4} {'win':4} {'atkko':5} {'turns'}")
    for r in results:
        if r["kind"] == "band" and r["fmt"] == "1v1" and r["chem"] == "live":
            label = f"1v1 ap{r['ap']} {r['move']}"
        elif r["kind"] == "band":
            continue
        else:
            label = f"{r['attacker']} {r['policy']} {r['move']}"
        if r["kind"] == "band" and not (r["fmt"] == "1v1" and r["chem"] == "live"):
            continue
        print(f"{r['kind']:6} {label:28} {r['chem']:7} {r['hp']:5} {str(r['first_ko']):4} {str(r['winner']):4} {str(r['atk_ko']):5} {r['turns']}")
    print("--- 2v2 live ---")
    for r in results:
        if r["kind"] == "band" and r["fmt"] == "2v2" and r["chem"] == "live":
            print(f"ap{r['ap']} {r['hp']:5} ko {r['first_ko']} win {r['winner']} turns {r['turns']}")
    print("--- races live base ---")
    for r in results:
        if r["kind"] == "race" and r["chem"] == "live" and r["hp"] == "base":
            print(f"{r['attacker']:10} {r['policy']:4} {r['move']:18} vs {r['defender']:10} ko {r['first_ko']} atkko {r['atk_ko']} win {r['winner']} t {r['turns']}")


if __name__ == "__main__":
    main()
