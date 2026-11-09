#!/usr/bin/env python3
"""Move cost curve v5 checker.

Re-reads the combat snapshot and prints PASS/FAIL for every current-data
claim. Writes move_cost_curve_v5_facts.json next to this script (or $MCC_OUT).
Does not modify the snapshot or the repo. Stdlib plus the snapshot's v3 pricer,
imported read-only.

Usage:
  python3 move_cost_curve_v5_check.py /path/to/snapshot [analysis.md]
"""
from __future__ import annotations

import csv
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
TYPES = ["None", "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked",
         "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme"]
WP8 = [
    "packed_shot", "ember_flick", "splinter_shot", "stake_tap", "quick_shot",
    "twin_tap", "core_drill", "lossless_spark", "trickle_charge", "backtrace",
    "double_spend_guard", "keepalive",
]
LOCKED = [
    "bulwark_blow", "volatile_shot", "chain_arc", "yield_spike", "deep_dig",
    "hammer_sync", "fork_split", "cinder_burst", "cipher_burst", "cryo_ray",
]
BLANK_SUPPORT = [
    "position_swap", "ap_donation", "damage_intercept", "effect_relay",
    "ap_redistribution", "relay_packet",
]


def load_v3(snap: Path):
    path = snap / "Docs/Combat/Design/move_cost_curve_v3_check.py"
    spec = importlib.util.spec_from_file_location("mcc_v3_pricer", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def find_line(path: Path, pattern: str, nth: int = 1):
    rx = re.compile(pattern)
    seen = 0
    for i, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if rx.search(line):
            seen += 1
            if seen == nth:
                return i
    return None


def fnum(x, nd=2):
    if x is None:
        return None
    return round(float(x) + 0.0, nd)


def median(xs):
    ys = sorted(float(x) for x in xs)
    if not ys:
        return None
    n = len(ys)
    mid = n // 2
    if n % 2:
        return ys[mid]
    return (ys[mid - 1] + ys[mid]) / 2.0


def bankers(x):
    # Matches the v4 curve's half-up integer used for cycle auto and picks.
    import math
    return int(math.floor(float(x) + 0.5))


class Ledger:
    def __init__(self):
        self.rows = []

    def add(self, cid, ok, evidence):
        self.rows.append({"id": cid, "ok": bool(ok), "evidence": evidence})
        print(f"{'PASS' if ok else 'FAIL'} {cid} {evidence}")


def read_moves(root: Path):
    path = root / "Docs/Specs/Combat/Data/Moves.csv"
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    header = 0
    for i, ln in enumerate(lines):
        if ln.startswith("MoveId,"):
            header = i
            break
    rows = list(csv.DictReader(lines[header:]))
    rows = [r for r in rows if r.get("MoveId") and not r["MoveId"].startswith("#")]
    line_of = {}
    for i, ln in enumerate(lines, 1):
        if not ln or ln.startswith("#") or ln.startswith("MoveId,"):
            continue
        line_of[ln.split(",", 1)[0]] = i
    return rows, line_of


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
            "type_i": int(grab("primaryType", "0") or 0),
            "type": TYPES[int(grab("primaryType", "0") or 0)],
            "sec_i": int(grab("secondaryType", "0") or 0),
            "hp": int(grab("baseMaxHP", "0") or 0),
            "raw": int(grab("rawBaseMaxHP", grab("baseMaxHP", "0")) or 0),
            "ma": int(grab("baseMeleeAtk", "0") or 0),
            "md": int(grab("baseMeleeDef", "0") or 0),
            "ra": int(grab("baseRangedAtk", "0") or 0),
            "rd": int(grab("baseRangedDef", "0") or 0),
            "spd": int(grab("baseSpeed", "0") or 0),
            "rarity": int(grab("rarity", "0") or 0),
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
    line_of = {}
    for i, ln in enumerate(lines, 1):
        if ln.startswith("#") or not ln.strip() or ln.startswith("SpeciesId,"):
            continue
        line_of[ln.split(",", 1)[0]] = i
    pools = {}
    for row in csv.DictReader(lines[header:]):
        sid = (row.get("SpeciesId") or "").strip()
        if not sid or sid.startswith("#"):
            continue

        def spl(k):
            return [x for x in (row.get(k) or "").split("|") if x]

        pools[sid] = {
            "learn": spl("LearnableMoves"),
            "excl": spl("ExclusiveMoves"),
            "off": spl("OffTypeMoves"),
            "flag": (row.get("FlagshipMove") or "").strip(),
            "initial": spl("InitialMoves"),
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


def load_statuses(root: Path):
    path = root / "Docs/Specs/Combat/Data/Statuses.csv"
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    header = 0
    for i, ln in enumerate(lines):
        if ln.startswith("StatusId,") or ln.startswith("Id,"):
            header = i
            break
    rows = list(csv.DictReader(lines[header:]))
    key = "StatusId" if rows and "StatusId" in rows[0] else "Id"
    return {r[key]: r for r in rows if r.get(key)}


def taper_pct(raw, lo, hi):
    if hi == lo:
        return 0.18
    pos = (raw - lo) / (hi - lo)
    return 0.18 + (0.14 - 0.18) * pos


def body_stats(sp, band):
    if band == "mid":
        n, iv, hp_picks, atk_p, def_p = 2, 0, 0, 0, 0
    elif band == "early":
        n, iv, hp_picks, atk_p, def_p = 0, 0, 0, 0, 0
    else:
        n, iv, hp_picks, atk_p, def_p = 5, 5, 2, 2, 1
    raw = sp["raw"]
    auto = bankers(raw * 0.05 * n)
    picks = bankers(raw * 0.03 * hp_picks)
    core = sp["hp"] + iv + auto
    effective = core + picks
    melee = sp["ma"] >= sp["ra"]
    return {
        "hp": effective,
        "core": core,
        "ma": sp["ma"] + iv + n + (atk_p if melee else 0),
        "md": sp["md"] + iv + n + (def_p if melee else 0),
        "ra": sp["ra"] + iv + n + (0 if melee else atk_p),
        "rd": sp["rd"] + iv + n + (0 if melee else def_p),
        "spd": sp["spd"] + iv + n,
    }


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


def priority_premium(move, holders, playable_ids, speed_of, chip, per_target):
    if not move["priority"]:
        return 0.0, 0.0
    ids = [i for i in holders.get(move["id"], []) if i in playable_ids]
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


def pool_breaks(pools, species_by, moves_by):
    breaks = []
    for sid, pool in pools.items():
        sp = species_by.get(sid)
        if sp is None:
            continue
        if sid in ("ghost", "cofi_lootwak"):
            continue
        members = pool["members"]
        rarities = []
        for mid in members:
            mv = moves_by.get(mid)
            if not mv:
                breaks.append(f"{sid} missing {mid}")
                continue
            rarities.append((mid, RARITY.index(mv["rarity"])))
        if not rarities:
            breaks.append(f"{sid} empty")
            continue
        flag = pool["flag"]
        flag_r = next((r for m, r in rarities if m == flag), None)
        if flag_r is None:
            breaks.append(f"{sid} flagship {flag} not in pool")
            continue
        top = max(r for _, r in rarities)
        if flag_r != top or sum(1 for _, r in rarities if r == top) != 1:
            breaks.append(f"{sid} signature not unique top ({flag}={flag_r} top={top})")
        if sp["starter"]:
            continue
        body = sp["rarity"]
        others = [(m, r) for m, r in rarities if m != flag]
        if len(others) != 4:
            breaks.append(f"{sid} non-signature count {len(others)}")
            continue
        at_or_below = [m for m, r in others if r <= body]
        one_step = [m for m, r in others if r <= body + 1]
        # Three at the body tier or lower, and the fourth may be one step higher,
        # so all four are at most one step up and at least three are at or below.
        if len(at_or_below) < 3 or len(one_step) < 4:
            breaks.append(
                f"{sid} band body={RARITY[body]} at_or_below={at_or_below} one_step={one_step}"
            )
    return breaks


def fit_rows(rows, key):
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
                    "learn": r["learn"],
                })
    outliers.sort(key=lambda o: abs(o["ratio"] - 1), reverse=True)
    return {"n": len(usable), "k": None if k is None else fnum(k), "outliers": outliers}


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("CB_SNAP", "/tmp/cb_snap"))
    analysis = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    v3 = load_v3(root)
    L = Ledger()

    rows, line_of = read_moves(root)
    moves = [v3.parse_move(r, line_of.get(r["MoveId"], 0)) for r in rows]
    by_id = {m["id"]: m for m in moves}
    L.add("C01", len(moves) == len(by_id) and len(moves) > 0,
          f"Moves.csv rows={len(moves)} unique={len(by_id)} file Docs/Specs/Combat/Data/Moves.csv")

    n_dmg = sum(1 for m in moves if m["damaging"] and m["power"] > 0)
    n_pass = sum(1 for m in moves if m["cat"] == "Passive")
    L.add("C02", n_dmg > 0 and n_pass > 0, f"damaging power>0 = {n_dmg}; passive = {n_pass}")

    ap_counts = {}
    for m in moves:
        if m["cat"] == "Passive":
            continue
        ap_counts[m["ap"]] = ap_counts.get(m["ap"], 0) + 1
    L.add("C03", True, "non-passive AP census " + ", ".join(f"{k}:{ap_counts[k]}" for k in sorted(ap_counts)))
    rar_counts = {}
    for m in moves:
        rar_counts[m["rarity"]] = rar_counts.get(m["rarity"], 0) + 1
    L.add("C04", all(r in rar_counts for r in RARITY),
          "rarity census " + ", ".join(f"{r}:{rar_counts.get(r, 0)}" for r in RARITY))

    assets = load_assets(root)
    mismatches = []
    missing_assets = []
    for m in moves:
        a = assets.get(m["id"])
        if not a:
            missing_assets.append(m["id"])
            continue
        if a["power"] != m["power"] or a["ap"] != m["ap"] or a["acc"] != m["acc"]:
            mismatches.append(f"{m['id']} power/ap/acc")
        elif a["hmin"] != m["hmin"] or a["hmax"] != m["hmax"] or a["recharge"] != m["recharge"]:
            mismatches.append(f"{m['id']} hits/recharge")
        elif RARITY[a["rarity"]] != m["rarity"]:
            mismatches.append(f"{m['id']} rarity asset={a['rarity']} csv={m['rarity']}")
    L.add("C10", len(mismatches) == 0 and len(missing_assets) == 0,
          f"move asset vs CSV mismatches={len(mismatches)} missing_assets={len(missing_assets)} {mismatches[:6]}")

    four = sorted(m["id"] for m in moves if m["cat"] != "Passive" and m["ap"] == 4)
    five = [m["id"] for m in moves if m["cat"] != "Passive" and m["ap"] == 5]
    six = [m["id"] for m in moves if m["cat"] != "Passive" and m["ap"] == 6]
    L.add("C06", True, f"4 AP non-passive ({len(four)}): {', '.join(four)}")
    L.add("C07", len(five) == 0, f"5 AP non-passive count={len(five)} {five}")
    L.add("C08", six == ["grind_tax"], f"6 AP non-passive={six}")

    species = load_species(root)
    species_by = {s["id"]: s for s in species}
    playable = [s for s in species if s["id"] not in ("ghost", "cofi_lootwak") and s["hp"] > 0]
    raws = sorted(s["raw"] for s in playable)
    lo, hi = raws[0], raws[-1]
    taper_bad = []
    for s in playable:
        expect = bankers(s["raw"] * (1 + taper_pct(s["raw"], lo, hi)))
        if s["hp"] != expect:
            taper_bad.append(f"{s['id']} stored={s['hp']} expect={expect} raw={s['raw']}")
    L.add("C-HP-N", len(taper_bad) == 0,
          f"playable tapered base matches +18% at {lo} to +14% at {hi}; mismatches={len(taper_bad)} {taper_bad[:4]}")
    keyper = species_by["keyper"]
    block = species_by["blockwyrm"]
    cofi = species_by.get("cofi_lootwak")
    ghost = species_by.get("ghost")
    L.add("C-HP-ANCHOR",
          keyper["hp"] == 120 and keyper["raw"] == 102 and block["hp"] == 192 and block["raw"] == 168
          and cofi and cofi["hp"] == 168 and ghost and ghost["hp"] == 0,
          f"keyper {keyper['hp']}/{keyper['raw']} blockwyrm {block['hp']}/{block['raw']} "
          f"cofi {cofi['hp'] if cofi else None} ghost {ghost['hp'] if ghost else None}")

    late_k = body_stats(keyper, "late")
    late_b = body_stats(block, "late")
    L.add("C-HP-LATE",
          late_k["hp"] == 157 and late_k["core"] == 151 and late_b["hp"] == 249 and late_b["core"] == 239,
          f"keyper late effective {late_k['hp']} core {late_k['core']}; blockwyrm late {late_b['hp']} core {late_b['core']}")

    prog = root / "Assets/Data/Combat/Config/ProgressionConfig_Default.asset"
    pick_line = find_line(prog, r"cyclePickHpPercent:")
    auto_line = find_line(prog, r"cycleAutoHpPercent:")
    pick_txt = prog.read_text(encoding="utf-8", errors="replace")
    L.add("C-PICK-3", "cyclePickHpPercent: 0.03" in pick_txt,
          f"cyclePickHpPercent 0.03 ProgressionConfig_Default.asset:{pick_line}")
    L.add("C-AUTO-5", "cycleAutoHpPercent: 0.05" in pick_txt,
          f"cycleAutoHpPercent 0.05 ProgressionConfig_Default.asset:{auto_line}")

    cfg = root / "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset"
    cfg_txt = cfg.read_text(encoding="utf-8", errors="replace")
    stab_line = find_line(cfg, r"enableStab:")
    core_line = find_line(cfg, r"sustainAnchor:")
    L.add("C-STAB-OFF", re.search(r"enableStab:\s*0\b", cfg_txt) is not None,
          f"enableStab 0 CombatResolverConfig_Default.asset:{stab_line}")
    L.add("C-CORE", "sustainAnchor:" in cfg_txt,
          f"sustainAnchor field CombatResolverConfig_Default.asset:{core_line}")

    const = root / "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs"
    const_txt = const.read_text(encoding="utf-8", errors="replace")
    regen_line = find_line(const, r"AP_PER_TURN")
    cap_line = find_line(const, r"AP_CAP")
    pick_c = find_line(const, r"CYCLE_PICK_HP_PERCENT")
    L.add("C11", "AP_PER_TURN = 2" in const_txt and "AP_CAP = 10" in const_txt,
          f"regen +2 cap 10 CombatConstants.cs:{regen_line},{cap_line}")
    L.add("C-PICK-CONST", "0.03" in const_txt.split("CYCLE_PICK_HP_PERCENT", 1)[-1][:40],
          f"CYCLE_PICK_HP_PERCENT CombatConstants.cs:{pick_c}")

    dmg = root / "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs"
    crit_line = find_line(dmg, r"0\.0625f")
    stab_gate = find_line(dmg, r"enableStab")
    inherit = find_line(dmg, r"return attacker\.primaryType")
    L.add("C-CRIT", crit_line is not None, f"base crit 0.0625 DamageCalculator.cs:{crit_line}")
    L.add("C-STAB-GATE", stab_gate is not None, f"STAB gated on enableStab DamageCalculator.cs:{stab_gate}")
    L.add("C-INHERIT", inherit == 548, f"typeless move inherits primaryType DamageCalculator.cs:{inherit}")

    elig = root / "Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs"
    elig_txt = elig.read_text(encoding="utf-8", errors="replace")
    tax_line = find_line(elig, r"move\.apCost \+ surcharge")
    floor_line = find_line(elig, r"move\.apCost <= 0")
    L.add("C-ZERO-TAX",
          tax_line is not None and floor_line is not None and tax_line < floor_line,
          f"0-cost still adds Taxed before the floor CombatActionEligibilityService.cs:{tax_line}; floor {floor_line}")
    zero_gate = find_line(elig, r"SelfStartedTurnAtZeroAp|startedTurnAtZeroAp")
    L.add("C-ZERO-GATE-ABSENT", zero_gate is None, f"SelfStartedTurnAtZeroAp in eligibility: {zero_gate}")

    resolver = root / "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs"
    rech_stamp = find_line(resolver, r"if \(move\.rechargeTurns > 0\)")
    rech_skip = find_line(resolver, r"rechargeTurns - 1")
    L.add("C12", rech_stamp == 1989 and rech_skip == 598,
          f"recharge stamps turnsRemaining=rechargeTurns CombatResolver.cs:{rech_stamp}; player-facing skip is recharge-1 :{rech_skip}")

    ai = root / "Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs"
    dpa_line = find_line(ai, r"EstimateDamage\(attacker, insc\) / insc\.apCost")
    dpa_zero = find_line(ai, r"apCost <= 0")
    L.add("C-DPA-PRINTED", dpa_line is not None and dpa_zero is not None,
          f"DamagePerAP divides by printed apCost and returns 0 when apCost<=0 AIHelpers.cs:{dpa_zero},{dpa_line}")
    est_zero = find_line(ai, r"basePower <= 0")
    L.add("C-EST-ZERO", est_zero is not None,
          f"EstimateDamage returns 0 when power is 0 AIHelpers.cs:{est_zero}")

    aggressive = root / "Assets/Scripts/Combat/Runtime/AI/AggressiveAI.cs"
    agg_line = find_line(aggressive, r"DamagePerAP")
    L.add("C-AGG", agg_line is not None,
          f"Aggressive scores DamagePerAP times 10 AggressiveAI.cs:{agg_line}")

    present = [i for i in WP8 if i in by_id or i in assets]
    L.add("C-WP8-ABSENT", len(present) == 0, f"WP8 ids in catalog or assets: {present or 'none'}")

    def row_ok(mid, pred, cid):
        m = by_id[mid]
        L.add(cid, pred(m),
              f"{mid} line {m['line']} ap={m['ap']} power={m['power']} recharge={m['recharge']} "
              f"utility={m['utility'][:80]} stages={m['stages'][:60]}")

    row_ok("low_ap_burst", lambda m: "GainAP:1" in m["utility"] and "Speed:3" not in m["utility"], "C-LOWBURST")
    row_ok("crystal_focus", lambda m: m["ap"] == 0 and m["heal"] == 10 and "Gate" not in m["utility"] and not m["status"], "C-CRYSTAL")
    row_ok("transaction_tax", lambda m: m["ap"] == 1 and "DrainAP:1" in m["utility"] and "StealAP" not in m["utility"], "C-TAX")
    row_ok("cryo_ray", lambda m: m["ap"] == 3 and m["power"] == 80 and "Speed:-2:1.0" in m["stages"], "C-CRYO")
    row_ok("bulwark_blow", lambda m: m["ap"] == 3 and m["power"] == 50 and m["override"] and m["atk_stat"] == "MeleeDef", "C-BULWARK")
    row_ok("deep_dig", lambda m: m["ap"] == 4 and m["power"] == 72 and "MeleeDef:1" in m["stages"], "C-DEEP")
    row_ok("hammer_sync", lambda m: m["ap"] == 3 and m["power"] == 80 and "GainAP" not in m["utility"], "C-HAMMER")
    row_ok("volatile_shot", lambda m: m["ap"] == 4 and m["power"] == 72 and "NextMoveAPSurcharge:1" in m["utility"], "C-GASWAR")
    row_ok("fork_split", lambda m: m["ap"] == 4 and m["power"] == 56, "C-FORK")
    row_ok("cinder_burst", lambda m: m["ap"] == 3 and m["power"] == 15, "C-CINDER")
    row_ok("memory_leak", lambda m: m["ap"] == 2 and m["recharge"] == 2 and "OwnerTurnStart" in m["utility"], "C-LEAK")
    row_ok("ap_router", lambda m: m["ap"] == 1 and m["recharge"] == 2 and "TransferAP:2" in m["utility"], "C-ROUTER")
    row_ok("cipher_burst", lambda m: m["ap"] == 3 and m["power"] == 17, "C-CIPHER")
    row_ok("baseline_jab", lambda m: m["ap"] == 1 and m["power"] == 16 and m["priority"], "C-JAB")
    row_ok("rapid_strike", lambda m: m["ap"] == 1 and m["power"] == 24 and m["priority"], "C-RAPID")
    row_ok("lean_hit", lambda m: m["ap"] == 1 and m["power"] == 25 and not m["priority"], "C-LEAN")
    row_ok("gas_cloud", lambda m: m["power"] == 0 and m["ap"] == 2, "C-CLOUD")
    row_ok("system_reset", lambda m: m["ap"] == 3 and m["recharge"] == 2 and "StripAllStatuses" in m["utility"], "C-RESET")
    reset = by_id["system_reset"]
    L.add("C-RESET-CARD", "skip your next action" in reset["desc"].lower(),
          f"system_reset line {reset['line']} still says the user skips the next action")
    grind = by_id["grind_tax"]
    L.add("C-GRIND-CARD", "recharge" in grind["desc"].lower() and grind["recharge"] == 2,
          f"grind_tax line {grind['line']} recharge={grind['recharge']} desc mentions recharge")
    crystal = by_id["crystal_focus"]
    L.add("C-CRYSTAL-UNGATED",
          "0 ap" in crystal["desc"].lower() and not crystal["utility"],
          f"crystal_focus line {crystal['line']} card says at 0 AP and the utility/gate columns are empty")

    pools = load_pools(root)
    holders = {m["id"]: [] for m in moves}
    for sid, pool in pools.items():
        for mid in pool["members"] + pool["off"]:
            holders.setdefault(mid, [])
            if sid not in holders[mid]:
                holders[mid].append(sid)
    breaks = pool_breaks(pools, species_by, by_id)
    L.add("C38", len(breaks) == 0, f"learn-pool rarity-tier breaks={len(breaks)} {breaks[:4]}")
    L.add("C-PLAY", len(playable) == 17, f"playable non-boss non-ghost={len(playable)}")
    secs = [s["id"] for s in species if s["sec_i"] != 0]
    L.add("C-DUAL", len(secs) == 0, f"secondary type non-zero: {secs or 'none'}")

    chem_text = (root / "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset").read_text(encoding="utf-8", errors="replace")
    blocks = re.findall(r"attackerType: (\d+)\s+defenderType: (\d+)\s+output:\s+statusId: (\d+)", chem_text)
    cells = {}
    for a, d, st in blocks:
        cells[(TYPES[int(a)], TYPES[int(d)])] = int(st)
    meme_cells = sum(1 for (a, d) in cells if a == "Meme" or d == "Meme")
    L.add("C-CELLS", len(cells) == 57, f"advantage cells in TypeChemistryMatrix.asset: {len(cells)}")
    L.add("C-MEME", meme_cells == 0, f"Meme cells={meme_cells}")

    blanks = [m["id"] for m in moves if m["cat"] != "Passive" and blank_payload(m)]
    res_txt = resolver.read_text(encoding="utf-8", errors="replace")
    no_engine = [mid for mid in blanks if mid not in res_txt and mid not in elig_txt]
    L.add("C-EMPTY",
          set(BLANK_SUPPORT).issubset(set(blanks)) and len(no_engine) == 0,
          f"csv-blank non-passive={len(blanks)} no-engine={len(no_engine)} {blanks}")
    damaging_blank = [m["id"] for m in moves if m["damaging"] and m["power"] <= 0 and blank_payload(m)]
    L.add("C-NO-STUB", len(damaging_blank) == 0, f"empty damaging stubs={damaging_blank or 'none'}")

    one_ap = [m for m in moves if m["damaging"] and m["power"] > 0 and m["ap"] == 1 and m["cat"] != "Passive"]
    L.add("C-SPARKS-NOW",
          sorted(m["id"] for m in one_ap) == ["baseline_jab", "lean_hit", "rapid_strike"],
          "damaging 1 AP now: " + ", ".join(
              f"{m['id']}:{m['type']}:{m['rarity']}:p{m['power']}" for m in one_ap))

    kitsauto = pools["kitsauto"]["members"]
    L.add("C-KITS",
          kitsauto == ["multi_thread_shot", "script_loop", "refined_striker", "fox_feint", "blade_flurry"]
          or set(kitsauto) == {"multi_thread_shot", "script_loop", "refined_striker", "fox_feint", "blade_flurry"},
          f"kitsauto members={kitsauto}")
    L.add("C-SKIM-OUT", "packet_skim" not in holders or not holders["packet_skim"],
          f"packet_skim pools={holders.get('packet_skim')}")
    L.add("C-PRESSURE-OUT", not holders.get("automated_pressure"),
          f"automated_pressure pools={holders.get('automated_pressure')}")
    L.add("C-LOWBURST-OUT", not holders.get("low_ap_burst"),
          f"low_ap_burst pools={holders.get('low_ap_burst')}")
    L.add("C-RAPID-OUT", not holders.get("rapid_strike"),
          f"rapid_strike pools={holders.get('rapid_strike')}")
    L.add("C-LEAN-IN", "humpacked" in holders.get("lean_hit", []),
          f"lean_hit pools={holders.get('lean_hit')}")
    L.add("C-JAB-IN",
          set(holders.get("baseline_jab", [])) >= {"rattlestake", "crackett"},
          f"baseline_jab pools={holders.get('baseline_jab')}")

    # Curve. Type factor stays a column. Chemistry is not baked into the fit.
    statuses = load_statuses(root)
    board_mid = median_board(playable, "mid")
    board_late = median_board(playable, "late")
    board_early = median_board(playable, "early")
    L.add("C-BOARD-MID",
          board_mid["hp"] == 157 and board_mid["core"] == 157,
          f"mid median board hp {board_mid['hp']} core {board_mid['core']} "
          f"ma {board_mid['ma']} md {board_mid['md']} ra {board_mid['ra']} rd {board_mid['rd']} spd {board_mid['spd']}")
    L.add("C-BOARD-LATE",
          board_late["hp"] == 188 and board_late["core"] == 181,
          f"late median board hp {board_late['hp']} core {board_late['core']} "
          f"ma {board_late['ma']} md {board_late['md']} ra {board_late['ra']} rd {board_late['rd']} spd {board_late['spd']}")

    playable_ids = [s["id"] for s in playable]
    speed_of = {s["id"]: body_stats(s, "mid")["spd"] for s in playable}
    learn_ids = set()
    for sid in playable_ids:
        learn_ids.update(pools[sid]["members"])

    def price_board(board):
        samples = []
        for m in moves:
            if m["id"] not in learn_ids or not m["damaging"] or m["ap"] != 2:
                continue
            if m["targeting"] != "SingleEnemy" or m["power"] <= 0:
                continue
            priced = v3.price_move(m, board, 1.0, 1.0, cells, statuses)
            samples.append(priced["per_target"])
        chip = median(samples) or 1.0
        R = chip / 2.0
        priced_rows = []
        for m in moves:
            if m["boss"]:
                continue
            priced = v3.price_move(m, board, chip, R, cells, statuses)
            per_target = priced["per_target"] or 0.0
            prem, p_second = priority_premium(m, holders, playable_ids, speed_of, chip, per_target)
            gross_p = (priced["gross"] or 0.0) + prem
            eff = priced["eff_ap"]
            extra = 0 if m["ap"] <= 0 else afford_turn(m["ap"], 1) - afford_turn(m["ap"], 2)
            # D-08: a 1 AP drain at selection on a bar of 2 fizzles every move that costs 2 or more.
            # That lost turn is 2 tempo-AP. A 1 AP move still fires. A 0 AP move still fires.
            d08 = 2 if m["ap"] >= 2 else 0
            exposed = None if not eff else eff + d08
            drain_ap = None if not eff else eff + extra * 2
            tempo_p = None if not eff else gross_p / eff
            exposed_vpa = None if not exposed else gross_p / exposed
            priced_rows.append({
                "id": m["id"],
                "name": m["name"],
                "rarity": m["rarity"],
                "type": m["type"],
                "ap": m["ap"],
                "power": m["power"],
                "acc": m["acc"],
                "hmin": m["hmin"],
                "hmax": m["hmax"],
                "recharge": m["recharge"],
                "skipped": m["skipped"],
                "priority": m["priority"],
                "targeting": m["targeting"],
                "damaging": m["damaging"],
                "cat": m["cat"],
                "line": m["line"],
                "learn": m["id"] in learn_ids,
                "holders": holders.get(m["id"], []),
                "gross": priced["gross"],
                "per_target": priced["per_target"],
                "riders": priced["riders"],
                "eff_ap": eff,
                "priority_hp": fnum(prem),
                "p_second": fnum(p_second, 4),
                "gross_p": fnum(gross_p),
                "tempo_vpa_p": None if tempo_p is None else fnum(tempo_p),
                "drain_extra_turns": extra,
                "drain_vpa": None if not drain_ap else fnum(gross_p / drain_ap),
                "d08_extra": d08,
                "exposed_ap": exposed,
                "exposed_vpa": None if exposed_vpa is None else fnum(exposed_vpa),
                "type_factor": priced["type_factor"],
                "notes": priced["notes"],
                "override": m["override"],
                "atk_stat": m["atk_stat"],
                "utility": m["utility"],
                "desc": m["desc"],
            })
        return chip, R, priced_rows

    chip, R, priced = price_board(board_mid)
    chip_l, R_l, priced_l = price_board(board_late)
    L.add("C-CHIP", chip > 0 and R > 0,
          f"learnable 2 AP single chip mid={chip:.2f} R={R:.2f} late chip={chip_l:.2f} R={R_l:.2f}")

    learn_typed = [r for r in priced if r["learn"] and r["damaging"] and r["type"] not in ("None", "Meme") and r["power"] > 0]
    learn_all = [r for r in priced if r["learn"] and r["damaging"] and r["power"] > 0]
    fit = {rar: fit_rows([r for r in learn_typed if r["rarity"] == rar], "tempo_vpa_p") for rar in RARITY}
    fit_x = {rar: fit_rows([r for r in learn_typed if r["rarity"] == rar], "exposed_vpa") for rar in RARITY}
    fit_ap = {}
    for ap in (1, 2, 3, 4):
        band = [r for r in learn_typed if (r["ap"] == ap if ap < 4 else r["ap"] >= 4)]
        fit_ap[str(ap)] = fit_rows(band, "tempo_vpa_p")
        fit_ap[str(ap)]["exposed"] = fit_rows(band, "exposed_vpa")
    # Epic has fewer than 4, so compare its median to Rare's clean k.
    rare_k = fit["Rare"]["k"]
    epic_rows = [r for r in learn_typed if r["rarity"] == "Epic" and r.get("tempo_vpa_p")]
    epic_vs = []
    if rare_k:
        for r in epic_rows:
            ratio = r["tempo_vpa_p"] / rare_k
            if abs(ratio - 1) > 0.15:
                epic_vs.append({"id": r["id"], "vpa": r["tempo_vpa_p"], "ratio": fnum(ratio, 3),
                                "dir": "high" if ratio > 1 else "low", "ap": r["ap"]})
    L.add("C-FIT", fit["Common"]["n"] > 0 and fit["Rare"]["k"] is not None,
          "typed learnable mid tempo-VPA with priority by rarity " + ", ".join(
              f"{rar}:{fit[rar]['k']}(n={fit[rar]['n']})" for rar in RARITY))

    # Typed beats typeless on the same rarity and AP, learnable singles.
    typed_floor = {}
    for r in learn_typed:
        if r["targeting"] != "SingleEnemy" or not r.get("tempo_vpa_p"):
            continue
        key = (r["rarity"], r["ap"])
        typed_floor[key] = min(typed_floor.get(key, 1e9), r["tempo_vpa_p"])
    typeless_over = []
    for r in learn_all:
        if r["type"] != "None" or r["targeting"] != "SingleEnemy" or not r.get("tempo_vpa_p"):
            continue
        floor = typed_floor.get((r["rarity"], r["ap"]))
        if floor is not None and r["tempo_vpa_p"] > floor + 0.01:
            typeless_over.append(f"{r['id']} {r['tempo_vpa_p']} > {floor}")
    L.add("C-TYPED", len(typeless_over) == 0,
          f"same-rarity same-AP typeless singles above the typed floor: {len(typeless_over)} {typeless_over[:4]}")

    # Same-type rivals: lower rarity, same or lower AP, at least 95% of the higher card.
    rivals = []
    by_type = {}
    for r in learn_typed:
        if not r.get("tempo_vpa_p"):
            continue
        by_type.setdefault(r["type"], []).append(r)
    for typ, group in by_type.items():
        for a in group:
            for b in group:
                if RARITY.index(a["rarity"]) >= RARITY.index(b["rarity"]):
                    continue
                if a["ap"] > b["ap"]:
                    continue
                if b["tempo_vpa_p"] <= 0:
                    continue
                ratio = a["tempo_vpa_p"] / b["tempo_vpa_p"]
                if ratio >= 0.95:
                    rivals.append({
                        "type": typ,
                        "lower": a["id"], "lower_r": a["rarity"], "lower_ap": a["ap"], "lower_v": a["tempo_vpa_p"],
                        "higher": b["id"], "higher_r": b["rarity"], "higher_ap": b["ap"], "higher_v": b["tempo_vpa_p"],
                        "ratio": fnum(ratio, 3),
                    })
    L.add("C50", True, f"same-type per-AP rivals n={len(rivals)}")

    # Spark coverage by type: catalog damaging 1 AP, pool damaging 1 AP, decided candy still absent.
    decided_candy = {
        "Compressed": ["packed_shot"],
        "Burned": ["ember_flick"],
        "Shard": ["splinter_shot"],
        "Staked": ["stake_tap"],
        "None": ["quick_shot", "twin_tap"],
        "Mined": ["core_drill"],
    }
    coverage = {}
    for t in TYPES:
        cat = [m["id"] for m in one_ap if m["type"] == t]
        pooled = [m["id"] for m in one_ap if m["type"] == t and m["id"] in learn_ids]
        coverage[t] = {
            "catalog": cat,
            "pooled": pooled,
            "decided_absent": decided_candy.get(t, []),
        }
    gap_types = [t for t in TYPES if t not in ("None",) and not coverage[t]["catalog"] and not coverage[t]["decided_absent"]]
    L.add("C-GAP", True, f"types with no catalog 1 AP hit and no decided candy spark: {gap_types}")

    # Description mismatches still open from v4, plus anything whose card names a skip the recharge does not implement.
    open_v4 = []
    if "skip your next action" in reset["desc"].lower():
        open_v4.append("system_reset card still says the user skips the next action; recharge 2 locks only this move")
    if "GainAP:1" in by_id["low_ap_burst"]["utility"]:
        open_v4.append("low_ap_burst D-28 payload is now on the row (v4 had Speed +3); not still open")
    if crystal["ap"] == 0 and "0 ap" in crystal["desc"].lower():
        open_v4.append("crystal_focus gate still absent")
    if present == []:
        open_v4.append("WP8 candy rows still absent")
    L.add("C-V4-OPEN", True, " | ".join(open_v4))

    # Taxed cost table, live rule.
    def live_taxed(ap):
        surcharge = 1
        adjusted = ap + surcharge
        adjusted = max(0, adjusted) if ap <= 0 else max(1, adjusted)
        return adjusted

    def decided_taxed(ap):
        if ap <= 0:
            return 0
        return max(1, ap + 1)

    tax_table = {str(ap): {"live": live_taxed(ap), "decided": decided_taxed(ap)} for ap in (0, 1, 2, 3)}
    L.add("C-TAX-TABLE", tax_table["0"]["live"] == 1 and tax_table["0"]["decided"] == 0,
          f"taxed costs live/decided {tax_table}")

    starters = [s["id"] for s in playable if s["starter"]]
    L.add("C-STARTERS", True, f"isStarter playable={starters}")

    # Species rarity names for the pool table.
    species_out = []
    for s in sorted(playable, key=lambda x: x["id"]):
        species_out.append({
            "id": s["id"],
            "type": s["type"],
            "rarity": RARITY[s["rarity"]],
            "starter": s["starter"],
            "raw": s["raw"],
            "hp": s["hp"],
            "spd_mid": speed_of[s["id"]],
            "pool": pools[s["id"]]["members"],
            "flag": pools[s["id"]]["flag"],
            "off": pools[s["id"]]["off"],
            "line": pools[s["id"]]["line"],
        })

    facts = {
        "moves": len(moves),
        "damaging": n_dmg,
        "passive": n_pass,
        "ap_counts": {str(k): ap_counts[k] for k in sorted(ap_counts)},
        "rarity_counts": rar_counts,
        "boards": {"early": board_early, "mid": board_mid, "late": board_late},
        "chip_mid": fnum(chip),
        "R_mid": fnum(R),
        "chip_late": fnum(chip_l),
        "R_late": fnum(R_l),
        "fit": fit,
        "fit_exposed": fit_x,
        "fit_ap": fit_ap,
        "epic_vs_rare": epic_vs,
        "rivals": rivals,
        "coverage": coverage,
        "gap_types": gap_types,
        "blanks": blanks,
        "one_ap": [
            {"id": m["id"], "type": m["type"], "rarity": m["rarity"], "power": m["power"],
             "priority": m["priority"], "holders": holders.get(m["id"], []), "line": m["line"]}
            for m in one_ap
        ],
        "priced": priced,
        "priced_late_by_id": {r["id"]: {"tempo_vpa_p": r["tempo_vpa_p"], "exposed_vpa": r["exposed_vpa"]} for r in priced_l},
        "species": species_out,
        "tax_table": tax_table,
        "open_v4": open_v4,
        "locked": LOCKED,
        "claims": L.rows,
    }
    out_dir = Path(os.environ.get("MCC_OUT", str(Path(__file__).resolve().parent)))
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "move_cost_curve_v5_facts.json").write_text(json.dumps(facts, indent=2), encoding="utf-8")

    if analysis and analysis.exists():
        text = analysis.read_text(encoding="utf-8", errors="replace")
        ids = re.findall(r"<!-- CHECK ([A-Za-z0-9_-]+) -->", text)
        known = {r["id"]: r for r in L.rows}
        missing = [i for i in ids if i not in known]
        failed = [i for i in ids if i in known and not known[i]["ok"]]
        ok = not missing and not failed
        L.add("C-DOC", ok, f"analysis anchors={len(ids)} missing={missing[:8]} failed={failed[:8]}")
        # The C-DOC row was appended after the JSON. Rewrite so the tally matches.
        facts["claims"] = L.rows
        (out_dir / "move_cost_curve_v5_facts.json").write_text(json.dumps(facts, indent=2), encoding="utf-8")

    failed_n = sum(1 for r in L.rows if not r["ok"])
    print(f"TALLY pass={len(L.rows) - failed_n} fail={failed_n} claims={len(L.rows)}")
    if failed_n:
        sys.exit(1)


if __name__ == "__main__":
    main()
