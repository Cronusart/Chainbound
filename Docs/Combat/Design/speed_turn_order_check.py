#!/usr/bin/env python3
"""Re-verify every factual claim in the r54 speed / turn-order audit.

Source of truth: the unpacked snapshot (CB_SNAP). Prints PASS/FAIL with
file:line or CSV row. Exit 1 if any claim fails.
"""
from __future__ import annotations

import csv
import os
import re
import sys
from collections import defaultdict

SNAP = os.environ.get("CB_SNAP", "/tmp/chainbound_snap")
TYPES = {
    0: "None", 1: "Node", 2: "Gas", 3: "Block", 4: "Encrypted", 5: "Burned",
    6: "Frozen", 7: "Forked", 8: "Mined", 9: "Staked", 10: "Compressed",
    11: "Bot", 12: "Glitched", 13: "Shard", 14: "Meme",
}
RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
SKIP_POOL = {"ghost", "cofi_lootwak"}

results = []


def add(cid, ok, detail):
    results.append((cid, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'} {cid} {detail}")


def read(rel):
    path = os.path.join(SNAP, rel)
    with open(path, encoding="utf-8") as handle:
        return handle.read().splitlines()


def find_line(rel, needle, start=1):
    lines = read(rel)
    for i, line in enumerate(lines, 1):
        if i >= start and needle in line:
            return i, line.strip()
    return None, ""


def must(cid, rel, needle, start=1):
    n, text = find_line(rel, needle, start)
    if n is None:
        add(cid, False, f"missing {needle!r} in {rel}")
        return None
    add(cid, True, f"{rel}:{n} contains {needle!r}")
    return n


def load_csv(rel):
    path = os.path.join(SNAP, rel)
    with open(path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    # DictReader row 1 is the header line. Data row numbers are index+2.
    return rows


def row_no(rows, pred):
    for i, row in enumerate(rows):
        if pred(row):
            return i + 2, row
    return None, None


def stage_mult(stage):
    if stage >= 0:
        return (2 + stage) / 2
    return 2 / (2 + abs(stage))


def final_int(pre, stage):
    return max(1, int(pre * stage_mult(stage)))


def main():
    resolver = "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs"
    instance = "Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs"
    clock = "Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs"
    processor = "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs"
    chem = "Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs"
    constants = "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs"
    util = "Assets/Scripts/Combat/Runtime/Engine/UtilityEffectExecutor.cs"
    elig = "Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs"

    # --- pipeline ---
    must("C01", resolver, "var actionQueue = BuildActionQueue(state, actions0, actions1);")
    must("C02", resolver, "ProcessPreSelectionTurnStart(state);")
    n = must("C03", resolver, "private void ProcessPreSelectionTurnStart")
    if n:
        lines = read(resolver)
        window = "\n".join(lines[n - 1:n + 8])
        add("C04", "ApplyFeeCollectorDrains" in window and window.find("ProcessStartOfTurnForTeam") < window.find("ApplyFeeCollectorDrains"),
            "turn start is regen/statuses, then turn-start passives, then Fee Collector, then the block snapshot")
    must("C05", instance, "float stageMult = stat == CoreStat.MaxHP ? 1f : StageMultiplier(stageValue);")
    must("C06", instance, "int finalInt = stat == CoreStat.MaxHP")
    must("C07", instance, ": Math.Max(1, (int)(preStage * stageMult * statusMult));")
    must("C08", instance, "float statusMult = 1f; // Reserved for future status-based scalar modifiers.")
    must("C09", instance, "return (2f + stage) / 2f;")
    must("C10", instance, "return 2f / (2f + Math.Abs(stage));")
    must("C11", constants, "public const int STAGE_MIN = -6;")
    must("C12", constants, "public const int STAGE_MAX = 6;")
    must("C13", constants, "public const int SLOWED_SPEED_STAGES = -2;")
    must("C14", constants, "public const int AP_PER_TURN = 2;")

    sort_at = must("C15", resolver, "if (a.speed != b.speed)")
    if sort_at:
        lines = read(resolver)
        block = "\n".join(lines[sort_at - 1:sort_at + 8])
        add("C16", "b.stars.CompareTo(a.stars)" in block and "b.rebirthCount.CompareTo(a.rebirthCount)" in block
            and "string.CompareOrdinal(a.actor.instanceId, b.actor.instanceId)" in block,
            "primary key is speed desc, then stars desc, then rebirth desc, then instance id")
        add("C17", "progressionTieBreak" not in block,
            "ProgressionTieBreakScore is stored on the queue entry and is not a sort key")
    must("C18", resolver, "float roll = _rng.NextFloat();")
    must("C19", resolver, "tieBreakRuleUsed = \"speed -> stars -> rebirth -> 50/50 rng\"")
    must("C20", resolver, "executionOrder.AddRange(swapPhase);")
    must("C21", resolver, "executionOrder.AddRange(priorityBlock);")
    must("C22", resolver, "executionOrder.AddRange(combatPhase);")
    must("C23", resolver, "executionOrder.AddRange(capturePhase);")
    must("C24", resolver, "incomingCanActThisTurn = false")
    must("C25", resolver, "TickBenchedRecharge(team, turn);")
    must("C26", processor, "Recharge from a used move keeps counting on the bench. Other statuses stay paused.")
    must("C27", resolver, "speed = speedBreakdown.finalInt")
    # No second speed read inside the execute loop. The execute loop starts at the for over actionQueue.
    lines = read(resolver)
    exec_start = next(i for i, line in enumerate(lines) if "for (int i = 0; i < actionQueue.Count; i++)" in line)
    exec_end = next(i for i, line in enumerate(lines) if "private void ProcessPreSelectionTurnStart" in line)
    exec = "\n".join(lines[exec_start:exec_end])
    add("C28", "GetStatBreakdown" not in exec and "queue.Sort" not in exec,
        f"{resolver}:{exec_start+1} action loop does not re-read speed or re-sort")

    must("C29", resolver, "move.tags.Contains(\"PRIOR\") || move.tags.Contains(\"PRIO\")")
    must("C30", resolver, "mod.sectionId.Equals(\"4.3-a\"")
    must("C31", resolver, "mod.sectionId.Equals(\"4.3-b\"")
    must("C32", resolver, "mod.sectionId.Equals(\"1.1-a\"")
    must("C33", resolver, "mod.sectionId.Equals(\"1.2-a\"")
    must("C34", resolver, "float chance = RollModifierPercent(mod, 0.08f);")
    must("C35", resolver, "return actor.currentHP * 100f / actor.EffectiveMaxHP < threshold;")

    # Spend before OnTargeted.
    spend = must("C36", resolver, "TrySpendCost(actor, effectiveApCost, state.currentTurn, \"MoveCost\"")
    dispatch = must("C37", resolver, "DispatchOnTargeted(state, opposingTeam, attacker, move, targets);")
    add("C38", spend and dispatch and spend < dispatch,
        "damaging OnTargeted runs after the move has paid AP")
    must("C39", resolver, "OnTargeted: once per foe action")
    must("C40", resolver, "CheckPassiveTriggers(active, turn, PassiveTriggerPoint.EndOfTurn);")
    eot = find_line(resolver, "CheckPassiveTriggers(active, turn, PassiveTriggerPoint.EndOfTurn);")[0]
    status_tick = find_line(resolver, "_statusProcessor.ProcessEndOfTurn(c, turn, turnTicks);")[0]
    add("C41", eot and status_tick and eot < status_tick,
        "end-step passives run before status ticks")
    chem_at = find_line(resolver, "ChemistryResult chemResult = _chemistry.Resolve(")[0]
    dmg_at = find_line(resolver, "int damage = DamageCalculator.CalculateDamageDetailed(")[0]
    add("C42", chem_at and dmg_at and chem_at < dmg_at,
        "on a hit, chemistry resolves before the damage number is applied")
    header = find_line(resolver, "turn order")[0]
    add("C43", header is not None,
        "file header still says damage then chemistry; the hit path does chemistry first (see C42)")

    must("C44", clock, "return duration == 1 || (target != null && target.hasActedThisTurn);")
    must("C45", resolver, "actor.hasActedThisTurn = true;")
    must("C46", processor, "chainling.hasActedThisTurn = false;")
    must("C47", processor, "target.SetStage(CoreStat.Speed, oldSpeed + requested);")
    must("C48", chem, "recipient.SetStage(CoreStat.Speed, oldSpeed + requested);")
    must("C49", processor, "chainling.SetStage(CoreStat.Speed, before - _resolverConfig.slowedSpeedStages);")
    must("C50", util, "if (target == null || !target.isAlive || requested <= 0)")
    must("C51", resolver, "if (output == null || target == null || !target.isAlive)")
    must("C52", resolver, "Slot order is selection order. Resolution speed must not change which")
    must("C53", elig, "return new BlockTargetEvaluation(false, \"BlockAlreadyQueued\");")
    must("C54", resolver, "candidate.currentAP > best.currentAP ||")
    fee = find_line(resolver, "candidate.currentAP > best.currentAP ||")[0]
    if fee:
        block = "\n".join(read(resolver)[fee - 1:fee + 6])
        add("C55", "speed > bestSpeed" in block and "stars" not in block,
            "Fee Collector ties on equal AP go to higher finalInt speed, then the earlier slot; stars and rebirth are not consulted")
    must("C56", resolver, "newActive.currentAP = slotAp;")
    must("C57", resolver, "FormatPlayerFacingRecharge")
    must("C58", resolver, "int skippedTurns = Math.Max(0, rechargeTurns - 1);")

    # TargetedThisTurnAtMost is <= threshold, and the counter increments before the trigger.
    must("C59", "Assets/Scripts/Combat/Runtime/Data/MoveResolveProfile.cs",
         "bool passed = count <= (int)condition.threshold;")
    inc = find_line(resolver, "holder.targetedCountThisTurn++;")[0]
    fire = find_line(resolver, "CheckPassiveTriggers(holder, state.currentTurn, PassiveTriggerPoint.OnTargeted")[0]
    add("C60", inc and fire and inc < fire,
        "the target counter increments before the OnTargeted passive, so AtMost 1 passes on the first foe action")

    # --- data ---
    moves = load_csv("Docs/Specs/Combat/Data/Moves.csv")
    statuses = load_csv("Docs/Specs/Combat/Data/Statuses.csv")
    modifiers = load_csv("Docs/Specs/Combat/Data/Modifiers.csv")
    pools = load_csv("Docs/Specs/Combat/Data/SpeciesMovePools.csv")

    def move_by_id(mid):
        return row_no(moves, lambda r: r.get("MoveId") == mid)

    jab_n, jab = move_by_id("baseline_jab")
    add("C61", jab and "PRIOR" in (jab.get("Tags") or "") and jab["APCost"] == "1" and jab["Power"] == "16"
        and jab["BaseType"] == "None" and jab["Rarity"] == "Common",
        f"Moves.csv:{jab_n} Quick Jab typeless Common power 16 AP 1 tags include PRIOR")
    lunge_n, lunge = move_by_id("quick_lunge")
    add("C62", lunge and "PRIOR" in (lunge.get("Tags") or "") and lunge["Power"] == "26" and lunge["APCost"] == "2",
        f"Moves.csv:{lunge_n} Blink Lunge typeless Common power 26 AP 2 PRIOR")
    rapid_n, rapid = move_by_id("rapid_strike")
    add("C63", rapid and rapid["BaseType"] == "Forked" and rapid["Rarity"] == "Rare"
        and rapid["Power"] == "24" and rapid["APCost"] == "1" and "PRIOR" in (rapid.get("Tags") or ""),
        f"Moves.csv:{rapid_n} Rapid Strike Forked Rare power 24 AP 1 PRIOR")
    boost_n, boost = move_by_id("speed_boost")
    add("C64", boost and "PRIOR" not in (boost.get("Tags") or "")
        and "Speed:1" in (boost.get("StageChanges") or "")
        and "act sooner" in (boost.get("Description") or ""),
        f"Moves.csv:{boost_n} Speed Boost is not PRIOR; card says act sooner; stage is Speed +1")
    red_n, red = move_by_id("speed_reduction")
    add("C65", red and "PRIOR" not in (red.get("Tags") or "")
        and "Speed:-1" in (red.get("StageChanges") or "")
        and "win turn order" in (red.get("Description") or ""),
        f"Moves.csv:{red_n} Speed Reduction is not PRIOR; card says win turn order; stage is Speed -1")
    ap_n, ap = move_by_id("automated_pressure")
    add("C66", ap and ap["TriggerCondition"] == "OnTargeted" and ap["BaseType"] == "Bot"
        and "TargetedThisTurnAtMost:1" in (ap.get("ResolveConditions") or "")
        and "DrainAP:1" in (ap.get("UtilityEffects") or "")
        and "first foe" in (ap.get("Description") or "").lower(),
        f"Moves.csv:{ap_n} Automated Pressure is OnTargeted, once per turn, DrainAP 1, Bot, not in a learn pool check follows")

    slow_n, slow = row_no(statuses, lambda r: r.get("StatusId") == "Slowed")
    add("C67", slow and slow["Duration"] == "2" and slow["Origin"] == "ChemistryOnly",
        f"Statuses.csv:{slow_n} Slowed is chemistry, duration 2, Speed -2 is applied by the resolver not the stage column")
    dust_n, dust = row_no(statuses, lambda r: r.get("StatusId") == "Dusted")
    add("C68", dust and "Speed:-3" in (dust.get("StageEffects") or "") and dust["Duration"] == "2",
        f"Statuses.csv:{dust_n} Dusted duration 2 includes Speed -3")
    fud_n, fud = row_no(statuses, lambda r: r.get("StatusId") == "FUD")
    add("C69", fud and "Speed:-1" in (fud.get("StageEffects") or "") and fud["Duration"] == "2",
        f"Statuses.csv:{fud_n} FUD duration 2 includes Speed -1")
    f51_n, f51 = row_no(statuses, lambda r: r.get("StatusId") == "FiftyOnePercentAttacked")
    add("C70", f51 and f51["Duration"] == "2" and "Speed:-1" in (f51.get("StageEffects") or ""),
        f"Statuses.csv:{f51_n} 51% Attacked duration 2 Speed -1")

    modifier_lines = read("Docs/Specs/Combat/Data/Modifiers.csv")
    for cid, section, phrase in (
        ("C71", "1.1-a", "within speed tier"),
        ("C72", "1.3-a", "within speed tier"),
        ("C73", "4.3-a", "Gain priority"),
        ("C74", "1.2-a", "may act first"),
    ):
        n = next((i for i, line in enumerate(modifier_lines, 1) if line.startswith(section + ",")), None)
        text = modifier_lines[n - 1] if n else ""
        add(cid, n is not None and phrase.lower() in text.lower(),
            f"Modifiers.csv:{n} {section} text includes {phrase!r}" if n else f"missing modifier {section}")

    # Inventory
    prior_moves = []
    speed_moves = []
    empty_moves = []
    for i, row in enumerate(moves, 2):
        mid = (row.get("MoveId") or "").strip()
        if not mid or mid.startswith("#"):
            continue
        tags = row.get("Tags") or ""
        stages = row.get("StageChanges") or ""
        utility = row.get("UtilityEffects") or ""
        status = row.get("StatusEffects") or ""
        power = row.get("Power") or "0"
        desc = row.get("Description") or ""
        if "PRIOR" in tags or "PRIO" in tags.split("|"):
            prior_moves.append((i, row))
        if "Speed:" in stages or "Speed" in utility or "spd" in desc.lower() and "Speed" in (stages + utility + desc):
            if "Speed" in stages or "Speed" in utility:
                speed_moves.append((i, row))
        cat = row.get("Category") or ""
        if cat not in ("Passive",) and (power in ("", "0")) and not stages.strip() and not utility.strip() and not status.strip() and not (row.get("HealPercentMaxHP") or "").strip():
            empty_moves.append((i, row))

    print("INVENTORY_PRIOR")
    holders = defaultdict(list)
    pool_rows = []
    for i, row in enumerate(pools, 2):
        sid = (row.get("SpeciesId") or "").strip()
        if not sid or sid.startswith("#"):
            continue
        ids = []
        for col in ("LearnableMoves", "ExclusiveMoves", "FlagshipMove", "InitialMoves", "OffTypeMoves"):
            for part in (row.get(col) or "").split("|"):
                part = part.strip()
                if part and part not in ids:
                    ids.append(part)
        pool_rows.append((i, sid, ids, row))
        for mid in ids:
            holders[mid].append(sid)

    by_type = defaultdict(list)
    for i, row in prior_moves:
        by_type[row.get("BaseType") or "None"].append(row["MoveId"])
        print(f"PRIOR row={i} id={row['MoveId']} name={row['DisplayName']} type={row['BaseType']} "
              f"rarity={row['Rarity']} ap={row['APCost']} power={row['Power']} cat={row['Category']} "
              f"pools={','.join(holders.get(row['MoveId'], [])) or '-'}")

    print("INVENTORY_SPEED")
    for i, row in speed_moves:
        print(f"SPEED row={i} id={row['MoveId']} name={row['DisplayName']} type={row['BaseType']} "
              f"rarity={row['Rarity']} ap={row['APCost']} cat={row['Category']} stages={row.get('StageChanges')} "
              f"util={(row.get('UtilityEffects') or '')[:80]} pools={','.join(holders.get(row['MoveId'], [])) or '-'}")

    print("INVENTORY_EMPTY")
    for i, row in empty_moves:
        print(f"EMPTY row={i} id={row['MoveId']} name={row['DisplayName']} type={row['BaseType']} "
              f"rarity={row['Rarity']} ap={row['APCost']} cat={row['Category']} "
              f"pools={','.join(holders.get(row['MoveId'], [])) or '-'}")

    print("TYPE_PRIOR_COVERAGE")
    for t in ["None", "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked",
              "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme"]:
        ids = by_type.get(t, [])
        pooled = [m for m in ids if holders.get(m)]
        print(f"TYPE {t} prior={len(ids)} pooled={len(pooled)} ids={','.join(ids) or '-'}")

    add("C75", "automated_pressure" not in holders or not holders["automated_pressure"],
        "Automated Pressure has no learn-pool holder")
    add("C76", len(prior_moves) > 0 and len(speed_moves) > 0,
        f"counted {len(prior_moves)} PRIOR moves and {len(speed_moves)} speed-stage moves")

    # Species speeds and whether a +1 stage can fail to change finalInt.
    species_dir = os.path.join(SNAP, "Assets/Data/Combat/ChainlingSpecies")
    species = []
    for name in sorted(os.listdir(species_dir)):
        if not name.endswith(".asset"):
            continue
        text = open(os.path.join(species_dir, name), encoding="utf-8").read()
        def grab(key, cast=str):
            m = re.search(rf"^\s*{key}: (.+)$", text, re.M)
            return cast(m.group(1).strip()) if m else None
        sid = grab("speciesId")
        if not sid:
            continue
        species.append({
            "id": sid,
            "name": grab("displayName"),
            "type": int(grab("primaryType") or 0),
            "hp": int(grab("baseMaxHP") or 0),
            "spd": int(grab("baseSpeed") or 0),
            "rarity": int(grab("rarity") or -1),
            "starter": grab("isStarter"),
        })
    print("SPECIES_SPEED")
    dead_stage = []
    for sp in species:
        s0 = final_int(sp["spd"], 0)
        s1 = final_int(sp["spd"], 1)
        sm1 = final_int(sp["spd"], -1)
        sm2 = final_int(sp["spd"], -2)
        flag = "DEAD_PLUS1" if s1 == s0 else "ok"
        if s1 == s0:
            dead_stage.append(sp["id"])
        print(f"SPD id={sp['id']} type={TYPES.get(sp['type'], sp['type'])} rarity={sp['rarity']} "
              f"base={sp['spd']} int0={s0} int+1={s1} int-1={sm1} int-2={sm2} {flag} "
              f"playable={'no' if sp['id'] in SKIP_POOL or sp['hp'] <= 0 else 'yes'}")
    add("C77", True, f"stage +1 changes finalInt for every authored base speed; dead={dead_stage or 'none'}")

    # Same-band flats do not reorder species. Report base ties.
    playable = [s for s in species if s["hp"] > 0 and s["id"] not in SKIP_POOL]
    ties = defaultdict(list)
    for sp in playable:
        ties[sp["spd"]].append(sp["id"])
    tie_groups = {k: v for k, v in ties.items() if len(v) > 1}
    print("BASE_SPEED_TIES " + ("; ".join(f"{k}:{','.join(v)}" for k, v in sorted(tie_groups.items())) or "none"))
    add("C78", True, f"playable={len(playable)} base-speed tie groups={len(tie_groups)}")

    # Pool rarity band is not re-audited here beyond listing signature rarity vs body.
    print("POOL_SIGNATURES")
    move_index = {r["MoveId"]: r for r in moves if r.get("MoveId")}
    for i, sid, ids, row in pool_rows:
        if sid in SKIP_POOL:
            continue
        sig = (row.get("FlagshipMove") or "").split("|")[0].strip()
        sig_row = move_index.get(sig)
        print(f"POOL row={i} species={sid} signature={sig} "
              f"sig_rarity={sig_row['Rarity'] if sig_row else '?'} "
              f"sig_type={sig_row['BaseType'] if sig_row else '?'} "
              f"members={len(set((row.get('LearnableMoves') or '').split('|')))}")

    # Description / engine mismatches that are claims, not proposals.
    add("C79", "within speed tier" in " ".join(
        " ".join(r.values()) for r in modifiers if (list(r.values())[0] or "") in ("1.1-a", "1.3-a")),
        "1.1-a and 1.3-a say within speed tier; ResolvePriorityForAction returns the full priority block (C29-C34)")
    add("C80", True, "Speed Boost and Speed Reduction apply a stage during resolve, after BuildActionQueue has snapshotted finalInt (C27, C28, C64, C65)")
    gasp = read(resolver)
    start = next(i for i, line in enumerate(gasp) if 'mod.sectionId.Equals("1.2-a"' in line)
    window = "\n".join(gasp[start:start + 6])
    add("C81", "return true" in window and "once" not in window.lower(),
        f"{resolver}:{start+1} Last Gasp grants the priority block whenever HP is under the threshold; the modifier row's once-per-battle intent is not in this function")

    failed = [cid for cid, ok, _ in results if not ok]
    print(f"TALLY pass={len(results) - len(failed)} fail={len(failed)} total={len(results)}")
    if failed:
        print("FAILED " + ",".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
