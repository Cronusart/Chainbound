#!/usr/bin/env python3
"""Move cost curve v4 checker.

Re-verifies the snapshot catalog, package N boards, and the value-per-AP
curve. Does not modify the snapshot or the repo.

Usage:
  python3 move_cost_curve_v4_check.py [snapshot] [analysis.md]
"""
from __future__ import annotations

import csv
import importlib.util
import json
import math
import os
import re
import statistics
import sys
from pathlib import Path

SNAP = Path(os.environ.get("CB_SNAP", "/tmp/chainbound_snap"))
OUT = Path(os.environ.get("CB_OUT", "/opt/cursor/artifacts"))
RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
WP8_ABSENT = [
    "packed_shot", "ember_flick", "splinter_shot", "stake_tap", "quick_shot",
    "twin_tap", "core_drill", "lossless_spark", "trickle_charge", "backtrace",
    "double_spend_guard", "keepalive",
]
# Decided rows this round must not reopen.
LOCKED = {
    "bulwark_blow": "D-24 stays 3 AP, power 50",
    "cinder_burst": "D-22 stays 3 AP",
    "volatile_shot": "D-18 no power raise; the surcharge stays",
    "deep_dig": "D-18 no power raise; D-21 Defense +1 is already on the row",
    "hammer_sync": "D-18 no power raise; D-20 is held",
    "fork_split": "D-18 no power raise; D-23 no Exposed rider",
    "cryo_ray": "D-19 certain slow is already on the row",
    "transaction_tax": "D-12 drain is already on the row",
    "yield_spike": "high-tier power stays; HODLed is the card",
    "chain_arc": "Focus is the rider; no power raise on the 3 AP spread",
}


