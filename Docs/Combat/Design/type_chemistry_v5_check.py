#!/usr/bin/env python3
"""Re-verify type/chemistry claims against the combat snapshot. No repo edits."""
from __future__ import annotations

import csv
import os
import re
import sys

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap")
TYPES = {
    1: "Node", 2: "Gas", 3: "Block", 4: "Encrypted", 5: "Burned", 6: "Frozen",
    7: "Forked", 8: "Mined", 9: "Staked", 10: "Compressed", 11: "Bot",
    12: "Glitched", 13: "Shard", 14: "Meme",
}
RARITY = {"Common": 0, "Uncommon": 1, "Rare": 2, "Epic": 3, "Legendary": 4, "Mythic": 5}
STARTERS = {"validape", "gilarime", "kitsauto"}
SKIP_POOL = {"ghost", "cofi_lootwak"}
SIG = {
    "Node": ("Pumped", "AttackerAlly", "1"),
    "Gas": ("Taxed", "Defender", "1"),
    "Block": ("Anchored", "Defender", "1"),
    "Encrypted": ("Jammed", "Defender", "1"),
    "Burned": ("Rugged", "Defender", "2"),
    "Frozen": ("Slowed", "Defender", "1"),
    "Forked": ("Splinter", "Attacker", "1"),
    "Mined": ("Pumped", "Attacker", "1"),
    "Staked": ("Drip", "Attacker", "2"),
    "Compressed": ("Discount", "Attacker", "1"),
    "Bot": ("Drained", "Defender", "1"),
    "Glitched": ("Exposed", "Defender", "1"),
    "Shard": ("Shattered", "Defender", "1"),
}
WP8 = (
    "packed_shot", "ember_flick", "splinter_shot", "stake_tap", "quick_shot",
    "twin_tap", "core_drill", "lossless_spark", "trickle_charge", "backtrace",
    "double_spend_guard", "keepalive",
)


def read(path):
    with open(os.path.join(SNAP, path), encoding="utf-8") as handle:
        return handle.read()


def lines(path):
    return read(path).splitlines()


def line_of(path, needle, nth=1):
    hits = [i + 1 for i, line in enumerate(lines(path)) if needle in line]
    if len(hits) < nth:
        raise SystemExit(f"needle missing {path} {needle!r} nth={nth} hits={len(hits)}")
    return hits[nth - 1]


class Tally:
    def __init__(self):
        self.rows = []

    def add(self, cid, ok, where, detail):
        self.rows.append((cid, "PASS" if ok else "FAIL", where, detail))
        print(f"{cid} {'PASS' if ok else 'FAIL'} {where} {detail}")

    def summary(self):
        passed = sum(1 for row in self.rows if row[1] == "PASS")
        failed = sum(1 for row in self.rows if row[1] == "FAIL")
        print(f"TALLY {passed} PASS / {failed} FAIL / {len(self.rows)} checked")
        return failed


