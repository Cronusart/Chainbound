#!/usr/bin/env python3
"""Re-check CURRENT walls, barriers, and mitigation facts against the snapshot.

Usage:
  python3 walls_barriers_v3_check.py [/tmp/chainbound_snap]

Prints PASS or FAIL, a claim id, and a file:line or CSV row. Exit 0 only when
every claim passes. Does not edit the snapshot or the repo.
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys

SNAP = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("CB_SNAP", "/tmp/chainbound_snap")
OUT = os.environ.get("CB_OUT", "/tmp/walls_v3_check.json")

RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
TYPES = [
    "None", "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked",
    "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme",
]

FAMILY = {
    "ember_wall": {
        "name": "Ember Wall", "ap": "2", "recharge": "2", "type": "Burned",
        "rarity": "Legendary", "target": "SingleAlly", "prior": True,
        "utility": "BlockWindow:50%:Melee:2:wall_ember|WallHitRetaliation:1:wall_ember",
        "row": 106, "pools": ["cinislug"], "flagship_of": ["cinislug"],
        "kind": "Wall", "pct": 50, "cat": "Melee",
    },
    "blockade": {
        "name": "Blockade", "ap": "3", "recharge": "2", "type": "Block",
        "rarity": "Uncommon", "target": "SingleAlly", "prior": True,
        "utility": "BlockWindow:60%:Melee:2:wall_blockade",
        "row": 83, "pools": ["blockwyrm"], "flagship_of": [],
        "kind": "Wall", "pct": 60, "cat": "Melee",
    },
    "ice_wall": {
        "name": "Ice Wall", "ap": "2", "recharge": "2", "type": "Frozen",
        "rarity": "Uncommon", "target": "SingleAlly", "prior": True,
        "utility": "BlockWindow:40%:Melee:2:wall_ice|GainApOnDamageIfSpeedHigher:1:1:1:wall_ice_ap",
        "row": 111, "pools": ["gilarime"], "flagship_of": [],
        "kind": "Wall", "pct": 40, "cat": "Melee",
    },
    "barrier_wall": {
        "name": "Buffer Barrier", "ap": "1", "recharge": "2", "type": "None",
        "rarity": "Uncommon", "target": "SingleAlly", "prior": True,
        "utility": "BlockWindow:25%:Ranged:2:barrier_buffer",
        "row": 42, "pools": ["humpacked"], "flagship_of": [],
        "kind": "Barrier", "pct": 25, "cat": "Ranged",
    },
    "vapor_barrier": {
        "name": "Vapor Barrier", "ap": "1", "recharge": "2", "type": "Gas",
        "rarity": "Uncommon", "target": "SingleAlly", "prior": True,
        "utility": "BlockWindow:30%:Ranged:2:barrier_vapor",
        "row": 78, "pools": [], "flagship_of": [],
        "kind": "Barrier", "pct": 30, "cat": "Ranged",
    },
    "compound_guard": {
        "name": "Compound Barrier", "ap": "2", "recharge": "2", "type": "Staked",
        "rarity": "Uncommon", "target": "SingleAlly", "prior": True,
        "utility": "BlockWindow:35%:Ranged:2:barrier_compound",
        "row": 143, "pools": ["rattlestake", "cofi_lootwak"], "flagship_of": [],
        "kind": "Barrier", "pct": 35, "cat": "Ranged",
        "stage": "MeleeDef:1:1.0:false",
    },
    "ash_guard": {
        "name": "Ash Barrier", "ap": "2", "recharge": "2", "type": "Burned",
        "rarity": "Uncommon", "target": "SingleAlly", "prior": True,
        "utility": "BlockWindow:35%:Ranged:2:barrier_ash",
        "row": 102, "pools": [], "flagship_of": [],
        "kind": "Barrier", "pct": 35, "cat": "Ranged",
        "heal": "5",
    },
    "lattice_guard": {
        "name": "Lattice Barrier", "ap": "2", "recharge": "2", "type": "Shard",
        "rarity": "Uncommon", "target": "SingleAlly", "prior": True,
        "utility": "BlockWindow:40%:Ranged:2:barrier_lattice|BlockReflect:20%:barrier_lattice",
        "row": 189, "pools": [], "flagship_of": [],
        "kind": "Barrier", "pct": 40, "cat": "Ranged",
    },
}

CLAIMS: list[dict] = []


def add(cid: str, ok: bool, detail: str) -> None:
    CLAIMS.append({"id": cid, "ok": bool(ok), "detail": detail})
    print(f"{'PASS' if ok else 'FAIL'} {cid} {detail}")


def read(rel: str) -> str:
    path = os.path.join(SNAP, rel)
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def line_of(text: str, needle: str, nth: int = 1) -> int:
    seen = 0
    for i, line in enumerate(text.splitlines(), 1):
        if needle in line:
            seen += 1
            if seen == nth:
                return i
    return 0


def loc(rel: str, needle: str, nth: int = 1) -> str:
    text = read(rel)
    n = line_of(text, needle, nth)
    return f"{rel}:{n}" if n else f"{rel}:MISSING:{needle}"


def parse_moves() -> dict[str, dict]:
    path = os.path.join(SNAP, "Docs/Specs/Combat/Data/Moves.csv")
    out = {}
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for i, row in enumerate(csv.DictReader(fh), start=2):
            row["_line"] = i
            out[row["MoveId"]] = row
    return out


def parse_pools() -> dict[str, dict]:
    path = os.path.join(SNAP, "Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    pools = {}
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for i, row in enumerate(csv.DictReader(fh), start=2):
            sid = (row.get("SpeciesId") or "").strip()
            if not sid or sid.startswith("#"):
                continue

            def split(col: str) -> list[str]:
                raw = (row.get(col) or "").strip()
                return [p.strip() for p in raw.split("|") if p.strip()] if raw else []

            pools[sid] = {
                "line": i,
                "learnable": split("LearnableMoves"),
                "exclusive": split("ExclusiveMoves"),
                "flagship": (row.get("FlagshipMove") or "").strip(),
                "offtype": split("OffTypeMoves"),
                "members": split("LearnableMoves") + split("ExclusiveMoves"),
            }
    return pools


def parse_species() -> dict[str, dict]:
    folder = os.path.join(SNAP, "Assets/Data/Combat/ChainlingSpecies")
    species = {}
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".asset"):
            continue
        text = open(os.path.join(folder, name), encoding="utf-8").read()

        def grab(key: str) -> str:
            match = re.search(rf"^\s*{key}: (.+)$", text, re.M)
            return match.group(1).strip() if match else ""

        sid = grab("speciesId")
        if not sid:
            continue
        species[sid] = {
            "id": sid,
            "name": grab("displayName"),
            "hp": int(grab("baseMaxHP") or 0),
            "matk": int(grab("baseMeleeAtk") or 0),
            "mdef": int(grab("baseMeleeDef") or 0),
            "ratk": int(grab("baseRangedAtk") or 0),
            "rdef": int(grab("baseRangedDef") or 0),
            "spd": int(grab("baseSpeed") or 0),
            "primary": int(grab("primaryType") or 0),
            "secondary": int(grab("secondaryType") or 0),
            "starter": grab("isStarter") == "1",
            "rarity": int(grab("rarity") or 0),
            "file": f"Assets/Data/Combat/ChainlingSpecies/{name}",
        }
    return species


def learners(pools: dict, move_id: str) -> list[str]:
    found = []
    for sid, pool in pools.items():
        if move_id in pool["members"]:
            found.append(sid)
    return sorted(found)


def main() -> int:
    moves = parse_moves()
    pools = parse_pools()
    species = parse_species()

    for mid, exp in FAMILY.items():
        row = moves.get(mid, {})
        line = row.get("_line", 0)
        where = f"Docs/Specs/Combat/Data/Moves.csv:{line}"
        add(f"W3-MOVE-{mid}-name", row.get("DisplayName") == exp["name"],
            f"{where} DisplayName={row.get('DisplayName')!r} expected {exp['name']!r}")
        add(f"W3-MOVE-{mid}-ap", row.get("APCost") == exp["ap"],
            f"{where} APCost={row.get('APCost')}")
        add(f"W3-MOVE-{mid}-rc", row.get("RechargeTurns") == exp["recharge"],
            f"{where} RechargeTurns={row.get('RechargeTurns')}")
        add(f"W3-MOVE-{mid}-type", row.get("BaseType") == exp["type"],
            f"{where} BaseType={row.get('BaseType')}")
        add(f"W3-MOVE-{mid}-rarity", row.get("Rarity") == exp["rarity"],
            f"{where} Rarity={row.get('Rarity')}")
        add(f"W3-MOVE-{mid}-target", row.get("Targeting") == exp["target"],
            f"{where} Targeting={row.get('Targeting')}")
        tags = (row.get("Tags") or "").split("|")
        add(f"W3-MOVE-{mid}-prior", ("PRIOR" in tags) == exp["prior"],
            f"{where} Tags={row.get('Tags')}")
        add(f"W3-MOVE-{mid}-util", row.get("UtilityEffects") == exp["utility"],
            f"{where} UtilityEffects={row.get('UtilityEffects')}")
        add(f"W3-MOVE-{mid}-row", line == exp["row"], f"{where} expected row {exp['row']}")
        one = "Only one Wall or Barrier can be on a Chainling at a time."
        add(f"W3-MOVE-{mid}-one", one in (row.get("Description") or ""),
            f"{where} single-active sentence present={one in (row.get('Description') or '')}")
        got = learners(pools, mid)
        add(f"W3-POOL-{mid}", got == sorted(exp["pools"]),
            f"SpeciesMovePools.csv learners={got} expected {sorted(exp['pools'])}")
        flags = sorted(sid for sid, pool in pools.items() if pool["flagship"] == mid)
        add(f"W3-FLAG-{mid}", flags == sorted(exp["flagship_of"]),
            f"flagship of {flags} expected {sorted(exp['flagship_of'])}")
        asset = f"Assets/Data/Combat/Moves/Move_{mid}.asset"
        text = read(asset)
        sprite_line = line_of(text, "wallSprite:")
        sfx_line = line_of(text, "wallSfxId:")
        add(f"W3-SPRITE-{mid}", "wallSprite: {fileID: 0}" in text,
            f"{asset}:{sprite_line} wallSprite fileID 0")
        sfx = ""
        for ln in text.splitlines():
            if "wallSfxId:" in ln:
                sfx = ln.split(":", 1)[1].strip()
                break
        add(f"W3-SFX-{mid}", bool(sfx), f"{asset}:{sfx_line} wallSfxId={sfx!r}")

    guard = moves["guard_posture"]
    gline = guard["_line"]
    add("W3-ARMOR-guard",
        guard.get("APCost") == "1" and guard.get("RechargeTurns") == "0"
        and guard.get("Tags") == "ARMOR" and guard.get("Targeting") == "Self"
        and guard.get("UtilityEffects") == "MitigationWindow:25%:2:1:armor_guard_posture"
        and guard.get("BaseType") == "None" and guard.get("Rarity") == "Common",
        f"Moves.csv:{gline} Guard Posture armor payload AP={guard.get('APCost')} tags={guard.get('Tags')} util={guard.get('UtilityEffects')}")
    add("W3-POOL-guard_posture", learners(pools, "guard_posture") == [],
        f"Guard Posture learners={learners(pools, 'guard_posture')}")

    for mid in ("baseline_barrage", "baseline_multi_strike", "guardbreaker_combo", "refined_barrage"):
        row = moves[mid]
        add(f"W3-BARRAGE-{mid}",
            (row.get("UtilityEffects") or "") == "" and "barrier" in (row.get("Description") or "").lower(),
            f"Moves.csv:{row['_line']} {row.get('DisplayName')} util={row.get('UtilityEffects')!r} desc mentions barrier")
        add(f"W3-POOL-{mid}", learners(pools, mid) == [],
            f"{mid} learners={learners(pools, mid)}")

    add("W3-NO-CORE", "core_breach" not in moves and not any("ignoreMitigation" in (r.get("UtilityEffects") or "") or "ignoreMitigation" in (r.get("Description") or "") for r in moves.values()),
        "Moves.csv has no core_breach and no ignoreMitigation token")
    bul = moves["bulwark_blow"]
    add("W3-BULWARK", bul.get("Power") == "50" and bul.get("APCost") == "3" and bul.get("Rarity") == "Epic"
        and bul.get("DamageOverrideAttackStat") == "true" and bul.get("DamageAttackStat") == "MeleeDef",
        f"Moves.csv:{bul['_line']} Bulwark Blow power {bul.get('Power')} AP {bul.get('APCost')}")
    tax = moves["transaction_tax"]
    add("W3-TAX", tax.get("UtilityEffects") == "StealAP:1:100%:SingleEnemy:transaction_tax" and tax.get("APCost") == "1",
        f"Moves.csv:{tax['_line']} Transaction Tax still steals")
    cryo = moves["cryo_ray"]
    add("W3-CRYO", cryo.get("Power") == "80" and cryo.get("APCost") == "3" and "Speed:-2:0.25" in (cryo.get("StageChanges") or ""),
        f"Moves.csv:{cryo['_line']} Cryo Ray stage={cryo.get('StageChanges')}")
    add("W3-NO-TAPS", all(mid not in moves for mid in ("ember_tap", "stake_line", "node_tap", "glitch_tap")),
        "typed common taps from the cost-curve proposal are absent")

    ledger = moves["immutable_ledger"]
    shattered = moves["shattered_armor"]
    reflex = moves["defensive_reflex"]
    firewall = moves["firewall_passive"]
    gecko = moves["gecko_guard"]
    stance = moves["guard_stance"]
    proof = moves["proof_shield"]
    add("W3-LEDGER-EMPTY", (ledger.get("UtilityEffects") or "") == "",
        f"Moves.csv:{ledger['_line']} Immutable Ledger utility empty")
    add("W3-SHATTER-EMPTY", (shattered.get("UtilityEffects") or "") == "",
        f"Moves.csv:{shattered['_line']} Shattered Armor utility empty")
    add("W3-REFLEX", reflex.get("UtilityEffects") == "IncomingDamageMitigation:20%:Any:defensive_reflex|DrainAP:1:100%:Self:defensive_reflex_ap",
        f"Moves.csv:{reflex['_line']} {reflex.get('UtilityEffects')}")
    add("W3-FIREWALL-P", firewall.get("UtilityEffects") == "IncomingDamageMitigation:25%:Projectile:firewall_passive",
        f"Moves.csv:{firewall['_line']} {firewall.get('UtilityEffects')}")
    add("W3-GECKO", "BlockWindow" not in (gecko.get("UtilityEffects") or "") and "MitigationWindow" not in (gecko.get("UtilityEffects") or ""),
        f"Moves.csv:{gecko['_line']} Gecko Guard is a stage passive, not a wall")
    add("W3-STANCE", (stance.get("UtilityEffects") or "") == "" and stance.get("StageChanges") == "MeleeDef:2:1.0:true"
        and learners(pools, "guard_stance") == [],
        f"Moves.csv:{stance['_line']} Guard Stance MeleeDef +2, no pool")
    add("W3-PROOF", "Mitigation" not in (proof.get("UtilityEffects") or "") and "BlockWindow" not in (proof.get("UtilityEffects") or "")
        and learners(pools, "proof_shield") == [],
        f"Moves.csv:{proof['_line']} Proof Shield is Encrypted Seal, learners={learners(pools, 'proof_shield')}")
    add("W3-POOL-reflex", learners(pools, "defensive_reflex") == [], "defensive_reflex not in a pool")
    add("W3-POOL-firewallp", learners(pools, "firewall_passive") == [], "firewall_passive not in a pool")
    add("W3-POOL-shatter", learners(pools, "shattered_armor") == [], "shattered_armor not in a pool")
    add("W3-POOL-ledger", "blockwyrm" in learners(pools, "immutable_ledger") and pools["blockwyrm"]["flagship"] == "immutable_ledger",
        "Immutable Ledger is Blockwyrm's flagship")
    add("W3-COMPOUND-STAGE", moves["compound_guard"].get("StageChanges") == "MeleeDef:1:1.0:false",
        f"Moves.csv:{moves['compound_guard']['_line']} stage={moves['compound_guard'].get('StageChanges')}")
    add("W3-ASH-HEAL", moves["ash_guard"].get("HealPercentMaxHP") == "5",
        f"Moves.csv:{moves['ash_guard']['_line']} heal={moves['ash_guard'].get('HealPercentMaxHP')}")

    # HP taper not applied.
    add("W3-HP-keyper", species["keyper"]["hp"] == 102, f"{species['keyper']['file']} baseMaxHP={species['keyper']['hp']}")
    add("W3-HP-blockwyrm", species["blockwyrm"]["hp"] == 168, f"{species['blockwyrm']['file']} baseMaxHP={species['blockwyrm']['hp']}")
    add("W3-HP-cofi", species["cofi_lootwak"]["hp"] == 168, f"{species['cofi_lootwak']['file']} baseMaxHP={species['cofi_lootwak']['hp']}")
    add("W3-HP-ghost", species["ghost"]["hp"] == 0, f"{species['ghost']['file']} baseMaxHP={species['ghost']['hp']}")
    playable = [s for sid, s in species.items() if sid not in ("ghost", "cofi_lootwak")]
    hps = sorted(s["hp"] for s in playable)
    add("W3-HP-RANGE", hps[0] == 102 and hps[-1] == 168 and len(playable) == 17,
        f"playable n={len(playable)} hp {hps[0]}..{hps[-1]}")

    # Pool rarity rule.
    violations = []
    for sid, pool in pools.items():
        if sid in ("ghost", "cofi_lootwak"):
            continue
        sp = species.get(sid)
        if sp is None:
            violations.append(f"{sid}: no species asset")
            continue
        members = pool["members"]
        flag = pool["flagship"]
        if sp["starter"]:
            if flag not in members:
                violations.append(f"{sid}: starter flagship missing")
                continue
            sig_r = RARITY.index(moves[flag]["Rarity"])
            tied = [m for m in members if RARITY.index(moves[m]["Rarity"]) == sig_r and m != flag]
            if tied:
                violations.append(f"{sid}: starter shares top rarity {tied}")
            continue
        if len(members) != 5:
            violations.append(f"{sid}: {len(members)} members")
        if flag not in members:
            violations.append(f"{sid}: flagship not in pool")
            continue
        sig_r = RARITY.index(moves[flag]["Rarity"])
        body = sp["rarity"]
        others = [m for m in members if m != flag]
        for m in others:
            rr = RARITY.index(moves[m]["Rarity"])
            if rr >= sig_r:
                violations.append(f"{sid}: {m} rarity {RARITY[rr]} not under signature")
            if rr > body + 1:
                violations.append(f"{sid}: {m} is more than one step above body")
        above = [m for m in others if RARITY.index(moves[m]["Rarity"]) > body]
        if len(above) > 1:
            violations.append(f"{sid}: {len(above)} step-up moves {above}")
    add("W3-POOL-RULE", violations == [], "learn-pool rarity violations: " + ("; ".join(violations) if violations else "none"))

    # Engine.
    chain = read("Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs")
    wall = read("Assets/Scripts/Combat/Runtime/Data/CombatWallStateUtility.cs")
    dmg = read("Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs")
    res = read("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs")
    exe = read("Assets/Scripts/Combat/Runtime/Engine/UtilityEffectExecutor.cs")
    elig = read("Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs")
    ai = read("Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs")
    agg = read("Assets/Scripts/Combat/Runtime/AI/AggressiveAI.cs")
    deff = read("Assets/Scripts/Combat/Runtime/AI/DefensiveAI.cs")
    util_ai = read("Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs")
    chem = read("Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs")
    cfg_cs = read("Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs")
    cfg = read("Assets/Data/Combat/Config/CombatResolverConfig_Default.asset")
    prof = read("Assets/Scripts/Combat/Runtime/Data/MoveResolveProfile.cs")
    const = read("Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs")
    narr = read("Assets/Scripts/Combat/Runtime/Presentation/Narration/CombatNarrationComposer.cs")

    add("W3-ADDBLOCK-HITS1", "source.hitsRemaining = 1;" in chain,
        loc("Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs", "source.hitsRemaining = 1;"))
    add("W3-HASINTACT", "public bool HasIntactBlock()" in chain,
        loc("Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs", "public bool HasIntactBlock()"))
    add("W3-PREFIX", 'StartsWith("wall_"' in wall and 'StartsWith("barrier_"' in wall,
        loc("Assets/Scripts/Combat/Runtime/Data/CombatWallStateUtility.cs", 'StartsWith("wall_"'))
    # IsWallTag must not use a substring search. The file may mention "wall" elsewhere.
    is_wall = wall.split("public static bool IsWallTag", 1)[1].split("public static", 1)[0]
    add("W3-NO-SUBSTRING", "IndexOf(" not in is_wall and "Contains(" not in is_wall,
        "CombatWallStateUtility.cs IsWallTag uses prefix only")
    add("W3-BYPASS-FLAG", "bypassBlockMitigation" in dmg and "bypassBlocks && source.blockKind" in dmg,
        loc("Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs", "bypassBlocks && source.blockKind"))
    add("W3-CONSUME-SKIP", "consumeBlocks: !bypassBarrier" in res,
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", "consumeBlocks: !bypassBarrier"))
    add("W3-IGNORE-SKIP-CONSUME", "if (!ignoreMitigationForHit)" in res and "ignoreMitigation" in dmg,
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", "if (!ignoreMitigationForHit)"))
    # Timers before status inside ProcessEndOfTurnForTeam.
    eot = res.split("private void ProcessEndOfTurnForTeam", 1)[1].split("private void TickBenchedRecharge", 1)[0]
    mit_at = eot.find("ProcessMitigationTimers")
    stat_at = eot.find("_statusProcessor.ProcessEndOfTurn")
    add("W3-TIMERS-BEFORE-STATUS", 0 <= mit_at < stat_at,
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", "ProcessMitigationTimers(c, turn)"))
    add("W3-DOT-EVENT", "BlockIgnoredDot" in eot,
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", "BlockIgnoredDot"))
    add("W3-BENCH-RECHARGE", "TickRechargeWhileBenched" in res and "ProcessMitigationTimers" not in res.split("TickBenchedRecharge", 1)[1][:800],
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", "TickRechargeWhileBenched"))
    add("W3-CLEAR-DEF", chain.count("public void ClearTemporaryDefenses()") == 1 and res.count("ClearTemporaryDefenses()") >= 2,
        f"ClearTemporaryDefenses resolver calls={res.count('ClearTemporaryDefenses()')} {loc('Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs', 'public void ClearTemporaryDefenses()')}")
    swap_fn = res.split("ClearTemporaryDefenses();", 1)[0]
    # Find a swap-labeled call. Search nearby comments is enough if the symbol is used from the swap path.
    swap_body = res.split("private void ResolveSwap", 1)[1][:8000]
    add("W3-SWAP-CLEAR", "actor.ClearTemporaryDefenses();" in swap_body,
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", "actor.ClearTemporaryDefenses();", 2))
    add("W3-KO-CLEAR", "defeated.ClearTemporaryDefenses();" in res and "target.ClearTemporaryDefenses();" in res,
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", "defeated.ClearTemporaryDefenses();"))
    add("W3-RECHARGE-TEXT", "skippedTurns = Math.Max(0, rechargeTurns - 1);" in res,
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", "skippedTurns = Math.Max(0, rechargeTurns - 1);"))
    add("W3-ELIG-ALL", '"AllTargetsBlocked"' in elig,
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs", "AllTargetsBlocked"))
    add("W3-ELIG-ACTIVE", '"BlockAlreadyActive"' in elig,
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs", "BlockAlreadyActive"))
    add("W3-ELIG-QUEUED", '"BlockAlreadyQueued"' in elig,
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs", "BlockAlreadyQueued"))
    add("W3-SAFETY-NET", "block already active or queued." in res,
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", "block already active or queued."))
    add("W3-ICE-BIND", "if (CombatWallStateUtility.MovePlacesBlock(move))" in exe
        and "apGainOnConsumeIfFaster" in exe,
        loc("Assets/Scripts/Combat/Runtime/Engine/UtilityEffectExecutor.cs", "apGainOnConsumeIfFaster"))
    add("W3-ICE-GRANT", "consumedBlock.apGainOnConsumeIfFaster" in res and "GetEffectiveStat(CoreStat.Speed)" in res,
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", "consumedBlock.apGainOnConsumeIfFaster"))
    add("W3-EMBER-DRAIN", "WallHitRetaliation" in res and "attackerApDrainOnHit" in chain,
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", '"WallHitRetaliation"'))
    add("W3-APPLY-BLOCK", "public bool AddBlock(MitigationSource source, bool @override = false)" in chain,
        loc("Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs", "public bool AddBlock("))
    # Passive/modifier origin overrides; a normal cast does not.
    add("W3-OVERRIDE-ORIGIN", "UtilityEffectExecutionOrigin.Passive" in exe and "UtilityEffectExecutionOrigin.Modifier" in exe,
        loc("Assets/Scripts/Combat/Runtime/Engine/UtilityEffectExecutor.cs", "UtilityEffectExecutionOrigin.Passive"))

    # Stale bypass comment still names chemistry. The body must not read chemResult.
    drain_doc = res.split("private int ResolveWallStrikeApDrain", 1)[0][-500:]
    bypass = res.split("private BarrierBypassResult CheckBarrierBypass", 1)[1].split("private static int FindSlotOf", 1)[0]
    add("W3-BYPASS-COMMENT", "chemistry advantage" in drain_doc.lower() and "chemistry advantage" not in bypass.lower(),
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", "Bypass sources: chemistry advantage"))
    body_only = bypass.split("{", 1)[1]
    add("W3-BYPASS-CHEM-UNUSED", "chemResult" not in body_only,
        "CheckBarrierBypass body does not read chemResult")
    add("W3-BYPASS-43", 'section.Equals("4.3-b"' in res and "barrierBypassChance = Math.Max(context.barrierBypassChance, 1f);" in res,
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", 'section.Equals("4.8-a"'))
    add("W3-BLEED", 'section.Equals("4.7-a"' in res and "barrierPenetrationPercent" in res,
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", 'section.Equals("4.7-a"'))
    add("W3-67-BARRIER", "attacker.AddBarrier(" in res and "6.7-c" in res,
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", 'section.Equals("6.7-c"'))
    add("W3-SHATTER-HARD", 'defId == "shattered_armor"' in res and "AddMitigationSource(0.05f, 1, -1" in res,
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", 'defId == "shattered_armor"'))
    add("W3-LEDGER-HARD", "TryImmutableLedgerAp" in res or "immutable_ledger" in res,
        loc("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", "immutable_ledger"))

    # AI.
    add("W3-AI-SCORE", "public static float ScoreBlockValue(" in ai,
        loc("Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs", "public static float ScoreBlockValue("))
    est = ai.split("public static float EstimateDamage", 1)[1].split("public static float DamagePerAP", 1)[0]
    add("W3-AI-ESTIMATE", "atk / 100f" in est and "GetEffectiveStat" in est and "mitigation" not in est.lower() and "currentHP" not in est,
        loc("Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs", "atk / 100f"))
    add("W3-AI-BANK", "mitigation <= 0.5f" in ai and "move.apCost <= CombatConstants.AP_PER_TURN" in ai,
        loc("Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs", "mitigation <= 0.5f"))
    add("W3-AI-AGG", "score = 0.1f;" in agg and "IsDamaging(move)" in agg,
        loc("Assets/Scripts/Combat/Runtime/AI/AggressiveAI.cs", "score = 0.1f;"))
    add("W3-AI-DEF-40", "HEAL_HP_THRESHOLD = 0.40f" in deff and "MovePlacesBlock" in deff,
        loc("Assets/Scripts/Combat/Runtime/AI/DefensiveAI.cs", "HEAL_HP_THRESHOLD = 0.40f"))
    add("W3-AI-DEF-BANK", "ShouldBankForGreaterBlock" in deff,
        loc("Assets/Scripts/Combat/Runtime/AI/DefensiveAI.cs", "ShouldBankForGreaterBlock"))
    add("W3-AI-UTIL-BLOCK", "MovePlacesBlock(move)" in util_ai and "return sa.score;" in util_ai,
        loc("Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs", "MovePlacesBlock(move)"))
    # No encounter asset assigns Defensive. Enum value is confirmed from the harness.
    harness = read("Assets/Scripts/Combat/Runtime/Combat2TestHarness.cs")
    enum_body = harness.split("enum AIPersonality", 1)[1].split("}", 1)[0]
    names = re.findall(r"\b(Dumb|Aggressive|Defensive|Utility|Random)\b", enum_body)
    def_index = names.index("Defensive") if "Defensive" in names else -1
    asset_hits = []
    for dirpath, _, files in os.walk(os.path.join(SNAP, "Assets/Data")):
        for fn in files:
            if not fn.endswith(".asset"):
                continue
            path = os.path.join(dirpath, fn)
            text = open(path, encoding="utf-8", errors="replace").read()
            if re.search(r"aiPersonality:\s*" + str(def_index) + r"\b", text):
                asset_hits.append(os.path.relpath(path, SNAP))
    add("W3-NO-DEF-ASSET", def_index >= 0 and asset_hits == [],
        f"AIPersonality.Defensive index {def_index}; encounter assets assigning it: {asset_hits or 'none'}")
    cpu = read("Assets/Scripts/Combat/Runtime/Presentation/CombatBattleController.cs")
    add("W3-CPU-DEFAULT", "AIPersonality cpuAI = AIPersonality.Aggressive" in cpu or "cpuAI = AIPersonality.Aggressive" in cpu,
        loc("Assets/Scripts/Combat/Runtime/Presentation/CombatBattleController.cs", "cpuAI = AIPersonality.Aggressive"))

    # Chemistry is signature-only.
    add("W3-SIG-RULES", "public static bool TryGetSignature(" in chem and "SignatureChemistryRules.TryGetSignature(attacker, out output);" in chem,
        loc("Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs", "SignatureChemistryRules.TryGetSignature(attacker, out output);"))
    add("W3-SIG-BACKLASH", "StatusId.BacklashType" in chem and "ChemistryRuleException.Retired" in chem,
        loc("Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs", "ChemistryRuleException.Retired"))
    add("W3-NO-MODE", "ChemistryOutputMode" not in chem and "enableChainMarks = false" in cfg_cs,
        loc("Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs", "enableChainMarks = false"))
    add("W3-ASSET-CHEM", "chemistryAdvantageFactor: 1.2" in cfg and "chemistryDisadvantageFactor: 0.8" in cfg
        and "mitigationFloor: 0.1" in cfg and "enableStab: 0" in cfg
        and "progressionDamageFactor: 1" in cfg and "randomRollMin: 0.85" in cfg
        and "randomRollMax: 1" in cfg and "mitigationSingleSourceCap: 1" in cfg
        and "exclusiveBarriersAndWalls: 1" in cfg and "apPerTurn: 2" in cfg
        and "enableChainMarks:" not in cfg,
        "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset factors, floor, stab off, chain marks omitted")
    add("W3-MIN-DMG", "public int minimumFinalDamage = 1;" in prof and "public float additiveDamageConstant = 1f;" in prof,
        loc("Assets/Scripts/Combat/Runtime/Data/MoveResolveProfile.cs", "public int minimumFinalDamage = 1;"))
    add("W3-RATIO-LINEAR",
        "float baseDamage = power * (atk / def) * levelFactor * randomRoll + damageTuning.additiveDamageConstant;" in dmg
        and "(2f * atk) / (atk + def)" not in dmg,
        loc("Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs", "float baseDamage = power * (atk / def) * levelFactor * randomRoll"))
    add("W3-BURN-CONST", "SIGNATURE_BURN_TIER_ONE_PERCENT = 0.06f" in const and "SIGNATURE_BURN_TIER_TWO_PERCENT = 0.12f" in const,
        loc("Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs", "SIGNATURE_BURN_TIER_ONE_PERCENT = 0.06f"))
    add("W3-EXPOSED", "exploitMarkDamageMultiplier = 1.15f" in prof,
        loc("Assets/Scripts/Combat/Runtime/Data/MoveResolveProfile.cs", "exploitMarkDamageMultiplier = 1.15f"))
    add("W3-AP-CONST", "AP_PER_TURN = 2" in const and "AP_CAP = 10" in const,
        loc("Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs", "AP_PER_TURN = 2"))
    prog = read("Assets/Data/Combat/Config/ProgressionConfig_Default.asset")
    add("W3-PROG", "cycleAutoHpPercent: 0.05" in prog and "cycleAutoStatFlat: 1" in prog and "cycleAutoStatPercent: 0" in prog
        and "cyclePickHpPercent: 0.05" in prog and "cyclePickStatFlat: 1" in prog,
        "Assets/Data/Combat/Config/ProgressionConfig_Default.asset cycle flats")

    # Signature switch, one output per attacking type. Meme absent.
    switch = chem.split("public static bool TryGetSignature", 1)[1].split("private static ChemistryOutput Output", 1)[0]
    expected_sig = {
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
    for typ, (status, who, dur) in expected_sig.items():
        needle = f"ChainlingType.{typ}: output = Output(StatusId.{status}, ChemistryRecipient.{who}, {dur})"
        add(f"W3-SIG-{typ}", needle in switch,
            loc("Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs", f"ChainlingType.{typ}:"))
    add("W3-SIG-MEME", "ChainlingType.Meme" not in switch,
        "Meme has no signature case")
    add("W3-SIG-NO-FIREWALL", "Firewall" not in switch,
        "Block's signature is Anchored; Firewall is not a live chemistry output")

    # Narration present. Selection UI copy and generated tables are not in this slim snapshot.
    add("W3-NARR-BROKE", "broke {target}'s {wall}" in narr,
        loc("Assets/Scripts/Combat/Runtime/Presentation/Narration/CombatNarrationComposer.cs", "broke {target}'s {wall}"))
    add("W3-NARR-FADED", "'s {wallName} faded." in narr or "faded." in narr,
        loc("Assets/Scripts/Combat/Runtime/Presentation/Narration/CombatNarrationComposer.cs", "faded."))
    add("W3-NARR-DOT", "BlockIgnoredDot" in narr,
        loc("Assets/Scripts/Combat/Runtime/Presentation/Narration/CombatNarrationComposer.cs", "BlockIgnoredDot"))
    ui = "Assets/Scripts/Combat/Runtime/UI/UGUI/CombatSelectionCoordinatorUGUI.cs"
    manifest = "backend/Chainbound.BattleService/manifests/gameplay-manifest.json"
    move_ap = "Supabase/functions/_shared/move_ap.ts"
    add("W3-UI-ABSENT", not os.path.exists(os.path.join(SNAP, ui)),
        f"slim snapshot does not contain {ui}")
    add("W3-MANIFEST-ABSENT", not os.path.exists(os.path.join(SNAP, manifest)),
        f"slim snapshot does not contain {manifest}")
    add("W3-MOVEAP-ABSENT", not os.path.exists(os.path.join(SNAP, move_ap)),
        f"slim snapshot does not contain {move_ap}")

    tests = read("Assets/Scripts/Combat/Tests/WallsBarriersTieredV1Tests.cs")
    for name in (
        "Wall_BlocksMeleeOnly_BarrierBlocksRangedOnly",
        "Block_MitigatesTierPercent_OnOneHit_ThenConsumed",
        "CoreBreach_IgnoresArmorAndBlock_ConsumesNeither",
        "SwapOut_ClearsBlocks_BenchDoesNotTickThem",
        "WallTimers_TickBeforeStatusTicks",
        "MoveCatalog_RarityTypePoolsUnchanged",
    ):
        add(f"W3-TEST-{name}", name in tests, f"WallsBarriersTieredV1Tests.cs contains {name}")
    mod_tests = read("Assets/Scripts/Combat/Tests/CombatModifierResolverAndPopupTests.cs")
    add("W3-TEST-IgnoreWalls", "public void IgnoreWalls_BypassesFirstHitBarrier()" in mod_tests
        and "IgnoreWalls_BypassesFirstHitBarrier" not in tests,
        loc("Assets/Scripts/Combat/Tests/CombatModifierResolverAndPopupTests.cs", "IgnoreWalls_BypassesFirstHitBarrier"))

    # Modifiers that still grant plain mitigation or old barriers.
    mod_path = os.path.join(SNAP, "Docs/Specs/Combat/Data/Modifiers.csv")
    mod_rows = {}
    with open(mod_path, newline="", encoding="utf-8-sig") as fh:
        raw = (ln for ln in fh if not ln.startswith("#"))
        for i, row in enumerate(csv.DictReader(raw), start=2):
            mod_rows[row["SectionId"]] = (i, row)
    for mid, blurb in (
        ("4.3-b", "Wallbreaker"),
        ("4.8-a", "Ignore Walls"),
        ("4.6-a", "Slipstream"),
        ("4.7-a", "Bleedthrough"),
        ("6.7-a", "Afterguard"),
        ("6.7-b", "Double Guard"),
        ("6.7-c", "Threshold Guard"),
        ("6.3-c", "Grit Guard"),
        ("6.4-a", "Brace"),
        ("6.4-d", "Cover Ally"),
        ("6.4-g", "Fade Guard"),
        ("6.8-e", "Sparse Ward"),
        ("7.1-b", "Shield Link"),
    ):
        line, row = mod_rows[mid]
        add(f"W3-MOD-{mid}", row.get("DisplayName") == blurb,
            f"Modifiers.csv {mid} {row.get('DisplayName')} {row.get('MinRarity')} {row.get('EffectDescription')}")

    # Full absorb opcodes are not on the family anymore.
    for mid in FAMILY:
        util = moves[mid].get("UtilityEffects") or ""
        add(f"W3-NO-ABSORB-{mid}", "FullAbsorbBarrier" not in util and "DamageThresholdBarrier" not in util,
            f"Moves.csv:{moves[mid]['_line']} {mid} has no full-absorb opcode")

    passed = sum(1 for c in CLAIMS if c["ok"])
    failed = sum(1 for c in CLAIMS if not c["ok"])
    summary = {"pass": passed, "fail": failed, "total": len(CLAIMS), "snap": SNAP}
    print(f"TALLY pass={passed} fail={failed} total={len(CLAIMS)}")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump({"summary": summary, "claims": CLAIMS}, fh, indent=2)
    print(f"WROTE {OUT}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