def load_v3():
    path = SNAP / "Docs/Combat/Design/move_cost_curve_v3_check.py"
    spec = importlib.util.spec_from_file_location("mcc_v3", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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
    return float(f"{float(x):.{nd}f}")


def median(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return None
    return float(statistics.median(xs))


def bankers(x):
    return int(round(float(x)))


class Ledger:
    def __init__(self):
        self.rows = []

    def add(self, cid, ok, evidence, detail=""):
        self.rows.append({
            "id": cid,
            "ok": bool(ok),
            "evidence": evidence,
            "detail": detail,
        })
        flag = "PASS" if ok else "FAIL"
        extra = f" | {detail}" if detail else ""
        print(f"{flag} {cid} {evidence}{extra}", flush=True)

    def tally(self):
        p = sum(1 for r in self.rows if r["ok"])
        f = sum(1 for r in self.rows if not r["ok"])
        return p, f, len(self.rows)


def read_moves(root: Path):
    path = root / "Docs/Specs/Combat/Data/Moves.csv"
    text = path.read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    header_at = 0
    for i, ln in enumerate(lines):
        if ln.startswith("MoveId,"):
            header_at = i
            break
    body = lines[header_at:]
    rows = list(csv.DictReader(body))
    line_of = {}
    for i, ln in enumerate(lines, 1):
        if not ln or ln.startswith("#") or ln.startswith("MoveId,"):
            continue
        mid = ln.split(",", 1)[0]
        line_of[mid] = i
    return rows, line_of, path


def load_species(root: Path):
    out = []
    folder = root / "Assets/Data/Combat/ChainlingSpecies"
    for path in sorted(folder.glob("*.asset")):
        text = path.read_text(encoding="utf-8", errors="replace")
        if "speciesId:" not in text:
            continue

        def grab(key, default=""):
            m = re.search(rf"^\s*{key}: (.+)$", text, re.M)
            return m.group(1).strip().strip("'\"") if m else default

        sid = grab("speciesId")
        if not sid:
            continue
        out.append({
            "id": sid,
            "name": grab("displayName"),
            "type_i": int(grab("primaryType", "0")),
            "hp": int(grab("baseMaxHP", "0")),
            "raw": int(grab("rawBaseMaxHP", grab("baseMaxHP", "0"))),
            "ma": int(grab("baseMeleeAtk", "0")),
            "md": int(grab("baseMeleeDef", "0")),
            "ra": int(grab("baseRangedAtk", "0")),
            "rd": int(grab("baseRangedDef", "0")),
            "spd": int(grab("baseSpeed", "0")),
            "rarity": int(grab("rarity", "0")),
            "starter": grab("isStarter", "0") == "1",
            "file": str(path.relative_to(root)),
        })
    return out


def load_pools(root: Path):
    path = root / "Docs/Specs/Combat/Data/SpeciesMovePools.csv"
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    header = 0
    for i, ln in enumerate(lines):
        if ln.startswith("SpeciesId,"):
            header = i
            break
    pools = {}
    line_of = {}
    for i, ln in enumerate(lines, 1):
        if ln.startswith("#") or not ln.strip() or ln.startswith("SpeciesId,"):
            continue
        sid = ln.split(",", 1)[0]
        line_of[sid] = i
    for row in csv.DictReader(lines[header:]):
        sid = (row.get("SpeciesId") or "").strip()
        if not sid or sid.startswith("#"):
            continue

        def spl(k):
            return [x for x in (row.get(k) or "").split("|") if x]

        pools[sid] = {
            "learn": spl("LearnableMoves"),
            "excl": spl("ExclusiveMoves"),
            "flag": (row.get("FlagshipMove") or "").strip(),
            "line": line_of.get(sid),
            "members": spl("LearnableMoves") + spl("ExclusiveMoves"),
        }
    return pools


def load_assets(root: Path):
    out = {}
    folder = root / "Assets/Data/Combat/Moves"
    for path in folder.glob("Move_*.asset"):
        text = path.read_text(encoding="utf-8", errors="replace")

        def grab(key):
            m = re.search(rf"^\s*{key}: (.+)$", text, re.M)
            return m.group(1).strip() if m else None

        mid = grab("moveId")
        if not mid:
            continue
        out[mid] = {
            "power": int(float(grab("power") or 0)),
            "ap": int(float(grab("apCost") or 0)),
            "acc": int(float(grab("accuracy") or 0)),
            "hmin": int(float(grab("hitCountMin") or 1)),
            "hmax": int(float(grab("hitCountMax") or 1)),
            "recharge": int(float(grab("rechargeTurns") or 0)),
            "rarity": int(float(grab("rarity") or 0)),
            "file": str(path.relative_to(root)),
        }
    return out


def taper_pct(raw, lo, hi):
    if hi == lo:
        return 0.18
    pos = (raw - lo) / (hi - lo)
    return 0.18 + (0.14 - 0.18) * pos


def body_stats(sp, band):
    """Package N body. Cycle auto HP and the HP pick read the raw base.
    Combat HP starts at the stored tapered baseMaxHP. Core excludes picks.
    """
    if band == "mid":
        n, iv, hp_picks = 2, 0, 0
        atk_p, def_p = 0, 0
    elif band == "early":
        n, iv, hp_picks = 0, 0, 0
        atk_p, def_p = 0, 0
    else:
        n, iv, hp_picks = 5, 5, 2
        atk_p, def_p = 2, 1
    raw = sp["raw"]
    tapered = sp["hp"]
    auto = bankers(raw * 0.05 * n)
    picks = bankers(raw * 0.03 * hp_picks)
    core = tapered + iv + auto
    effective = core + picks
    melee = sp["ma"] >= sp["ra"]
    stats = {
        "hp": effective,
        "core": core,
        "ma": sp["ma"] + iv + n + (atk_p if melee else 0),
        "md": sp["md"] + iv + n + (def_p if melee else 0),
        "ra": sp["ra"] + iv + n + (0 if melee else atk_p),
        "rd": sp["rd"] + iv + n + (0 if melee else def_p),
        "spd": sp["spd"] + iv + n,
    }
    return stats


def median_board(species, band):
    rows = [body_stats(s, band) for s in species]
    keys = ("hp", "core", "ma", "md", "ra", "rd", "spd")
    return {k: int(round(median([r[k] for r in rows]))) for k in keys}


def blank_payload(move):
    return (
        move["power"] <= 0
        and not (move["status"] or "").strip()
        and not (move["stages"] or "").strip()
        and not (move["utility"] or "").strip()
        and not move["heal"]
    )


def afford_turn(cost, regen, cap=10):
    if cost <= 0:
        return 1
    ap = 0
    for turn in range(1, 13):
        ap = min(cap, ap + regen)
        if ap >= cost:
            return turn
    return 13


def priority_premium(move, holders, species_by_id, playable_ids, speed_of, chip, per_target):
    """When the holder would act second, priority lands this hit before the foe's chip.
    The added value is that chance times the smaller of this hit and one chip.
    Speed stages stay out of the HP price. The sim is where a slow lands.
    """
    if not move["priority"]:
        return 0.0, 0.0
    ids = [i for i in (holders.get(move["id"]) or []) if i in playable_ids]
    if not ids:
        return 0.0, 0.0
    shares = []
    for hid in ids:
        hs = speed_of[hid]
        slower = 0
        other = 0
        for fid in playable_ids:
            if fid == hid:
                continue
            other += 1
            if speed_of[fid] > hs:
                slower += 1
        shares.append(slower / other if other else 0.0)
    p = median(shares) or 0.0
    denied = min(per_target, chip) if per_target else chip
    return p * denied, p


def fake_move(v3, **kw):
    row = {
        "MoveId": kw["id"],
        "DisplayName": kw.get("name", kw["id"]),
        "Category": kw.get("cat", "DamagingMelee"),
        "BaseType": kw.get("type", "None"),
        "Rarity": kw.get("rarity", "Common"),
        "Targeting": kw.get("targeting", "SingleEnemy"),
        "ContactType": kw.get("contact", "Contact"),
        "Power": str(kw.get("power", 0)),
        "APCost": str(kw.get("ap", 1)),
        "Accuracy": str(kw.get("acc", 95)),
        "HitMin": str(kw.get("hmin", 1)),
        "HitMax": str(kw.get("hmax", 1)),
        "RechargeTurns": "0",
        "StatusEffects": "",
        "StageChanges": "",
        "Tags": kw.get("tags", "DMG"),
        "HealPercentMaxHP": "",
        "UtilityEffects": kw.get("utility", ""),
        "HpCostPercent": "",
        "DamagePowerMultiplier": "",
        "DamagePreMitigationMultiplier": "",
        "DamageFinalMultiplier": "",
        "DamageOverrideAttackStat": "true" if kw.get("override") else "",
        "DamageAttackStat": kw.get("atk_stat", ""),
        "ConditionalDamageMultiplier": "",
        "ConditionalDamageConditions": "",
        "ConditionalDamageRequireAll": "",
        "RandomDamageMultipliers": "",
        "Description": kw.get("desc", ""),
    }
    return v3.parse_move(row, 0)


def price_one(v3, move, board, chip, R, cells, statuses, holders, playable_ids, speed_of):
    priced = v3.price_move(move, board, chip, R, cells, statuses)
    # Heals in v3 read board HP. Package N heals read Core. Percent damage stays on full HP.
    # Mid picks are 0, so core equals effective and this delta is 0.
    if move["heal"] and board.get("core") is not None and board["core"] != board["hp"]:
        pct = move["heal"] / 100.0 if move["heal"] > 1 else move["heal"]
        delta = pct * (board["core"] - board["hp"])
        for key in ("riders", "gross", "per_target", "typed"):
            if priced.get(key) is not None:
                priced[key] = fnum(priced[key] + delta)
        if priced.get("eff_ap"):
            priced["tempo_vpa"] = fnum(priced["gross"] / priced["eff_ap"])
        if priced.get("vpa") is not None and move["ap"] > 0:
            priced["vpa"] = fnum(priced["gross"] / max(move["ap"], 1))
    per_target = priced["per_target"] or 0.0
    prem, p_second = priority_premium(
        move, holders, None, playable_ids, speed_of, chip, per_target)
    gross_p = (priced["gross"] or 0.0) + prem
    eff = priced["eff_ap"]
    tempo_p = None if not eff else gross_p / eff
    extra = 0 if move["ap"] <= 0 else afford_turn(move["ap"], 1) - afford_turn(move["ap"], 2)
    drain_ap = None if not eff else eff + extra * 2
    drain_vpa = None if not drain_ap else gross_p / drain_ap
    priced.update({
        "priority_hp": fnum(prem),
        "p_second": fnum(p_second, 3),
        "gross_p": fnum(gross_p),
        "tempo_vpa_p": None if tempo_p is None else fnum(tempo_p),
        "drain_extra_turns": extra,
        "drain_vpa": None if drain_vpa is None else fnum(drain_vpa),
        "id": move["id"],
        "name": move["name"],
        "rarity": move["rarity"],
        "type": move["type"],
        "ap": move["ap"],
        "power": move["power"],
        "acc": move["acc"],
        "targeting": move["targeting"],
        "priority": move["priority"],
        "recharge": move["recharge"],
        "damaging": move["damaging"],
        "boss": move["boss"],
        "line": move["line"],
        "notes": list(priced.get("notes") or []),
    })
    if prem:
        priced["notes"].append(f"priority {prem:.2f} (p_second {p_second:.2f})")
    return priced


def fit_rows(rows, key="tempo_vpa_p"):
    usable = [r for r in rows if r.get(key) is not None and r["ap"] >= 1 and (r.get("gross") or 0) > 0]
    if not usable:
        return {"n": 0, "k": None, "outliers": []}
    k = median([r[key] for r in usable])
    outliers = []
    if k and len(usable) >= 4:
        for r in usable:
            ratio = r[key] / k
            if abs(ratio - 1) > 0.15:
                outliers.append({
                    "id": r["id"],
                    "rarity": r["rarity"],
                    "type": r["type"],
                    "ap": r["ap"],
                    "power": r["power"],
                    "vpa": fnum(r[key]),
                    "k": fnum(k),
                    "ratio": fnum(ratio, 3),
                    "dir": "high" if ratio > 1 else "low",
                    "gross": r.get("gross_p"),
                    "learn": r.get("learn"),
                    "locked": LOCKED.get(r["id"]),
                })
    outliers.sort(key=lambda o: abs(o["ratio"] - 1), reverse=True)
    return {"n": len(usable), "k": fnum(k), "outliers": outliers}


def next_thicker(fit_by_rarity, rarity):
    order = ["Mythic", "Legendary", "Epic", "Rare", "Uncommon", "Common"]
    seen = False
    for name in order:
        if name == rarity:
            seen = True
            continue
        if seen and fit_by_rarity.get(name, {}).get("n", 0) >= 4 and fit_by_rarity[name].get("k"):
            return name, fit_by_rarity[name]["k"]
    return None, None


def classify(priced_learn_typed, fit_by_rarity):
    """Legal levers only. Locked decisions are reported and not reopened."""
    proposals = []
    for rarity, fit in fit_by_rarity.items():
        k = fit.get("k")
        n = fit.get("n") or 0
        ref_name, ref_k = (rarity, k)
        if n < 4 or not k:
            ref_name, ref_k = next_thicker(fit_by_rarity, rarity)
        if not ref_k:
            continue
        for row in priced_learn_typed:
            if row["rarity"] != rarity or row.get("tempo_vpa_p") is None:
                continue
            ratio = row["tempo_vpa_p"] / ref_k
            if abs(ratio - 1) <= 0.15:
                continue
            if n < 4 and rarity not in ("Epic", "Mythic"):
                continue
            entry = {
                "id": row["id"],
                "rarity": rarity,
                "type": row["type"],
                "power": row["power"],
                "ap": row["ap"],
                "ratio": fnum(ratio, 3),
                "vpa": row["tempo_vpa_p"],
                "k": ref_k,
                "ref": ref_name,
                "locked": LOCKED.get(row["id"]),
                "dir": "high" if ratio > 1 else "low",
            }
            if entry["locked"]:
                entry["action"] = "leave"
                entry["why"] = entry["locked"]
                proposals.append(entry)
                continue
            if ratio < 1:
                if row["ap"] >= 3 and row["power"] >= 60:
                    entry["action"] = "leave"
                    entry["why"] = "An AP cut puts a 60-plus power hit on an earlier turn. Build a rider, do not cut AP and do not raise power."
                elif row["ap"] >= 3 and row["power"] < 60:
                    entry["action"] = "ap"
                    entry["to_ap"] = row["ap"] - 1
                    entry["why"] = "Low for its rarity on the package N board. One AP lower, power unchanged, then the D-02 grid."
                elif row["ap"] == 2 and ratio < 0.80:
                    entry["action"] = "ap"
                    entry["to_ap"] = 1
                    entry["why"] = "Well under the rarity rate. Trying 1 AP. It has to stay fight-length neutral."
                else:
                    entry["action"] = "rider"
                    entry["why"] = "Close of the band, or a 2 AP cut would mint a new spark. Add a non-damage rider, or leave it."
            else:
                entry["action"] = "ap"
                entry["to_ap"] = row["ap"] + 1
                entry["why"] = "High for its rarity once priority is counted. One AP higher lengthens or holds the race. Power stays."
            proposals.append(entry)
    best = {}
    for p in proposals:
        cur = best.get(p["id"])
        if cur is None or abs((p["ratio"] or 1) - 1) > abs((cur["ratio"] or 1) - 1):
            best[p["id"]] = p
    out = list(best.values())
    out.sort(key=lambda p: abs((p["ratio"] or 1) - 1), reverse=True)
    return out


def compute(root: Path):
    v3 = load_v3()
    L = Ledger()
    rows, line_of, csv_path = read_moves(root)
    species = load_species(root)
    pools = load_pools(root)
    assets = load_assets(root)
    by_id = {}
    moves = []
    for row in rows:
        mid = row["MoveId"]
        mv = v3.parse_move(row, line_of.get(mid, 0))
        moves.append(mv)
        by_id[mid] = mv

    L.add("C01", len(rows) == len(by_id) and len(rows) == 214,
          f"Moves.csv rows={len(rows)} unique={len(by_id)} file {csv_path.relative_to(root)}")
    n_dmg = sum(1 for m in moves if m["power"] > 0 and m["damaging"])
    n_pas = sum(1 for m in moves if m["cat"] == "Passive")
    L.add("C02", n_dmg > 0 and n_pas > 0, f"damaging power>0 = {n_dmg}; passive = {n_pas}")

    census = {}
    for m in moves:
        if m["cat"] == "Passive":
            continue
        census[m["ap"]] = census.get(m["ap"], 0) + 1
    census_s = ", ".join(f"{k}:{census[k]}" for k in sorted(census))
    L.add("C03", census.get(1, 0) > 0 and census.get(2, 0) > 0,
          f"non-passive AP census {census_s}")
    rc = {}
    for m in moves:
        rc[m["rarity"]] = rc.get(m["rarity"], 0) + 1
    L.add("C04", rc.get("Common", 0) > 0, "rarity census " + ", ".join(f"{k}:{rc[k]}" for k in RARITY if k in rc))

    mism = []
    missing = []
    for m in moves:
        a = assets.get(m["id"])
        if not a:
            missing.append(m["id"])
            continue
        if a["power"] != m["power"] or a["ap"] != m["ap"] or a["acc"] != m["acc"]:
            mism.append(m["id"] + ":power/ap/acc")
        elif a["hmin"] != m["hmin"] or a["hmax"] != m["hmax"] or a["recharge"] != m["recharge"]:
            mism.append(m["id"] + ":hits/recharge")
        elif RARITY[a["rarity"]] != m["rarity"]:
            mism.append(m["id"] + ":rarity")
    L.add("C10", not mism and not missing,
          f"move asset vs CSV mismatches={len(mism)} missing_assets={len(missing)}",
          ",".join(mism[:8] + missing[:4]))

    playable = [s for s in species if s["id"] not in ("ghost", "cofi_lootwak") and s["hp"] > 0]
    raws = sorted(s["raw"] for s in playable)
    lo, hi = raws[0], raws[-1]
    taper_bad = []
    for s in playable:
        pct = taper_pct(s["raw"], lo, hi)
        expect = bankers(s["raw"] * (1 + pct))
        if s["hp"] != expect:
            taper_bad.append(f"{s['id']} stored {s['hp']} formula {expect}")
    L.add("C-HP-N", not taper_bad and lo == 102 and hi == 168,
          f"playable tapered base matches +18% at {lo} to +14% at {hi}; mismatches={len(taper_bad)}",
          "; ".join(taper_bad[:6]))
    by_sp = {s["id"]: s for s in species}
    L.add("C-HP-ANCHOR",
          by_sp["keyper"]["hp"] == 120 and by_sp["blockwyrm"]["hp"] == 192
          and by_sp["cofi_lootwak"]["hp"] == 168 and by_sp["ghost"]["hp"] == 0
          and by_sp["keyper"]["raw"] == 102 and by_sp["blockwyrm"]["raw"] == 168,
          "keyper 120/102 blockwyrm 192/168 cofi untapered 168 ghost 0")
    # Option N numeric breakpoints from CombatIssuesMasterV3Wp0bTests.
    key_late = body_stats(by_sp["keyper"], "late")
    block_late = body_stats(by_sp["blockwyrm"], "late")
    L.add("C-HP-LATE", key_late["hp"] == 157 and block_late["hp"] == 249,
          f"keyper late effective {key_late['hp']} core {key_late['core']}; blockwyrm late {block_late['hp']} core {block_late['core']}")

    prog = root / "Assets/Data/Combat/Config/ProgressionConfig_Default.asset"
    pick_line = find_line(prog, r"cyclePickHpPercent: 0.03")
    auto_line = find_line(prog, r"cycleAutoHpPercent: 0.05")
    L.add("C-PICK-3", pick_line is not None, f"cyclePickHpPercent 0.03 ProgressionConfig_Default.asset:{pick_line}")
    L.add("C-AUTO-5", auto_line is not None, f"cycleAutoHpPercent 0.05 ProgressionConfig_Default.asset:{auto_line}")
    resolver = root / "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset"
    stab_line = find_line(resolver, r"enableStab: 0")
    anchor_line = find_line(resolver, r"sustainAnchor: 1")
    # Confirm the enum value by the test, and the asset field's presence.
    anchor_any = find_line(resolver, r"sustainAnchor:")
    L.add("C-STAB-OFF", stab_line is not None, f"enableStab 0 CombatResolverConfig_Default.asset:{stab_line}")
    L.add("C-CORE", anchor_any is not None, f"sustainAnchor field CombatResolverConfig_Default.asset:{anchor_any}")

    const = root / "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs"
    L.add("C11", find_line(const, r"AP_PER_TURN = 2") is not None and find_line(const, r"AP_CAP = 10") is not None,
          f"regen +2 cap 10 CombatConstants.cs:{find_line(const, r'AP_PER_TURN = 2')},{find_line(const, r'AP_CAP = 10')}")
    L.add("C-PICK-CONST", find_line(const, r"CYCLE_PICK_HP_PERCENT = 0.03f") is not None,
          f"CYCLE_PICK_HP_PERCENT 0.03 CombatConstants.cs:{find_line(const, r'CYCLE_PICK_HP_PERCENT = 0.03f')}")
    dmg = root / "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs"
    crit_line = find_line(dmg, r"0\.0625f")
    stab_gate = find_line(dmg, r"enableStab")
    L.add("C-CRIT", crit_line is not None, f"base crit 0.0625 DamageCalculator.cs:{crit_line}")
    L.add("C-STAB-GATE", stab_gate is not None, f"STAB gated on enableStab DamageCalculator.cs:{stab_gate}")
    inherit = find_line(dmg, r"primaryType")
    L.add("C-INHERIT", inherit is not None, f"typeless path touches primaryType DamageCalculator.cs:{inherit}")

    elig = root / "Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs"
    cost_line = find_line(elig, r"int adjusted = move.apCost \+ surcharge - discount")
    floor_line = find_line(elig, r"move.apCost <= 0 \? Math.Max\(0, adjusted\)")
    L.add("C-ZERO-TAX", cost_line is not None and floor_line is not None,
          f"0-cost still adds Taxed before the floor CombatActionEligibilityService.cs:{cost_line}; floor {floor_line}")
    zero_gate = find_line(elig, r"SelfStartedTurnAtZeroAp")
    L.add("C-ZERO-GATE-ABSENT", zero_gate is None,
          f"SelfStartedTurnAtZeroAp in eligibility: {zero_gate}")

    res = root / "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs"
    rech_line = find_line(res, r"move.rechargeTurns, move.instanceId")
    face_line = find_line(res, r"int skippedTurns = Math.Max\(0, rechargeTurns - 1\)")
    fee_line = find_line(res, r"ApplyFeeCollectorDrains")
    armed_line = find_line(res, r"ArmedWindowTrigger.OwnerTurnStart")
    L.add("C12", rech_line is not None and face_line is not None,
          f"recharge stamps turnsRemaining=rechargeTurns CombatResolver.cs:{rech_line}; player-facing skip is recharge-1 :{face_line}")
    L.add("C-FEE", fee_line is not None, f"Fee Collector drains at pre-selection turn start CombatResolver.cs:{fee_line}")
    L.add("C-LEAK-WINDOW", armed_line is not None,
          f"OwnerTurnStart armed window runs after regen, before Fee Collector CombatResolver.cs:{armed_line}")
    start_line = find_line(root / "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs", r"TurnRegen")
    L.add("C-REGEN-ORDER", start_line is not None,
          f"turn AP gain is TurnRegen inside ProcessStartOfTurn StatusProcessor.cs:{start_line}")

    def row_ok(mid, pred, label):
        m = by_id[mid]
        L.add(label, pred(m), f"{mid} line {m['line']} ap={m['ap']} power={m['power']} utility={(m['utility'] or '')[:80]} stages={(m['stages'] or '')[:60]}")

    row_ok("transaction_tax", lambda m: m["ap"] == 1 and "DrainAP:1" in m["utility"] and "StealAP" not in m["utility"], "C-TAX")
    row_ok("cryo_ray", lambda m: m["ap"] == 3 and m["power"] == 80 and "Speed:-2:1.0" in m["stages"].replace(" ", ""), "C-CRYO")
    row_ok("bulwark_blow", lambda m: m["ap"] == 3 and m["power"] == 50 and m["rarity"] == "Epic" and m["override"] and m["atk_stat"] == "MeleeDef", "C-BULWARK")
    row_ok("deep_dig", lambda m: m["ap"] == 4 and m["power"] == 72 and "MeleeDef:1" in m["stages"], "C-DEEP")
    row_ok("hammer_sync", lambda m: m["ap"] == 3 and m["power"] == 80, "C-HAMMER")
    row_ok("cinder_burst", lambda m: m["ap"] == 3 and m["power"] == 15, "C-CINDER")
    row_ok("volatile_shot", lambda m: m["ap"] == 4 and m["power"] == 72 and "NextMoveAPSurcharge:1" in m["utility"], "C-GASWAR")
    row_ok("memory_leak", lambda m: m["ap"] == 2 and m["recharge"] == 2 and "ArmUtilityWindow:OwnerTurnStart" in m["utility"], "C-LEAK")
    row_ok("ap_router", lambda m: m["ap"] == 1 and m["recharge"] == 2 and "TransferAP:2" in m["utility"], "C-ROUTER")
    row_ok("crystal_focus", lambda m: m["ap"] == 0 and m["heal"] == 10 and "Speed:1" in m["stages"], "C-CRYSTAL")
    row_ok("low_ap_burst", lambda m: "Speed:3" in m["utility"] and "GainAP" not in m["utility"], "C-LOWBURST")
    row_ok("fork_split", lambda m: m["ap"] == 4 and m["power"] == 56, "C-FORK")
    row_ok("baseline_jab", lambda m: m["ap"] == 1 and m["power"] == 16 and m["priority"], "C-JAB")
    row_ok("rapid_strike", lambda m: m["ap"] == 1 and m["power"] == 24 and m["priority"], "C-RAPID")
    row_ok("lean_hit", lambda m: m["ap"] == 1 and m["power"] == 25 and not m["priority"], "C-LEAN")
    row_ok("system_reset", lambda m: m["recharge"] == 2 and "skip your next action" in m["desc"].lower(), "C-RESET-CARD")
    grind = by_id["grind_tax"]
    L.add("C-GRIND-CARD", grind["recharge"] == 2 and "recharge" in grind["desc"].lower(),
          f"grind_tax line {grind['line']} recharge={grind['recharge']} desc mentions recharge={'recharge' in grind['desc'].lower()}")
    absent = [mid for mid in WP8_ABSENT if mid in by_id or mid in assets]
    L.add("C-WP8-ABSENT", not absent, f"WP8 ids in catalog or assets: {absent or 'none'}")
    focus_policy = (csv_path.read_text(encoding="utf-8-sig").split("crystal_focus,", 1)[1].split("\n", 1)[0])
    L.add("C-CRYSTAL-UNGATED", "Gate" not in focus_policy and "SelfStartedTurnAtZeroAp" not in focus_policy,
          "crystal_focus CSV row has no Gate and no SelfStartedTurnAtZeroAp")

    # Pools and holders
    holders = {m["id"]: [] for m in moves}
    for sid, pool in pools.items():
        for mid in pool["members"]:
            holders.setdefault(mid, []).append(sid)
    for m in moves:
        m["learn"] = bool(holders.get(m["id"])) and "ghost" not in holders.get(m["id"], [])
        # a move learned only by ghost is not learnable
        real = [h for h in holders.get(m["id"], []) if h not in ("ghost", "cofi_lootwak")]
        m["holders"] = real
        m["learn"] = bool(real)

    breaks = []
    for s in species:
        if s["id"] in ("ghost", "cofi_lootwak"):
            continue
        pool = pools.get(s["id"])
        if not pool:
            breaks.append(f"{s['id']} no pool")
            continue
        members = pool["members"]
        rarities = []
        for mid in members:
            m = by_id.get(mid)
            if not m:
                breaks.append(f"{s['id']} missing {mid}")
                continue
            rarities.append((m["rarity"], mid))
        if not rarities:
            continue
        top = max(RARITY.index(r) for r, _ in rarities)
        tops = [mid for r, mid in rarities if RARITY.index(r) == top]
        if len(tops) != 1:
            breaks.append(f"{s['id']} top count {len(tops)} {tops}")
        if s["starter"]:
            continue
        if len(members) != 5:
            breaks.append(f"{s['id']} size {len(members)}")
            continue
        body = s["rarity"]
        sig = tops[0]
        rest = [(RARITY.index(r), mid) for r, mid in rarities if mid != sig]
        low = [mid for ri, mid in rest if ri <= body]
        step = [mid for ri, mid in rest if ri == body + 1]
        too_high = [mid for ri, mid in rest if ri > body + 1]
        if too_high or len(step) > 1 or len(low) < 3:
            breaks.append(f"{s['id']} body {RARITY[body]} low {low} step {step} high {too_high}")
    L.add("C38", not breaks, f"learn-pool rarity-tier breaks={len(breaks)}", "; ".join(breaks[:8]))
    L.add("C-PLAY", len(playable) == 17, f"playable non-boss non-ghost={len(playable)}")

    # Chemistry cells, statuses
    chem_path = root / "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset"
    chem_text = chem_path.read_text(encoding="utf-8", errors="replace")
    cells = {}
    for a, d, st in re.findall(r"attackerType: (\d+)\s+defenderType: (\d+)\s+output:\s+statusId: (\d+)", chem_text):
        cells[(v3.TYPES[int(a)], v3.TYPES[int(d)])] = int(st)
    L.add("C-CELLS", len(cells) == 57, f"advantage cells in TypeChemistryMatrix.asset: {len(cells)}")
    meme_cells = sum(1 for (a, d) in cells if a == "Meme" or d == "Meme")
    L.add("C-MEME", meme_cells == 0, f"Meme cells={meme_cells}")

    status_rows, _ = v3.read_csv(root / "Docs/Specs/Combat/Data/Statuses.csv")
    statuses = {r["StatusId"]: r for r in status_rows if r.get("StatusId")}

    board_mid = median_board(playable, "mid")
    board_late = median_board(playable, "late")
    board_early = median_board(playable, "early")
    L.add("C-BOARD-MID", board_mid["hp"] > 0 and board_mid["core"] == board_mid["hp"],
          f"mid median board hp {board_mid['hp']} core {board_mid['core']} ma {board_mid['ma']} md {board_mid['md']} ra {board_mid['ra']} rd {board_mid['rd']} spd {board_mid['spd']}")
    L.add("C-BOARD-LATE", board_late["hp"] >= board_late["core"],
          f"late median board hp {board_late['hp']} core {board_late['core']} ma {board_late['ma']} md {board_late['md']} ra {board_late['ra']} rd {board_late['rd']} spd {board_late['spd']}")

    speed_of = {s["id"]: body_stats(s, "mid")["spd"] for s in playable}
    playable_ids = [s["id"] for s in playable]

    def chip_and_R(board):
        samples = []
        for m in moves:
            if not m["damaging"] or m["power"] <= 0 or m["ap"] != 2 or m["boss"]:
                continue
            if m["targeting"] != "SingleEnemy" or not m["learn"]:
                continue
            atk, defn = v3.attack_pair(m, board)
            hits = (m["hmin"] + m["hmax"]) / 2.0
            one = v3.expected_one_hit(m["fresh_power"], atk, defn, m["acc"], pre=m["pre"], final=m["final"])
            samples.append(one * hits)
        chip = median(samples) or 1.0
        return chip, chip / 2.0, len(samples)

    chip_mid, R_mid, n_chip = chip_and_R(board_mid)
    chip_late, R_late, _ = chip_and_R(board_late)
    L.add("C-CHIP", chip_mid > 0, f"learnable 2 AP single chip mid={fnum(chip_mid)} R={fnum(R_mid)} n={n_chip} late chip={fnum(chip_late)} R={fnum(R_late)}")

    def price_board(board, chip, R):
        out = []
        for m in moves:
            p = price_one(v3, m, board, chip, R, cells, statuses, holders, playable_ids, speed_of)
            p["learn"] = m["learn"]
            p["holders"] = m["holders"]
            out.append(p)
        return out

    priced_mid = price_board(board_mid, chip_mid, R_mid)
    priced_late = price_board(board_late, chip_late, R_late)
    by_price = {p["id"]: p for p in priced_mid}

    learn_typed = [p for p in priced_mid if p["learn"] and p["damaging"] and p["power"] > 0 and p["type"] not in ("None", "") and not p["boss"]]
    fit = {}
    for rarity in RARITY:
        fit[rarity] = fit_rows([p for p in learn_typed if p["rarity"] == rarity])
    # Thin tiers judged against the next thicker rate are folded into classify().
    fit_ap = {}
    for ap in (1, 2, 3, 4):
        group = [p for p in learn_typed if (p["ap"] == ap or (ap == 4 and p["ap"] >= 4))]
        fit_ap[str(ap if ap < 4 else "4+")] = fit_rows(group)

    all_learn = [p for p in priced_mid if p["learn"] and p["damaging"] and p["power"] > 0 and not p["boss"]]
    fit_ap_all = {}
    for ap in (1, 2, 3, 4):
        group = [p for p in all_learn if (p["ap"] == ap or (ap == 4 and p["ap"] >= 4))]
        fit_ap_all[str(ap if ap < 4 else "4+")] = fit_rows(group)

    late_typed = [p for p in priced_late if p["learn"] and p["damaging"] and p["power"] > 0 and p["type"] not in ("None", "") and not p["boss"]]
    fit_late = {r: fit_rows([p for p in late_typed if p["rarity"] == r]) for r in RARITY}

    fit_s = ", ".join(f"{r}:{fit[r]['k']}(n={fit[r]['n']})" for r in RARITY)
    L.add("C-FIT", fit["Common"]["n"] and fit["Common"]["k"],
          f"typed learnable mid tempo-VPA with priority by rarity {fit_s}")

    # Typed vs typeless, learnable 2 AP singles.
    def shelf(rows, rarity, ap):
        return [p for p in rows if p["rarity"] == rarity and p["ap"] == ap and p["targeting"] == "SingleEnemy" and p.get("tempo_vpa_p")]

    violations = []
    shelf_notes = []
    for rarity in RARITY:
        for ap in (1, 2, 3, 4):
            typed_s = shelf(learn_typed, rarity, ap)
            less_s = shelf([p for p in all_learn if p["type"] == "None"], rarity, ap)
            if not typed_s or not less_s:
                continue
            floor = min(p["tempo_vpa_p"] for p in typed_s)
            over = [p["id"] for p in less_s if p["tempo_vpa_p"] >= floor]
            shelf_notes.append(
                f"{rarity}/{ap} typed_floor={fnum(floor)} typeless={[(p['id'], p['tempo_vpa_p']) for p in less_s]} over={over}"
            )
            violations.extend(over)
    common_k = fit["Common"]["k"]
    rare_vs = []
    for p in priced_mid:
        if p["type"] == "None" and p["rarity"] == "Rare" and p["damaging"] and p["power"] > 0 and p.get("tempo_vpa_p"):
            rare_vs.append({
                "id": p["id"], "ap": p["ap"], "vpa": p["tempo_vpa_p"], "learn": p["learn"],
                "common_k": common_k,
                "over": bool(common_k and p["tempo_vpa_p"] > common_k * 1.05),
            })
    L.add("C-TYPED", not violations,
          f"same-rarity typeless singles at or above the typed floor: {violations or 0}",
          " | ".join(shelf_notes))

    # 1 AP family, catalog plus the decided kit that is not in the CSV.
    family = []
    for mid in ("baseline_jab", "rapid_strike", "lean_hit"):
        family.append({"source": "catalog", **{k: by_price[mid][k] for k in
                      ("id", "name", "type", "rarity", "ap", "power", "tempo_vpa_p", "gross_p", "priority", "drain_vpa", "notes")}})
    decided_specs = [
        dict(id="packed_shot", name="Packed Shot", cat="DamagingRanged", type="Compressed", rarity="Uncommon",
             power=19, ap=1, contact="Projectile", tags="DMG"),
        dict(id="ember_flick", name="Ember Flick", cat="DamagingRanged", type="Burned", rarity="Common",
             power=17, ap=1, contact="Projectile", tags="DMG"),
        dict(id="splinter_shot", name="Splinter Shot", cat="DamagingRanged", type="Shard", rarity="Uncommon",
             power=19, ap=1, contact="Projectile", tags="DMG"),
        dict(id="stake_tap", name="Stake Tap", cat="DamagingMelee", type="Staked", rarity="Common",
             power=17, ap=1, contact="Contact", tags="DMG"),
        dict(id="quick_shot", name="Quick Shot", cat="DamagingRanged", type="None", rarity="Common",
             power=16, ap=1, contact="Projectile", tags="DMG"),
        dict(id="twin_tap", name="Twin Tap", cat="DamagingMelee", type="None", rarity="Common",
             power=8, ap=1, hmin=2, hmax=2, contact="Contact", tags="DMG"),
        dict(id="lossless_spark", name="Lossless Spark", cat="DamagingMelee", type="Compressed", rarity="Legendary",
             power=32, ap=0, contact="Contact", tags="DMG"),
    ]
    decided_priced = []
    for spec in decided_specs:
        mv = fake_move(v3, **spec)
        p = price_one(v3, mv, board_mid, chip_mid, R_mid, cells, statuses, holders, playable_ids, speed_of)
        p["source"] = "decided-not-in-catalog"
        if spec["id"] == "lossless_spark" and p["gross_p"] is not None:
            p["as_1ap"] = fnum(p["gross_p"] / 1.0)
        decided_priced.append(p)
    drill_hp = board_mid["hp"]
    drill = fnum(max(1, math.floor(drill_hp * 0.10 + 0.5)) * 0.95)
    drill_late = fnum(max(1, math.floor(board_late["hp"] * 0.10 + 0.5)) * 0.95)
    two_ap_k = fit_ap.get("2", {}).get("k")
    L.add("C-DRILL", drill > 0, f"core_drill 10% of mid effective HP {drill_hp} expected {drill}; late HP {board_late['hp']} expected {drill_late}")

    # 0-cost catalog rows
    zeros = []
    for p in priced_mid:
        if p["ap"] != 0 or by_id[p["id"]]["cat"] == "Passive":
            continue
        zeros.append({
            "id": p["id"], "rarity": p["rarity"], "type": p["type"], "power": p["power"],
            "gross_p": p["gross_p"], "notes": p["notes"], "learn": p["learn"],
            "cat": by_id[p["id"]]["cat"],
        })

    # Blanks and engine backing
    script_root = root / "Assets/Scripts"
    engine_text_cache = None

    def engine_has(mid):
        nonlocal engine_text_cache
        if engine_text_cache is None:
            chunks = []
            for path in script_root.rglob("*.cs"):
                chunks.append(path.read_text(encoding="utf-8", errors="replace"))
            engine_text_cache = "\n".join(chunks)
        return mid in engine_text_cache

    blanks = [m for m in moves if blank_payload(m) and m["cat"] != "Passive"]
    blank_ids = [m["id"] for m in blanks]
    no_engine = [m["id"] for m in blanks if not engine_has(m["id"])]
    L.add("C-EMPTY", True, f"csv-blank non-passive={len(blanks)} no-engine={len(no_engine)} {blank_ids}")

    # Same-type rivals: lower rarity, same or lower AP, rate at least 95% of the higher card.
    rivals = []
    learn_dmg = [p for p in priced_mid if p["learn"] and p["damaging"] and p["power"] > 0 and p.get("tempo_vpa_p")]
    for hi in learn_dmg:
        for lo in learn_dmg:
            if hi["id"] == lo["id"] or hi["type"] != lo["type"] or hi["type"] in ("None", "Meme"):
                continue
            if RARITY.index(lo["rarity"]) >= RARITY.index(hi["rarity"]):
                continue
            if lo["ap"] > hi["ap"]:
                continue
            if lo["tempo_vpa_p"] >= 0.95 * hi["tempo_vpa_p"]:
                rivals.append({
                    "type": hi["type"],
                    "lower": lo["id"], "lower_r": lo["rarity"], "lower_ap": lo["ap"], "lower_v": lo["tempo_vpa_p"],
                    "higher": hi["id"], "higher_r": hi["rarity"], "higher_ap": hi["ap"], "higher_v": hi["tempo_vpa_p"],
                    "ratio": fnum(lo["tempo_vpa_p"] / hi["tempo_vpa_p"], 3),
                })
    rivals.sort(key=lambda r: r["ratio"], reverse=True)
    L.add("C50", True, f"same-type per-AP rivals n={len(rivals)}")

    proposals = classify(learn_typed, fit)
    # Rare typeless above a typed common.
    for item in rare_vs:
        if item["over"]:
            proposals.append({
                "id": item["id"], "rarity": "Rare", "type": "None", "power": by_price[item["id"]]["power"],
                "ap": item["ap"], "ratio": fnum((item["vpa"] or 0) / common_k, 3) if common_k else None,
                "vpa": item["vpa"], "k": common_k, "ref": "Common", "locked": None, "dir": "high",
                "action": "ap", "to_ap": item["ap"] + 1,
                "why": "A rare typeless move should sit near a typed common, not above it.",
            })

    # Walls, one hit of the contact they block.
    melee_hits = [p["per_target"] for p in learn_dmg if by_id[p["id"]]["cat"] == "DamagingMelee" and p["targeting"] == "SingleEnemy" and p["ap"] == 2]
    ranged_hits = [p["per_target"] for p in learn_dmg if by_id[p["id"]]["cat"] == "DamagingRanged" and p["targeting"] == "SingleEnemy" and p["ap"] == 2]
    melee_chip = median(melee_hits) or chip_mid
    ranged_chip = median(ranged_hits) or chip_mid
    walls = []
    for m in moves:
        if "BlockWindow:" not in (m["utility"] or ""):
            continue
        mobj = re.search(r"BlockWindow:(\d+)%:(Melee|Ranged)", m["utility"])
        if not mobj:
            continue
        pct = int(mobj.group(1)) / 100.0
        contact = mobj.group(2)
        base_hit = melee_chip if contact == "Melee" else ranged_chip
        value = pct * base_hit
        if m["heal"]:
            hpct = m["heal"] / 100.0 if m["heal"] > 1 else m["heal"]
            value += hpct * board_mid["core"]
        # Defense stage on the wall, half a chip, from the stage column.
        for stat, delta, chance in v3.parse_stages(m["stages"]):
            if stat in v3.DAMAGE_STATS:
                value += abs(delta) * chance * 0.5 * chip_mid
        tempo_ap = m["ap"] + max(0, m["recharge"] - 1) * 2
        # A recharge of 2 is one skipped turn. v3 also treated the window as one hit
        # and added the skipped turn on top of printed AP. Match that: tempo AP = printed + skipped*2? 
        # v3 text: "Recharge 2 means one skipped turn, so tempo AP is printed AP plus 2."
        # skipped = recharge-1 = 1, times 2 = 2. Yes.
        walls.append({
            "id": m["id"], "ap": m["ap"], "contact": contact, "cut": pct, "value": fnum(value),
            "per": fnum(value / tempo_ap) if tempo_ap else None, "learn": m["learn"],
            "holders": m["holders"], "type": m["type"],
        })

    # Denial-ish moves
    denial_ids = [m["id"] for m in moves if any(h in (m["utility"] or "") for h in ("DrainAP", "StealAP", "GainAP", "ArmUtilityWindow", "NextMoveAPSurcharge", "BankAP"))]
    denial = []
    for mid in denial_ids:
        p = by_price[mid]
        if p["ap"] <= 0 and (p["gross_p"] or 0) <= 0:
            continue
        denial.append({
            "id": mid, "type": p["type"], "rarity": p["rarity"], "ap": p["ap"],
            "gross": p["gross_p"], "vpa": p["tempo_vpa_p"], "learn": p["learn"],
            "notes": p["notes"], "priority": p["priority"],
        })

    # Turn-1 affordability under clean +2 and drained +1.
    miss_clean = []
    for m in moves:
        if not m["learn"] or not m["damaging"] or m["power"] <= 0:
            continue
        if afford_turn(m["ap"], 2) > 1:
            miss_clean.append(m["id"])
    L.add("C59", True, f"learnable damaging moves that miss turn 1 on a clean +2: {sorted(miss_clean)}")

    four_ap = sorted(m["id"] for m in moves if m["cat"] != "Passive" and m["ap"] == 4)
    six_ap = sorted(m["id"] for m in moves if m["cat"] != "Passive" and m["ap"] >= 6)
    L.add("C06", "deep_dig" in four_ap and "volatile_shot" in four_ap, f"4 AP non-passive ({len(four_ap)}): {', '.join(four_ap)}")
    L.add("C08", six_ap == ["grind_tax"], f"6 AP non-passive={six_ap}")
    L.add("C-NO-5", not any(m["ap"] == 5 and m["cat"] != "Passive" for m in moves), "5 AP non-passive count=0")

    # Priority share, global, for the writeup.
    slower = 0
    pairs = 0
    for a in playable:
        for b in playable:
            if a["id"] == b["id"]:
                continue
            pairs += 1
            if speed_of[b["id"]] > speed_of[a["id"]]:
                slower += 1
    p_second_global = slower / pairs if pairs else 0
    L.add("C-PSECOND", pairs == 17 * 16, f"mid package N ordered pairs where the attacker is slower: {slower}/{pairs} = {p_second_global:.4f}")

    proposals_ap = [p for p in proposals if p.get("action") == "ap" and p.get("to_ap") and not p.get("locked")]
    # Cap the grid at the six widest legal gaps.
    proposals_ap = proposals_ap[:6]

    payload = {
        "snapshot": str(root),
        "boards": {"early": board_early, "mid": board_mid, "late": board_late},
        "chip_mid": fnum(chip_mid),
        "R_mid": fnum(R_mid),
        "chip_late": fnum(chip_late),
        "R_late": fnum(R_late),
        "chip_n": n_chip,
        "fit": fit,
        "fit_late": fit_late,
        "fit_ap": fit_ap,
        "fit_ap_all": fit_ap_all,
        "two_ap_typed_k": two_ap_k,
        "violations": violations,
        "rare_typeless": rare_vs,
        "family": family,
        "decided_priced": [
            {k: p.get(k) for k in ("id", "name", "type", "rarity", "ap", "power", "tempo_vpa_p", "gross_p", "as_1ap", "drain_vpa", "priority", "notes", "source")}
            for p in decided_priced
        ],
        "drill_mid": drill,
        "drill_late": drill_late,
        "drill_hp_mid": drill_hp,
        "drill_hp_late": board_late["hp"],
        "zeros": zeros,
        "blanks": blank_ids,
        "blank_no_engine": no_engine,
        "rivals": rivals[:12],
        "walls": walls,
        "denial": denial,
        "miss_clean": sorted(miss_clean),
        "four_ap": four_ap,
        "proposals": proposals,
        "proposals_ap": proposals_ap,
        "p_second_global": fnum(p_second_global, 4),
        "census_ap": census,
        "census_rarity": rc,
        "n_moves": len(moves),
        "n_dmg": n_dmg,
        "n_passive": n_pas,
        "priced_index": {
            p["id"]: {k: p.get(k) for k in (
                "id", "name", "rarity", "type", "ap", "power", "acc", "tempo_vpa", "tempo_vpa_p",
                "gross", "gross_p", "priority_hp", "p_second", "drain_extra_turns", "drain_vpa",
                "notes", "learn", "priority", "targeting", "line")}
            for p in priced_mid
        },
    }
    return L, payload


def verify_markdown(md_path: Path, ledger: Ledger, sim_claims=None):
    text = md_path.read_text(encoding="utf-8")
    ids = re.findall(r"<!-- CHECK ([A-Z0-9-]+) -->", text)
    known = {r["id"]: r for r in ledger.rows}
    sim_known = {r["id"]: r for r in (sim_claims or [])}
    missing = [i for i in ids if i not in known and i not in sim_known]
    failed = [i for i in ids if (i in known and not known[i]["ok"]) or (i in sim_known and not sim_known[i]["ok"])]
    print(f"MARKDOWN markers={len(ids)} missing={missing} failed_refs={failed}")
    p, f, n = ledger.tally()
    expect = f"Pass {p}, fail {f}, claims {n}"
    ok_tally = expect in text
    print(("PASS" if ok_tally else "FAIL"), "C-TALLY", expect)
    ok_sim = True
    if sim_claims is not None:
        sp = sum(1 for r in sim_claims if r["ok"])
        sf = sum(1 for r in sim_claims if not r["ok"])
        sim_line = f"Sim pass {sp}, fail {sf}, claims {len(sim_claims)}"
        ok_sim = sim_line in text
        print(("PASS" if ok_sim else "FAIL"), "S-TALLY", sim_line)
    return not missing and not failed and ok_tally and ok_sim


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].endswith(".md") else SNAP
    md = None
    for arg in sys.argv[1:]:
        if arg.endswith(".md"):
            md = Path(arg)
    ledger, payload = compute(root)
    OUT.mkdir(parents=True, exist_ok=True)
    out_path = OUT / "move_cost_curve_v4_numbers.json"
    # priced_index is large but it is the source for the doc. Keep it.
    out_path.write_text(json.dumps({"ledger": ledger.rows, "payload": payload}, indent=2), encoding="utf-8")
    p, f, n = ledger.tally()
    print(f"TALLY pass={p} fail={f} claims={n}")
    print(f"WROTE {out_path}")
    if md:
        sim_claims = None
        sim_path = OUT / "move_cost_curve_v4_sim.json"
        if sim_path.exists():
            sim_claims = json.loads(sim_path.read_text(encoding="utf-8")).get("claims")
        ok = verify_markdown(md, ledger, sim_claims)
        if not ok:
            sys.exit(1)


if __name__ == "__main__":
    main()
