#!/usr/bin/env python3
"""Re-verify walls, barriers, and armor facts against the r63 snapshot.

Every claim prints PASS or FAIL, an id, and a file:line or CSV row.
Exit 0 only when every claim passes.

    CB_SNAP=/tmp/cb_snap_r63 python3 walls_barriers_v4_check.py
"""
from __future__ import annotations

import csv
import os
import re
import sys

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap_r63")
RESULTS = []


def rel(*parts):
    return os.path.join(SNAP, *parts)


def read(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read()


def lines(path):
    text = read(path)
    return text.splitlines()


def find_line(path, needle, nth=1):
    found = 0
    for i, line in enumerate(lines(path), 1):
        if needle in line:
            found += 1
            if found == nth:
                return i, line.strip()
    return None, ""


def claim(cid, ok, evidence):
    status = "PASS" if ok else "FAIL"
    RESULTS.append((status, cid, evidence))
    print(f"{status} {cid} {evidence}")


def claim_line(cid, path, needle, extra_ok=True, nth=1):
    line_no, text = find_line(path, needle, nth)
    short = os.path.relpath(path, SNAP)
    ok = line_no is not None and extra_ok
    evidence = f"{short}:{line_no} {text}" if line_no else f"{short} missing {needle!r}"
    claim(cid, ok, evidence)
    return line_no


def load_moves():
    path = rel("Docs/Specs/Combat/Data/Moves.csv")
    rows = {}
    order = []
    with open(path, newline="", encoding="utf-8") as handle:
        for i, row in enumerate(csv.DictReader(handle), 2):
            mid = (row.get("MoveId") or "").strip()
            if not mid or mid.startswith("#"):
                continue
            row["_line"] = i
            rows[mid] = row
            order.append(mid)
    return rows, order


def load_pools():
    path = rel("Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    pools = {}
    with open(path, newline="", encoding="utf-8") as handle:
        for i, row in enumerate(csv.DictReader(handle), 2):
            sid = (row.get("SpeciesId") or "").strip()
            if not sid or sid.startswith("#"):
                continue
            row["_line"] = i
            pools[sid] = row
    return pools


def pool_ids(row):
    ids = []
    for col in ("LearnableMoves", "ExclusiveMoves", "FlagshipMove"):
        for part in (row.get(col) or "").split("|"):
            part = part.strip()
            if part and part not in ids:
                ids.append(part)
    return ids


def load_species():
    root = rel("Assets/Data/Combat/ChainlingSpecies")
    out = {}
    for name in os.listdir(root):
        if not name.endswith(".asset"):
            continue
        text = read(os.path.join(root, name))
        def grab(key, default=None):
            match = re.search(rf"^\s*{key}: (.+)$", text, re.M)
            if not match:
                return default
            return match.group(1).strip()
        sid = grab("speciesId")
        if not sid:
            continue
        out[sid] = {
            "id": sid,
            "hp": int(grab("baseMaxHP", "0")),
            "raw_hp": int(grab("rawBaseMaxHP", grab("baseMaxHP", "0"))),
            "rarity": int(grab("rarity", "-1")),
            "starter": int(grab("isStarter", "0")),
            "type": int(grab("primaryType", "0")),
            "secondary": int(grab("secondaryType", "0")),
            "file": name,
        }
    return out


def enum_index(path, enum_name, member):
    """Line walk. Skips comments so a `}` inside a doc comment cannot truncate the body."""
    src = lines(path)
    start = None
    for i, line in enumerate(src):
        if re.search(rf"\benum {enum_name}\b", line):
            start = i
            break
    if start is None:
        return None
    idx = 0
    started = False
    for line in src[start:]:
        if "{" in line:
            started = True
        if not started:
            continue
        code = line.split("//")[0]
        if "///" in line or code.strip().startswith("["):
            if "}" in code and started and code.strip() == "}":
                break
            continue
        if code.strip() == "}":
            break
        # A member is an identifier, optionally `= number`, sitting on its own line.
        match = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*(?:=\s*(\d+))?\s*,?\s*$", code)
        if not match:
            continue
        name, explicit = match.group(1), match.group(2)
        if explicit is not None:
            idx = int(explicit)
        if name == member:
            return idx
        idx += 1
    return None


def asset_field(path, field):
    text = read(path)
    match = re.search(rf"^\s*{re.escape(field)}: (.+)$", text, re.M)
    return match.group(1).strip() if match else None


def main():
    moves, _order = load_moves()
    pools = load_pools()
    species = load_species()
    resolver = rel("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs")
    calculator = rel("Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs")
    instance = rel("Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs")
    wall_state = rel("Assets/Scripts/Combat/Runtime/Data/CombatWallStateUtility.cs")
    wall_fx = rel("Assets/Scripts/Combat/Runtime/Data/CombatWallEffectUtility.cs")
    executor = rel("Assets/Scripts/Combat/Runtime/Engine/UtilityEffectExecutor.cs")
    eligibility = rel("Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs")
    coordinator = rel("Assets/Scripts/Combat/Runtime/UI/UGUI/CombatSelectionCoordinatorUGUI.cs")
    enums = rel("Assets/Scripts/Combat/Runtime/Data/MoveEnums.cs")
    tests = rel("Assets/Scripts/Combat/Tests/WallsBarriersTieredV1Tests.cs")
    ai_helpers = rel("Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs")
    aggressive = rel("Assets/Scripts/Combat/Runtime/AI/AggressiveAI.cs")
    defensive = rel("Assets/Scripts/Combat/Runtime/AI/DefensiveAI.cs")
    controller = rel("Assets/Scripts/Combat/Runtime/Presentation/CombatBattleController.cs")
    config = rel("Assets/Data/Combat/Config/CombatResolverConfig_Default.asset")
    csv_tests = rel("Assets/Scripts/Combat/Tests/CombatCsvIntegrityTests.cs")
    modifiers = rel("Docs/Specs/Combat/Data/Modifiers.csv")
    brief = rel("Docs/Combat/Design/COMBAT_ISSUES_DECISION_BRIEF_V4.md")
    master = rel("Docs/Combat/COMBAT_ISSUES_MASTER_V3.md")

    family = {
        "ember_wall": dict(name="Ember Wall", type="Burned", rarity="Legendary", ap="2",
                           window="BlockWindow:50%:Melee:2:wall_ember", extra="WallHitRetaliation:1:wall_ember",
                           prior=True, recharge="2", heal=""),
        "blockade": dict(name="Blockade", type="Block", rarity="Uncommon", ap="3",
                         window="BlockWindow:60%:Melee:2:wall_blockade", extra="",
                         prior=True, recharge="2", heal=""),
        "ice_wall": dict(name="Ice Wall", type="Frozen", rarity="Uncommon", ap="2",
                         window="BlockWindow:40%:Melee:2:wall_ice",
                         extra="GainApOnDamageIfSpeedHigher:1:1:1:wall_ice_ap",
                         prior=True, recharge="2", heal=""),
        "barrier_wall": dict(name="Buffer Barrier", type="None", rarity="Uncommon", ap="1",
                             window="BlockWindow:25%:Ranged:2:barrier_buffer", extra="",
                             prior=True, recharge="2", heal=""),
        "vapor_barrier": dict(name="Vapor Barrier", type="Gas", rarity="Uncommon", ap="1",
                              window="BlockWindow:30%:Ranged:2:barrier_vapor", extra="",
                              prior=True, recharge="2", heal=""),
        "compound_guard": dict(name="Compound Barrier", type="Staked", rarity="Uncommon", ap="2",
                               window="BlockWindow:35%:Ranged:2:barrier_compound", extra="",
                               prior=True, recharge="2", heal="", stage="MeleeDef:1:"),
        "ash_guard": dict(name="Ash Barrier", type="Burned", rarity="Uncommon", ap="2",
                          window="BlockWindow:35%:Ranged:2:barrier_ash", extra="",
                          prior=True, recharge="2", heal="5"),
        "lattice_guard": dict(name="Lattice Barrier", type="Shard", rarity="Uncommon", ap="2",
                              window="BlockWindow:40%:Ranged:2:barrier_lattice",
                              extra="BlockReflect:20%:barrier_lattice",
                              prior=True, recharge="2", heal=""),
    }
    learners = {
        "ember_wall": ["cinislug"],
        "blockade": ["blockwyrm"],
        "ice_wall": ["gilarime"],
        "barrier_wall": ["humpacked"],
        "vapor_barrier": [],
        "compound_guard": ["rattlestake", "cofi_lootwak"],
        "ash_guard": [],
        "lattice_guard": [],
    }

    for mid, spec in family.items():
        row = moves[mid]
        line = row["_line"]
        util = row.get("UtilityEffects") or ""
        tags = row.get("Tags") or ""
        desc = row.get("Description") or ""
        ok = (
            row["DisplayName"] == spec["name"]
            and row["BaseType"] == spec["type"]
            and row["Rarity"] == spec["rarity"]
            and row["APCost"] == spec["ap"]
            and row["RechargeTurns"] == spec["recharge"]
            and row["Category"] == "Support"
            and row["Targeting"] == "SingleAlly"
            and spec["window"] in util
            and (not spec["extra"] or spec["extra"] in util)
            and ("PRIOR" in tags) == spec["prior"]
            and (row.get("HealPercentMaxHP") or "").strip() in ("", "0", spec["heal"])
            and (not spec["heal"] or (row.get("HealPercentMaxHP") or "").strip() == spec["heal"])
            and "Only one Wall or Barrier" in desc
            and "Blocks 1 hit" in desc
            and "Recharge 1" in desc
        )
        if spec.get("stage"):
            ok = ok and spec["stage"] in (row.get("StageChanges") or "")
        claim(
            f"W4-MOVE-{mid}",
            ok,
            f"Docs/Specs/Combat/Data/Moves.csv:{line} {mid} {row['DisplayName']} "
            f"ap={row['APCost']} rech={row['RechargeTurns']} util={util} "
            f"stage={row.get('StageChanges') or '-'} heal={row.get('HealPercentMaxHP') or '-'}",
        )
        holders = sorted(
            sid for sid, pool in pools.items() if mid in pool_ids(pool)
        )
        claim(
            f"W4-POOL-{mid}",
            holders == sorted(learners[mid]),
            f"SpeciesMovePools.csv holders={holders or 'none'}",
        )
        if mid == "ember_wall":
            claim(
                "W4-FLAG-ember",
                pools["cinislug"]["FlagshipMove"].strip() == "ember_wall",
                f"SpeciesMovePools.csv:{pools['cinislug']['_line']} cinislug flagship="
                f"{pools['cinislug']['FlagshipMove'].strip()}",
            )

    gp = moves["guard_posture"]
    claim(
        "W4-ARMOR-ROW",
        gp["DisplayName"] == "Guard Posture"
        and gp["BaseType"] == "None"
        and gp["Rarity"] == "Common"
        and gp["Category"] == "StatusUtility"
        and gp["Targeting"] == "Self"
        and gp["APCost"] == "1"
        and gp["RechargeTurns"] == "0"
        and "ARMOR" in (gp.get("Tags") or "")
        and "PRIOR" not in (gp.get("Tags") or "")
        and (gp.get("UtilityEffects") or "") == "MitigationWindow:25%:2:1:armor_guard_posture"
        and "25%" in (gp.get("Description") or "")
        and "flat" not in (gp.get("Description") or "").lower(),
        f"Moves.csv:{gp['_line']} {gp['DisplayName']} util={gp.get('UtilityEffects')} tags={gp.get('Tags')}",
    )
    gp_holders = sorted(sid for sid, pool in pools.items() if "guard_posture" in pool_ids(pool))
    claim("W4-ARMOR-UNPOOLED", gp_holders == [], f"guard_posture holders={gp_holders or 'none'}")

    gs = moves["guard_stance"]
    claim(
        "W4-STANCE-ROW",
        gs["DisplayName"] == "Guard Stance"
        and gs["BaseType"] == "Block"
        and gs["Rarity"] == "Common"
        and gs["APCost"] == "1"
        and "MeleeDef:2:" in (gs.get("StageChanges") or "")
        and not (gs.get("UtilityEffects") or "").strip(),
        f"Moves.csv:{gs['_line']} stage={gs.get('StageChanges')} util={gs.get('UtilityEffects') or '-'}",
    )
    stance_holders = sorted(sid for sid, pool in pools.items() if "guard_stance" in pool_ids(pool))
    claim("W4-STANCE-UNPOOLED", stance_holders == [], f"guard_stance holders={stance_holders or 'none'}")

    sa = moves["shattered_armor"]
    claim(
        "W4-SHATTER-ROW",
        sa["Category"] == "Passive"
        and sa["BaseType"] == "Shard"
        and sa["Rarity"] == "Rare"
        and not (sa.get("UtilityEffects") or "").strip()
        and "5%" in (sa.get("Description") or ""),
        f"Moves.csv:{sa['_line']} util empty category={sa['Category']}",
    )
    shatter_holders = sorted(sid for sid, pool in pools.items() if "shattered_armor" in pool_ids(pool))
    claim("W4-SHATTER-UNPOOLED", shatter_holders == [], f"shattered_armor holders={shatter_holders or 'none'}")

    ledger = moves["immutable_ledger"]
    claim(
        "W4-LEDGER-ROW",
        ledger["Category"] == "Passive"
        and not (ledger.get("UtilityEffects") or "").strip()
        and pools["blockwyrm"]["FlagshipMove"].strip() == "immutable_ledger",
        f"Moves.csv:{ledger['_line']} utility empty; SpeciesMovePools.csv:{pools['blockwyrm']['_line']} flagship",
    )

    fw = moves["firewall_passive"]
    claim(
        "W4-FIREWALL-P",
        fw["DisplayName"] == "Cipher Screen"
        and "IncomingDamageMitigation:25%:Projectile:firewall_passive" in (fw.get("UtilityEffects") or ""),
        f"Moves.csv:{fw['_line']} {fw['DisplayName']} util={fw.get('UtilityEffects')}",
    )
    reflex = moves["defensive_reflex"]
    claim(
        "W4-REFLEX-ROW",
        "IncomingDamageMitigation:20%:Any:defensive_reflex" in (reflex.get("UtilityEffects") or "")
        and "NextMoveAPSurcharge:1:" in (reflex.get("UtilityEffects") or "")
        and not any("defensive_reflex" in pool_ids(pool) for pool in pools.values()),
        f"Moves.csv:{reflex['_line']} util={reflex.get('UtilityEffects')}",
    )

    for mid in ("baseline_barrage", "baseline_multi_strike", "guardbreaker_combo", "refined_barrage"):
        row = moves[mid]
        holders = sorted(sid for sid, pool in pools.items() if mid in pool_ids(pool))
        claim(
            f"W4-BREAK-{mid}",
            not (row.get("UtilityEffects") or "").strip()
            and holders == []
            and float(row["HitMax"]) > float(row["HitMin"] or 1) or float(row["HitMax"]) >= 2,
            f"Moves.csv:{row['_line']} {row['DisplayName']} hits={row['HitMin']}-{row['HitMax']} "
            f"util={row.get('UtilityEffects') or '-'} pools={holders or 'none'}",
        )

    claim("W4-NO-CORE", "core_breach" not in moves and "core_drill" not in moves,
          "Moves.csv has neither core_breach nor core_drill")

    # Engine settled rules.
    claim_line("W4-ADDBLOCK-HITS1", instance, "source.hitsRemaining = 1;")
    claim_line("W4-ADDBLOCK-DENY", instance, "if (!@override)", )
    # The deny is `if (!@override) return false;`
    line_no, text = find_line(instance, "if (!@override)")
    claim("W4-ADDBLOCK-NOOVERRIDE", line_no is not None and "return false" in lines(instance)[line_no],
          f"ChainlingInstance.cs:{line_no + 1} return false when override is false" if line_no else "missing")
    claim_line("W4-OVERRIDE-ORIGIN", executor,
               "context.origin == UtilityEffectExecutionOrigin.Passive ||")
    claim_line("W4-BLOCK-HITS-FORCED", executor, "hitsRemaining = 1,")
    claim_line("W4-PREFIX", wall_state, 'normalized.StartsWith("wall_"')
    claim_line("W4-PREFIX-BARRIER", wall_state, 'normalized.StartsWith("barrier_"')
    claim_line("W4-ICE-EARLY", executor, "if (CombatWallStateUtility.MovePlacesBlock(move))")
    claim_line("W4-ICE-GRANT", resolver, "consumedBlock.apGainOnConsumeIfFaster")
    claim_line("W4-APGAIN-AUTHORED", wall_fx, "return Math.Max(0, effect.apGain > 0 ? effect.apGain : 1);")
    claim_line("W4-BYPASS-SKIP", calculator, "if (bypassBlocks && source.blockKind != BlockKind.None)")
    claim_line("W4-CONSUME-SKIP", resolver, "consumeBlocks: !bypassBarrier,")
    claim_line("W4-IGNORE-FLAG", resolver, "bool ignoreMitigationForHit = resolveProfile.damage != null && resolveProfile.damage.ignoreMitigation;")
    claim_line("W4-IGNORE-SKIP-CONSUME", resolver, "if (!ignoreMitigationForHit)")
    claim_line("W4-MIN-DMG", rel("Assets/Scripts/Combat/Runtime/Data/MoveResolveProfile.cs"),
               "public int minimumFinalDamage = 1;")
    claim_line("W4-FLOOR-ASSET", config, "mitigationFloor: 0.1")
    claim_line("W4-STAB-OFF", config, "enableStab: 0")
    claim_line("W4-ANCHOR-CORE", config, "sustainAnchor: 0")
    claim_line("W4-TIMERS-BEFORE-STATUS", resolver, "ProcessMitigationTimers(c, turn);")
    # next non-empty should be barrier timers then status
    timer_line, _ = find_line(resolver, "ProcessMitigationTimers(c, turn);")
    status_after = False
    if timer_line:
        window = "\n".join(lines(resolver)[timer_line:timer_line + 8])
        status_after = "ProcessEndOfTurn" in window and window.find("ProcessMitigationTimers") < window.find("ProcessEndOfTurn")
    claim("W4-TIMERS-ORDER", status_after, f"CombatResolver.cs:{timer_line} mitigation timers before ProcessEndOfTurn")
    claim_line("W4-DOT-EVENT", resolver, "CombatEventType.BlockIgnoredDot")
    claim_line("W4-BENCH-RECHARGE", resolver, "_statusProcessor.TickRechargeWhileBenched(chainling, turn);")
    claim_line("W4-CLEAR-DEFENSES", instance, "public void ClearTemporaryDefenses()")
    # swap and KO call ClearTemporaryDefenses. Count occurrences in resolver.
    clear_hits = [(i, line.strip()) for i, line in enumerate(lines(resolver), 1) if "ClearTemporaryDefenses()" in line]
    claim("W4-CLEAR-CALLS", len(clear_hits) >= 4,
          "CombatResolver.cs calls ClearTemporaryDefenses at " + ", ".join(str(i) for i, _ in clear_hits))
    claim_line("W4-BYPASS-COMMENT", resolver, "Bypass sources: chemistry advantage")
    claim_line("W4-BYPASS-CHEM-UNUSED", resolver, "private BarrierBypassResult CheckBarrierBypass(")
    # method body does not read chemResult
    start, _ = find_line(resolver, "private BarrierBypassResult CheckBarrierBypass(")
    # The parameter is named chemResult and is not read after the signature.
    body_lines = lines(resolver)[start + 6:start + 55] if start else []
    body = "\n".join(body_lines)
    claim("W4-BYPASS-NO-CHEM", start is not None and "chemResult" not in body and "Relay" in body and "Unsealed" in body,
          f"CombatResolver.cs:{start} CheckBarrierBypass reads Relay, Unsealed, barrierBypassChance; chemResult unused")
    claim_line("W4-MOD-43", resolver, 'section.Equals("4.3-b"')
    claim_line("W4-MOD-48", resolver, 'section.Equals("4.8-a"')
    claim_line("W4-MOD-46", resolver, 'section.Equals("4.6-a"')
    claim_line("W4-MOD-67", resolver, 'StartsWithSection(mod.sectionId, "6.7-")')
    claim_line("W4-67-ADDBARRIER", resolver, "replaced = attacker.AddBarrier(")
    claim_line("W4-ELIG-ACTIVE", eligibility, 'return new BlockTargetEvaluation(false, "BlockAlreadyActive");')
    claim_line("W4-ELIG-QUEUED", eligibility, 'return new BlockTargetEvaluation(false, "BlockAlreadyQueued");')
    claim_line("W4-ELIG-ALL", eligibility, 'return new MoveSelectionEvaluation(false, conditionMet, "AllTargetsBlocked");')
    claim_line("W4-SAFETY-BEFORE-SPEND", resolver, "cannot place {move.displayName}")
    spend_line, _ = find_line(resolver, "TrySpendCost(actor, effectiveApCost")
    safety_line, _ = find_line(resolver, "cannot place {move.displayName}")
    claim("W4-SAFETY-ORDER", safety_line is not None and spend_line is not None and safety_line < spend_line,
          f"CombatResolver.cs safety {safety_line} is before TrySpendCost {spend_line}")
    claim_line("W4-UI-ALLBLOCK", coordinator, "Every target already has a block.")
    claim_line("W4-UI-HASBLOCK", coordinator, "already has a block.")
    claim_line("W4-UI-SKIP", coordinator, "if (!_invalidBlockTargetIds.Contains(instanceId))")
    claim_line("W4-AI-AGG", aggressive, "score = 0.1f;")
    claim_line("W4-AI-BANK", ai_helpers, "if (mitigation <= 0.5f || move.apCost <= CombatConstants.AP_PER_TURN || actor.currentAP >= move.apCost)")
    claim_line("W4-AI-DEF-40", defensive, "private const float HEAL_HP_THRESHOLD = 0.40f;")
    claim_line("W4-CPU-DEFAULT", controller, "private AIPersonality cpuAI = AIPersonality.Aggressive;")
    claim_line("W4-SHATTER-HARD", resolver, 'if (defId == "shattered_armor" && superEffective && chainling.MarkOncePerTurn(defId, turn))')
    claim_line("W4-SHATTER-5", resolver, "chainling.AddMitigationSource(0.05f, 1, -1, defId, defId);")
    claim_line("W4-LEDGER-FALLBACK", resolver, 'bool ledger = defId == "immutable_ledger";')
    claim_line("W4-LEDGER-20", resolver, "mitigation = 0.20f;")
    claim_line("W4-ASH-ANCHOR", resolver, "SustainHpUtility.ResolveAnchor(target, _resolverConfig) * move.healPercentMaxHP / 100f")
    claim_line("W4-RECHARGE-TEXT", resolver, "int skippedTurns = Math.Max(0, rechargeTurns - 1);")
    claim_line("W4-PRODUCT", calculator, "surviving *= 1f - capped;")
    claim_line("W4-CONTACT-FILTER", calculator, "source.contactFilter == UtilityContactFilter.Contact")

    block_idx = enum_index(enums, "UtilityEffectType", "BlockWindow")
    mit_idx = enum_index(enums, "UtilityEffectType", "MitigationWindow")
    claim("W4-ENUM-BLOCK", block_idx == 31, f"MoveEnums.cs UtilityEffectType.BlockWindow index {block_idx}")
    claim("W4-ENUM-MIT", mit_idx == 0, f"MoveEnums.cs UtilityEffectType.MitigationWindow index {mit_idx}")

    assets = {
        "ember_wall": "Move_ember_wall.asset",
        "blockade": "Move_blockade.asset",
        "ice_wall": "Move_ice_wall.asset",
        "barrier_wall": "Move_barrier_wall.asset",
        "vapor_barrier": "Move_vapor_barrier.asset",
        "compound_guard": "Move_compound_guard.asset",
        "ash_guard": "Move_ash_guard.asset",
        "lattice_guard": "Move_lattice_guard.asset",
    }
    for mid, filename in assets.items():
        path = rel("Assets/Data/Combat/Moves", filename)
        text = read(path)
        spec = family[mid]
        sprite = "wallSprite: {fileID: 0}" in text
        name_ok = f"displayName: {spec['name']}" in text
        ap_ok = f"apCost: {spec['ap']}" in text
        effect_ok = f"effectType: {block_idx}" in text
        claim(
            f"W4-ASSET-{mid}",
            sprite and name_ok and ap_ok and effect_ok,
            f"Assets/Data/Combat/Moves/{filename} display={name_ok} ap={ap_ok} "
            f"effectType {block_idx}={effect_ok} spriteEmpty={sprite}",
        )

    gp_asset = read(rel("Assets/Data/Combat/Moves/Move_guard_posture.asset"))
    claim(
        "W4-ASSET-guard",
        "displayName: Guard Posture" in gp_asset
        and "stackKey: armor_guard_posture" in gp_asset
        and "effectType: 0" in gp_asset
        and "magnitude: 0.25" in gp_asset
        and "wallSprite: {fileID: 0}" in gp_asset
        and "wallSfxId: wall_guard_posture" in gp_asset,
        "Move_guard_posture.asset stackKey armor_guard_posture, wallSfxId still wall_guard_posture, magnitude 0.25, effectType 0, sprite empty",
    )

    # Tests that encode the settled rules exist.
    for name in (
        "Wall_BlocksMeleeOnly_BarrierBlocksRangedOnly",
        "Block_MitigatesTierPercent_OnOneHit_ThenConsumed",
        "BlockTarget_HoldingIntactBlock_IsNotSelectable",
        "BlockMove_AllTargetsBlocked_StaysUnavailable_NoApSpent",
        "Block_PassiveOrModifier_OverridesIntactBlock",
        "GuardPosture_IsArmor_StacksWithBlock_NotABlockTarget",
        "WallTag_PrefixOnly_FirewallIsNotAWall",
        "Block_AuthoredRecharge2_ShowsRecharge1_UsableTurnAfterNext",
        "CoreBreach_IgnoresArmorAndBlock_ConsumesNeither",
        "IceWall_GrantsAtMost1Ap_OnlyWhenHolderFaster",
        "CompoundBarrier_MeleeDefStacksOnRecast",
        "LatticeBarrier_Reflects20PercentOfPrevented",
        "Block_PriorityHitAfterBlock_IsMitigated",
        "SwapOut_ClearsBlocks_BenchDoesNotTickThem",
        "WallTimers_TickBeforeStatusTicks_AndDotIgnoresActiveBlock",
        "Resolver_BlockedCastSafetyNet_PassNoApNoRechargeNoEffects",
        "AI_NeverQueuesBlockedCast",
        "MoveCatalog_RarityTypePoolsUnchanged",
    ):
        claim_line(f"W4-TEST-{name}", tests, f"public void {name}(")

    # Core breach test fabricates ignoreMitigation; no catalog row (already W4-NO-CORE).
    claim_line("W4-TEST-IGNORE-SET", tests, "move.resolveProfile.damage.ignoreMitigation = true;")

    # Learn-pool band, same rule as CombatCsvIntegrityTests.PlayableLearnPoolsFollowTheBodyBand.
    rarity_rank = {"Common": 0, "Uncommon": 1, "Rare": 2, "Epic": 3, "Legendary": 4, "Mythic": 5}
    band_breaks = []
    wild = 0
    for sid, pool in sorted(pools.items()):
        if sid in ("ghost", "cofi_lootwak"):
            continue
        body = species.get(sid)
        if body is None or body["hp"] <= 0:
            band_breaks.append(f"{sid}: missing playable body")
            continue
        ids = set(pool_ids(pool))
        flagship = (pool.get("FlagshipMove") or "").strip()
        if flagship not in ids:
            band_breaks.append(f"{sid}: signature not in pool")
            continue
        sig_r = rarity_rank[moves[flagship]["Rarity"]]
        above = 0
        for mid in ids:
            if mid == flagship:
                continue
            rr = rarity_rank[moves[mid]["Rarity"]]
            if rr >= sig_r:
                band_breaks.append(f"{sid}: {mid} not below signature")
            if body["starter"] or rr <= body["rarity"]:
                continue
            above += 1
            if rr != body["rarity"] + 1:
                band_breaks.append(f"{sid}: {mid} more than one step above body")
        if body["starter"]:
            continue
        wild += 1
        if len(ids) != 5:
            band_breaks.append(f"{sid}: size {len(ids)}")
        if above > 1:
            band_breaks.append(f"{sid}: above-body {above}")
    claim("W4-POOL-BAND", band_breaks == [],
          f"wild pools checked={wild} breaks={band_breaks or 'none'}")
    claim_line("W4-POOL-TEST", csv_tests, "public void PlayableLearnPoolsFollowTheBodyBand()")

    # Dual type is not in use on playable bodies.
    dual = [sid for sid, sp in species.items() if sp["hp"] > 0 and sp["secondary"] not in (0, None)]
    claim("W4-NO-DUAL", dual == [], f"playable secondary types set: {dual or 'none'}")

    # Modifier rows still describe the old bypass / barrier stamps.
    mod_text = read(modifiers)
    for needle, cid in (
        ("4.3-b,Wallbreaker", "W4-MODROW-43"),
        ("4.8-a,Ignore Walls", "W4-MODROW-48"),
        ("4.6-a,Slipstream", "W4-MODROW-46"),
        ("4.7-a,Bleedthrough", "W4-MODROW-47"),
        ("6.7-a,Afterguard", "W4-MODROW-67a"),
        ("6.7-b,Double Guard", "W4-MODROW-67b"),
        ("6.7-c,Threshold Guard", "W4-MODROW-67c"),
    ):
        line_no, text = find_line(modifiers, needle)
        claim(cid, line_no is not None, f"Modifiers.csv:{line_no} {text[:120]}" if line_no else f"missing {needle}")

    # Held decisions remain held in the newest brief. Report, do not re-decide.
    for cid, needle in (
        ("W4-HELD-D16", "| D-16 |"),
        ("W4-HELD-D20", "| D-20 |"),
        ("W4-HELD-D25", "| D-25 / D-26 |"),
        ("W4-HELD-D32", "| D-32 |"),
    ):
        line_no, text = find_line(brief, needle)
        claim(cid, line_no is not None and "held" in text.lower(),
              f"COMBAT_ISSUES_DECISION_BRIEF_V4.md:{line_no} {text[:160]}" if line_no else "missing")

    # D-02 ceiling text is still the published fight clock.
    claim_line("W4-D02-TEXT", master, "1v1 `.382 / .331 / .191`")

    # No flat-armor opcode in the utility enum.
    enum_body = read(enums)
    claim("W4-NO-FLAT-OPCODE", "FlatArmor" not in enum_body and "ArmorFlat" not in enum_body,
          "MoveEnums.cs has no FlatArmor or ArmorFlat utility type")

    # Aggressive encounters: no Defensive assignment in battle provider assets.
    provider_root = rel("Assets/Data/Combat")
    defensive_assets = []
    for dirpath, _dirs, files in os.walk(provider_root):
        for name in files:
            if not name.endswith(".asset"):
                continue
            path = os.path.join(dirpath, name)
            text = read(path)
            if "AIPersonality" in text and "Defensive" in text:
                defensive_assets.append(os.path.relpath(path, SNAP))
    claim("W4-NO-DEF-ASSET", defensive_assets == [],
          f"combat assets naming Defensive personality: {defensive_assets or 'none'}")

    # Gecko guard still not on Gilarime.
    gila = pool_ids(pools["gilarime"])
    claim("W4-GECKO-OFF", "gecko_guard" not in gila and pools["gilarime"]["FlagshipMove"].strip() == "cryo_ray",
          f"gilarime pool={gila} flagship={pools['gilarime']['FlagshipMove'].strip()}")

    passed = sum(1 for status, _, _ in RESULTS if status == "PASS")
    failed = sum(1 for status, _, _ in RESULTS if status == "FAIL")
    print(f"CHECK TALLY: {passed} PASS / {failed} FAIL / {passed + failed} claims")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
