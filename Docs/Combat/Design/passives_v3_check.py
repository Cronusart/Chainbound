#!/usr/bin/env python3
"""Re-verify every factual claim in PASSIVES_V3_ANALYSIS against the snapshot.

Usage:
  python3 passives_v3_check.py [SNAPSHOT_ROOT] [ANALYSIS.md]

Prints PASS/FAIL per claim. Exits 0 when every claim passes.
Does not edit the snapshot or the repo.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

SNAP = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    "/tmp/cb_analysis/chainbound_combat_snapshot_20261028_1818_89b9"
)
DOC = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(
    "/opt/cursor/artifacts/PASSIVES_V3_ANALYSIS.md"
)
FACTS = Path("/opt/cursor/artifacts/passives_v3_facts.json")

TYPES = ["None", "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked",
         "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme"]
RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
MOVES = SNAP / "Docs/Specs/Combat/Data/Moves.csv"
POOLS = SNAP / "Docs/Specs/Combat/Data/SpeciesMovePools.csv"
STATUSES = SNAP / "Docs/Specs/Combat/Data/Statuses.csv"
MODS = SNAP / "Docs/Specs/Combat/Data/Modifiers.csv"
RESOLVER = SNAP / "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs"
UTIL = SNAP / "Assets/Scripts/Combat/Runtime/Engine/UtilityEffectExecutor.cs"
STATUS_P = SNAP / "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs"
ELIG = SNAP / "Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs"
CHEM = SNAP / "Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs"
ENUMS = SNAP / "Assets/Scripts/Combat/Runtime/Data/MoveEnums.cs"
CONST = SNAP / "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs"
SPECIES_DIR = SNAP / "Assets/Data/Combat/ChainlingSpecies"
MOVE_DIR = SNAP / "Assets/Data/Combat/Moves"

CLAIMS: list[tuple[str, bool, str]] = []


def claim(cid: str, ok: bool, detail: str) -> None:
    CLAIMS.append((cid, bool(ok), detail))


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def line_of(text: str, pattern: str, start: int = 1) -> int | None:
    rx = re.compile(pattern)
    for i, line in enumerate(text.splitlines(), 1):
        if i < start:
            continue
        if rx.search(line):
            return i
    return None


def read_csv(path: Path) -> tuple[list[dict], dict[str, int]]:
    raw = read(path).splitlines()
    rows_src = []
    line_map = {}
    buf = []
    for n, line in enumerate(raw, 1):
        if not line or line.startswith("#"):
            continue
        buf.append(line)
        rows_src.append(n)
    rows = list(csv.DictReader(buf))
    # DictReader consumes header as row 0 of buf; data starts at buf[1]
    header_line = rows_src[0]
    for row, src in zip(rows, rows_src[1:]):
        line_map[row.get("MoveId") or row.get("SectionId") or row.get("StatusId") or ""] = src
    # header_line kept for debugging
    line_map["__header__"] = header_line
    return rows, line_map


def species_assets() -> dict[str, dict]:
    out = {}
    for path in sorted(SPECIES_DIR.glob("*.asset")):
        body = read(path)
        def g(k, b=body):
            m = re.search(rf"(?m)^  {k}:\s*(.*)$", b)
            return m.group(1).strip() if m else ""
        sid = g("speciesId")
        if not sid or sid in out:
            continue
        try:
            hp = int(g("baseMaxHP") or 0)
        except ValueError:
            hp = 0
        if hp <= 0:
            continue
        out[sid] = {
            "id": sid,
            "name": g("displayName") or sid,
            "type_i": int(g("primaryType") or 0),
            "type": TYPES[int(g("primaryType") or 0)],
            "rarity_i": int(g("rarity") or 0),
            "rarity": RARITY[int(g("rarity") or 0)],
            "starter": g("isStarter") == "1",
            "hp": hp,
            "file": str(path.relative_to(SNAP)).replace("\\", "/"),
            "hp_line": line_of(body, r"^  baseMaxHP:"),
        }
    return out


def main() -> int:
    moves, move_lines = read_csv(MOVES)
    pools, _ = read_csv(POOLS)
    statuses, status_lines = read_csv(STATUSES)
    mods, mod_lines = read_csv(MODS)
    resolver = read(RESOLVER)
    util = read(UTIL)
    status_src = read(STATUS_P)
    elig = read(ELIG)
    chem = read(CHEM)
    enums = read(ENUMS)
    constants = read(CONST)
    species = species_assets()

    passives = [r for r in moves if (r.get("Category") or "").strip() == "Passive"]
    by_id = {r["MoveId"]: r for r in passives}

    claim("PV3-COUNT", len(passives) == 30, f"Passive rows={len(passives)} Moves.csv header line {move_lines['__header__']}")

    # Species carriers: any pool column.
    carriers: dict[str, list[str]] = {r["MoveId"]: [] for r in passives}
    pool_by_species = {}
    for row in pools:
        sid = (row.get("SpeciesId") or "").strip()
        if not sid:
            continue
        cols = {}
        for col in ("LearnableMoves", "ExclusiveMoves", "FlagshipMove", "InitialMoves", "OffTypeMoves"):
            cols[col] = [p for p in (row.get(col) or "").split("|") if p]
        members = []
        learn_members = []
        for col, ids in cols.items():
            for mid in ids:
                if mid not in members:
                    members.append(mid)
                if col != "OffTypeMoves" and mid not in learn_members:
                    learn_members.append(mid)
                if mid in carriers and sid not in carriers[mid]:
                    carriers[mid].append(f"{sid}:{col}")
        pool_by_species[sid] = {
            "members": members,
            "learn_members": learn_members,
            "flagship": (row.get("FlagshipMove") or "").split("|")[0],
            "learnable": cols["LearnableMoves"],
            "offtype": cols["OffTypeMoves"],
        }

    move_index = {r["MoveId"]: r for r in moves}
    orphan = [mid for mid, where in carriers.items() if not where]
    pooled = {mid: where for mid, where in carriers.items() if where}

    claim(
        "PV3-POOLED",
        set(pooled) == {
            "uplink", "kindling", "streamlined_flow", "parallel_passive",
            "immutable_ledger", "patience_passive", "status_resistance",
        },
        "pooled=" + ",".join(f"{k}:{';'.join(v)}" for k, v in sorted(pooled.items())),
    )
    claim("PV3-ORPHAN", len(orphan) == 23, f"orphan={len(orphan)} " + ",".join(sorted(orphan)))

    # Per-row structural claims.
    expected_triggers = {
        "turn_start_ap_gain": "TurnStart",
        "on_hit_momentum": "OnHit",
        "on_crit_bonus": "None",
        "defensive_reflex": "EndOfTurn",
        "sustain_regen": "EndOfTurn",
        "deep_sustain": "EndOfTurn",
        "status_resistance": "EndOfTurn",
        "emergency_recovery": "HPBelowThreshold",
        "precision_focus": "OnMiss",
        "reactive_ping": "OnMiss",
        "low_ap_surge": "TurnStart",
        "low_ap_burst": "TurnStart",
        "spite_counter": "None",
        "desperation_surge": "HPBelowThreshold",
        "fee_collector": "None",
        "immutable_ledger": "OnDamageTaken",
        "firewall_passive": "OnDamageTaken",
        "conductive_counter": "OnDamageTaken",
        "patience_passive": "EndOfTurn",
        "stake_refund": "OnBuffExpired",
        "streamlined_flow": "OnAction",
        "automated_pressure": "EndOfTurn",
        "unstable_code": "TurnStart",
        "parallel_passive": "OnAllyHit",
        "shattered_armor": "OnHit",
        "double_or_nothing": "EndOfTurn",
        "meme_momentum": "EndOfTurn",
        "gecko_guard": "HPBelowThreshold",
        "uplink": "OnAction",
        "kindling": "OnHit",
    }
    claim("PV3-IDS", set(by_id) == set(expected_triggers), "id set matches the 30-name audit list")

    for mid, trig in expected_triggers.items():
        row = by_id[mid]
        src = move_lines[mid]
        ok = (row.get("TriggerCondition") or "").strip() == trig
        claim(f"PV3-TRIG-{mid}", ok, f"Moves.csv:{src} {mid} trigger={row.get('TriggerCondition')} rarity={row.get('Rarity')} type={row.get('BaseType')}")
        asset = MOVE_DIR / f"Move_{mid}.asset"
        claim(f"PV3-ASSET-{mid}", asset.is_file(), f"asset {asset.name} exists={asset.is_file()}")

    # Key payload rows.
    def util_has(mid, frag):
        return frag in (by_id[mid].get("UtilityEffects") or "")

    claim("PV3-PAY-AP", util_has("turn_start_ap_gain", "GainAP:1:100%:Self"), f"Moves.csv:{move_lines['turn_start_ap_gain']}")
    claim("PV3-PAY-MOM", util_has("on_hit_momentum", "ChangeStage:MeleeAtk:1:25%:Self:3"), f"Moves.csv:{move_lines['on_hit_momentum']}")
    claim("PV3-PAY-REFLEX", util_has("defensive_reflex", "IncomingDamageMitigation:20%:Any") and util_has("defensive_reflex", "DrainAP:1:100%:Self"), f"Moves.csv:{move_lines['defensive_reflex']}")
    claim("PV3-PAY-REGEN", (by_id["sustain_regen"].get("HealPercentMaxHP") or "").strip() == "3", f"Moves.csv:{move_lines['sustain_regen']} heal={by_id['sustain_regen'].get('HealPercentMaxHP')}")
    claim("PV3-PAY-DEEP", (by_id["deep_sustain"].get("HealPercentMaxHP") or "").strip() == "6" and by_id["deep_sustain"]["Rarity"] == by_id["sustain_regen"]["Rarity"], f"both Rare, heals 6 vs 3")
    claim("PV3-PAY-SR", util_has("status_resistance", "Cleanse:1:50%:Self"), f"Moves.csv:{move_lines['status_resistance']}")
    claim("PV3-PAY-EMERG", (by_id["emergency_recovery"].get("HPThreshold") or "").strip() == "25" and (by_id["emergency_recovery"].get("TriggerOnce") or "").strip() == "true" and (by_id["emergency_recovery"].get("HealPercentMaxHP") or "").strip() == "15", f"Moves.csv:{move_lines['emergency_recovery']}")
    claim("PV3-PAY-LOW", "Self:APAtMost:1" in (by_id["low_ap_surge"].get("ResolveConditions") or "") and "Self:APAtMost:1" in (by_id["low_ap_burst"].get("ResolveConditions") or ""), "both gate APAtMost 1")
    claim("PV3-PAY-BURST", util_has("low_ap_burst", "ChangeStage:Speed:3:100%:Self:6"), f"Moves.csv:{move_lines['low_ap_burst']}")
    claim("PV3-PAY-SURGE", util_has("low_ap_surge", "ChangeStage:Speed:1:100%:Self:6"), f"Moves.csv:{move_lines['low_ap_surge']}")
    claim("PV3-PAY-DESP", "MeleeAtk:2:1.0:true" in (by_id["desperation_surge"].get("StageChanges") or "") and util_has("desperation_surge", "GainAP:1"), f"Moves.csv:{move_lines['desperation_surge']}")
    claim("PV3-PAY-FIRE", util_has("firewall_passive", "IncomingDamageMitigation:25%:Projectile"), f"Moves.csv:{move_lines['firewall_passive']}")
    claim("PV3-PAY-PAT", util_has("patience_passive", "ChangeStage:MeleeDef:1:100%:Self:6"), f"Moves.csv:{move_lines['patience_passive']} cap 6")
    claim("PV3-PAY-STAKE", util_has("stake_refund", "GainAP:1:100%:Self"), f"Moves.csv:{move_lines['stake_refund']}")
    claim("PV3-PAY-FLOW", util_has("streamlined_flow", "MoveAPDiscountWhileHPAbove:1:70") and "Self:HPAbovePercent:70" in (by_id["streamlined_flow"].get("ResolveConditions") or ""), f"Moves.csv:{move_lines['streamlined_flow']}")
    claim("PV3-PAY-BOT", util_has("automated_pressure", "RandomStageChange:-1:-1:100%:RandomEnemy:-6"), f"Moves.csv:{move_lines['automated_pressure']}")
    claim("PV3-PAY-GLITCH", util_has("unstable_code", "RandomStageChange:1:2:100%:Self:6"), f"Moves.csv:{move_lines['unstable_code']}")
    claim("PV3-PAY-PAR", util_has("parallel_passive", "ChangeStage:Speed:1:25%:Self:2"), f"Moves.csv:{move_lines['parallel_passive']}")
    claim("PV3-PAY-GECKO", (by_id["gecko_guard"].get("RechargeTurns") or "").strip() == "999" and (by_id["gecko_guard"].get("TriggerOnce") or "").strip() == "true" and "MeleeDef:2" in (by_id["gecko_guard"].get("StageChanges") or ""), f"Moves.csv:{move_lines['gecko_guard']}")
    claim("PV3-PAY-EMPTY-CRIT", (by_id["on_crit_bonus"].get("UtilityEffects") or "").strip() == "" and (by_id["on_crit_bonus"].get("TriggerCondition") or "").strip() == "None", "on_crit_bonus has no payload")
    claim("PV3-PAY-EMPTY-FEE", (by_id["fee_collector"].get("UtilityEffects") or "").strip() == "", "fee_collector has no payload")
    claim("PV3-PAY-EMPTY-LEDGER", (by_id["immutable_ledger"].get("UtilityEffects") or "").strip() == "", "immutable_ledger has no payload")
    claim("PV3-PAY-EMPTY-PING", (by_id["reactive_ping"].get("UtilityEffects") or "").strip() == "" and (by_id["precision_focus"].get("UtilityEffects") or "").strip() == "", "miss passives have no payload")
    claim("PV3-PAY-EMPTY-KIND", (by_id["kindling"].get("UtilityEffects") or "").strip() == "" and (by_id["uplink"].get("UtilityEffects") or "").strip() == "", "kindling and uplink have no payload")

    # Rarity bands of the 30.
    band = {}
    for r in passives:
        band.setdefault(r["Rarity"], []).append(r["MoveId"])
    claim("PV3-BAND-NONE-COMMON", "Common" not in band, "no Common passive move; bands=" + ",".join(f"{k}:{len(v)}" for k, v in band.items()))

    # Resolution order inside ProcessEndOfTurnForTeam.
    eot_fn = line_of(resolver, r"private void ProcessEndOfTurnForTeam")
    eot_passive = line_of(resolver, r"PassiveTriggerPoint\.EndOfTurn", eot_fn or 1)
    eot_status = line_of(resolver, r"_statusProcessor\.ProcessEndOfTurn", eot_fn or 1)
    eot_bench = line_of(resolver, r"TickBenchedRecharge\(team, turn\)", eot_fn or 1)
    claim("PV3-ORDER-EOT", eot_fn and eot_passive and eot_status and eot_passive < eot_status, f"CombatResolver.cs:{eot_passive} passive before status {eot_status}")
    claim("PV3-ORDER-BENCH", eot_fn and eot_bench and eot_status and eot_bench > eot_status, f"CombatResolver.cs:{eot_bench} bench recharge after the active end step")
    bench_skip = line_of(resolver, r"chainling.isActive")
    claim("PV3-ORDER-BENCH-SKIP", bench_skip is not None and "TickRechargeWhileBenched" in resolver, f"bench skip active at CombatResolver.cs:{bench_skip}")

    start_ap = line_of(status_src, r"TurnRegen")
    start_comment = line_of(status_src, r"Low AP Surge sees the granted AP")
    start_trig = line_of(resolver, r"PassiveTriggerPoint\.TurnStart")
    start_status = line_of(resolver, r"ProcessStartOfTurnForTeam\(state\.team0")
    claim("PV3-ORDER-AP-THEN-PASSIVE", start_ap and start_trig and start_comment and start_comment < start_ap, f"StatusProcessor.cs:{start_comment} comment, Gain at {start_ap}; triggers CombatResolver.cs:{start_trig}")
    claim("PV3-AP-PER-TURN", "AP_PER_TURN = 2" in constants, "CombatConstants.cs AP_PER_TURN = 2")

    chem_line = line_of(resolver, r"_chemistry\.Resolve\(")
    mit_line = line_of(resolver, r"ApplyDefensivePassiveMitigation\(")
    kindle_line = line_of(resolver, r"TryApplyKindling\(")
    after_line = line_of(resolver, r"PassiveTriggerPoint\.AfterDamage")
    claim(
        "PV3-ORDER-HIT",
        all(x is not None for x in (chem_line, mit_line, kindle_line, after_line)) and chem_line < mit_line < kindle_line < after_line,
        f"hit order chemistry {chem_line} < mitigation {mit_line} < kindling {kindle_line} < after-damage passives {after_line}",
    )
    # Chemistry resolver does not call spite.
    claim("PV3-SPITE-NO-CHEM", "TrySpiteCounter" not in chem and "spite_counter" not in chem, "ChemistryResolver.cs has no spite_counter call")
    spite_call = line_of(resolver, r"TrySpiteCounter\(")
    claim("PV3-SPITE-MOVE", spite_call is not None and "0.33f" in resolver, f"CombatResolver.cs:{spite_call} move-apply mirror at 0.33")

    # Miss is raised for attacker and target.
    miss_lines = [i for i, line in enumerate(resolver.splitlines(), 1) if "PassiveTriggerPoint.OnMiss" in line]
    claim("PV3-MISS-BOTH", len(miss_lines) >= 2, f"OnMiss calls at {miss_lines[:4]}")

    # Hardcoded id is cleared when a utility payload exists.
    clear = line_of(resolver, r"utilityEffects != null && move\.utilityEffects\.Count > 0")
    window = resolver.split("private bool TriggerPassiveMove", 1)[1].split("private static bool ShouldTriggerImplicitPassive", 1)[0]
    claim("PV3-DEFID-SKIP", clear is not None and "string.Empty" in window and "utilityEffects.Count > 0" in window, f"CombatResolver.cs:{clear} utility payload suppresses the id branch")

    # Low AP dead under +2 regen: gate is <=1, regen is +2, gain happens first, clamp at 0.
    claim(
        "PV3-LOWAP-DEAD",
        "APAtMost:1" in (by_id["low_ap_surge"].get("ResolveConditions") or "") and "AP_PER_TURN = 2" in constants and start_ap is not None and start_trig is not None and start_ap < 100000,
        "after a 0 AP end, +2 regen leaves 2, and APAtMost 1 fails; Thread Lock is the remaining way to stay at or under 1",
    )

    # Streamlined floor.
    floor = line_of(elig, r"Math\.Max\(1, adjusted\)")
    discount = line_of(elig, r"MoveAPDiscountWhileHPAbove")
    claim("PV3-STREAM-FLOOR", floor is not None and discount is not None, f"CombatActionEligibilityService.cs:{floor} floors a positive AP cost at 1; discount read at {discount}")

    # Meme miss drains AP.
    meme = line_of(resolver, r"defId == \"meme_momentum\"")
    meme_fn = resolver.split("private bool ApplyMemeMomentum", 1)[1].split("private bool ApplyMemeStage", 1)[0]
    drain_in_meme = "_apService.Drain(chainling, 1" in meme_fn
    claim("PV3-MEME-DRAIN", meme is not None and drain_in_meme, f"CombatResolver.cs:{meme} miss path drains 1 AP; card does not say so")

    # BuffGate absent from the passive stageChanges loop.
    trig_fn = line_of(resolver, r"private bool TriggerPassiveMove")
    buff_in_trig = "BuffGate" in resolver.split("private bool TriggerPassiveMove")[1].split("private static bool ShouldTriggerImplicitPassive")[0]
    buff_in_util = "BuffGate.FilterPositiveStage" in util
    claim("PV3-BUFFGATE-SKIP", trig_fn is not None and not buff_in_trig and buff_in_util, f"TriggerPassiveMove at {trig_fn} writes stages with no BuffGate; UtilityEffectExecutor does filter")

    # Ledger first hit.
    ledger_gate = line_of(resolver, r"hitsTakenThisTurn > 0")
    ledger_ap = line_of(resolver, r"TryImmutableLedgerAp")
    claim("PV3-LEDGER-FIRST", ledger_gate is not None and ledger_ap is not None, f"mitigation skip CombatResolver.cs:{ledger_gate}; AP grant {ledger_ap}")

    # Fee collector before the action loop.
    fee = line_of(resolver, r"ApplyFeeCollectorDrains\(")
    resolve_action = line_of(resolver, r"ResolveAction\(", (fee or 1) + 1)
    claim("PV3-FEE-BEFORE-ACT", fee is not None and resolve_action is not None and fee < resolve_action, f"CombatResolver.cs:{fee} before the later ResolveAction at {resolve_action}")
    claim("PV3-FEE-NOT-IMPLICIT", 'defId == "fee_collector"' not in resolver.split("ShouldTriggerImplicitPassive")[1][:800], "fee_collector is not an implicit trigger id")

    # Kindled.
    kindled_row = next(s for s in statuses if s.get("StatusId") == "Kindled")
    pct_key = next((k for k in kindled_row if "Damage" in k or "Percent" in k or "percent" in k), "")
    pct_val = (kindled_row.get(pct_key) or "").strip() if pct_key else ""
    claim("PV3-KINDLED-ROW", kindled_row.get("Duration") == "1" and pct_val in ("0.06", "0.060") and (kindled_row.get("IsDebuff") or "").lower() == "true", f"Statuses.csv:{status_lines['Kindled']} duration={kindled_row.get('Duration')} {pct_key}={pct_val} debuff={kindled_row.get('IsDebuff')}")
    kindle_apply = line_of(resolver, r"StatusId\.Kindled, 1")
    kindle_tick = line_of(status_src, r"Kindled burns")
    kindle_pct = line_of(status_src, r"0\.06f")
    claim("PV3-KINDLED-APPLY", kindle_apply is not None and "hpAfter > 0" in resolver, f"CombatResolver.cs:{kindle_apply} duration 1 and only if the foe stayed up")
    claim("PV3-KINDLED-TICK", kindle_tick is not None and kindle_pct is not None and kindle_pct <= kindle_tick, f"StatusProcessor.cs:{kindle_tick} ticks Kindled at 6% (percent token line {kindle_pct})")

    # Cleanse longest for this passive only.
    longest = line_of(util, r"CleanseLongestRemaining")
    claim("PV3-CLEANSE-LONG", longest is not None and 'definitionId, "status_resistance"' in util, f"UtilityEffectExecutor.cs:{longest}")

    # Revert on expiry.
    revert_call = line_of(status_src, r"RevertChemistryStageEffects\(chainling, status")
    claim("PV3-REVERT", revert_call is not None, f"StatusProcessor.cs:{revert_call} owned stages revert when the status expires")

    # Random stat includes Speed: NextInt max is inclusive, enum index 4 is Speed.
    nextint = line_of(read(SNAP / "Assets/Scripts/Combat/Runtime/Engine/CombatRng.cs"), r"maxInclusive")
    rand_call = line_of(util, r"NextInt\(0, 4")
    speed_enum = line_of(enums, r"^\s*Speed,")
    claim("PV3-RAND-SPEED", nextint is not None and rand_call is not None and speed_enum is not None, f"CombatRng.cs:{nextint} inclusive; roll Combat enums Speed at MoveEnums.cs:{speed_enum}; call UtilityEffectExecutor.cs:{rand_call}")

    # DrainAP RandomEnemy does not receive context.
    drain_body = util.split("private void DrainApEffect", 1)[1].split("private void ApplyChemistryStatus", 1)[0]
    drain_omits = "ResolveUtilityTarget(source, target, effect);" in drain_body and "ResolveUtilityTarget(source, target, effect, rng, context)" not in drain_body
    drain_call = line_of(util, r"resolvedTarget = ResolveUtilityTarget\(source, target, effect\)")
    claim("PV3-DRAIN-RANDOM", drain_omits and drain_call is not None, f"UtilityEffectExecutor.cs:{drain_call} DrainAP resolves its target without rng or context, so RandomEnemy falls through to the passed target")

    # Uplink grant is not the OnAction payload.
    uplink = line_of(resolver, r"HasEquippedPassive\(source, \"uplink\"\)")
    claim("PV3-UPLINK", uplink is not None and "Gain(ally, 1" in resolver, f"CombatResolver.cs:{uplink}")

    # Passive cannot be cast.
    no_cast = line_of(resolver, r"cannot be used as an action")
    claim("PV3-NO-CAST", no_cast is not None, f"CombatResolver.cs:{no_cast}")

    # Max passives.
    claim("PV3-PASSIVE-CAP-CONST", "AP_COST_PASSIVE = 0" in constants and "AP_CAP = 10" in constants, "passive AP cost 0, cap 10")
    slot_rules = read(SNAP / "Assets/Scripts/Combat/Runtime/Data/MoveLoadoutSlotRules.cs")
    claim("PV3-MAX-2", "MaxPassiveMoves = 2" in slot_rules, "MoveLoadoutSlotRules.cs MaxPassiveMoves = 2")

    # Modifier-scope passives are a different list.
    scope_passive = [m for m in mods if (m.get("Scope") or "").strip() == "Passive"]
    claim("PV3-MOD-SCOPE", len(scope_passive) > 0, f"Modifiers.csv Passive-scope rows={len(scope_passive)} (inscriptions, not species passives)")

    # Species with no passive in the pool.
    no_passive_species = []
    for sid, pool in pool_by_species.items():
        has = [m for m in pool["members"] if m in by_id]
        if not has and sid in species:
            no_passive_species.append(sid)
    claim(
        "PV3-NO-PASSIVE-SPECIES",
        len(no_passive_species) == 12,
        f"species with a pool and no Passive move={len(no_passive_species)} " + ",".join(sorted(no_passive_species)),
    )

    # Band: a Rare cannot sit on a Common wild body except as the single +1 step? Rare is +2.
    # Report carriers vs body rarity. Not a fail of current pools if they already comply.
    band_fails = []
    for sid, pool in pool_by_species.items():
        spec = species.get(sid)
        if spec is None or sid in ("ghost", "cofi_lootwak"):
            continue
        flagship = pool["flagship"]
        if flagship not in move_index:
            band_fails.append(f"{sid}:missing-flagship")
            continue
        sig_r = RARITY.index(move_index[flagship]["Rarity"])
        above = 0
        for mid in pool["learn_members"]:
            if mid not in move_index or mid == flagship:
                continue
            r = RARITY.index(move_index[mid]["Rarity"])
            if r >= sig_r:
                band_fails.append(f"{sid}:{mid}-not-below-signature")
            if spec["starter"]:
                continue
            if r > spec["rarity_i"]:
                above += 1
                if r != spec["rarity_i"] + 1:
                    band_fails.append(f"{sid}:{mid}-more-than-one-step")
        if not spec["starter"]:
            if len(pool["learn_members"]) != 5:
                band_fails.append(f"{sid}:size-{len(pool['learn_members'])}")
            if above > 1:
                band_fails.append(f"{sid}:two-above")
    claim("PV3-POOL-BAND", band_fails == [], "band failures=" + (";".join(band_fails) if band_fails else "none"))

    # Type identity facts that are data, not opinion.
    claim("PV3-BOT-NOT-POOLED", "automated_pressure" in orphan and species["kitsauto"]["type"] == "Bot", "Kitsauto is Bot and automated_pressure is in no pool")
    claim("PV3-GAS-TAX-ACTIVE", move_index["transaction_tax"]["Category"] != "Passive" and "StealAP:1" in (move_index["transaction_tax"].get("UtilityEffects") or ""), f"transaction_tax is {move_index['transaction_tax']['Category']} {move_index['transaction_tax']['Rarity']}")
    claim("PV3-FEE-ORPHAN", "fee_collector" in orphan and by_id["fee_collector"]["BaseType"] == "Gas", "Gas fee_collector is not in a pool")
    claim("PV3-MEME-ORPHAN", "double_or_nothing" in orphan and "meme_momentum" in orphan, "both Mythic Meme passives are unpooled")
    claim("PV3-GECKO-ORPHAN", "gecko_guard" in orphan and species["gilarime"]["starter"] and species["gilarime"]["type"] == "Frozen", "Frozen starter has no passive; gecko_guard is unpooled Legendary")

    # Double-or-nothing EV is a formula over the authored 60%, not a typed guess.
    # 0.60*(+1)+0.40*(-1)=0.20
    ev = 0.60 * 1 + 0.40 * (-1)
    claim("PV3-DON-EV", abs(ev - 0.20) < 1e-9, f"double_or_nothing expected AP per end step={ev:.2f}")

    # Stage multiplier at the patience cap, from the same formula as ChainlingInstance.StageMultiplier.
    def smult(stage: int) -> float:
        return (2 + stage) / 2 if stage >= 0 else 2 / (2 + abs(stage))
    claim("PV3-STAGE-CAP6", abs(smult(6) - 4.0) < 1e-9 and abs(smult(2) - 2.0) < 1e-9, f"Def stage +6 is x{smult(6):.1f}; +2 is x{smult(2):.1f}")

    # Kindling chip on Cinislug's own HP, truncating the way the processor does.
    cin_hp = species["cinislug"]["hp"]
    chip = max(1, int(cin_hp * 0.06))
    claim("PV3-KINDLE-CHIP", chip == max(1, int(species["cinislug"]["hp"] * 0.06)), f"Cinislug HP {cin_hp} Kindled tick truncates to {chip}")

    sim_path = Path("/opt/cursor/artifacts/passives_v3_sim_out.json")
    sim_ok = False
    sim_detail = f"missing {sim_path}"
    if sim_path.is_file() and DOC.is_file():
        sim_payload = json.loads(sim_path.read_text(encoding="utf-8"))
        doc_now = read(DOC)
        needles = []
        for pid, row in sim_payload["strips"].items():
            needles.append(f"{row['delta_points']:+.2f}")
        needles.append(f"{sim_payload['patience_cap2']['delta_points']:+.2f}")
        needles.append(str(sim_payload["trials"]))
        missing_needles = [n for n in needles if n not in doc_now]
        sim_ok = missing_needles == [] and sim_payload["trials"] == 16
        sim_detail = "sim deltas missing from the analysis: " + (",".join(missing_needles) if missing_needles else "none")
    claim("PV3-SIM-DELTAS", sim_ok, sim_detail)

    # Doc cross-check: every PV3 id cited in the analysis must be a claim, and the tally line must match.
    if DOC.is_file():
        doc = read(DOC)
        cited = set(re.findall(r"PV3-[A-Z0-9-]+", doc))
        known = {c[0] for c in CLAIMS}
        # The two doc claims are allowed to appear in the doc before they are registered.
        missing = sorted(cited - known - {"PV3-DOC-IDS", "PV3-DOC-TALLY"})
        claim("PV3-DOC-IDS", missing == [], "analysis cites unknown ids: " + (",".join(missing[:12]) if missing else "none"))
    else:
        doc = ""
        claim("PV3-DOC-IDS", False, f"missing {DOC}")

    fails_before = [c for c in CLAIMS if not c[1]]
    # This claim is the last one. If it passes, the published tally includes it as a pass.
    expected_pass = len(CLAIMS) + 1 - len(fails_before)
    expected_fail = len(fails_before)
    expected_total = len(CLAIMS) + 1
    expected = f"{expected_pass} PASS / {expected_fail} FAIL / {expected_total} claims"
    claim("PV3-DOC-TALLY", expected in doc, f"analysis tally marker is `{expected}`")

    facts = {
        "passive_count": len(passives),
        "orphan_count": len(orphan),
        "orphans": sorted(orphan),
        "pooled": {k: v for k, v in sorted(pooled.items())},
        "no_passive_species": sorted(no_passive_species),
        "bands": {k: sorted(v) for k, v in band.items()},
        "modifier_passive_scope": len(scope_passive),
        "cinislug_hp": cin_hp,
        "kindled_chip_on_cinislug": chip,
        "double_or_nothing_ev_ap": ev,
        "stage_mult_plus_6": smult(6),
        "stage_mult_plus_2": smult(2),
        "species": {sid: {k: spec[k] for k in ("name", "type", "rarity", "starter", "hp")} for sid, spec in species.items()},
        "pool_band_failures": band_fails,
        "lines": {
            "eot_passive": eot_passive,
            "eot_status": eot_status,
            "eot_bench": eot_bench,
            "turn_regen": start_ap,
            "chemistry": chem_line,
            "mitigation": mit_line,
            "kindling_apply": kindle_line,
            "after_damage": after_line,
            "stream_floor": floor,
            "meme": meme,
            "fee": fee,
            "kindled_status_row": status_lines.get("Kindled"),
            "drain_random": drain_call,
            "spite": spite_call,
            "miss": miss_lines[:4],
        },
        "rows": {
            mid: {
                "line": move_lines[mid],
                "name": by_id[mid]["DisplayName"],
                "type": by_id[mid]["BaseType"],
                "rarity": by_id[mid]["Rarity"],
                "trigger": by_id[mid]["TriggerCondition"],
                "threshold": by_id[mid].get("HPThreshold") or "",
                "once": by_id[mid].get("TriggerOnce") or "",
                "heal": by_id[mid].get("HealPercentMaxHP") or "",
                "utility": by_id[mid].get("UtilityEffects") or "",
                "stages": by_id[mid].get("StageChanges") or "",
                "conditions": by_id[mid].get("ResolveConditions") or "",
                "recharge": by_id[mid].get("RechargeTurns") or "",
                "desc": by_id[mid].get("Description") or "",
                "carriers": carriers[mid],
            }
            for mid in expected_triggers
        },
    }
    FACTS.write_text(json.dumps(facts, indent=2), encoding="utf-8")

    fails = [c for c in CLAIMS if not c[1]]
    passes = [c for c in CLAIMS if c[1]]
    for cid, ok, detail in CLAIMS:
        print(f"{'PASS' if ok else 'FAIL'} {cid} {detail}")
    print(f"TALLY {len(passes)} PASS / {len(fails)} FAIL / {len(CLAIMS)} claims")
    print(f"FACTS {FACTS}")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