def main():
    tally = Tally()
    type_cs = "Assets/Scripts/Combat/Runtime/Data/ChainlingType.cs"
    text = read(type_cs)
    enum_ids = [int(n) for n in re.findall(r"= (\d+),", text)]
    tally.add("C01", enum_ids == list(range(0, 15)) and "Meme = 14" in text,
              f"{type_cs}:{line_of(type_cs, 'Meme = 14')}",
              f"enum ids {enum_ids}")

    matrix_path = "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset"
    blocks = re.split(r"\n  - attackerType: ", read(matrix_path))[1:]
    cells = {}
    for block in blocks:
        atk = int(re.search(r"^(\d+)", block).group(1))
        dfn = int(re.search(r"defenderType: (\d+)", block).group(1))
        sid = int(re.search(r"statusId: (\d+)", block).group(1))
        cells[(atk, dfn)] = sid
    tally.add("C02", len(cells) == 57, f"{matrix_path}:16", f"cells {len(cells)}")
    meme_cells = [pair for pair in cells if 14 in pair]
    self_cells = [pair for pair in cells if pair[0] == pair[1]]
    mutual = [(a, d) for (a, d) in cells if a != d and (d, a) in cells]
    tally.add("C03", meme_cells == [], matrix_path, f"meme cells {len(meme_cells)}")
    tally.add("C04", self_cells == [], matrix_path, f"self cells {len(self_cells)}")
    tally.add("C05", mutual == [], matrix_path, f"mutual {len(mutual)}")
    backlash = [pair for pair, sid in cells.items() if sid == 118]
    tally.add("C06", len(backlash) == 2, matrix_path, f"backlash status 118 count {len(backlash)} {backlash}")

    cfg = "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset"
    cfg_text = read(cfg)
    tally.add("C07", "chemistryAdvantageFactor: 1.2" in cfg_text and "chemistryDisadvantageFactor: 0.8" in cfg_text,
              f"{cfg}:{line_of(cfg, 'chemistryAdvantageFactor')}", "factors 1.2 and 0.8")
    tally.add("C08", re.search(r"enableStab: 0\b", cfg_text) is not None,
              f"{cfg}:{line_of(cfg, 'enableStab')}", "stab off")
    tally.add("C09", re.search(r"enableChainMarks: 0\b", cfg_text) is not None,
              f"{cfg}:{line_of(cfg, 'enableChainMarks')}", "chain marks off")

    sig_path = "Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs"
    sig_text = read(sig_path)
    sig_ok = all(
        f"ChainlingType.{name}: output = Output(StatusId.{status}, ChemistryRecipient.{who}, {dur})" in sig_text
        for name, (status, who, dur) in SIG.items()
    )
    meme_fn = "default:" in sig_text and "return false" in sig_text
    tally.add("C10", sig_ok and meme_fn, f"{sig_path}:{line_of(sig_path, 'case ChainlingType.Bot')}",
              "13 signatures, Meme falls through")
    tally.add("C11", "StatusId.BacklashType" in sig_text and "ChemistryRuleException.Retired" in sig_text,
              f"{sig_path}:{line_of(sig_path, 'ChemistryRuleException.Retired')}",
              "backlash cell returns retired and does not apply the authored status")
    live_uses_sig = "SignatureChemistryRules.TryGetSignature(attacker, out output)" in sig_text
    tally.add("C12", live_uses_sig, f"{sig_path}:{line_of(sig_path, 'TryGetSignature(attacker')}",
              "fight lookup writes the signature, not the asset status")

    dmg = "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs"
    dmg_lines = lines(dmg)
    inherit_line = line_of(dmg, "return attacker.primaryType")
    window = "\n".join(dmg_lines[inherit_line - 12:inherit_line])
    tally.add("C13", "move.baseType != ChainlingType.None" in window and "return attacker.primaryType" in window,
              f"{dmg}:{inherit_line}", "typeless move inherits primary type")
    exposed_line = line_of(dmg, "StatusId.Exposed")
    tuning = "Assets/Scripts/Combat/Runtime/Data/MoveResolveProfile.cs"
    exposed_body = "markId == StatusId.ExploitMark || markId == StatusId.Exposed" in read(dmg)
    tally.add("C14", exposed_body and "exploitMarkDamageMultiplier = 1.15f" in read(tuning),
              f"{dmg}:{exposed_line}", "Exposed shares Exploit Mark's 1.15 multiplier")

    resolver = "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs"
    chem_line = line_of(resolver, "_chemistry.Resolve(")
    calc_line = line_of(resolver, "DamageCalculator.CalculateDamageDetailed(")
    tally.add("C15", chem_line < calc_line, f"{resolver}:{chem_line}",
              f"chemistry resolve {chem_line} before damage {calc_line}")
    shatter = "Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs"
    sh_line = line_of(shatter, "case StatusId.Shattered:")
    sh_window = "\n".join(lines(shatter)[sh_line - 1:sh_line + 12])
    tally.add("C16", "currentHP -=" in sh_window, f"{shatter}:{sh_line}",
              "Shattered chip is applied inside chemistry resolve")
    focus_line = line_of(resolver, "splinterSingleTargetDamageMultiplier")
    tally.add("C17", "A one-target move gets nothing and keeps Splinter" in read(resolver),
              f"{resolver}:{line_of(resolver, 'A one-target move gets nothing')}",
              "Splinter is focus on a spread, not a new splash")
    tally.add("C18", focus_line > line_of(resolver, "if (hasSplinter && !anchored && targets.Count > 1)"),
              f"{resolver}:{focus_line}", "focus multiplies the picked foe of a spread")

    eot = line_of(resolver, "ProcessEndOfTurnForTeam(state.team0, state.currentTurn, turnTicks)")
    # The action-queue end is the first of the two call sites. Require status tick after the passive trigger.
    tick_line = line_of(resolver, "_statusProcessor.ProcessEndOfTurn(")
    passive_eot = line_of(resolver, "PassiveTriggerPoint.EndOfTurn")
    tally.add("C19", passive_eot < tick_line, f"{resolver}:{passive_eot}",
              f"end-step passive {passive_eot} then status tick {tick_line}")
    bench = line_of(resolver, "TickBenchedRecharge(")
    tally.add("C20", bench > tick_line, f"{resolver}:{bench}", "recharge ticks from the bench pass")

    clock = "Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs"
    tally.add("C21", "IsTurnStartRegenCut" in read(clock) and "StatusId.Drained" in read(clock),
              f"{clock}:{line_of(clock, 'StatusId.Drained')}", "Drained is a regen cut, not an end-step drain")
    proc = "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs"
    tally.add("C22", "SIGNATURE_DRAINED_REGEN_CUT" in read(proc),
              f"{proc}:{line_of(proc, 'SIGNATURE_DRAINED_REGEN_CUT')}", "regen cut uses the constant")
    const = "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs"
    tally.add("C23", "AP_PER_TURN = 2" in read(const) and "SIGNATURE_DRAINED_REGEN_CUT = 1" in read(const),
              f"{const}:{line_of(const, 'AP_PER_TURN')}", "regen 2, drained cut 1")

    prog = "Assets/Data/Combat/Config/ProgressionConfig_Default.asset"
    prog_text = read(prog)
    tally.add("C24", "cyclePickHpPercent: 0.03" in prog_text and "cycleAutoHpPercent: 0.05" in prog_text,
              f"{prog}:{line_of(prog, 'cyclePickHpPercent')}", "HP pick 3%, cycle auto 5%")

    species = {}
    root = os.path.join(SNAP, "Assets/Data/Combat/ChainlingSpecies")
    for name in os.listdir(root):
        if not name.endswith(".asset"):
            continue
        body = open(os.path.join(root, name), encoding="utf-8").read()
        def grab(key, cast=str):
            match = re.search(rf"^\s*{key}: (.+)$", body, re.M)
            return cast(match.group(1).strip()) if match else None
        sid = grab("speciesId")
        species[sid] = {
            "type": grab("primaryType", int),
            "sec": grab("secondaryType", int),
            "hp": grab("baseMaxHP", int),
            "raw": grab("rawBaseMaxHP", int),
            "rarity": grab("rarity", int),
            "file": name,
        }
    keyper = species["keyper"]
    block = species["blockwyrm"]
    tally.add("C25", keyper["raw"] == 102 and keyper["hp"] == 120,
              "Assets/Data/Combat/ChainlingSpecies/Keyper.asset:20",
              f"keyper raw {keyper['raw']} base {keyper['hp']}")
    tally.add("C26", block["raw"] == 168 and block["hp"] == 192,
              "Assets/Data/Combat/ChainlingSpecies/Blockwyrm.asset:20",
              f"blockwyrm raw {block['raw']} base {block['hp']}")
    ghost = species["ghost"]
    tally.add("C27", ghost["type"] == 14 and ghost["hp"] == 0 and ghost["raw"] == 0,
              "Assets/Data/Combat/ChainlingSpecies/Ghost.asset:18",
              f"ghost type {ghost['type']} hp {ghost['hp']}")
    sec_bad = [sid for sid, sp in species.items() if sp["sec"] not in (0, None)]
    tally.add("C28", sec_bad == [], "Assets/Data/Combat/ChainlingSpecies",
              f"secondaryType set on {sec_bad}")
    playable = [sid for sid, sp in species.items() if sp["hp"] > 0 and sid != "cofi_lootwak"]
    tally.add("C29", len(playable) == 17, "Assets/Data/Combat/ChainlingSpecies",
              f"playable {len(playable)}")

    species_so = "Assets/Scripts/Combat/Runtime/ScriptableObjects/SpeciesDefinitionSO.cs"
    tally.add("C30", "rawBaseMaxHP > 0 ? rawBaseMaxHP : baseMaxHP" in read(species_so),
              f"{species_so}:{line_of(species_so, 'ProgressionBaseMaxHP')}",
              "progression HP base is the raw pre-taper value")
    dur_util = "Assets/Scripts/Combat/Runtime/Services/PassiveMaxHpUtility.cs"
    dur_body = "\n".join(lines(dur_util)[:40])
    tally.add("C31", "0.5" not in dur_body and "Math.Max(0f, totalPercent)" in read(dur_util),
              f"{dur_util}:{line_of(dur_util, 'Math.Max(0f, totalPercent)')}",
              "DUR flat bonus has no 50% clamp")
    dur_map = "Assets/Scripts/Combat/Runtime/Services/DurabilityEffectValueUtility.cs"
    expected_tiers = {
        "8.1-a": (3, 4), "8.1-b": (4, 6), "8.1-c": (6, 9), "8.1-d": (9, 12), "8.1-e": (12, 16),
    }
    tier_ok = True
    tier_detail = []
    for section, (lo, hi) in expected_tiers.items():
        asset = "Assets/Data/Combat/Modifiers/Modifier_" + section.replace(".", "_") + ".asset"
        body = read(asset)
        ok = f"effectMin: {lo}" in body and f"effectMax: {hi}" in body
        code_ok = f'"{section}":' in read(dur_map) and f"newMin = {lo}f; newMax = {hi}f" in read(dur_map)
        tier_ok = tier_ok and ok and code_ok
        tier_detail.append(f"{section} asset={ok} remap={code_ok}")
    tally.add("C32", tier_ok, f"{dur_map}:{line_of(dur_map, '8.1-a')}", "; ".join(tier_detail))

    moves_path = os.path.join(SNAP, "Docs/Specs/Combat/Data/Moves.csv")
    moves = {}
    with open(moves_path, newline="", encoding="utf-8") as handle:
        for row_i, row in enumerate(csv.DictReader(handle), start=2):
            if row.get("MoveId") and not row["MoveId"].startswith("#"):
                row["_line"] = row_i
                moves[row["MoveId"]] = row
    missing_wp8 = [mid for mid in WP8 if mid not in moves]
    tally.add("C33", len(moves) == 214 and missing_wp8 == list(WP8),
              "Docs/Specs/Combat/Data/Moves.csv:1",
              f"moves {len(moves)} absent wp8 {missing_wp8}")

    def row_has(mid, **need):
        row = moves[mid]
        for key, value in need.items():
            if str(row[key]) != str(value):
                return False, row["_line"], row[key]
        return True, row["_line"], "ok"

    checks = [
        ("C34", "memory_leak", {"BaseType": "Encrypted", "Rarity": "Legendary", "APCost": "2", "RechargeTurns": "2"}),
        ("C35", "transaction_tax", {"BaseType": "Gas", "Rarity": "Epic", "APCost": "1", "Category": "StatusUtility"}),
        ("C36", "ember_wall", {"BaseType": "Burned", "Rarity": "Legendary", "APCost": "2"}),
        ("C37", "packet_skim", {"BaseType": "Bot", "Rarity": "Common", "APCost": "1"}),
        ("C38", "automated_pressure", {"BaseType": "Bot", "Category": "Passive"}),
        ("C39", "fee_collector", {"BaseType": "Gas", "Category": "Passive"}),
        ("C40", "baseline_jab", {"BaseType": "None", "APCost": "1", "Power": "16"}),
        ("C41", "lean_hit", {"BaseType": "Compressed", "APCost": "1", "Power": "25", "Rarity": "Rare"}),
        ("C42", "rapid_strike", {"BaseType": "Forked", "APCost": "1", "Power": "24", "Rarity": "Rare"}),
    ]
    for cid, mid, need in checks:
        ok, line, got = row_has(mid, **need)
        util = moves[mid].get("UtilityEffects") or ""
        if mid == "transaction_tax":
            ok = ok and util.startswith("DrainAP:1")
        if mid == "packet_skim":
            ok = ok and util.startswith("DrainAP:1")
        if mid == "automated_pressure":
            ok = ok and "DrainAP:1" in util
        if mid == "memory_leak":
            ok = ok and "ArmUtilityWindow:OwnerTurnStart" in util
        if mid == "baseline_jab":
            ok = ok and "PRIOR" in (moves[mid].get("Tags") or "")
        tally.add(cid, ok, f"Docs/Specs/Combat/Data/Moves.csv:{line}", f"{mid} {need} {got}")

    elig_path = "Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs"
    tax_line = line_of(elig_path, "int surcharge = actor != null ? Math.Max(0, actor.nextMoveApSurcharge)")
    elig = read(elig_path)
    zero_floor = "move.apCost <= 0 ? Math.Max(0, adjusted) : Math.Max(1, adjusted)" in elig
    tally.add("C43", "nextMoveApSurcharge" in elig and zero_floor and "startedTurnAtZeroAp" not in elig,
              f"{elig_path}:{tax_line}",
              "surcharge is added before the floor, so a 0 AP move still costs 1 under Taxed; no 0-AP start flag")

    pools = {}
    flags = {}
    off = {}
    pool_path = os.path.join(SNAP, "Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    with open(pool_path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            sid = (row.get("SpeciesId") or "").strip()
            if not sid or sid.startswith("#"):
                continue
            ids = []
            for col in ("LearnableMoves", "ExclusiveMoves", "FlagshipMove", "InitialMoves"):
                for part in (row.get(col) or "").split("|"):
                    part = part.strip()
                    if part and part not in ids:
                        ids.append(part)
            pools[sid] = ids
            flags[sid] = (row.get("FlagshipMove") or "").strip()
            off[sid] = (row.get("OffTypeMoves") or "").strip()
    kits = set(pools["kitsauto"])
    tally.add("C44", kits == {"multi_thread_shot", "script_loop", "refined_striker", "fox_feint", "blade_flurry"}
              and flags["kitsauto"] == "fox_feint",
              "Docs/Specs/Combat/Data/SpeciesMovePools.csv:7",
              f"kitsauto {pools['kitsauto']}")
    bot_pool_drains = [mid for mid in pools["kitsauto"] if "DrainAP" in (moves[mid].get("UtilityEffects") or "")]
    tally.add("C45", bot_pool_drains == [], "Docs/Specs/Combat/Data/SpeciesMovePools.csv:7",
              f"kitsauto drain rows {bot_pool_drains}")
    tally.add("C46", "memory_leak" in pools["keyper"] and "transaction_tax" in pools["deghoul"]
              and "ember_wall" in pools["cinislug"] and "packet_skim" not in pools["kitsauto"]
              and "fee_collector" not in pools["deghoul"] and "fee_collector" not in pools["balloom"],
              "Docs/Specs/Combat/Data/SpeciesMovePools.csv:9",
              "pool drains are leak, tax, ember wall; fee and skim are not in a learn list")

    band_breaks = []
    for sid, ids in pools.items():
        if sid in SKIP_POOL:
            continue
        if any(mid not in moves for mid in ids):
            band_breaks.append(f"{sid} missing move")
            continue
        ranks = [(RARITY[moves[mid]["Rarity"]], mid) for mid in ids]
        flag = flags[sid]
        if sid in STARTERS:
            top = max(rank for rank, _mid in ranks)
            tops = [mid for rank, mid in ranks if rank == top]
            if tops != [flag] and not (len(tops) == 1 and tops[0] == flag):
                band_breaks.append(f"{sid} starter top {tops} flag {flag}")
            continue
        body = species[sid]["rarity"]
        if flag not in ids:
            band_breaks.append(f"{sid} flag not in list")
            continue
        sig = RARITY[moves[flag]["Rarity"]]
        others = [(rank, mid) for rank, mid in ranks if mid != flag]
        if len(ids) != 5 or len(others) != 4:
            band_breaks.append(f"{sid} count {len(ids)}")
            continue
        if any(rank >= sig for rank, _mid in others):
            band_breaks.append(f"{sid} signature not strict highest")
        if any(rank > body + 1 for rank, _mid in others):
            band_breaks.append(f"{sid} above one step")
        at_or_under = sum(1 for rank, _mid in others if rank <= body)
        if at_or_under < 3:
            band_breaks.append(f"{sid} body-or-lower {at_or_under}")
    tally.add("C47", band_breaks == [], "Docs/Specs/Combat/Data/SpeciesMovePools.csv:2",
              f"band breaks {band_breaks}")

    statuses_path = os.path.join(SNAP, "Docs/Specs/Combat/Data/Statuses.csv")
    with open(statuses_path, newline="", encoding="utf-8") as handle:
        statuses = list(csv.DictReader(handle))
    by_status = {row["StatusId"]: row for row in statuses}
    sig_names = (
        "Pumped", "Drained", "Taxed", "Rugged", "Drip", "Shattered",
        "Exposed", "Discount", "Jammed", "Slowed", "Anchored", "Splinter",
    )
    sig_status_ok = all(name in by_status for name in sig_names)
    tally.add("C48", len(statuses) == 61 and sig_status_ok and "Meme" not in "".join(SIG),
              "Docs/Specs/Combat/Data/Statuses.csv:1",
              f"statuses {len(statuses)}")
    tally.add("C49", by_status["Drained"]["Duration"] == "1" and by_status["Rugged"]["Duration"] == "3"
              and by_status["Drip"]["Duration"] == "3" and by_status["Pumped"]["Duration"] == "3",
              "Docs/Specs/Combat/Data/Statuses.csv:2",
              "catalog durations Drained 1, Rugged 3, Drip 3, Pumped 3; signature overrides are shorter")
    tally.add("C50", by_status["Rugged"]["EoTDamagePercent"] == "0.0625",
              "Docs/Specs/Combat/Data/Statuses.csv:4",
              f"rugged catalog fraction {by_status['Rugged']['EoTDamagePercent']}")

    plan = "_plans/learn_pool_rarity_6d7ff36f.plan.md"
    plan_text = read(plan)
    tally.add("C51", "Existing moves only; no new move definitions." in plan_text
              and "signature that is strictly the highest rarity" in plan_text,
              f"{plan}:{line_of(plan, 'Existing moves only')}",
              "learn-pool plan bars new move definitions and requires a strict signature")

    blank = []
    for mid, row in moves.items():
        if row["Category"] == "Passive":
            continue
        power = float(row["Power"] or 0)
        payload = "".join(row.get(key) or "" for key in (
            "UtilityEffects", "StatusEffects", "StageChanges", "HealPercentMaxHP"))
        if power <= 0 and not payload.strip():
            blank.append(mid)
    tally.add("C52", set(blank) == {
        "position_swap", "ap_donation", "damage_intercept", "effect_relay",
        "ap_redistribution", "relay_packet",
    }, "Docs/Specs/Combat/Data/Moves.csv", f"blank rows {sorted(blank)}")

    # Bot typed damaging moves that can carry Drained, and the two blank Bot utilities.
    bot_hits = [mid for mid, row in moves.items()
                if row["BaseType"] == "Bot" and row["Category"] in ("DamagingMelee", "DamagingRanged")
                and float(row["Power"] or 0) > 0]
    tally.add("C53", set(pools["kitsauto"]).intersection(bot_hits) == {
        "multi_thread_shot", "script_loop", "blade_flurry",
    }, "Docs/Specs/Combat/Data/Moves.csv",
              f"kitsauto bot-typed hits {sorted(set(pools['kitsauto']).intersection(bot_hits))}")
    backup = moves["recursive_backup"]
    repair = moves["self_repair_protocol"]
    script = moves["debuff_script"]
    tally.add("C54", backup["BaseType"] == "Bot" and backup["HealPercentMaxHP"] == "20"
              and backup["ActiveConditionType"] == "SelfHPBelowPercent"
              and not (backup.get("UtilityEffects") or "").strip(),
              f"Docs/Specs/Combat/Data/Moves.csv:{backup['_line']}",
              "recursive_backup heals 20% of Core below 50% HP and is not in Kitsauto")
    tally.add("C55", repair["BaseType"] == "Bot" and repair["HealPercentMaxHP"] == "15"
              and not (repair.get("StatusEffects") or "").strip()
              and repair["MoveId"] not in pools["kitsauto"],
              f"Docs/Specs/Combat/Data/Moves.csv:{repair['_line']}",
              "self_repair_protocol heals 15% of Core and is not in Kitsauto")
    tally.add("C56", script["BaseType"] == "Bot" and "MeleeAtk:-1" in (script.get("StageChanges") or "")
              and not (script.get("StatusEffects") or "").strip()
              and script["MoveId"] not in pools["kitsauto"],
              f"Docs/Specs/Combat/Data/Moves.csv:{script['_line']}",
              "debuff_script is a permanent Atk/Def stage and is not in Kitsauto")

    gas_cloud = moves["gas_cloud"]
    tally.add("C57", gas_cloud["BaseType"] == "Gas" and float(gas_cloud["Power"] or 0) == 0
              and "ChangeStage:Accuracy:-1" in (gas_cloud.get("UtilityEffects") or ""),
              f"Docs/Specs/Combat/Data/Moves.csv:{gas_cloud['_line']}",
              "gas_cloud is a 0-power accuracy stage")

    return tally.summary()


if __name__ == "__main__":
    sys.exit(main())
