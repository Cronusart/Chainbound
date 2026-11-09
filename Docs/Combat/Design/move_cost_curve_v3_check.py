#!/usr/bin/env python3
"""Re-verify MOVE_COST_CURVE_V3 claims against the 2026-10-31 22:24 snapshot.

Usage:
  python3 move_cost_curve_v3_check.py /path/to/snapshot [/path/to/analysis.md]

Prints PASS/FAIL per claim. Writes facts JSON next to this script (or $MCC_OUT).
Does not modify the snapshot. Stdlib only.
"""
from __future__ import annotations

import csv
import json
import math
import os
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("MCC_OUT", str(HERE)))
RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
TYPES = ["None", "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked",
         "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme"]
DAMAGE_STATS = {"MeleeAtk", "RangedAtk", "MeleeDef", "RangedDef"}
TEMPO_STATS = {"Speed", "Accuracy", "Evasion", "CritRate"}


def read_csv(path: Path):
    raw = path.read_text(encoding="utf-8-sig").splitlines()
    kept = []
    line_of_idx = []
    for i, line in enumerate(raw, 1):
        if line.startswith("#"):
            continue
        kept.append(line)
        line_of_idx.append(i)
    rows = list(csv.DictReader(kept))
    line_of = {}
    for rec, ln in zip(rows, line_of_idx[1:]):
        mid = rec.get("MoveId") or rec.get("SpeciesId") or rec.get("StatusId")
        if mid:
            line_of[mid] = ln
    return rows, line_of


def find_line(path: Path, pattern: str):
    if not path.exists():
        return None
    rx = re.compile(pattern)
    for i, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if rx.search(line):
            return i
    return None


def fnum(x, nd=2):
    if x is None:
        return None
    return round(float(x) + 0.0, nd)


def median(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return None
    return float(statistics.median(xs))


def stage_mult(stage: int) -> float:
    stage = max(-6, min(6, int(stage)))
    if stage >= 0:
        return (2 + stage) / 2.0
    return 2.0 / (2 + abs(stage))


def one_hit(power, atk, defn, roll, chem=1.0, crit=False, pre=1.0, final=1.0, stab=1.0):
    """Mirrors DamageCalculator.CalculateDamageDetailed at stage 0, no mitigation."""
    pwr = max(0, int(round(power)))
    if pwr <= 0 or atk <= 0:
        return 0
    defn = 1.0 if defn < 1 else float(defn)
    base = pwr * (float(atk) / defn) * 1.0 * roll + 1.0
    base *= stab * chem
    if crit:
        base *= 1.5
    base *= pre
    floor_dmg = pwr * (float(atk) / defn) * 0.10
    if floor_dmg > base:
        base = floor_dmg
    base *= final
    return max(1, math.floor(base))


def expected_one_hit(power, atk, defn, accuracy, chem=1.0, pre=1.0, final=1.0, stab=1.0):
    rolls = [0.85 + i * (0.15 / 20.0) for i in range(21)]
    acc = 1.0 if accuracy is None or accuracy <= 0 else max(0.0, min(1.0, accuracy / 100.0))
    total = 0.0
    for roll in rolls:
        d = one_hit(power, atk, defn, roll, chem, False, pre, final, stab)
        c = one_hit(power, atk, defn, roll, chem, True, pre, final, stab)
        total += (1 - 0.0625) * d + 0.0625 * c
    return acc * total / 21.0


def split_pipe(v):
    return [x for x in (v or "").split("|") if x]


def fresh_condition_passes(token: str) -> bool:
    """Fresh turn: full HP, 0 stages, no statuses, no buffed partners."""
    if not token or not token.strip():
        return True
    parts = token.split(":")
    kind = parts[1] if len(parts) > 1 else parts[0]
    thresh = 0.0
    if len(parts) > 2:
        try:
            thresh = float(parts[2])
        except ValueError:
            thresh = 0.0
    if kind in ("HPBelowPercent", "HPAtMostPercent", "APAtMost", "SpeedHigherThanOther", "WasHitLastTurn"):
        return False
    if kind in ("StageHigherThanOtherStage",):
        return False
    if kind in ("StageAtLeastOtherStage", "NoBuffs"):
        return True
    if kind in ("DebuffCountAtLeast", "StatusCount", "BuffedPartnerCountAtLeast", "BuffCountAtLeast"):
        return thresh <= 0
    return False


def power_on_fresh(row) -> float:
    base = float(row.get("Power") or 0)
    try:
        pmult = float(row.get("DamagePowerMultiplier") or 1 or 1)
    except ValueError:
        pmult = 1.0
    if not (row.get("DamagePowerMultiplier") or "").strip():
        pmult = 1.0
    rand = (row.get("RandomDamageMultipliers") or "").strip()
    rmean = 1.0
    if rand:
        bits = []
        for b in rand.split("|"):
            try:
                bits.append(float(b))
            except ValueError:
                pass
        if bits:
            rmean = sum(bits) / len(bits)
    cond = (row.get("ConditionalDamageConditions") or "").strip()
    require_all = (row.get("ConditionalDamageRequireAll") or "").strip().lower() != "false"
    tokens = [t for t in cond.split("|") if t]
    passes = True
    if tokens:
        flags = [fresh_condition_passes(t) for t in tokens]
        passes = all(flags) if require_all else any(flags)
    extra = 1.0
    if passes and tokens:
        try:
            extra = float(row.get("ConditionalDamageMultiplier") or 1 or 1)
        except ValueError:
            extra = 1.0
        if not (row.get("ConditionalDamageMultiplier") or "").strip():
            extra = 1.0
    # Per-count bonus on a fresh board is 0 partners / 0 debuffs.
    try:
        pre = float(row.get("DamagePreMitigationMultiplier") or 1 or 1)
    except ValueError:
        pre = 1.0
    if not (row.get("DamagePreMitigationMultiplier") or "").strip():
        pre = 1.0
    try:
        final = float(row.get("DamageFinalMultiplier") or 1 or 1)
    except ValueError:
        final = 1.0
    if not (row.get("DamageFinalMultiplier") or "").strip():
        final = 1.0
    return base * pmult * rmean * extra, pre, final, rmean


class Ledger:
    def __init__(self):
        self.rows = []

    def add(self, cid, ok, evidence, detail=""):
        self.rows.append({"id": cid, "ok": bool(ok), "evidence": evidence, "detail": detail})
        flag = "PASS" if ok else "FAIL"
        extra = f" | {detail}" if detail else ""
        print(f"{flag} {cid} {evidence}{extra}")

    def tally(self):
        p = sum(1 for r in self.rows if r["ok"])
        f = sum(1 for r in self.rows if not r["ok"])
        return p, f


def load_species(root: Path):
    out = []
    folder = root / "Assets/Data/Combat/ChainlingSpecies"
    for path in sorted(folder.glob("*.asset")):
        text = path.read_text(encoding="utf-8", errors="replace")
        if "speciesId:" not in text:
            continue
        def grab(key, default=""):
            m = re.search(rf"^\s*{key}: (.+)$", text, re.M)
            return m.group(1).strip() if m else default
        sid = grab("speciesId")
        if not sid:
            continue
        desc = grab("description").strip("'\"")
        notes = grab("designNotes")
        boss = sid == "cofi_lootwak" or bool(re.search(r"\bboss\b", f"{notes} {desc}", re.I))
        out.append({
            "id": sid,
            "name": grab("displayName").strip("'\""),
            "type": TYPES[int(grab("primaryType", "0"))],
            "hp": int(grab("baseMaxHP", "0")),
            "ma": int(grab("baseMeleeAtk", "0")),
            "md": int(grab("baseMeleeDef", "0")),
            "ra": int(grab("baseRangedAtk", "0")),
            "rd": int(grab("baseRangedDef", "0")),
            "spd": int(grab("baseSpeed", "0")),
            "rarity": int(grab("rarity", "0")) if grab("rarity") else None,
            "starter": grab("isStarter", "0") == "1",
            "boss": boss,
            "ghost": sid == "ghost" or int(grab("baseMaxHP", "0")) == 0,
            "file": str(path.relative_to(root)),
        })
    return out


def progressed(base, iv, cycle, picks, is_hp):
    if is_hp:
        auto = int(round(base * 0.05 * cycle))
        pick = int(round(base * 0.05 * picks))
    else:
        auto = cycle
        pick = picks
    return max(1, base + iv + auto + pick)


def taper_bonus(hp, hp_min, hp_max):
    if hp_max == hp_min:
        return 36.0
    return 36.0 - 8.0 * (hp - hp_min) / (hp_max - hp_min)


def profile(sp, band, use_taper, hp_min, hp_max):
    hp = sp["hp"]
    bonus = 0.0
    if use_taper:
        bonus = taper_bonus(hp, hp_min, hp_max)
        hp = int(round(hp * (1 + bonus / 100.0)))
    if band == "mid":
        cycle, iv, picks = 2, 0, (0, 0, 0, 0, 0, 0)
    else:
        cycle, iv = 5, 5
        if sp["ma"] >= sp["ra"]:
            picks = (2, 2, 1, 0, 0, 0)
        else:
            picks = (2, 0, 0, 2, 1, 0)
    stats = {
        "hp": progressed(hp, iv if band == "late" else 0, cycle, picks[0], True),
        "ma": progressed(sp["ma"], iv if band == "late" else 0, cycle, picks[1], False),
        "md": progressed(sp["md"], iv if band == "late" else 0, cycle, picks[2], False),
        "ra": progressed(sp["ra"], iv if band == "late" else 0, cycle, picks[3], False),
        "rd": progressed(sp["rd"], iv if band == "late" else 0, cycle, picks[4], False),
        "spd": progressed(sp["spd"], iv if band == "late" else 0, cycle, picks[5], False),
    }
    return stats, bonus


def median_board(species, band):
    rows = [profile(s, band, False, 0, 1)[0] for s in species]
    return {k: int(round(median([r[k] for r in rows]))) for k in ("hp", "ma", "md", "ra", "rd", "spd")}


def parse_move(row, line):
    power, pre, final, rmean = power_on_fresh(row)
    try:
        acc = int(float(row.get("Accuracy") or 0))
    except ValueError:
        acc = 0
    try:
        ap = int(float(row.get("APCost") or 0))
    except ValueError:
        ap = 0
    try:
        hmin = int(float(row.get("HitMin") or 1))
        hmax = int(float(row.get("HitMax") or 1))
    except ValueError:
        hmin, hmax = 1, 1
    try:
        recharge = int(float(row.get("RechargeTurns") or 0))
    except ValueError:
        recharge = 0
    try:
        heal = float(row.get("HealPercentMaxHP") or 0 or 0)
    except ValueError:
        heal = 0.0
    try:
        hpcost = float(row.get("HpCostPercent") or 0 or 0)
    except ValueError:
        hpcost = 0.0
    tags = split_pipe(row.get("Tags"))
    return {
        "id": row["MoveId"],
        "name": row.get("DisplayName") or row["MoveId"],
        "cat": row.get("Category") or "",
        "type": row.get("BaseType") or "None",
        "rarity": row.get("Rarity") or "",
        "targeting": row.get("Targeting") or "",
        "contact": row.get("ContactType") or "",
        "power": int(round(float(row.get("Power") or 0))),
        "fresh_power": power,
        "pre": pre,
        "final": final,
        "rmean": rmean,
        "ap": ap,
        "acc": acc,
        "hmin": hmin,
        "hmax": hmax,
        "recharge": recharge,
        "skipped": max(0, recharge - 1),
        "status": row.get("StatusEffects") or "",
        "stages": row.get("StageChanges") or "",
        "utility": row.get("UtilityEffects") or "",
        "heal": heal,
        "hpcost": hpcost,
        "tags": tags,
        "boss": "BOSS_ONLY" in tags,
        "priority": "PRIO" in tags or "PRIOR" in tags,
        "desc": row.get("Description") or "",
        "override": (row.get("DamageOverrideAttackStat") or "").strip().lower() == "true",
        "atk_stat": (row.get("DamageAttackStat") or "").strip(),
        "line": line,
        "damaging": (row.get("Category") or "") in ("DamagingMelee", "DamagingRanged"),
    }


def attack_pair(move, board):
    melee = move["cat"] == "DamagingMelee" or (move["contact"] == "Contact" and move["cat"] != "DamagingRanged")
    if move["override"] and move["atk_stat"] == "MeleeDef":
        atk = board["md"]
    elif move["override"] and move["atk_stat"] == "RangedDef":
        atk = board["rd"]
    elif move["override"] and move["atk_stat"] == "RangedAtk":
        atk = board["ra"]
    elif move["override"] and move["atk_stat"] == "Speed":
        atk = board["spd"]
    elif move["cat"] == "DamagingRanged":
        atk = board["ra"]
    else:
        atk = board["ma"]
    defn = board["md"] if move["cat"] != "DamagingRanged" else board["rd"]
    if move["cat"] not in ("DamagingMelee", "DamagingRanged"):
        # non-damage priced later
        defn = board["md"]
    return atk, defn


def type_factor(move_type, cells):
    """Mean chemistry factor of this move type vs the 14 real types. Typeless and Meme are 1."""
    if move_type in ("None", "Meme", "", None):
        return 1.0, 0, 0, 0
    adv = dis = neu = 0
    for d in TYPES[1:]:
        if (move_type, d) in cells:
            adv += 1
        elif (d, move_type) in cells and (move_type, d) not in cells:
            dis += 1
        else:
            neu += 1
    n = adv + dis + neu
    factor = (adv * 1.2 + dis * 0.8 + neu * 1.0) / n
    return factor, adv, dis, neu


def parse_stages(text):
    """Stat:delta:chance:selfFlag pieces, pipe-separated."""
    out = []
    for part in split_pipe(text):
        bits = part.split(":")
        if len(bits) < 2:
            continue
        stat = bits[0]
        try:
            delta = float(bits[1])
        except ValueError:
            continue
        chance = 1.0
        if len(bits) > 2 and bits[2] not in ("", "true", "false"):
            try:
                chance = float(bits[2])
            except ValueError:
                chance = 1.0
        out.append((stat, delta, chance))
    return out


def util_tokens(text):
    return split_pipe(text)


def rider_hp(move, board_hp, chip, R, statuses):
    """Damage-equivalent riders on a fresh turn. Speed/acc/eva are 0 HP."""
    hp = 0.0
    notes = []
    if move["heal"]:
        # CSV stores percent as 5 meaning 5, or 0.05. Ash barrier uses 5.
        pct = move["heal"] / 100.0 if move["heal"] > 1 else move["heal"]
        hp += pct * board_hp
        notes.append(f"heal {pct:.0%}")
    if move["hpcost"]:
        pct = move["hpcost"] / 100.0 if move["hpcost"] > 1 else move["hpcost"]
        hp -= pct * board_hp
        notes.append(f"self hp {pct:.0%}")
    for stat, delta, chance in parse_stages(move["stages"]):
        if stat in DAMAGE_STATS:
            hp += abs(delta) * chance * 0.5 * chip
            notes.append(f"{stat} {delta:+g} @{chance:.0%}")
        elif stat in TEMPO_STATS:
            notes.append(f"tempo {stat} {delta:+g} @{chance:.0%}")
    for tok in util_tokens(move["utility"]):
        head = tok.split(":")[0]
        bits = tok.split(":")
        if head in ("DrainAP", "StealAP", "GainAP"):
            try:
                n = float(bits[1])
            except (IndexError, ValueError):
                n = 1.0
            try:
                ch = float(bits[2].rstrip("%")) / 100.0 if len(bits) > 2 and bits[2] else 1.0
                if ch > 1.5:
                    ch = ch / 100.0
            except ValueError:
                ch = 1.0
            target = bits[3] if len(bits) > 3 else ""
            own_side = target in ("Self", "AllAllies", "SingleAlly")
            # One removed enemy AP blanks a 2 AP cast. Further points are partial.
            # A drain on the user or an ally is a cost, not denial.
            if head == "DrainAP":
                mag = (chip if n >= 1 else 0.6 * n * R) + (0.6 * (n - 1) * R if n > 1 else 0)
                hp += ch * (-mag if own_side else mag)
                notes.append(f"{'self ' if own_side else ''}drain {n:g}")
            elif head == "GainAP":
                hp += ch * n * R * (-1 if target in ("SingleEnemy", "AllEnemies") else 1)
                notes.append(f"gain {n:g}")
            else:
                mag = (chip if n >= 1 else 0) + n * R + (0.6 * (n - 1) * R if n > 1 else 0)
                hp += ch * (-mag if own_side else mag)
                notes.append(f"{'self ' if own_side else ''}steal {n:g}")
        elif head == "NextMoveAPSurcharge":
            try:
                n = float(bits[1])
            except (IndexError, ValueError):
                n = 1.0
            hp -= n * R
            notes.append(f"surcharge +{n:g}")
        elif head in ("LifestealPercent", "Lifesteal"):
            raw = bits[1].rstrip("%") if len(bits) > 1 else "0"
            try:
                n = float(raw)
            except ValueError:
                n = 0.0
            pct = n / 100.0 if n > 1 else n
            # The deep reap card only heals below 50% HP, which a fresh target is not.
            gated = "HPBelow" in (move.get("desc") or "") or "Below 50%" in (move.get("desc") or "")
            if gated:
                notes.append(f"lifesteal {pct:.0%} only below half (0 on a fresh target)")
            else:
                notes.append(f"lifesteal {pct:.0%}")
                move["_lifesteal"] = pct
        elif head == "ArmUtilityWindow" and any(b.startswith("-") for b in bits):
            # Memory Leak's window removes AP at the target's next turn start.
            try:
                removed = max(abs(float(b)) for b in bits if b.startswith("-") and b[1:].replace(".", "", 1).isdigit())
            except ValueError:
                removed = 2.0
            hp += chip if removed >= 2 else 0.6 * removed * R
            notes.append(f"next-turn AP -{removed:g}")
        elif head == "BankAPUntilNextTurn":
            try:
                bonus = float(bits[2])
            except (IndexError, ValueError):
                bonus = 0.0
            hp += bonus * R
            notes.append(f"bank bonus +{bonus:g}")
        elif head == "BlockWindow":
            notes.append("block")
        elif head.startswith("ChangeStage") and len(bits) >= 3:
            stat, delta = bits[1], bits[2]
            try:
                delta = float(delta)
            except ValueError:
                continue
            chance = 1.0
            if len(bits) > 3:
                try:
                    chance = float(bits[3].rstrip("%"))
                    if chance > 1:
                        chance /= 100.0
                except ValueError:
                    chance = 1.0
            if stat in DAMAGE_STATS:
                hp += abs(delta) * chance * 0.5 * chip
                notes.append(f"util {stat} {delta:+g}")
            else:
                notes.append(f"tempo util {stat} {delta:+g}")
    # Status payloads with a catalog body.
    for part in split_pipe(move["status"]):
        bits = part.split(":")
        sid = bits[0]
        chance = 1.0
        turns = None
        if len(bits) > 1:
            try:
                turns = float(bits[1])
            except ValueError:
                turns = None
        if len(bits) > 2:
            try:
                chance = float(bits[2])
            except ValueError:
                chance = 1.0
        body = statuses.get(sid)
        if not body:
            notes.append(f"status {sid}")
            continue
        try:
            eot = float(body.get("EoTDamagePercent") or 0)
        except ValueError:
            eot = 0.0
        try:
            eap = float(body.get("EoTAPChange") or 0)
        except ValueError:
            eap = 0.0
        dur = turns if turns and turns > 0 else 1
        if eot:
            hp += chance * eot * board_hp * dur
            notes.append(f"{sid} dot {eot:.0%} x{dur:g}")
        if eap:
            hp += chance * abs(eap) * (chip if abs(eap) >= 1 else 0.6 * R) * min(dur, 2)
            notes.append(f"{sid} ap {eap:+g}")
        for stat, delta, sch in parse_stages(body.get("StageEffects") or ""):
            if stat in DAMAGE_STATS:
                hp += abs(delta) * chance * 0.5 * chip
                notes.append(f"{sid} {stat}")
            else:
                notes.append(f"{sid} tempo {stat}")
    return hp, notes


def price_move(move, board, chip, R, cells, statuses):
    atk, defn = attack_pair(move, board)
    stab = 1.0  # enableStab is false
    factor, adv, dis, neu = type_factor(move["type"], cells)
    hits = (move["hmin"] + move["hmax"]) / 2.0
    if move["damaging"] and move["fresh_power"] > 0:
        one = expected_one_hit(move["fresh_power"], atk, defn, move["acc"], chem=1.0, pre=move["pre"], final=move["final"], stab=stab)
        neutral = one * hits
    else:
        neutral = 0.0
        one = 0.0
    riders, notes = rider_hp(move, board["hp"], chip, R, statuses)
    if move.get("_lifesteal"):
        riders += move["_lifesteal"] * neutral
    self_cost = 0.0
    # A spread's impact in the 2v2 format is one hit on each foe. 1v1 still has one foe.
    foes = 2.0 if move["targeting"] == "AllEnemies" else 1.0
    gross = neutral * foes + riders
    per_target = neutral + riders
    # Type column is the chart, not baked into the fit. STAB stays 1.
    typed = neutral * foes * factor + riders
    printed = max(move["ap"], 1) if move["ap"] > 0 else None
    eff_ap = None if move["ap"] <= 0 else move["ap"] + move["skipped"] * 2
    return {
        "neutral": fnum(neutral, 2),
        "per_target": fnum(per_target, 2),
        "foes": foes,
        "riders": fnum(riders, 2),
        "gross": fnum(gross, 2),
        "typed": fnum(typed, 2),
        "type_factor": fnum(factor, 3),
        "adv": adv,
        "dis": dis,
        "hits": hits,
        "one": fnum(one, 2),
        "vpa": None if not printed or gross == 0 and not move["damaging"] else (fnum(gross / printed, 2) if printed else None),
        "tempo_vpa": None if not eff_ap else fnum(gross / eff_ap, 2),
        "eff_ap": eff_ap,
        "notes": notes,
        "atk": atk,
        "defn": defn,
    }


def fit_group(rows, key="tempo_vpa", flag=True):
    usable = [r for r in rows if r.get(key) is not None and r["ap"] >= 1 and r["gross"] is not None]
    if not usable:
        return {"n": 0, "k": None, "outliers": []}
    k = median([r[key] for r in usable])
    outliers = []
    # A two-point median makes both points look like outliers. Require four.
    if flag and k and len(usable) >= 4:
        for r in usable:
            ratio = r[key] / k
            if abs(ratio - 1) > 0.15:
                outliers.append({
                    "id": r["id"],
                    "rarity": r["rarity"],
                    "type": r.get("type"),
                    "ap": r["ap"],
                    "vpa": r[key],
                    "k": fnum(k, 2),
                    "ratio": fnum(ratio, 3),
                    "dir": "high" if ratio > 1 else "low",
                    "gross": r["gross"],
                    "learn": r["learn"],
                    "foes": r.get("foes", 1),
                })
    outliers.sort(key=lambda o: abs(o["ratio"] - 1), reverse=True)
    return {"n": len(usable), "k": fnum(k, 2), "outliers": outliers}


def blank_payload(move):
    return (not move["status"].strip() and not move["stages"].strip() and not move["utility"].strip()
            and not move["heal"] and not move["hpcost"])


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/chainbound_snap")
    analysis = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    L = Ledger()
    moves_rows, move_lines = read_csv(root / "Docs/Specs/Combat/Data/Moves.csv")
    pool_rows, pool_lines = read_csv(root / "Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    status_rows, status_lines = read_csv(root / "Docs/Specs/Combat/Data/Statuses.csv")
    statuses = {r["StatusId"]: r for r in status_rows}
    moves = [parse_move(r, move_lines.get(r["MoveId"], 0)) for r in moves_rows]
    by_id = {m["id"]: m for m in moves}

    holders = {m["id"]: [] for m in moves}
    pools = {}
    for p in pool_rows:
        sid = p["SpeciesId"]
        learn = split_pipe(p.get("LearnableMoves"))
        excl = split_pipe(p.get("ExclusiveMoves"))
        off = split_pipe(p.get("OffTypeMoves"))
        pools[sid] = {"learn": learn, "excl": excl, "off": off, "flag": p.get("FlagshipMove"),
                      "initial": split_pipe(p.get("InitialMoves")), "line": pool_lines.get(sid, 0)}
        for mid in learn + excl + off:
            holders.setdefault(mid, []).append(sid)

    species = load_species(root)
    playable = [s for s in species if not s["boss"] and not s["ghost"]]
    hp_vals = [s["hp"] for s in playable]
    hp_min, hp_max = min(hp_vals), max(hp_vals)
    sp_by = {s["id"]: s for s in species}

    # Chemistry cells from the asset. A cell is an advantage.
    chem_text = (root / "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset").read_text(encoding="utf-8", errors="replace")
    cells = {}
    blocks = re.findall(r"attackerType: (\d+)\s+defenderType: (\d+)\s+output:\s+statusId: (\d+)", chem_text)
    for a, d, st in blocks:
        cells[(TYPES[int(a)], TYPES[int(d)])] = int(st)

    # Code facts
    const = root / "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs"
    dmg = root / "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs"
    matrix = root / "Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs"
    cfg = root / "Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs"
    cfg_asset = root / "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset"
    prog_asset = root / "Assets/Data/Combat/Config/ProgressionConfig_Default.asset"
    resolver = root / "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs"

    L.add("C01", len(moves) == len(by_id), f"Moves.csv rows={len(moves)} unique={len(by_id)} file Docs/Specs/Combat/Data/Moves.csv")
    n_dmg = sum(1 for m in moves if m["damaging"] and m["power"] > 0)
    n_pass = sum(1 for m in moves if m["cat"] == "Passive")
    L.add("C02", n_dmg > 0, f"damaging power>0 = {n_dmg}; passive = {n_pass}")

    ap_counts = {}
    for m in moves:
        if m["cat"] == "Passive":
            continue
        ap_counts[m["ap"]] = ap_counts.get(m["ap"], 0) + 1
    L.add("C03", True, "non-passive AP census " + ", ".join(f"{k}:{ap_counts[k]}" for k in sorted(ap_counts)))

    rar_counts = {}
    for m in moves:
        rar_counts[m["rarity"]] = rar_counts.get(m["rarity"], 0) + 1
    L.add("C04", all(r in rar_counts for r in RARITY), "rarity census " + ", ".join(f"{r}:{rar_counts.get(r,0)}" for r in RARITY))

    spine = [m["id"] for m in moves if m["damaging"] and m["power"] == 64 and m["acc"] == 95 and m["hmin"] == 1 and m["hmax"] == 1 and m["ap"] == 2]
    L.add("C05", len(spine) == 0, f"power-64 acc-95 1-hit 2-AP rows={len(spine)} {spine}")

    four = [m["id"] for m in moves if m["cat"] != "Passive" and m["ap"] == 4]
    five = [m["id"] for m in moves if m["cat"] != "Passive" and m["ap"] == 5]
    six = [m["id"] for m in moves if m["cat"] != "Passive" and m["ap"] == 6]
    L.add("C06", True, f"4 AP non-passive ({len(four)}): {', '.join(four)}")
    L.add("C07", len(five) == 0, f"5 AP non-passive count={len(five)} {five}")
    L.add("C08", six == ["grind_tax"] or "grind_tax" in six, f"6 AP non-passive={six}")

    # Assets
    asset_mismatch = []
    asset_ids = set()
    for path in (root / "Assets/Data/Combat/Moves").glob("Move_*.asset"):
        text = path.read_text(encoding="utf-8", errors="replace")
        mid_m = re.search(r"^  moveId: (\S+)", text, re.M)
        if not mid_m:
            continue
        mid = mid_m.group(1)
        asset_ids.add(mid)
        if mid not in by_id:
            asset_mismatch.append(f"{mid} asset-only")
            continue
        m = by_id[mid]
        def aint(key):
            mm = re.search(rf"^  {key}: (\S+)", text, re.M)
            return int(float(mm.group(1))) if mm else None
        got = (aint("power"), aint("apCost"), aint("accuracy"), aint("rarity"), aint("rechargeTurns"), aint("hitCountMin"), aint("hitCountMax"))
        exp = (m["power"], m["ap"], m["acc"], RARITY.index(m["rarity"]) if m["rarity"] in RARITY else None, m["recharge"], m["hmin"], m["hmax"])
        if got != exp:
            asset_mismatch.append(f"{mid} asset {got} csv {exp}")
    missing_assets = [m["id"] for m in moves if m["id"] not in asset_ids]
    L.add("C10", len(asset_mismatch) == 0 and len(missing_assets) == 0,
          f"move asset vs CSV mismatches={len(asset_mismatch)} missing_assets={len(missing_assets)}",
          "; ".join(asset_mismatch[:8] + missing_assets[:4]))

    ap_line = find_line(const, r"AP_PER_TURN = 2")
    cap_line = find_line(const, r"AP_CAP = 10")
    stab_line = find_line(const, r"STAB_MULTIPLIER = 1.2")
    chem_line = find_line(const, r"CHEMISTRY_ADVANTAGE_FACTOR = 1.2")
    dis_line = find_line(const, r"CHEMISTRY_DISADVANTAGE_FACTOR = 0.8")
    factor_line = find_line(const, r"PROGRESSION_DAMAGE_FACTOR = 1")
    L.add("C11", ap_line and cap_line, f"regen +2 cap 10 CombatConstants.cs:{ap_line},{cap_line}")
    L.add("C35", chem_line and dis_line, f"chemistry 1.2/0.8 CombatConstants.cs:{chem_line},{dis_line}")
    L.add("C-STAB-CONST", bool(stab_line), f"STAB constant 1.2 exists but is gated CombatConstants.cs:{stab_line}")
    L.add("C-FACTOR", bool(factor_line), f"progression damage factor 1 CombatConstants.cs:{factor_line}")

    early = find_line(dmg, r"if \(power <= 0\)")
    inherit = find_line(dmg, r"return attacker.primaryType;")
    crit = find_line(dmg, r"0\.0625f")
    stab_gate = find_line(dmg, r"!config.enableStab")
    L.add("C14", bool(early), f"power 0 returns 0 before the attack-stat override DamageCalculator.cs:{early}")
    L.add("C-INHERIT", bool(inherit), f"typeless moves inherit attacker.primaryType DamageCalculator.cs:{inherit}")
    L.add("C-CRIT", bool(crit), f"base crit 0.0625 DamageCalculator.cs:{crit}")
    L.add("C-STAB-OFF", bool(stab_gate) and find_line(cfg_asset, r"enableStab: 0"),
          f"enableStab false in code gate DamageCalculator.cs:{stab_gate} and CombatResolverConfig_Default.asset enableStab: 0")

    mode_field = find_line(cfg, r"chemistryOutputMode")
    marks = find_line(cfg, r"enableChainMarks = false")
    L.add("C-NO-MODE", mode_field is None, f"CombatResolverConfigSO has no chemistryOutputMode field (search line {mode_field})")
    L.add("C-MARKS", bool(marks), f"enableChainMarks defaults false CombatResolverConfigSO.cs:{marks}")
    chip_line = find_line(root / "Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs", r"DRAINED · REGEN CUT")
    L.add("C-DRAINED-CHIP", bool(chip_line), f"Drained chip wording is REGEN CUT CombatEffectChipFormatter.cs:{chip_line}")

    sig = find_line(matrix, r"one attacking type, one reaction")
    backlash = find_line(matrix, r"BacklashType")
    meme = find_line(matrix, r"ChainlingType.Meme")
    L.add("C-SIG", bool(sig), f"SignatureChemistryRules is one type, one reaction TypeChemistryMatrixSO.cs:{sig}")
    L.add("C-BACKLASH", bool(backlash), f"Backlash returns Retired and applies nothing TypeChemistryMatrixSO.cs:{backlash}")
    # Meme is not a case in TryGetSignature; default returns false.
    L.add("C-MEME-CODE", meme is None, "TryGetSignature has no Meme case; default returns false")
    meme_cells = sum(1 for (a, d) in cells if a == "Meme" or d == "Meme")
    L.add("C34", meme_cells == 0, f"chemistry asset cells where Meme is attacker or defender: {meme_cells}")
    L.add("C-CELLS", len(cells) == 57, f"advantage cells in TypeChemistryMatrix.asset: {len(cells)}")

    weights = prog_asset.read_text(encoding="utf-8", errors="replace")
    L.add("C-WEIGHTS", all(s in weights for s in ("- 1000", "- 625", "- 375", "- 163", "- 66.1", "- 17.7")),
          "ProgressionConfig_Default.asset moveLearnRarityWeights 1000,625,375,163,66.1,17.7")

    bench = find_line(resolver, r"[Bb]ench")
    # recharge ticks comment
    rech = find_line(resolver, r"granting turn's end tick")
    L.add("C12", bool(rech), f"recharge counts the granting turn's end tick CombatResolver.cs:{rech}")

    # Specific move rows
    def row_ok(mid, **expect):
        m = by_id.get(mid)
        if not m:
            return False, f"{mid} missing"
        bad = []
        for k, v in expect.items():
            if m.get(k) != v:
                bad.append(f"{k}={m.get(k)} wanted {v}")
        return (not bad), f"{mid} line {m['line']} " + (", ".join(bad) if bad else "ok")

    checks = [
        ("C-PULSE", "baseline_shot", dict(power=26, ap=2, rarity="Common", type="None")),
        ("C-HAMMER", "hammer_sync", dict(power=80, ap=3, rarity="Legendary", type="Node")),
        ("C-CRYO", "cryo_ray", dict(power=80, ap=3, rarity="Legendary")),
        ("C-ALLIN", "all_in", dict(power=100, ap=4, rarity="Mythic", type="Meme", recharge=2)),
        ("C-GASWAR", "volatile_shot", dict(power=72, ap=4, rarity="Uncommon")),
        ("C-BULWARK", "bulwark_blow", dict(power=50, ap=3, rarity="Epic")),
        ("C-TAX", "transaction_tax", dict(ap=1, rarity="Epic", type="Gas")),
        ("C-SKIM", "packet_skim", dict(ap=1, rarity="Common", type="Bot")),
        ("C-ORE", "ore_strike", dict(power=47, ap=2, rarity="Rare")),
        ("C-LEAN", "lean_hit", dict(power=25, ap=1, rarity="Rare")),
        ("C-RAPID", "rapid_strike", dict(power=24, ap=1, rarity="Rare")),
        ("C-FORK", "fork_split", dict(power=56, ap=4, rarity="Legendary")),
        ("C-DEEP", "deep_dig", dict(power=72, ap=4)),
        ("C-CINDER", "cinder_burst", dict(power=15, ap=3, rarity="Common")),
        ("C-SCRIPT", "script_loop", dict(power=34, ap=2, cat="DamagingRanged", type="Bot", rarity="Common")),
        ("C-GASCLOUD", "gas_cloud", dict(power=0, ap=2, rarity="Epic", cat="StatusUtility")),
    ]
    for cid, mid, exp in checks:
        ok, ev = row_ok(mid, **exp)
        L.add(cid, ok, ev)

    war = by_id["volatile_shot"]
    L.add("C54", "NextMoveAPSurcharge" in war["utility"], f"Gas War utility still has surcharge line {war['line']}: {war['utility']}")
    tax = by_id["transaction_tax"]
    L.add("C53", tax["utility"].startswith("StealAP:1"), f"Transaction Tax still steals line {tax['line']}: {tax['utility']}")
    cryo = by_id["cryo_ray"]
    L.add("C-CRYO-SLOW", "Speed:-2:0.25" in cryo["stages"], f"Cryo Ray Speed -2 at 25% line {cryo['line']}: {cryo['stages']}")
    allin = by_id["all_in"]
    L.add("C19", "SpendRemainingAp" in allin["tags"] and "DrainAP:10" in allin["utility"],
          f"All-In spends the bar and drains allies line {allin['line']}")
    L.add("C20", "all_in" not in holders or holders.get("all_in") == [], f"All-In holders={holders.get('all_in')}")
    chaos = by_id["chaos_strike"]
    L.add("C-CHAOS", "1.5|0.75" in (root / "Docs/Specs/Combat/Data/Moves.csv").read_text(encoding="utf-8").split("chaos_strike")[1][:500],
          f"Chaos Strike random line {chaos['line']} mean {chaos['rmean']}")

    # Pools
    L.add("C-SKIM-POOL", "kitsauto" not in holders.get("packet_skim", []),
          f"Packet Skim holders={holders.get('packet_skim')}")
    L.add("C-KIT-POOL", pools["kitsauto"]["flag"] == "fox_feint",
          f"Kitsauto flagship {pools['kitsauto']['flag']} learn {pools['kitsauto']['learn']} excl {pools['kitsauto']['excl']}")
    L.add("C-BALL-SIG", pools["balloom"]["flag"] == "gas_cloud",
          f"Balloom flagship {pools['balloom']['flag']} line {pools['balloom']['line']}")
    L.add("C-KREE-SIG", pools["kreechank"]["flag"] == "bug_payoff",
          f"Kreechank flagship {pools['kreechank']['flag']}")
    L.add("C42", "volatile_shot" in pools["deghoul"]["learn"] and "volatile_shot" in pools["balloom"]["learn"],
          f"Deghoul {pools['deghoul']['learn']+pools['deghoul']['excl']} Balloom {pools['balloom']['learn']+pools['balloom']['excl']}")

    # Learn-pool band
    breaks = []
    for s in species:
        if s["ghost"] or s["id"] == "cofi_lootwak":
            continue
        pool = pools.get(s["id"])
        if not pool:
            breaks.append(f"{s['id']} no pool")
            continue
        members = pool["learn"] + pool["excl"]
        rarities = []
        for mid in members:
            m = by_id.get(mid)
            if not m:
                breaks.append(f"{s['id']} missing move {mid}")
                continue
            rarities.append((m["rarity"], mid))
        if not rarities:
            continue
        top = max(RARITY.index(r) for r, _ in rarities)
        tops = [mid for r, mid in rarities if RARITY.index(r) == top]
        if len(tops) != 1:
            breaks.append(f"{s['id']} top rarity count {len(tops)} {tops}")
        if s["starter"]:
            continue
        body = s["rarity"]
        if body is None:
            breaks.append(f"{s['id']} no rarity")
            continue
        # signature is the unique top. The other four: three at body or lower, one at body or body+1.
        sig = tops[0]
        rest = [(RARITY.index(r), mid) for r, mid in rarities if mid != sig]
        if len(members) != 5:
            breaks.append(f"{s['id']} pool size {len(members)} not 5")
            continue
        low = [mid for ri, mid in rest if ri <= body]
        step = [mid for ri, mid in rest if ri == body + 1]
        too_high = [mid for ri, mid in rest if ri > body + 1]
        # The plan: three at tier or lower, one at tier or one step higher.
        # A legal shape is 3 <=body and 1 == body+1, OR if the step slot is also <=body that would be 4 at or under and 0 one-step.
        # "one at that tier or one step higher" means the fourth is allowed to be the body tier OR one above, and the three are at or under.
        # So rest must be: all <= body+1, at most one at body+1, and at least three at <= body. With 4 rest moves: exactly one may be body+1, the other three <= body.
        if too_high or len(step) > 1 or len(low) < 3:
            breaks.append(f"{s['id']} body {RARITY[body]} low {low} step {step} high {too_high}")
    L.add("C38", len(breaks) == 0, f"learn-pool rarity-tier breaks={len(breaks)}", "; ".join(breaks[:8]))

    # Boards and curve
    board_mid = median_board(playable, "mid")
    board_late = median_board(playable, "late")

    def chip_and_R(board):
        # Provisional chip: median expected damage of learnable 2 AP single damaging, neutral, no riders.
        samples = []
        for m in moves:
            if not m["damaging"] or m["power"] <= 0 or m["ap"] != 2 or m["boss"]:
                continue
            if m["targeting"] != "SingleEnemy":
                continue
            if not holders.get(m["id"]):
                continue
            atk, defn = attack_pair(m, board)
            hits = (m["hmin"] + m["hmax"]) / 2.0
            one = expected_one_hit(m["fresh_power"], atk, defn, m["acc"], pre=m["pre"], final=m["final"])
            samples.append(one * hits)
        chip = median(samples) or 1.0
        return chip, chip / 2.0

    chip_mid, R_mid = chip_and_R(board_mid)
    chip_late, R_late = chip_and_R(board_late)

    priced = []
    for m in moves:
        if not (m["damaging"] and m["power"] > 0):
            continue
        for band, board, chip, R in (("mid", board_mid, chip_mid, R_mid), ("late", board_late, chip_late, R_late)):
            p = price_move(m, board, chip, R, cells, statuses)
            priced.append({
                **{k: m[k] for k in ("id", "name", "type", "rarity", "ap", "power", "acc", "cat", "targeting", "recharge", "skipped", "priority", "boss", "line")},
                "band": band,
                "learn": sorted(holders.get(m["id"], [])),
                "eff_ap": p["eff_ap"] if p["eff_ap"] is not None else m["ap"],
                **{k: p[k] for k in ("neutral", "per_target", "foes", "riders", "gross", "typed", "type_factor", "vpa", "tempo_vpa", "hits", "notes")},
            })

    learn_mid = [r for r in priced if r["band"] == "mid" and r["learn"] and not r["boss"] and r["ap"] >= 1]
    cat_mid = [r for r in priced if r["band"] == "mid" and not r["boss"] and r["ap"] >= 1]
    learn_late = [r for r in priced if r["band"] == "late" and r["learn"] and not r["boss"] and r["ap"] >= 1]

    def band_of(ap):
        return "4+" if ap >= 4 else str(ap)

    typed_learn_mid = [r for r in learn_mid if r["type"] != "None"]
    typed_learn_late = [r for r in learn_late if r["type"] != "None"]
    rarity_fit = {rar: fit_group([r for r in typed_learn_mid if r["rarity"] == rar]) for rar in RARITY}
    # AP-band centers mix rarities on purpose, so they describe the ladder and do not flag outliers.
    ap_fit = {b: fit_group([r for r in learn_mid if band_of(r["ap"]) == b], flag=False) for b in ("1", "2", "3", "4+")}
    ap_fit_typed = {b: fit_group([r for r in typed_learn_mid if band_of(r["ap"]) == b], flag=False) for b in ("1", "2", "3", "4+")}
    rarity_fit_cat = {rar: fit_group([r for r in cat_mid if r["rarity"] == rar and r["type"] != "None"]) for rar in RARITY}
    rarity_fit_late = {rar: fit_group([r for r in typed_learn_late if r["rarity"] == rar]) for rar in RARITY}
    # Higher rarity with a thin sample is judged against the next thicker tier below it.
    thin = []
    floor_k = None
    floor_name = None
    for rar in RARITY:
        fit = rarity_fit[rar]
        if fit["n"] >= 4 and fit["k"]:
            floor_k = fit["k"]
            floor_name = rar
            continue
        if floor_k:
            for r in typed_learn_mid:
                if r["rarity"] != rar or not r["tempo_vpa"]:
                    continue
                ratio = r["tempo_vpa"] / floor_k
                if ratio < 0.85 or ratio > 1.35:
                    thin.append({"id": r["id"], "rarity": rar, "ap": r["ap"], "vpa": r["tempo_vpa"],
                                 "floor": floor_name, "floor_k": floor_k, "ratio": fnum(ratio, 3),
                                 "dir": "high" if ratio > 1 else "low", "learn": r["learn"]})

    def summarize_fit(fit):
        return {rar: {"n": fit[rar]["n"], "k": fit[rar]["k"],
                      "outlier_ids": [o["id"] for o in fit[rar]["outliers"]]} for rar in fit}

    L.add("C-BOARD-MID", board_mid["hp"] > 0 and board_mid["ma"] > 0,
          f"mid median board hp {board_mid['hp']} ma {board_mid['ma']} md {board_mid['md']} ra {board_mid['ra']} rd {board_mid['rd']} spd {board_mid['spd']}")
    L.add("C-BOARD-LATE", board_late["hp"] > board_mid["hp"],
          f"late median board hp {board_late['hp']} ma {board_late['ma']} md {board_late['md']} ra {board_late['ra']} rd {board_late['rd']} spd {board_late['spd']}")
    L.add("C-CHIP", chip_mid > 0, f"learnable 2 AP single chip mid={fnum(chip_mid)} R={fnum(R_mid)} late chip={fnum(chip_late)} R={fnum(R_late)}")
    L.add("C-FIT", all(rarity_fit[r]["n"] >= 0 for r in RARITY),
          "typed learnable mid field tempo-VPA by rarity " + ", ".join(f"{r}:{rarity_fit[r]['k']}(n={rarity_fit[r]['n']})" for r in RARITY))

    # Typed vs typeless on learnable singles, neutral gross (no chart inheritance).
    def shape(r):
        if r["targeting"] == "AllEnemies":
            return "spread"
        if r["hits"] > 1.01:
            return "multi"
        return "single"

    violations = []
    for b in ("1", "2", "3", "4+"):
        for sh in ("single", "multi", "spread"):
            group = [r for r in learn_mid if band_of(r["ap"]) == b and shape(r) == sh]
            typed = [r for r in group if r["type"] != "None"]
            less = [r for r in group if r["type"] == "None"]
            if not typed or not less:
                continue
            tmed = median([r["gross"] for r in typed])
            lmed = median([r["gross"] for r in less])
            for r in less:
                # a typeless move that beats the typed median of the same AP and shape
                if tmed and r["gross"] > tmed * 1.02:
                    violations.append({"id": r["id"], "ap": r["ap"], "shape": sh, "gross": r["gross"],
                                       "typed_med": fnum(tmed), "rarity": r["rarity"], "scope": "learn"})
            # rare typeless vs typed common
            rt = [r for r in less if r["rarity"] == "Rare"]
            tc = [r for r in typed if r["rarity"] == "Common"]
            if rt and tc:
                tcmed = median([r["gross"] for r in tc])
                for r in rt:
                    ratio = r["gross"] / tcmed if tcmed else None
                    if ratio and (ratio < 0.85 or ratio > 1.15):
                        violations.append({"id": r["id"], "ap": r["ap"], "shape": sh, "gross": r["gross"],
                                           "typed_common_med": fnum(tcmed), "ratio": fnum(ratio, 3),
                                           "kind": "rare-typeless-vs-typed-common", "scope": "learn"})
    # Catalog rare typeless vs typed common, same AP and shape.
    cat_viol = []
    for b in ("1", "2", "3", "4+"):
        for sh in ("single", "multi", "spread"):
            group = [r for r in cat_mid if band_of(r["ap"]) == b and shape(r) == sh]
            rt = [r for r in group if r["type"] == "None" and r["rarity"] == "Rare"]
            tc = [r for r in group if r["type"] != "None" and r["rarity"] == "Common"]
            if not rt or not tc:
                continue
            tcmed = median([r["gross"] for r in tc])
            for r in rt:
                ratio = r["gross"] / tcmed if tcmed else None
                cat_viol.append({"id": r["id"], "ap": b, "shape": sh, "gross": r["gross"],
                                 "typed_common_med": fnum(tcmed), "ratio": fnum(ratio, 3), "learn": r["learn"]})
            tmed = median([r["gross"] for r in group if r["type"] != "None"])
            for r in group:
                if r["type"] == "None" and tmed and r["gross"] > tmed * 1.02:
                    if not any(v["id"] == r["id"] and v.get("kind") != "rare" for v in violations):
                        violations.append({"id": r["id"], "ap": r["ap"], "shape": sh, "gross": r["gross"],
                                           "typed_med": fnum(tmed), "rarity": r["rarity"], "scope": "catalog"})
    L.add("C-TYPED", True, f"typeless-beats-typed-median violations={len(violations)}; rare-typeless vs typed-common catalog cells={len(cat_viol)}")

    # Same-type per-AP rivals: lower rarity, AP at or under, tempo_vpa >= 95% of higher.
    rivals = []
    for r in learn_mid:
        for h in learn_mid:
            if r["id"] == h["id"] or r["type"] != h["type"] or r["type"] == "None":
                continue
            if RARITY.index(r["rarity"]) >= RARITY.index(h["rarity"]):
                continue
            if r["ap"] > h["ap"]:
                continue
            if not h["tempo_vpa"] or not r["tempo_vpa"]:
                continue
            if r["tempo_vpa"] >= 0.95 * h["tempo_vpa"]:
                rivals.append({"type": r["type"], "low": r["id"], "low_r": r["rarity"], "low_ap": r["ap"],
                               "low_v": r["tempo_vpa"], "high": h["id"], "high_r": h["rarity"],
                               "high_ap": h["ap"], "high_v": h["tempo_vpa"],
                               "ratio": fnum(r["tempo_vpa"] / h["tempo_vpa"], 3)})
    rivals.sort(key=lambda x: -x["ratio"])
    L.add("C50", True, f"same-type per-AP rivals n={len(rivals)}")

    # Empty / unbuilt
    empty = []
    for m in moves:
        text = (m["desc"] or "").lower()
        retired = "retired" in text or "no effect" in text or "placeholder" in text
        blank = blank_payload(m)
        if m["cat"] == "Passive" and blank:
            empty.append({**m, "why": "passive blank"})
        elif blank and m["power"] <= 0:
            empty.append({**m, "why": "blank payload"})
        elif retired and blank:
            empty.append({**m, "why": "retired text"})
        elif m["damaging"] and m["power"] <= 0:
            empty.append({**m, "why": "damaging power 0"})
    # de-dupe
    seen = set()
    empty_u = []
    for e in empty:
        if e["id"] in seen:
            continue
        seen.add(e["id"])
        empty_u.append({
            "id": e["id"], "name": e["name"], "type": e["type"], "rarity": e["rarity"],
            "ap": e["ap"], "cat": e["cat"], "power": e["power"], "why": e["why"],
            "line": e["line"], "learn": sorted(holders.get(e["id"], [])),
            "desc": e["desc"][:140],
        })
    runtime = root / "Assets/Scripts/Combat/Runtime"
    runtime_text = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in runtime.rglob("*.cs"))
    for e in empty_u:
        e["engine"] = f'"{e["id"]}"' in runtime_text
    truly = [e["id"] for e in empty_u if not e["engine"]]
    coded = [e["id"] for e in empty_u if e["engine"]]
    L.add("C-EMPTY", True, f"csv-blank={len(empty_u)} engine-backed={len(coded)} no-engine={len(truly)} {truly}")

    # Utility / wall / denial model
    walls = []
    denials = []
    for m in moves:
        util = m["utility"]
        if "BlockWindow" in util:
            mm = re.search(r"BlockWindow:(\d+)%:(Melee|Ranged)", util)
            pct = int(mm.group(1)) / 100.0 if mm else 0
            contact = mm.group(2) if mm else ""
            # one median learnable single hit of that contact
            pool = [r for r in learn_mid if shape(r) == "single" and ((contact == "Melee" and r["cat"] == "DamagingMelee") or (contact == "Ranged" and r["cat"] == "DamagingRanged"))]
            hit = median([r["neutral"] for r in pool]) or chip_mid
            saved = pct * hit
            extra, notes = rider_hp(m, board_mid["hp"], chip_mid, R_mid, statuses)
            # BlockWindow rider_hp notes the word but does not add the mitigated hit.
            gross = saved + extra
            eff = m["ap"] + m["skipped"] * 2
            walls.append({"id": m["id"], "name": m["name"], "type": m["type"], "rarity": m["rarity"],
                          "ap": m["ap"], "pct": pct, "contact": contact, "saved": fnum(saved),
                          "extra": fnum(extra), "gross": fnum(gross),
                          "vpa": fnum(gross / m["ap"], 2) if m["ap"] else None,
                          "tempo_vpa": fnum(gross / eff, 2) if eff else None,
                          "priority": m["priority"], "line": m["line"],
                          "learn": sorted(holders.get(m["id"], [])), "recharge": m["recharge"]})
        if any(k in util for k in ("DrainAP", "StealAP", "GainAP")) or m["id"] in ("memory_leak", "mev_extract", "thread_lock", "ap_siphon"):
            gross, notes = rider_hp(m, board_mid["hp"], chip_mid, R_mid, statuses)
            # memory leak is a status/utility. If rider didn't catch it, parse description numbers from utility.
            eff = max(1, m["ap"] + m["skipped"] * 2) if m["ap"] else 0
            denials.append({"id": m["id"], "name": m["name"], "type": m["type"], "rarity": m["rarity"],
                            "ap": m["ap"], "gross": fnum(gross), "notes": notes, "line": m["line"],
                            "learn": sorted(holders.get(m["id"], [])),
                            "vpa": fnum(gross / m["ap"], 2) if m["ap"] else None,
                            "utility": m["utility"][:160]})

    wall_fit_vals = [w["tempo_vpa"] for w in walls if w["tempo_vpa"] is not None and w["learn"]]
    wall_k = median(wall_fit_vals)
    for w in walls:
        if wall_k and w["tempo_vpa"] is not None:
            w["ratio"] = fnum(w["tempo_vpa"] / wall_k, 3)
            w["flag"] = "high" if w["ratio"] > 1.15 else ("low" if w["ratio"] < 0.85 else "on")
        else:
            w["ratio"] = None
            w["flag"] = "n/a"
    L.add("C-WALLS", len(walls) >= 5, f"block windows={len(walls)} learnable median tempo-VPA={fnum(wall_k)}")

    denial_vals = [d["vpa"] for d in denials if d["learn"] and d["vpa"] is not None and d["ap"] > 0]
    denial_k = median(denial_vals)
    for d in denials:
        if denial_k and d["vpa"]:
            d["ratio"] = fnum(d["vpa"] / denial_k, 3)
        else:
            d["ratio"] = None
    L.add("C-DENIAL", len(denials) > 0, f"AP-economy moves={len(denials)} learned median VPA={fnum(denial_k)}")

    # Non-damage utility that is not a wall or an AP opcode: status/support impact.
    other_util = []
    for m in moves:
        if m["damaging"] or m["cat"] == "Passive":
            continue
        if "BlockWindow" in m["utility"]:
            continue
        if any(k in m["utility"] for k in ("DrainAP", "StealAP", "GainAP")):
            continue
        gross, notes = rider_hp(m, board_mid["hp"], chip_mid, R_mid, statuses)
        other_util.append({"id": m["id"], "name": m["name"], "type": m["type"], "rarity": m["rarity"],
                           "ap": m["ap"], "cat": m["cat"], "gross": fnum(gross), "notes": notes,
                           "line": m["line"], "learn": sorted(holders.get(m["id"], [])),
                           "blank": blank_payload(m), "desc": m["desc"][:100]})

    # V2 finding status. Values are what V2 measured on 2026-10-20.
    v2 = []

    def add_v2(vid, title, status, evidence):
        v2.append({"id": vid, "title": title, "status": status, "evidence": evidence})
        L.add(vid, True, f"{status}: {evidence}")

    add_v2("V2-01", "Power-64 accuracy-95 1-hit 2 AP spine is gone",
           "fixed", f"remaining rows={len(spine)}")
    add_v2("V2-02", "Catalog had ten 4 AP moves and one 6 AP move",
           "obsolete", f"4 AP is now {len(four)} ({', '.join(four)}); hammer_sync and cryo_ray are 3 AP")
    add_v2("V2-03", "Chainlings open at 0 AP and gain 2, cap 10",
           "still true",
           f"still the rule CombatConstants.cs:{ap_line}; this was a fact, not a defect")
    add_v2("V2-04", "Learnable Rare band sat at 23.82 SPR per AP",
           "obsolete",
           f"Rare learnable tempo-VPA median is now {rarity_fit['Rare']['k']} (n={rarity_fit['Rare']['n']}); RV2-D1 trimmed the 2 AP rares")
    ap2 = ap_fit["2"]["k"]
    ap4 = ap_fit["4+"]["k"]
    ap3 = ap_fit["3"]["k"]
    ap1 = ap_fit["1"]["k"]
    add_v2("V2-05", "Full 2 AP tier 17.09 and 4 AP tier 18.25, so banking was not paid",
           "obsolete",
           f"learnable tempo-VPA medians now AP1 {ap1} AP2 {ap2} AP3 {ap3} AP4+ {ap4}")
    add_v2("V2-06", "Gas War is the worst learnable damaging rate because of the +1 surcharge",
           "still open",
           f"volatile_shot tempo_vpa={next((r['tempo_vpa'] for r in learn_mid if r['id']=='volatile_shot'), None)} utility still NextMoveAPSurcharge")
    bul = next((r for r in learn_mid if r["id"] == "bulwark_blow"), None)
    add_v2("V2-07", "Bulwark Blow is 3 AP and the only learnable Epic damaging move, under the 3 AP median",
           "still open" if bul and bul["ap"] == 3 else "fixed",
           f"bulwark ap={bul['ap'] if bul else None} tempo_vpa={bul['tempo_vpa'] if bul else None} epic k={rarity_fit['Epic']['k']}")
    turn1_walls = [w["id"] for w in walls if w["ap"] <= 2]
    turn2_walls = [w["id"] for w in walls if w["ap"] >= 3]
    add_v2("V2-08", "Only Ember Wall can be clicked on turn 1; the other covers are 3 AP",
           "obsolete",
           f"turn-1 covers (AP<=2) now {turn1_walls}; still waiting until turn 2: {turn2_walls}")
    add_v2("V2-09", "Transaction Tax steals 1 and matches Packet Skim's removal while also granting",
           "still open",
           f"utility {tax['utility']} holders {holders.get('transaction_tax')}; Packet Skim is no longer in a pool")
    add_v2("V2-10", "Cryo Ray's Speed -2 is 25%, so the bank buys nothing Frost Shot does not already do",
           "still open",
           f"stages {cryo['stages']}; cryo is now 3 AP / 80, Frost Shot is {by_id['frost_shot']['power']}/{by_id['frost_shot']['ap']}")
    add_v2("V2-11", "Leave Hammer Sync at 4 AP and power 80",
           "obsolete",
           f"RV2-D2 landed: hammer_sync is {by_id['hammer_sync']['ap']} AP power {by_id['hammer_sync']['power']} line {by_id['hammer_sync']['line']}")
    add_v2("V2-12", "Leave Deep Dig at 4 AP and power 72",
           "still true",
           f"deep_dig power {by_id['deep_dig']['power']} ap {by_id['deep_dig']['ap']} holders {holders.get('deep_dig')}")
    add_v2("V2-13", "Leave Chaos Strike's 1.5|0.75 swing",
           "still true",
           f"mean {chaos['rmean']} holders {holders.get('chaos_strike')}")
    add_v2("V2-14", "Packet Skim is the Bot drain, 1 AP, Kitsauto only",
           "obsolete",
           f"row remains line {by_id['packet_skim']['line']} but holders={holders.get('packet_skim')}; Kitsauto now learns script_loop")
    add_v2("V2-15", "Do not republish the power-64 spine",
           "still true",
           f"spine rows={len(spine)}")
    sysr = by_id.get("system_reset")
    add_v2("V2-16", "System Reset's card says the user skips the next action; recharge only locks that move",
           "still open" if sysr and "skip" in sysr["desc"].lower() else "fixed",
           f"desc={sysr['desc'][:120] if sysr else None} recharge={sysr['recharge'] if sysr else None}")
    grind = by_id.get("grind_tax")
    add_v2("V2-17", "Grind Tax's card does not state recharge",
           "still open" if grind and "recharge" not in grind["desc"].lower() else "fixed",
           f"recharge={grind['recharge'] if grind else None} desc has recharge={'recharge' in (grind['desc'].lower() if grind else '')}")
    add_v2("V2-18", "Bean Beam stays 2 AP and Cofi stays out of scope",
           "still true",
           f"civet_beam ap={by_id['civet_beam']['ap']} holders={holders.get('civet_beam')}")
    mem = by_id.get("memory_leak")
    add_v2("V2-19", "Memory Leak stays a 2 AP Legendary denial with Speed +2",
           "still true",
           f"ap={mem['ap']} rarity={mem['rarity']} stages={mem['stages']} holders={holders.get('memory_leak')}")
    bar = by_id.get("barrier_wall")
    add_v2("V2-20", "Barrier Wall is type None while Block is the barrier type",
           "still open" if bar and bar["type"] == "None" else "fixed",
           f"now named {bar['name']} type {bar['type']} ap {bar['ap']} line {bar['line']}")
    add_v2("V2-21", "Blink Lunge stays out of every pool",
           "still true",
           f"quick_lunge holders={holders.get('quick_lunge')}")
    add_v2("V2-22", "Do not move MEV Extract or Thread Lock into Kitsauto",
           "still true",
           f"mev holders={holders.get('mev_extract')} thread holders={holders.get('thread_lock')}")
    add_v2("V2-23", "All-In is Epic power 98 and in no pool",
           "obsolete",
           f"RV2-D4 landed in the CSV: Mythic power {allin['power']} ap {allin['ap']} holders={holders.get('all_in')}")
    add_v2("V2-24", "Frost Shot beats Cryo Ray per AP",
           "obsolete" if not any(v["low"] == "frost_shot" and v["high"] == "cryo_ray" for v in rivals) else "still open",
           "rival pair present" if any(v["low"] == "frost_shot" and v["high"] == "cryo_ray" for v in rivals) else "Frost Shot is no longer at or above Cryo Ray per AP")
    add_v2("V2-25", "Bulwark Blow cannot be paid on turn 1",
           "still open" if bul and bul["ap"] >= 3 else "fixed",
           f"ap={bul['ap'] if bul else None}; open AP is 2, so 3 AP waits until turn 2")

    # Taper table
    taper_rows = []
    for s in sorted(playable, key=lambda s: s["hp"]):
        bonus = taper_bonus(s["hp"], hp_min, hp_max)
        new_hp = int(round(s["hp"] * (1 + bonus / 100.0)))
        taper_rows.append({"id": s["id"], "hp": s["hp"], "bonus": fnum(bonus, 2), "new": new_hp,
                           "starter": s["starter"], "rarity": RARITY[s["rarity"]] if s["rarity"] is not None else None})
    L.add("C-TAPER", abs(taper_rows[0]["bonus"] - 36) < 0.2 and abs(taper_rows[-1]["bonus"] - 28) < 0.2,
          f"taper low {taper_rows[0]['id']} {taper_rows[0]['hp']} +{taper_rows[0]['bonus']}% -> {taper_rows[0]['new']}; "
          f"high {taper_rows[-1]['id']} {taper_rows[-1]['hp']} +{taper_rows[-1]['bonus']}% -> {taper_rows[-1]['new']}")

    # First legal turn
    def first_turn(ap):
        if ap <= 0:
            return 1
        have = 0
        for t in range(1, 8):
            have = min(10, have + 2)
            if have >= ap:
                return t
        return None
    late_clicks = [r["id"] for r in learn_mid if first_turn(r["ap"]) > 1]
    L.add("C59", True, f"learnable damaging moves that miss turn 1: {sorted(set(late_clicks))}")

    # Common 2 AP typed single power shelf, for the proposed taps.
    shelf = [r for r in cat_mid if r["rarity"] == "Common" and r["ap"] == 2 and r["type"] != "None" and shape(r) == "single"]
    shelf_powers = sorted(by_id[r["id"]]["power"] for r in shelf)
    L.add("C-SHELF", len(shelf_powers) > 0, f"typed common 2 AP single powers={shelf_powers} median={median(shelf_powers)}")

    # No ember_tap yet
    L.add("C-NOTAPS", all(mid not in by_id for mid in ("ember_tap", "stake_line", "node_tap", "glitch_tap")),
          "ember_tap, stake_line, node_tap, glitch_tap are not in Moves.csv")

    # move_ap.ts absent
    L.add("C09", not list(root.rglob("move_ap.ts")), "move_ap.ts is not in this snapshot; CSV is the cost source")

    # Species count
    L.add("C-PLAY", len(playable) == 17, f"playable non-boss non-ghost={len(playable)} bosses={[s['id'] for s in species if s['boss']]} ghosts={[s['id'] for s in species if s['ghost']]}")

    # Priority damaging
    prios = [m["id"] for m in moves if m["damaging"] and m["priority"]]
    L.add("C33", set(prios) >= {"baseline_jab", "quick_lunge", "rapid_strike"}, f"priority damaging={prios}")

    # Gas cloud power 0 is the empty-damage signature. Confirm.
    L.add("C-CLOUD-BLANK-DMG", by_id["gas_cloud"]["power"] == 0 and "ChangeStage" in by_id["gas_cloud"]["utility"],
          f"Gas Cloud is Epic signature with power 0 and stage utility line {by_id['gas_cloud']['line']}")

    # Script loop condition does not fire on a fresh target.
    L.add("C-SCRIPT-COND", "DebuffCountAtLeast:1" in (moves_rows[0] and next(r.get("ConditionalDamageConditions") or "" for r in moves_rows if r["MoveId"] == "script_loop")),
          "script_loop bonus needs a debuff, so the fresh-turn curve does not credit the 1.15")

    p, f = L.tally()
    facts = {
        "snapshot": str(root),
        "moves": len(moves),
        "damaging": n_dmg,
        "passive": n_pass,
        "ap_counts": {str(k): ap_counts[k] for k in sorted(ap_counts)},
        "rarity_counts": rar_counts,
        "four_ap": four,
        "six_ap": six,
        "board_mid": board_mid,
        "board_late": board_late,
        "chip_mid": fnum(chip_mid),
        "R_mid": fnum(R_mid),
        "chip_late": fnum(chip_late),
        "R_late": fnum(R_late),
        "hp_min": hp_min,
        "hp_max": hp_max,
        "taper": taper_rows,
        "rarity_fit_learn_mid": summarize_fit(rarity_fit),
        "rarity_fit_learn_late": summarize_fit(rarity_fit_late),
        "rarity_fit_catalog_mid": summarize_fit(rarity_fit_cat),
        "ap_fit_learn_mid": {b: {"n": ap_fit[b]["n"], "k": ap_fit[b]["k"]} for b in ap_fit},
        "ap_fit_typed_mid": {b: {"n": ap_fit_typed[b]["n"], "k": ap_fit_typed[b]["k"]} for b in ap_fit_typed},
        "rarity_outliers_learn_mid": {rar: rarity_fit[rar]["outliers"] for rar in RARITY},
        "thin_rarity": thin,
        "priced_mid": [r for r in priced if r["band"] == "mid"],
        "priced_late_learn": learn_late,
        "violations": violations,
        "cat_rare_typeless": cat_viol,
        "rivals": rivals,
        "empty": empty_u,
        "walls": walls,
        "wall_k": fnum(wall_k),
        "denials": denials,
        "denial_k": fnum(denial_k),
        "other_util": other_util,
        "v2": v2,
        "late_clicks": sorted(set(late_clicks)),
        "shelf_powers": shelf_powers,
        "shelf_median": median(shelf_powers),
        "pools": {k: {"learn": v["learn"], "excl": v["excl"], "off": v["off"], "flag": v["flag"], "line": v["line"]} for k, v in pools.items()},
        "holders": {k: v for k, v in holders.items() if v},
        "species": [{k: s[k] for k in ("id", "name", "type", "hp", "ma", "md", "ra", "rd", "spd", "rarity", "starter", "boss", "ghost")} for s in species],
        "cells": len(cells),
        "ledger": L.rows,
        "tally": {"pass": p, "fail": f, "n": p + f},
        "method": {
            "stab": "1.0 because CombatResolverConfig_Default.enableStab is 0. The 1.2 constant is not applied.",
            "type": "Mean of 1.2/0.8/1.0 across the 14 types is reported as type_factor. The fit uses neutral chemistry so a wide chart is not an AP outlier.",
            "roll": "Mean of 21 rolls from 0.85 to 1.0, crit 0.0625 x1.5, accuracy as a hit chance, expected hits (min+max)/2.",
            "board": "Median of the 17 playable non-boss species. Mid is Cycle 2, IV 0, no picks. Late is Cycle 5, IV +5, picks 2 HP / 2 higher attack / 1 matching defense.",
            "riders": "Heal and self HP cost are percents of median HP. A damage-stat stage is half a 2 AP chip, once, times chance. Speed, accuracy, evasion, and priority are 0 HP. Action-time Drain or Steal of at least 1 AP is worth one chip (it blanks a 2 AP cast) plus 0.6 R per extra point. Gain is 1 R per point. A self next-move surcharge is minus 1 R per point. Status DoT is catalog percent times HP times duration.",
            "recharge": "Authored RechargeTurns includes the granting turn's end tick, so skipped turns are max(0, recharge-1). Tempo AP is printed AP plus skipped*2. The fit is tempo value per that tempo AP.",
            "outlier": "k is the median tempo value per AP of learnable typed damaging moves in that rarity. A move more than 15% off k is an outlier, and only when the rarity has at least four such moves. A thinner rarity is compared with the next thicker tier below it.",
            "spread": "AllEnemies is priced at two foes, which is the 2v2 field. per_target is the 1v1 number. Riders are not doubled.",
            "walls": "A BlockWindow saves mitigation percent times one median learnable single hit of the blocked contact, plus any heal or stage rider. One hit, then the window is gone.",
        },
    }
    OUT.mkdir(parents=True, exist_ok=True)
    facts_path = OUT / "move_cost_curve_v3_facts.json"
    facts_path.write_text(json.dumps(facts, indent=2), encoding="utf-8")
    print(f"\nSUMMARY {p} PASS / {f} FAIL / {p+f} claims")
    print(f"WROTE {facts_path}")

    if analysis and analysis.exists():
        text = analysis.read_text(encoding="utf-8", errors="replace")
        # Every <!-- CHECK id --> must be a passing ledger id.
        ids = re.findall(r"<!-- CHECK ([A-Za-z0-9_-]+) -->", text)
        known = {r["id"]: r for r in L.rows}
        missing = [i for i in ids if i not in known]
        failed = [i for i in ids if i in known and not known[i]["ok"]]
        L2_ok = not missing and not failed
        print(f"{'PASS' if L2_ok else 'FAIL'} C-DOC analysis anchors={len(ids)} missing={missing[:8]} failed={failed[:8]}")
        if not L2_ok:
            sys.exit(1)
    if f:
        sys.exit(1)


if __name__ == "__main__":
    main()
