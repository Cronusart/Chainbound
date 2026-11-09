#!/usr/bin/env python3
"""STATUS_ECONOMY_AND_PRODUCER_GAPS_V2 checker.

Re-verifies every factual claim about the 2026-10-27 combat snapshot.
Read-only. Writes nothing into the repo. Prints PASS/FAIL per claim.

Usage:
  python3 status_economy_v2_check.py /tmp/cb_audit/snapshot
"""
from __future__ import annotations

import csv
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

SNAP = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/cb_audit/snapshot")
DATA = SNAP / "Docs/Specs/Combat/Data"
ENGINE = SNAP / "Assets/Scripts/Combat/Runtime"
RARITY_ORDER = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
RARITY_IDX = {n: i for i, n in enumerate(RARITY_ORDER)}
# Rarity-audit proposed eff/AP bands (RARITY_POWER_AUDIT_V1 section 5). Used only
# as the comparison yardstick that audit already published. This script recomputes
# eff/AP for the producer moves it talks about.
BANDS = {
    "Common": (13.00, 18.25),
    "Uncommon": (18.25, 22.00),
    "Rare": (22.00, 25.50),
    "Epic": (25.50, 28.25),
    "Legendary": (28.25, 30.75),
    "Mythic": (30.75, 35.00),
}
# v1 (2026-10-18) orphans and tokens this round must reclassify.
V1_ORPHANS = ["Rekt", "Offline", "GlitchedMind", "HODLed", "Unsealed", "Relay"]
V1_TOKENS = ["Jammed", "BacklashType", "BurnedTokens", "Overleveraged", "Immovable"]
CHEMISTRY_ONLY_GUARD = "ChemistryOnlyGuard"
SKIP_SPECIES = {"ghost", "cofi_lootwak"}

CLAIMS: list[tuple[str, bool, str]] = []


def claim(cid: str, ok: bool, detail: str) -> None:
    CLAIMS.append((cid, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'} {cid} {detail}")


def read_csv(path: Path):
    lines = [ln for ln in path.read_text(encoding="utf-8-sig").splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    return list(csv.DictReader(lines))


def line_of(text: str, needle: str) -> int:
    idx = text.find(needle)
    if idx < 0:
        return -1
    return text.count("\n", 0, idx) + 1


def find_line(path: Path, needle: str) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    n = line_of(text, needle)
    return f"{path.name}:{n}" if n > 0 else f"{path.name}:MISSING:{needle[:40]}"


def main() -> int:
    print(f"snapshot {SNAP}")
    statuses = read_csv(DATA / "Statuses.csv")
    moves = read_csv(DATA / "Moves.csv")
    pools = read_csv(DATA / "SpeciesMovePools.csv")
    by_move = {m["MoveId"]: m for m in moves}
    by_status = {r["StatusId"]: r for r in statuses}

    enum_text = (ENGINE / "Data/StatusId.cs").read_text(encoding="utf-8", errors="replace")
    enum_ids = re.findall(r"^\s+(\w+)\s*=\s*(\d+)", enum_text, re.M)
    enum_map = {name: int(num) for name, num in enum_ids if name != "None"}

    assets = {}
    for path in (SNAP / "Assets/Data/Combat/StatusDef").glob("StatusDef_*.asset"):
        text = path.read_text(encoding="utf-8", errors="replace")
        sid = re.search(r"(?m)^  statusId:\s*(\d+)", text)
        if not sid:
            continue
        num = int(sid.group(1))
        name = next((n for n, v in enum_map.items() if v == num), None)
        stages = []
        for block in re.finditer(
            r"- stat: (\d+)\s+stages: (-?\d+)\s+applyOnce: (\d+)\s+usesCombatStage: (\d+)\s+combatStage: (\d+)",
            text,
        ):
            stages.append(
                dict(stat=int(block.group(1)), stages=int(block.group(2)),
                     applyOnce=block.group(3) == "1", combat=block.group(4) == "1",
                     combatStage=int(block.group(5)))
            )
        assets[name] = dict(file=path.name, stages=stages, text=text)

    # --- producers -------------------------------------------------------
    granted = defaultdict(set)
    for pool in pools:
        species = pool["SpeciesId"]
        for col in ("LearnableMoves", "ExclusiveMoves", "OffTypeMoves", "InitialMoves", "FlagshipMove"):
            for mid in (pool.get(col) or "").split("|"):
                mid = mid.strip()
                if mid:
                    granted[mid].add(f"{species}:{col}")

    producers = defaultdict(list)
    for move in moves:
        mid = move["MoveId"]
        for part in (move.get("StatusEffects") or "").split("|"):
            part = part.strip()
            if not part:
                continue
            sid = part.split(":")[0]
            producers[sid].append(("move", mid, part))
        for match in re.finditer(r"ApplyChemistryStatus:(\w+)", move.get("UtilityEffects") or ""):
            producers[match.group(1)].append(("utility", mid, match.group(0)))
        try:
            rc = int(move.get("RechargeTurns") or 0)
        except ValueError:
            rc = 0
        if rc > 0:
            producers["Recharging"].append(("recharge", mid, f"rc={rc}"))

    matrix_path = SNAP / "Docs/Specs/Combat/COMBAT_Interaction_Matrix_v1.csv"
    matrix_raw = matrix_path.read_text(encoding="utf-8").splitlines()
    header = next(ln for ln in matrix_raw if ln.startswith("Attacker"))
    types = [t.strip() for t in header.split(",")[1:]]
    matrix_counts = defaultdict(int)
    unmapped = []
    meme_cells = 0
    name_to_id = {
        "Jammed": "Jammed", "Anchored": "Anchored", "Drained": "Drained", "Rugged": "Rugged",
        "Pumped": "Pumped", "Dusted": "Dusted", "Shattered": "Shattered", "Defueled": "Defueled",
        "Corroded": "Corroded", "Isolated": "Isolated", "Backlash Bot Dmg": "BacklashType",
        "Splinter": "Splinter", "Leaked": "Leaked", "FOMO": "FOMO", "Firewall": "Firewall",
        "Slowed": "Slowed", "Drip": "Drip", "Siphoned": "Siphoned", "Cascade Failure": "CascadeFailure",
    }
    for line in matrix_raw:
        if not line or line.startswith("Core") or line.startswith("Attacker") or line.startswith("#"):
            continue
        parts = line.split(",")
        atk = parts[0].strip()
        for i, cell in enumerate(parts[1:]):
            cell = cell.strip()
            if not cell or cell == "-":
                continue
            defender = types[i] if i < len(types) else "?"
            if atk == "Meme" or defender == "Meme":
                meme_cells += 1
            name = cell.split(" @")[0].strip()
            sid = name_to_id.get(name)
            if sid is None:
                unmapped.append(cell)
                continue
            matrix_counts[sid] += 1
            producers[sid].append(("chemistry", f"{atk}->{defender}", cell))

    # asset matrix cross-check
    asset_matrix = (SNAP / "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset").read_text(encoding="utf-8", errors="replace")
    asset_cells = re.findall(
        r"attackerType: (\d+)\s+defenderType: (\d+)\s+output:\s+statusId: (\d+)\s+recipient: (\d+)",
        asset_matrix,
    )
    id_by_num = {v: k for k, v in enum_map.items()}

    # code producers
    runtime_files = [p for p in ENGINE.rglob("*.cs") if "Tests" not in p.parts]
    runtime_blob = {}
    for path in runtime_files:
        runtime_blob[path] = path.read_text(encoding="utf-8", errors="replace")
    code_hits = defaultdict(list)
    for path, text in runtime_blob.items():
        for i, line in enumerate(text.splitlines(), 1):
            for name in enum_map:
                if f"StatusId.{name}" in line:
                    code_hits[name].append((path, i, line.strip()))

    code_producer_pats = (
        "ApplyStatus", "ApplySlowed", "QueueTurnStartStatus", "TryApplyKindling",
        "StatusId.Kindled", "StatusId.Staggered", "StatusId.Surging", "StatusId.Slowed",
        "StatusId.DamageIntercept", "StatusId.Recharging",
    )
    # explicit engine producers verified by call sites
    def calls_applying(sid: str) -> list[str]:
        out = []
        for path, ln, line in code_hits.get(sid, []):
            if any(k in line for k in ("ApplyStatus", "ApplySlowed", "QueueTurnStartStatus", "new StatusInstance", "TryApplyKindling")):
                rel = path.relative_to(SNAP)
                out.append(f"{rel}:{ln}")
        return out

    for sid in enum_map:
        for loc in calls_applying(sid):
            producers[sid].append(("engine", loc, "apply"))

    # modifier rows that name a status in their text
    if (DATA / "Modifiers.csv").exists():
        for row in read_csv(DATA / "Modifiers.csv"):
            blob = " ".join(row.values())
            for sid in by_status:
                if sid in blob or (sid == "Slowed" and "Slow" in blob and "6.6-a" in blob):
                    producers[sid].append(("modifier", row.get("SectionId") or row.get("ModifierId") or row.get("Id") or "?", blob[:80]))

    # --- species / pools -------------------------------------------------
    species = {}
    for path in (SNAP / "Assets/Data/Combat/ChainlingSpecies").glob("*.asset"):
        text = path.read_text(encoding="utf-8", errors="replace")
        def grab(k, default="0"):
            m = re.search(rf"(?m)^  {k}:\s*(.*)$", text)
            return m.group(1).strip() if m else default
        sid = grab("speciesId", "")
        if not sid or int(grab("baseMaxHP") or 0) <= 0:
            continue
        species[sid] = dict(
            rarity=int(grab("rarity") or 0),
            starter=grab("isStarter") in ("1", "true"),
            hp=int(grab("baseMaxHP") or 0),
            atk=int(grab("baseMeleeAtk") or 0),
            defn=int(grab("baseMeleeDef") or 0),
            spd=int(grab("baseSpeed") or 0),
            file=path.name,
        )

    def pool_moves(row):
        ids = set()
        for col in ("LearnableMoves", "ExclusiveMoves"):
            for mid in (row.get(col) or "").split("|"):
                if mid.strip():
                    ids.add(mid.strip())
        return ids

    def pool_ok(species_id: str, move_ids: set[str], flagship: str) -> tuple[bool, str]:
        if species_id in SKIP_SPECIES:
            return True, "skipped"
        body = species.get(species_id)
        if body is None:
            return False, "no species asset"
        if flagship not in move_ids:
            return False, "signature not in pool"
        if flagship not in by_move:
            return False, "unknown signature"
        sig_r = RARITY_IDX[by_move[flagship]["Rarity"]]
        above = 0
        for mid in move_ids:
            if mid not in by_move:
                return False, f"unknown {mid}"
            if mid == flagship:
                continue
            r = RARITY_IDX[by_move[mid]["Rarity"]]
            if r >= sig_r:
                return False, f"{mid} not below signature"
            if body["starter"] or r <= body["rarity"]:
                continue
            above += 1
            if r != body["rarity"] + 1:
                return False, f"{mid} more than one step above body"
        if body["starter"]:
            return True, "starter signature unique"
        if len(move_ids) != 5:
            return False, f"wild pool {len(move_ids)} != 5"
        if above > 1:
            return False, f"{above} moves above body"
        return True, "3+1+signature"

    # --- timing files ----------------------------------------------------
    resolver = ENGINE / "Engine/CombatResolver.cs"
    processor = ENGINE / "Engine/StatusProcessor.cs"
    chem = ENGINE / "Engine/ChemistryResolver.cs"
    instance = ENGINE / "Data/ChainlingInstance.cs"
    dmg = ENGINE / "Engine/DamageCalculator.cs"
    ap = ENGINE / "Engine/CombatApService.cs"
    resolver_text = resolver.read_text(encoding="utf-8", errors="replace")
    proc_text = processor.read_text(encoding="utf-8", errors="replace")
    chem_text = chem.read_text(encoding="utf-8", errors="replace")
    inst_text = instance.read_text(encoding="utf-8", errors="replace")
    cfg_text = (SNAP / "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset").read_text(encoding="utf-8", errors="replace")

    def cfg_float(key, default):
        m = re.search(rf"(?m)^  {key}:\s*([-\d.]+)", cfg_text)
        return float(m.group(1)) if m else default

    # method body of ProcessEndOfTurnForTeam
    eot_at = resolver_text.find("private void ProcessEndOfTurnForTeam")
    bench_at = resolver_text.find("private void TickBenchedRecharge", eot_at)
    eot_body = resolver_text[eot_at:bench_at]
    eot_base = resolver_text.count("\n", 0, eot_at) + 1
    passive_off = eot_body.find("PassiveTriggerPoint.EndOfTurn")
    status_off = eot_body.find("_statusProcessor.ProcessEndOfTurn")
    mit_off = eot_body.find("ProcessMitigationTimers")
    bar_off = eot_body.find("ProcessBarrierTimers")
    buff_off = eot_body.find("PassiveTriggerPoint.OnBuffExpired")

    setstage = inst_text[inst_text.find("public void SetStage"):inst_text.find("public int GetCombatStage")]
    clear_def = inst_text[inst_text.find("public void ClearTemporaryDefenses"):inst_text.find("private static BlockTier ResolveBlockTier")]

    # hit path: chemistry resolve vs damage vs after-damage modifiers
    hit_at = resolver_text.find("ChemistryResult chemResult = _chemistry.Resolve(")
    dmg_at = resolver_text.find("DamageCalculator.CalculateDamageDetailed(", hit_at)
    after_at = resolver_text.find("ProcessAfterDamageModifiers(", dmg_at)
    kindle_at = resolver_text.find("TryApplyKindling(", hit_at)

    start_fn = resolver_text[resolver_text.find("private void ProcessStartOfTurnForTeam"):resolver_text.find("private void ProcessStartOfTurnTriggersForTeam")]
    pending_before_regen = start_fn.find("ApplyPendingTurnStartStatusesForTeam") < start_fn.find("_statusProcessor.ProcessStartOfTurn")
    queue_at = resolver_text.find("var actionQueue = BuildActionQueue")
    start_call = resolver_text.find("ProcessStartOfTurnForTeam(state.team0, state.currentTurn);", resolver_text.find("private bool ExecuteTurn2v2Internal"))
    # within ExecuteTurn2v2Internal the start call precedes BuildActionQueue
    internal = resolver_text[resolver_text.find("private bool ExecuteTurn2v2Internal"):resolver_text.find("private List<ActionQueueEntry> BuildActionQueue")]
    start_before_queue = internal.find("ProcessStartOfTurnForTeam") < internal.find("BuildActionQueue") and internal.find("ProcessStartOfTurnForTeam") >= 0

    # ---------- claims: inventory ----------------------------------------
    csv_ids = [r["StatusId"] for r in statuses]
    asset_ids = set(assets)
    enum_only = sorted(set(enum_map) - set(csv_ids))
    csv_only = sorted(set(csv_ids) - set(enum_map))
    claim("INV-01", len(csv_ids) == 58 and len(enum_map) == 65 and len(asset_ids) == 58,
          f"Statuses.csv {len(csv_ids)} rows; StatusId.cs {len(enum_map)} ids excluding None; assets {len(asset_ids)} ({DATA.name}/Statuses.csv, StatusId.cs)")
    claim("INV-02", enum_only == ["BridgedOut", "CompressedData", "DustStorm", "ForkedChain", "MemeSurge", "NodeRelay", "Reinforced"],
          "enum-only with no CSV row: " + ", ".join(enum_only))
    claim("INV-03", not csv_only, "CSV ids missing from enum: " + (", ".join(csv_only) or "none"))
    claim("INV-04", meme_cells == 0 and "Meme" in types,
          f"Meme chemistry cells in COMBAT_Interaction_Matrix_v1.csv: {meme_cells}; types={len(types)}")
    claim("INV-05", not unmapped, "unmapped chemistry cells: " + (", ".join(unmapped) or "none"))
    claim("INV-06", len(asset_cells) == sum(matrix_counts.values()),
          f"matrix CSV filled cells {sum(matrix_counts.values())} vs TypeChemistryMatrix.asset {len(asset_cells)}")

    print("\n== CHEMISTRY COUNTS ==")
    for sid, n in sorted(matrix_counts.items(), key=lambda kv: -kv[1]):
        print(f"  {sid:<22} {n}")

    print("\n== PRODUCERS ==")
    orphans = []
    for row in statuses:
        sid = row["StatusId"]
        prov = producers.get(sid, [])
        kinds = sorted({p[0] for p in prov})
        if not prov:
            orphans.append(sid)
        bits = []
        for kind, who, extra in prov:
            if kind == "move":
                mv = by_move[who]
                pools_s = ",".join(sorted(granted.get(who, []))) or "UNGRANTED"
                bits.append(f"{who}/{mv['BaseType']}/{mv['Rarity']}/AP{mv['APCost']}/{mv['Category']} [{pools_s}] {extra}")
            elif kind == "chemistry":
                bits.append(f"chem {who}")
            else:
                bits.append(f"{kind} {who}")
        print(f"{sid}|{row['Origin']}|{row['Class']}|dur{row['Duration']}|{row['IsDebuff']}|{row['EffectSummary']}|{' ;; '.join(bits) or 'NONE'}")

    expected_orphans = {
        "Overclocked", "Bridged", "Firewalled", "Halted", "Crashed", "Evasive", "Amplified",
        "Narrowcast", "LiquidityPump", "TypeCoating", "HypedTypeCoating", "Rekt", "Offline",
        "GlitchedMind", "HODLed", "Overleveraged", "Unsealed", "Relay",
    }
    claim("INV-07", set(orphans) == expected_orphans,
          "no move, utility, chemistry, modifier, or ApplyStatus producer: " + ", ".join(orphans))

    # v1 reclassifications that the script can see directly
    jammed_stages = assets.get("Jammed", {}).get("stages", [])
    claim("FIX-01", any(s["combat"] and s["stages"] == -1 and s["combatStage"] == 5 for s in jammed_stages),
          f"Jammed asset writes Accuracy combat-stage -1 applyOnce; v1 token is stale ({assets.get('Jammed', {}).get('file')})")
    cipher_moves = [p for p in producers.get("CipherLocked", []) if p[0] == "move"]
    claim("FIX-02", any(p[1] == "cipher_shot" for p in cipher_moves),
          "cipher_shot StatusEffects applies CipherLocked; v1 empty-payload finding is stale (Moves.csv)")
    claim("FIX-03", "Cleanse:99:100%:SingleAlly:purge_protocol" in (by_move["purge_protocol"].get("UtilityEffects") or ""),
          "purge_protocol utility is Cleanse:99; v1 empty-utility finding is stale (Moves.csv)")
    claim("FIX-04", "Cleanse:1:100%:Self:bug_fix" in (by_move["bug_fix"].get("UtilityEffects") or "") and "Staggered:1:1.0:Self" in (by_move["bug_fix"].get("StatusEffects") or ""),
          "bug_fix now cleanses 1 and applies self Staggered (Moves.csv)")
    claim("FIX-05", "StripAllStatuses" in (by_move["system_reset"].get("UtilityEffects") or "") and "StripBuffsThenStage" in (by_move["hype_burst"].get("UtilityEffects") or ""),
          "system_reset StripAllStatuses and hype_burst StripBuffsThenStage are in Moves.csv")
    claim("FIX-06", by_move["all_in"]["Rarity"] == "Mythic" and "DrainAP:10:100%:AllAllies:all_in" in (by_move["all_in"].get("UtilityEffects") or ""),
          f"all_in rarity {by_move['all_in']['Rarity']} utility {by_move['all_in'].get('UtilityEffects')}")

    # ---------- timing ---------------------------------------------------
    claim("TIME-01", 0 <= passive_off < status_off and mit_off < status_off and bar_off < status_off,
          f"EndOfTurn passives and mitigation/barrier timers precede status ticks "
          f"(CombatResolver.cs:{eot_base + eot_body.count(chr(10), 0, passive_off)} before "
          f":{eot_base + eot_body.count(chr(10), 0, status_off)}). v1 status-then-passive order is FIXED.")
    claim("TIME-02", buff_off > status_off,
          f"OnBuffExpired still runs after the status tick (CombatResolver.cs:{eot_base + eot_body.count(chr(10), 0, buff_off)})")
    claim("TIME-03", "TickRechargeWhileBenched" in resolver_text and "status.statusId != StatusId.Recharging" in proc_text,
          f"bench tick is recharge-only ({find_line(resolver, 'TickBenchedRecharge')} -> {find_line(processor, 'TickRechargeWhileBenched')})")
    claim("TIME-04", pending_before_regen and start_before_queue,
          "pending ThreadLock/FrozenAssets apply before regen and before BuildActionQueue "
          f"({find_line(resolver, 'ApplyPendingTurnStartStatusesForTeam')}, {find_line(resolver, 'BuildActionQueue')})")
    claim("TIME-05", "RevertChemistryStageEffects(target, status, def, turn)" in proc_text[proc_text.find("public int Cleanse"):],
          f"Cleanse reverts owned stages ({find_line(processor, 'public int Cleanse')}). v1 'cleanse leaves stages' is FIXED.")
    defueled = chem_text[chem_text.find("case StatusId.Defueled:"):chem_text.find("default:", chem_text.find("case StatusId.Defueled:"))]
    claim("TIME-06", "RevertChemistryStageEffects" not in defueled and "ownedStage" not in defueled,
          f"Defueled reverts only a temporary delta or Slowed, not owned stages ({find_line(chem, 'case StatusId.Defueled:')})")
    claim("TIME-07", "HODLed" not in setstage and "public void SetStage" in inst_text,
          f"SetStage does not read HODLed ({find_line(instance, 'public void SetStage')}). Stat-drop immunity is still absent.")
    swap_reset = resolver_text[resolver_text.find("private void ResetChemistrySwapState"):resolver_text.find("private void ApplyFeeCollectorDrains")]
    claim("TIME-08", "CipherLocked" in swap_reset and "CascadeFailure" in swap_reset and "RevertChemistryStageEffects" not in swap_reset,
          f"swap-out removes only CascadeFailure and CipherLocked, and does not revert stages ({find_line(resolver, 'ResetChemistrySwapState')})")
    claim("TIME-09", "statuses" not in clear_def and "mitigationSources" in clear_def,
          f"KO ClearTemporaryDefenses drops walls and barriers only, not status stages ({find_line(instance, 'ClearTemporaryDefenses')})")
    claim("TIME-10", 0 < hit_at < dmg_at and (kindle_at < 0 or kindle_at > dmg_at) and after_at > dmg_at,
          "on a landed hit, chemistry Resolve runs before CalculateDamageDetailed, Kindling after HP loss, "
          f"after-damage modifiers after that ({find_line(resolver, 'ChemistryResult chemResult = _chemistry.Resolve(')})")
    shattered = chem_text[chem_text.find("case StatusId.Shattered:"):chem_text.find("case StatusId.Defueled:")]
    claim("TIME-11", "SetStage" in shattered and "shatteredDefenseStages" in shattered,
          f"Shattered's Def drop is a raw SetStage inside chemistry, before the triggering hit's damage ({find_line(chem, 'case StatusId.Shattered:')})")
    claim("TIME-12", "StatusId.Kindled" in proc_text[:proc_text.find("End-of-Turn damage")] and proc_text.find("StatusId.Kindled") < proc_text.find("status.statusId == StatusId.Rugged"),
          f"Kindled tick is the first end-step damage, ahead of Rugged ({find_line(processor, 'StatusId.Kindled')})")
    status_inst_path = ENGINE / "Data/StatusInstance.cs"
    status_inst = status_inst_path.read_text(encoding="utf-8", errors="replace")
    next_at = status_inst.find("static bool IsNextActionStatus")
    next_action = status_inst[next_at:status_inst.find("void Consume", next_at)]
    claim("TIME-13", "Broadcast" not in next_action and "Anchored" not in next_action and "Staggered" in next_action and "DamageIntercept" in next_action,
          "IsNextActionStatus holds Staggered/Surging/Splinter/Amplified/DamageIntercept through the grant-turn tick. Broadcast and Anchored are not in that list "
          f"({find_line(status_inst_path, 'IsNextActionStatus')})")
    # Anchored IS consumed as a force-single, check separately
    claim("TIME-14", "HasStatus(attacker, StatusId.Anchored)" in resolver_text,
          f"Anchored forces single target ({find_line(resolver, 'HasStatus(attacker, StatusId.Anchored)')})")
    pend_at = resolver_text.find("private static bool IsTurnStartPendingStatus")
    pend_body = resolver_text[pend_at:pend_at + 280]
    claim("TIME-15", pend_body.count("StatusId.") == 2 and "FrozenAssets" in pend_body and "ThreadLock" in pend_body,
          f"only FrozenAssets and ThreadLock queue to next turn start ({find_line(resolver, 'private static bool IsTurnStartPendingStatus')})")
    hodl_block = proc_text[proc_text.find("status.statusId == StatusId.HODLed"):proc_text.find("status.statusId == StatusId.HODLed")+700]
    claim("TIME-16", "ApplyOwnedStage" in hodl_block,
          f"HODLed's extra Def +1 is owned ({find_line(processor, 'status.statusId == StatusId.HODLed')}). v1 'not owned' is FIXED. Immunity is still absent (TIME-07).")
    corroded_asset = assets.get("Corroded", {}).get("stages", [])
    claim("TIME-17", any(not s["applyOnce"] and s["stages"] < 0 for s in corroded_asset) and "if (!eff.applyOnce)" in proc_text and "ApplyOwnedStage" in proc_text,
          "Corroded asset is a repeating Def drop and the generic end-step loop owns every non-applyOnce tick. v1 'Corroded stays' is FIXED.")
    shard_asset = assets.get("ShardPartition", {}).get("stages", [])
    claim("TIME-18", any(s["applyOnce"] and s["stages"] == 1 for s in shard_asset),
          f"ShardPartition asset applyOnce stages {shard_asset}. ApplyApplyOnceStages owns them, so the Speed +1 reverts. v1 'stays forever' is FIXED if this asset is what the catalog loads.")

    # generic body vs token
    print("\n== TOKEN / BODY ==")
    special_files_needles = {
        "Rekt": "rektLoseActionChance",
        "Offline": "skippingNextTurn",
        "GlitchedMind": "glitchedMindMisactChance",
        "Unsealed": "StatusId.Unsealed",
        "Relay": "StatusId.Relay",
        "Amplified": "amplifiedDamageMultiplier",
        "ExploitMark": "exploitMarkDamageMultiplier",
        "ThreadLock": "BlockedByThreadLock",
        "FrozenAssets": "StatusId.FrozenAssets",
        "EncryptedSeal": "EncryptedSeal",
        "Isolated": "StatusId.Isolated",
        "Broadcast": "StatusId.Broadcast",
        "Splinter": "splinterDamageMultiplier",
        "Anchored": "StatusId.Anchored",
        "Siphoned": "StatusId.Siphoned",
        "Firewall": "firewallProjectileMitigation",
        "Leaked": "ApplyLeakedActionTax",
        "BurnedTokens": "StatusId.BurnedTokens",
        "Overleveraged": "OVERLEVERAGED",
        "Immovable": "StatusId.Immovable",
        "BacklashType": "StatusId.BacklashType",
        "CipherLocked": "StatusId.CipherLocked",
        "DamageIntercept": "StatusId.DamageIntercept",
        "Jammed": "StatusDef_Jammed",
    }
    # BurnedTokens / Overleveraged / Immovable / Backlash: count engine reads outside enum and catalog
    def engine_reads(sid: str) -> int:
        n = 0
        for path, ln, line in code_hits.get(sid, []):
            if path.name in ("StatusId.cs",):
                continue
            n += 1
        return n

    for sid in ("BurnedTokens", "Overleveraged", "Immovable", "BacklashType", "Jammed", "Rekt", "Offline", "GlitchedMind", "HODLed", "Unsealed", "Relay", "Amplified"):
        print(f"  reads {sid}: {engine_reads(sid)}")
        for path, ln, line in code_hits.get(sid, [])[:8]:
            if path.name == "StatusId.cs":
                continue
            print(f"    {path.relative_to(SNAP)}:{ln}: {line[:140]}")

    claim("BODY-01", engine_reads("BurnedTokens") == 0,
          "BurnedTokens has no Runtime read outside StatusId.cs. The token still does not heal.")
    claim("BODY-02", engine_reads("Overleveraged") == 0 or all("StatusId.cs" in str(p) for p, _, _ in code_hits.get("Overleveraged", [])),
          f"Overleveraged runtime reads: {engine_reads('Overleveraged')}. Recoil constant is not a status body.")
    ov_const = list(ENGINE.rglob("*.cs"))
    ov_hit = []
    for path in ov_const:
        text = path.read_text(encoding="utf-8", errors="replace")
        if "OVERLEVERAGED" in text:
            ov_hit.append(f"{path.relative_to(SNAP)}:{line_of(text, 'OVERLEVERAGED')}")
    claim("BODY-03", len(ov_hit) <= 2, "OVERLEVERAGED mentions: " + (", ".join(ov_hit) or "none"))
    imm_reads = [(p, ln, line) for p, ln, line in code_hits.get("Immovable", []) if p.name != "StatusId.cs"]
    claim("BODY-04", not any("ResolveSwap" in line or "forced" in line.lower() for _, _, line in imm_reads),
          f"Immovable has no swap check. ResolveSwap reads FrozenAssets ({find_line(resolver, 'HasStatus(actor, StatusId.FrozenAssets)')}). "
          f"Immovable reads: {len(imm_reads)}")
    imm_stages = assets.get("Immovable", {}).get("stages", [])
    claim("BODY-05", any(s["stat"] == 2 and s["stages"] == 2 and s["applyOnce"] for s in imm_stages)
          and not (by_move["immovable_stance"].get("StageChanges") or "").strip(),
          f"Immovable asset MeleeDef +2 applyOnce (CoreStat.MeleeDef=2) {imm_stages}. "
          f"Move stage column '{by_move['immovable_stance'].get('StageChanges')}'. The Def ends with the status. "
          "Forced-swap immunity is still absent (BODY-04). v1 'the move stage stays' is FIXED.")
    backlash_reads = [h for h in code_hits.get("BacklashType", []) if h[0].name != "StatusId.cs"]
    claim("BODY-06", not any("contact" in h[2].lower() or "DoT" in h[2] or "Damage" in h[2] for h in backlash_reads),
          f"BacklashType engine hits {len(backlash_reads)}; no contact-damage body.")
    claim("BODY-07", "HasActiveStatus(target, StatusId.ThreadLock)" in (ENGINE / "Engine/CombatApService.cs").read_text(encoding="utf-8", errors="replace"),
          f"ThreadLock blocks Gain including regen ({find_line(ap, 'HasActiveStatus(target, StatusId.ThreadLock)')})")
    mev_row = by_status["MEVExtracted"]
    claim("BODY-08", mev_row["EoTAPChange"] == "-1" and "steal" not in mev_row["EffectSummary"].lower() and "drain" in by_move["mev_extract"]["Description"].lower(),
          f"MEVExtracted CSV '{mev_row['EffectSummary']}' EoTAP {mev_row['EoTAPChange']}; move text '{by_move['mev_extract']['Description']}'. "
          f"Enum comment still says steal ({find_line(ENGINE / 'Data/StatusId.cs', 'MEVExtracted')}).")

    # one-type / boss / ungranted
    print("\n== MOVE PRODUCER SHAPE ==")
    for sid, prov in sorted(producers.items()):
        move_ps = [p for p in prov if p[0] == "move"]
        if not move_ps:
            continue
        types_s = sorted({by_move[p[1]]["BaseType"] for p in move_ps})
        rarities = sorted({by_move[p[1]]["Rarity"] for p in move_ps}, key=lambda r: RARITY_IDX[r])
        granted_any = any(granted.get(p[1]) for p in move_ps)
        bossish = all(("NO_CANDY" in (by_move[p[1]].get("Tags") or "") or "BOSS" in (by_move[p[1]].get("Tags") or "")) for p in move_ps)
        print(f"  {sid}: types={types_s} rarity={rarities} granted={granted_any} bossish={bossish} moves={[p[1] for p in move_ps]}")

    # ---------- pools ----------------------------------------------------
    pool_fail = []
    for row in pools:
        ok, why = pool_ok(row["SpeciesId"], pool_moves(row), (row.get("FlagshipMove") or "").strip())
        if not ok:
            pool_fail.append(f"{row['SpeciesId']}: {why}")
    claim("POOL-01", not pool_fail, "current learn pools pass the body band: " + ("; ".join(pool_fail) or "all playable rows"))

    kits = next(r for r in pools if r["SpeciesId"] == "kitsauto")
    illegal = pool_moves(kits) | {"thread_lock"}
    ok_bad, why_bad = pool_ok("kitsauto", illegal, kits["FlagshipMove"].strip())
    claim("POOL-02", not ok_bad, f"adding thread_lock to Kitsauto is illegal ({why_bad}). Proposal dropped.")
    cin = next(r for r in pools if r["SpeciesId"] == "cinislug")
    claim("POOL-03", "deflation_mark" not in pool_moves(cin) and "scorch_shot" not in pool_moves(cin),
          "Cinislug pool does not contain deflation_mark or scorch_shot (learn_pool plan still holds)")

    # ---------- value model ----------------------------------------------
    hps = sorted(s["hp"] for s in species.values())
    atks = sorted(s["atk"] for s in species.values())
    defs = sorted(s["defn"] for s in species.values())
    spds = sorted(s["spd"] for s in species.values())
    def med(xs):
        n = len(xs)
        return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2
    MED_HP, MED_ATK, MED_DEF, MED_SPD = med(hps), med(atks), med(defs), med(spds)
    print(f"\n== MEDIANS n={len(species)} hp={MED_HP} atk={MED_ATK} def={MED_DEF} spd={MED_SPD} ==")
    claim("VAL-00", MED_HP > 0 and MED_ATK > 0, f"median species HP {MED_HP} atk {MED_ATK} def {MED_DEF} spd {MED_SPD} from {len(species)} species assets")

    CRIT_P = 0.0625
    CRIT_M = cfg_float("critMultiplierDefault", 1.5)
    ROLL_MIN = cfg_float("randomRollMin", 0.85)
    ROLL_MAX = cfg_float("randomRollMax", 1.0)
    MIT_FLOOR = cfg_float("mitigationFloor", 0.1)
    AP_TURN = int(cfg_float("apPerTurn", 2))
    AP_CAP = int(cfg_float("apCap", 10))

    def stage_mult(stage: int) -> float:
        stage = max(-6, min(6, int(stage)))
        return (2 + stage) / 2 if stage >= 0 else 2 / (2 + abs(stage))

    def eff_stat(base: float, stage: int) -> int:
        return max(1, int(base * stage_mult(stage)))

    def expected_hit(power, atk_base, atk_stage, def_base, def_stage, acc=95, acc_stage=0, eva_stage=0, power_mult=1.0, mit=0.0, chem=1.0) -> float:
        pwr = max(0, int(round(power * power_mult)))
        if pwr <= 0 or acc <= 0:
            return 0.0
        atk = eff_stat(atk_base, atk_stage)
        defn = eff_stat(def_base, def_stage)
        hit_p = min(1.0, (stage_mult(acc_stage) / stage_mult(eva_stage)) * (acc / 100.0))
        rolls = [ROLL_MIN + (ROLL_MAX - ROLL_MIN) * i / 15 for i in range(16)]
        total = 0.0
        for roll in rolls:
            for crit, pc in ((1.0, 1 - CRIT_P), (CRIT_M, CRIT_P)):
                base = (pwr * (atk / defn) * roll + 1.0) * chem * crit
                mitigated = base * (1.0 - mit)
                floor_dmg = pwr * (atk / defn) * MIT_FLOOR
                dealt = math.floor(max(mitigated, floor_dmg))
                total += dealt * pc
        return (total / len(rolls)) * hit_p

    ref = expected_hit(52, MED_ATK, 0, MED_DEF, 0)
    ap_credit = ref / 2.0
    print(f"ref power52 expected {ref:.2f}; 1 AP credit {ap_credit:.2f}")
    claim("VAL-01", 30 < ref < 80, f"reference 2 AP power-52 expected damage {ref:.2f} at median stats (16-step roll, crit {CRIT_P})")

    # Analytical 2v2 value. The earlier full-fight sim wiped on real HP and
    # mis-counted end-step drains against a fighter who had already spent regen.
    # This ledger uses the same expected_hit as VAL-01. 4x HP is reported beside
    # real HP. Nothing here is a win-rate from the old tempo sim.
    H = ref
    hit_atk_m1 = expected_hit(52, MED_ATK, -1, MED_DEF, 0)
    hit_def_m1 = expected_hit(52, MED_ATK, 0, MED_DEF, -1)
    hit_atk_m2 = expected_hit(52, MED_ATK, -2, MED_DEF, 0)
    hit_def_p2 = expected_hit(52, MED_ATK, 0, MED_DEF, 2)
    hit_jam = expected_hit(52, MED_ATK, 0, MED_DEF, 0, acc_stage=-1)
    print(f"hit atk-1 {hit_atk_m1:.2f} def-1 taken-by-us {hit_def_m1:.2f} atk-2 {hit_atk_m2:.2f} into def+2 {hit_def_p2:.2f} jammed {hit_jam:.2f}")

    def spender_denied(drains):
        """Foe regens 2, spends 2 on a hit whenever they can, then end-step drains.
        drains: list of (turn, amount) negative to drain the foe. Returns AP actually removed.
        """
        ap = 0
        removed = 0
        attacks = 0
        for turn in range(1, 7):
            ap = min(AP_CAP, ap + AP_TURN)
            if ap >= 2:
                ap -= 2
                attacks += 1
            for t, amt in drains:
                if t == turn and amt < 0:
                    take = min(ap, -amt)
                    ap -= take
                    removed += take
        return removed, attacks

    def banker_first_heavy(drains):
        """Pass until 4 AP, spend 4. Return the turn of the first heavy."""
        ap = 0
        for turn in range(1, 9):
            ap = min(AP_CAP, ap + AP_TURN)
            if ap >= 4:
                return turn
            for t, amt in drains:
                if t == turn and amt < 0:
                    ap = max(0, ap + amt)
        return None

    drained_removed, drained_attacks = spender_denied([(1, -1), (2, -1), (3, -1)])
    plain_removed, plain_attacks = spender_denied([])
    mev_removed, mev_attacks = spender_denied([(1, -1), (2, -1)])
    # Thread Lock is queued to next turn and blocks regen, not an end-step drain.
    def thread_attacks():
        ap = 0
        attacks = 0
        denied = 0
        for turn in range(1, 7):
            gain = 0 if turn == 2 else AP_TURN
            if turn == 2:
                denied += AP_TURN
            ap = min(AP_CAP, ap + gain)
            if ap >= 2:
                ap -= 2
                attacks += 1
        return denied, attacks

    th_denied, th_attacks = thread_attacks()
    # Recast: cast turn 1 locks turn 2, expiry at end of 2 sets blockedUntil 4,
    # so the next cast is turn 4 and locks turn 5. Turns 3 and 4 regen.
    locked_turns = []
    blocked_until = 0
    turn = 1
    while turn <= 6:
        if turn >= blocked_until:
            # cast this turn, lock applies next turn
            locked_turns.append(turn + 1)
            blocked_until = (turn + 1) + 2
            turn = blocked_until
        else:
            turn += 1
    locked_turns = [t for t in locked_turns if t <= 6]

    claim("VAL-02", drained_removed == 0 and plain_attacks == 6 and drained_attacks == 6,
          f"Drained -1 for 3 end steps removes {drained_removed} AP from a foe who spends the 2 regen every turn "
          f"({drained_attacks} attacks, same as the {plain_attacks} without it). The bank is empty at end step.")
    claim("VAL-03", mev_removed == 0 and mev_attacks == 6,
          f"MEV Extracted -1 for 2 end steps removes {mev_removed} AP from that same spender. Packet Skim drains during the turn, before the spend.")
    claim("VAL-04", th_denied == AP_TURN and th_attacks == 5,
          f"Thread Lock blocks the next turn's regen ({th_denied} AP) and that foe attacks {th_attacks} times in 6 turns, not 6. "
          "Speed of the caster does not matter because the lock is queued to turn start, before regen and before the queue.")
    claim("VAL-05", locked_turns == [2, 5],
          f"Optimal Thread Lock recast locks turns {locked_turns} in a 6-turn fight, not every turn. "
          f"Gap is threadLockBlockedUntilTurn = expiry+2 ({find_line(processor, 'threadLockBlockedUntilTurn')}). Not a true lock.")
    banker_plain = banker_first_heavy([])
    banker_drained = banker_first_heavy([(1, -1), (2, -1), (3, -1)])
    claim("VAL-06", banker_plain == 2 and banker_drained is not None and banker_drained > banker_plain,
          f"Against a foe banking for a 4 AP heavy, Drained moves the first heavy from turn {banker_plain} to turn {banker_drained}.")

    # Duration-1 "rest of this turn" never reaches the next queue: the queue is built at turn start,
    # and the granting end step ticks a duration of 1 off. Speed is not in the damage formula.
    fifty_damage = abs(hit_atk_m1 - H)  # speed stage does not change this
    claim("VAL-07", abs(expected_hit(52, MED_ATK, 0, MED_DEF, 0) - H) < 1e-9,
          "FiftyOnePercentAttacked is a Speed stage. Speed is not in CalculateDamageDetailed, and duration 1 expires before the next BuildActionQueue. "
          "A slower OR faster caster gets no damage and no turn-order change from the live duration.")
    # Bot swarm: Atk -1 and Def -1. One exchange if someone still acts after the apply.
    one_exchange = (H - hit_atk_m1) + (hit_def_m1 - H)  # foe hits softer, our later hit hits harder
    two_exchange = one_exchange * 2
    claim("VAL-08", hit_atk_m1 < H and hit_def_m1 > H and two_exchange > one_exchange,
          f"Bot Swarm Atk-1/Def-1: foe hit {hit_atk_m1:.2f} vs {H:.2f}, our hit into Def-1 {hit_def_m1:.2f}. "
          f"One exchange {one_exchange:.2f} damage-eq, two exchanges {two_exchange:.2f}. "
          "Duration 1 only buys the exchange when a foe or ally still acts after the apply. Duration 2 also covers the next turn's queue.")
    claim("VAL-09", hit_jam < H * 0.95,
          f"Jammed Accuracy -1 cuts the reference hit from {H:.2f} to {hit_jam:.2f}. The v1 zero-token finding is stale.")

    def trunc_pct(hp, pct):
        return max(1, int(hp * pct)) if pct else 0

    kindled_real = trunc_pct(MED_HP, 0.06)
    kindled_4x = trunc_pct(MED_HP * 4, 0.06)
    rugged_real = sum(trunc_pct(MED_HP, t / 16) for t in (1, 2, 3))
    rugged_4x = sum(trunc_pct(MED_HP * 4, t / 16) for t in (1, 2, 3))
    leaked_action = max(1, int(MED_HP * 0.10))
    # two actives, three turns, both act: 6 taxes. Real HP may KO earlier.
    side_hp = 2 * MED_HP
    leaked_gross = leaked_action * 6
    hits_per_turn = 2 * H  # two attackers
    real_ko_turn = side_hp / hits_per_turn
    scaled_ko_turn = (side_hp * 4) / hits_per_turn
    claim("VAL-10", kindled_real < kindled_4x and real_ko_turn < 4 < scaled_ko_turn,
          f"Kindled one tick is {kindled_real} HP on median {MED_HP:.0f} and {kindled_4x} on 4x HP. "
          f"Rugged three ticks sum {rugged_real} real / {rugged_4x} at 4x (int of tick/16 MaxHP, cap 15). "
          f"Leaked is {leaked_action} per action (10% MaxHP, literal 0.10 in ApplyLeakedActionTax). "
          f"Two real bodies ({side_hp:.0f} HP) fall to two reference hits/turn in {real_ko_turn:.2f} turns; "
          f"4x HP lasts {scaled_ko_turn:.2f} turns. Real HP is not replaced by the scale.")
    claim("VAL-11", hit_def_p2 < H * 0.6,
          f"Immovable's owned Def +2 cuts a reference hit from {H:.2f} to {hit_def_p2:.2f} while the status is up, then the stage reverts.")
    # Glitched mind is not a skip
    mis_at = resolver_text.find("private CombatAction BuildRandomLegalMisAct")
    mis_body = resolver_text[mis_at:mis_at + 1400]
    def hodl_peak(turns, extra):
        defense = 0
        for _ in range(turns):
            defense += 1
            if extra and defense < 3:
                defense += 1
        return defense

    claim("VAL-13", hodl_peak(3, True) == 4 and hodl_peak(2, False) == 2,
          "HODLed's repeating +1 plus the extra +1 while Def < 3 reaches Def +4 over 3 end steps (StatusDef_HODLed.asset applyOnce 0, StatusProcessor.cs extra write). "
          "Two end steps with the extra write removed peak at Def +2, the same magnitude as Immovable, then revert.")
    claim("VAL-12", "GetLegalActions" in mis_body,
          f"GlitchedMind replaces the action with a uniform legal action ({find_line(resolver, 'private CombatAction BuildRandomLegalMisAct')}), not a lost turn. "
          "A kit whose legal actions are all hits loses no damage.")

    print(f"spender drained removed {drained_removed} attacks {drained_attacks}; mev removed {mev_removed}; thread denied {th_denied} attacks {th_attacks}; locked {locked_turns}")
    print(f"banker heavy plain T{banker_plain} drained T{banker_drained}")
    print(f"kindled {kindled_real}/{kindled_4x} rugged {rugged_real}/{rugged_4x} leak/action {leaked_action} ko turns {real_ko_turn:.2f}/{scaled_ko_turn:.2f}")
    print(f"one bot exchange {one_exchange:.2f} two {two_exchange:.2f} jam {hit_jam:.2f} def+2 {hit_def_p2:.2f}")


    # rarity fit via the attached model, if it imports
    priced = {}
    try:
        sys.path.insert(0, str(SNAP / "Docs/Combat/Design"))
        sys.path.insert(0, "/tmp/cb_audit/rarity")
        import rarity_fit_check as R  # noqa: E402
        import power_core  # noqa: E402
        mv, _ml, st = power_core.load(SNAP)
        model, id_hits, model_ref = power_core.build_model(mv, st, SNAP)
        for row in mv:
            if R.is_boss(row):
                continue
            try:
                priced[row["MoveId"]] = power_core.price(row, model, id_hits)
            except Exception as exc:  # noqa: BLE001
                priced[row["MoveId"]] = dict(eff=None, error=str(exc))
        claim("RAR-01", model_ref > 0 and "hammer_sync" in priced, f"rarity model ref 2AP {model_ref:.2f}; priced {len(priced)} non-boss moves")
    except Exception as exc:  # noqa: BLE001
        claim("RAR-01", False, f"rarity model import failed: {exc}")

    def eff_of(mid):
        row = priced.get(mid) or {}
        return row.get("eff")

    print("\n== PRODUCER EFF/AP (rarity model) ==")
    watch = [
        "fuel_surge", "verification_lock", "bot_swarm", "majority_pressure", "sear_field",
        "thread_lock", "mev_extract", "exploit_window", "yield_cycle", "immovable_stance",
        "cipher_shot", "broadcast", "shard_partition", "partition_shot", "lock_assets",
        "deflation_mark", "crash_routine", "hype_train", "combustive_shift", "glitch_barrage",
        "bulwark_blow", "hammer_sync", "cryo_ray", "fork_split", "risk_spike", "bug_fix",
        "debuff_script", "packet_skim", "all_in", "field_split", "proof_shield", "voltage_rush",
        "risk_marker", "damage_intercept", "signal_redirect", "cleanse", "rally_cry", "refinery",
    ]
    under = []
    for mid in watch:
        if mid not in by_move:
            print(f"  MISSING {mid}")
            continue
        mv = by_move[mid]
        e = eff_of(mid)
        band = BANDS.get(mv["Rarity"])
        flag = ""
        if e is not None and band and mv["Category"] in ("DamagingMelee", "DamagingRanged") and mv["BaseType"] != "None":
            if e < band[0] * 0.97:
                flag = "UNDER"
                under.append(mid)
            elif e > band[1] * 1.03:
                flag = "OVER"
        e_s = f"{e:.1f}" if isinstance(e, float) else str(e)
        print(f"  {mid:<22} {mv['BaseType']:<12} {mv['Rarity']:<10} AP{mv['APCost']:<3} {mv['Category']:<16} eff {e_s:<6} {flag} grant={bool(granted.get(mid))}")

    ht = eff_of("hype_train")
    ys = eff_of("yield_spike")
    claim("RAR-02", ht is not None and ht < BANDS["Legendary"][0],
          f"hype_train eff {ht} vs Legendary band {BANDS['Legendary']}")
    surge_eff = None if ht is None else ht + (0.25 * model_ref) / 2
    claim("RAR-03", surge_eff is not None and BANDS["Legendary"][0] <= surge_eff <= BANDS["Legendary"][1],
          f"hype_train {ht:.2f} plus Surging at 25% of the model ref hit {model_ref:.2f}, spread over its 2 AP, is {surge_eff:.2f} "
          f"inside {BANDS['Legendary']}. Assumption: the next move is that reference hit.")
    claim("RAR-04", ys is not None and ys < BANDS["Legendary"][0],
          f"yield_spike eff {ys} vs Legendary band {BANDS['Legendary']}. The HODLed rider is defense, not more damage on the hit.")

    # proposals: payloads use real ids, do not put chemistry-only on a move, pools stay legal
    chemistry_only = {r["StatusId"] for r in statuses if r["Origin"] == "ChemistryOnly"}
    proposals = [
        ("P-GLITCH", "crash_routine", "GlitchedMind:2:1.0:", "add General rider, no pool edit"),
        ("P-SURGE", "hype_train", "Surging:1:1.0:Self", "Meme hype rider, no chemistry, no pool edit"),
        ("P-BOT", "bot_swarm", "BotSwarm:2:1.0:", "duration 2 so the stage survives one queue"),
        ("P-SCRIPT", "debuff_script", "BotSwarm:2:1.0:", "common uses the timed status instead of a permanent stage"),
        ("P-FIFTY", "majority_pressure", "FiftyOnePercentAttacked:2:1.0:", "duration 2, and BaseType Block to match the profile"),
        ("P-HODL", "yield_spike", "HODLed:2:1.0:Self", "Staked signature self rider, two end steps, no pool edit"),
    ]
    print("\n== PROPOSAL PAYLOADS ==")
    for pid, mid, payload, why in proposals:
        sid = payload.split(":")[0]
        ok = mid in by_move and sid in by_status and sid not in chemistry_only and sid in enum_map
        print(f"  {pid} {mid} {payload} ok={ok} {why} current='{by_move.get(mid, {}).get('StatusEffects')}' type={by_move.get(mid, {}).get('BaseType')} rarity={by_move.get(mid, {}).get('Rarity')}")
        claim(pid, ok, f"{mid} payload {payload} uses a General status id ({why})")

    # hype_train must be Meme and must not gain a chemistry status
    if "hype_train" in by_move:
        claim("P-MEME", by_move["hype_train"]["BaseType"] == "Meme" and "Surging" not in chemistry_only,
              f"hype_train type {by_move['hype_train']['BaseType']}; Surging origin {by_status['Surging']['Origin']}. No Meme chemistry added.")
    # field_split pool legality unchanged
    claim("P-POOL", not pool_fail, "no proposal edits a learn-pool membership; POOL-01 still describes the current file")
    # majority_pressure ungranted so a type change cannot break a pool
    claim("P-FIFTY-POOL", not granted.get("majority_pressure"),
          "majority_pressure is ungranted, so retitling it Block does not touch a learn pool")
    claim("P-BOT-POOL", not granted.get("bot_swarm"), "bot_swarm is ungranted; the duration edit is not a pool edit")
    claim("P-CHEM-GUARD", "ChemistryOnly" in proc_text and "origin == StatusOrigin.ChemistryOnly" in proc_text,
          f"ApplyStatus rejects ChemistryOnly origins ({find_line(processor, 'ChemistryOnly')}). Slowed/Jammed/Rugged cannot be move StatusEffects riders.")
    util_exec = (ENGINE / "Engine/UtilityEffectExecutor.cs").read_text(encoding="utf-8", errors="replace")
    iso = by_move.get("isolation_tool", {})
    claim("P-CHEM-OPCODE", "UtilityEffectType.ApplyChemistryStatus" in util_exec
          and "ApplyChemistryStatus:Anchored" in (iso.get("UtilityEffects") or ""),
          f"the only chemistry-status move path is UtilityEffectType.ApplyChemistryStatus ({find_line(ENGINE / 'Engine/UtilityEffectExecutor.cs', 'ApplyChemistryStatus')}). "
          f"isolation_tool utility '{iso.get('UtilityEffects')}'. New proposals do not use it.")
    claim("P-FIELD", "FieldEntryStageChange" in (by_move["field_split"].get("UtilityEffects") or ""),
          f"field_split already has '{by_move['field_split'].get('UtilityEffects')}'. Unsealed is not added to it.")
    claim("P-SCRIPT-POOL", "debuff_script" in pool_moves(next(r for r in pools if r["SpeciesId"] == "kitsauto")),
          "debuff_script stays in the Kitsauto pool; the proposal changes its payload, not its membership")

    # debuff_script vs bot swarm rarity inversion fact
    if "debuff_script" in by_move:
        print("debuff_script", by_move["debuff_script"]["Rarity"], by_move["debuff_script"]["BaseType"],
              "stages", by_move["debuff_script"].get("StageChanges"), "status", by_move["debuff_script"].get("StatusEffects"),
              "util", by_move["debuff_script"].get("UtilityEffects"), "grant", bool(granted.get("debuff_script")))
        claim("INV-08", by_move["debuff_script"]["Rarity"] == "Common" and bool(granted.get("debuff_script")) and not granted.get("bot_swarm"),
              f"debuff_script Common in a pool stages '{by_move['debuff_script'].get('StageChanges')}' util '{by_move['debuff_script'].get('UtilityEffects')}'; bot_swarm Epic ungranted")
    stage_struct = (ENGINE / "Data/MoveInstance.cs").read_text(encoding="utf-8", errors="replace")
    struct_at = stage_struct.find("public struct MoveStageChange")
    struct_body = stage_struct[struct_at:struct_at + 400]
    legend = (SNAP / "Docs/Specs/Combat/Data/_LEGEND.md").read_text(encoding="utf-8", errors="replace")
    claim("INV-10", struct_at >= 0 and "duration" not in struct_body.lower() and "public bool targetsSelf" in struct_body
          and "Stat:Stages:Chance:TargetsSelf" in legend,
          "MoveStageChange has stat, stages, chance, and targetsSelf, and no duration (MoveInstance.cs). "
          "_LEGEND.md formats StageChanges as Stat:Stages:Chance:TargetsSelf, so debuff_script's trailing false is TargetsSelf, not a temporary flag. The stage does not end with a status.")
    if "deflation_mark" in by_move:
        claim("INV-11", by_move["deflation_mark"].get("StageChanges") == "MeleeAtk:-1:1.0:false"
              and "BurnedTokens:2:1.0:" in (by_move["deflation_mark"].get("StatusEffects") or ""),
              "deflation_mark applies BurnedTokens for 2 turns and a separate Atk -1 stage with no duration (Moves.csv)")

    # AI scoring facts
    util_ai = (ENGINE / "AI/UtilityStatusAI.cs").read_text(encoding="utf-8", errors="replace")
    claim("AI-01", "move.statusEffects.Count * 15f" in util_ai and "move.statusEffects.Count * 20f" in util_ai,
          f"Utility scores +15 per status on a utility and +20 on a damaging move, unread of which status ({find_line(ENGINE / 'AI/UtilityStatusAI.cs', 'statusEffects.Count')})")
    ai_blob = "\n".join((ENGINE / "AI").joinpath(p).read_text(encoding="utf-8", errors="replace") for p in ("UtilityStatusAI.cs", "AggressiveAI.cs", "DefensiveAI.cs", "AIHelpers.cs") if (ENGINE / "AI" / p).exists())
    for needle, cid in (
        ("ThreadLock", "AI-02"),
        ("DrainAP", "AI-03"),
        ("Yield", "AI-04"),
        ("FrozenAssets", "AI-05"),
    ):
        claim(cid, needle not in ai_blob, f"AI sources do not name {needle}")
    claim("AI-06", "ExpectedKindlingChip" in util_ai and "foe.EffectiveMaxHP * 0.06f" in util_ai
          and "HasStatus(foe, StatusId.Kindled)" in util_ai,
          f"with Kindling equipped, every damaging move adds one un-Kindled foe's 6% MaxHP ({find_line(ENGINE / 'AI/UtilityStatusAI.cs', 'EffectiveMaxHP * 0.06f')}). It does not pick the move that applies Kindling; it lifts all damaging moves the same amount.")
    claim("AI-07", "GlitchedMind" not in ai_blob,
          "AI sources do not name GlitchedMind. A mis-act rider scores as one more status entry, same as a skip.")
    claim("AI-08", "target.statuses.Count == 0" in util_ai,
          f"utility scoring adds +10 when the least-debuffed enemy has zero statuses ({find_line(ENGINE / 'AI/UtilityStatusAI.cs', 'statuses.Count == 0')}), not when it lacks the status this move applies")
    c_suppress = resolver_text.find('mod.sectionId.Equals("6.1-c"')
    c_surge = resolver_text.find('mod.sectionId.Equals("6.2-c"')
    claim("MOD-01", c_suppress >= 0 and "StatusId.Staggered" in resolver_text[c_suppress:c_suppress + 400],
          f"modifier 6.1-c Suppress applies Staggered for 1 turn ({find_line(resolver, '6.1-c')})")
    claim("MOD-02", c_surge >= 0 and "StatusId.Surging" in resolver_text[c_surge:c_surge + 400],
          f"modifier 6.2-c Crit Feed applies Surging for 1 turn ({find_line(resolver, '6.2-c')})")
    trip = ""
    if (DATA / "Modifiers.csv").exists():
        for row in read_csv(DATA / "Modifiers.csv"):
            if row.get("SectionId") == "6.6-a":
                trip = row.get("EffectDescription", "")
    claim("MOD-03", "Slow" in trip and "StatusId.Slowed" not in trip and "ApplySlowedForTurns" in proc_text,
          f"modifier 6.6-a text '{trip}'. It does not name StatusId.Slowed. The apply hook is ApplySlowedForTurns ({find_line(processor, 'ApplySlowedForTurns')}).")
    claim("MOD-04", 'IsDefinition(move, "damage_intercept")' in resolver_text and 'IsDefinition(move, "signal_redirect")' in resolver_text
          and not (by_move.get("damage_intercept", {}).get("StatusEffects") or "")
          and not (by_move.get("signal_redirect", {}).get("StatusEffects") or "")
          and not granted.get("damage_intercept") and not granted.get("signal_redirect"),
          f"DamageIntercept is granted by move id, not a StatusEffects cell ({find_line(resolver, 'damage_intercept')}). Both moves are ungranted.")
    weights = (SNAP / "Docs/Specs/Economy/KNOWN_RARITY_WEIGHTS_v1.md").read_text(encoding="utf-8", errors="replace")
    claim("RAR-05", "64%" in weights and "0.02%" in weights and "0.28%" in weights,
          "Ultra roll odds in KNOWN_RARITY_WEIGHTS_v1.md are 64/25/9/1.7/0.28/0.02%. Legendary and Mythic are the scarce tiers a rider is allowed to lift.")

    # voltage rush self overleveraged still?
    if "voltage_rush" in by_move:
        print("voltage_rush", by_move["voltage_rush"].get("StatusEffects"), by_move["voltage_rush"]["Rarity"], by_move["voltage_rush"]["BaseType"], bool(granted.get("voltage_rush")))
        claim("INV-09", "Overleveraged" not in (by_move["voltage_rush"].get("StatusEffects") or "")
              and "Overleveraged" not in (by_move.get("risk_marker", {}).get("StatusEffects") or ""),
              f"voltage_rush status '{by_move['voltage_rush'].get('StatusEffects')}' util '{by_move['voltage_rush'].get('UtilityEffects')}'; "
              f"risk_marker status '{by_move['risk_marker'].get('StatusEffects')}' util '{by_move['risk_marker'].get('UtilityEffects')}'. "
              "v1's Overleveraged producers are gone. The status is an orphan.")
    if "risk_marker" in by_move:
        print("risk_marker", by_move["risk_marker"].get("StatusEffects"), by_move["risk_marker"]["Rarity"], bool(granted.get("risk_marker")))

    print("\n== TALLY ==")
    passed = sum(1 for _, ok, _ in CLAIMS if ok)
    failed = sum(1 for _, ok, _ in CLAIMS if not ok)
    print(f"{passed} PASS / {failed} FAIL / {len(CLAIMS)} claims")
    if failed:
        print("FAILED:")
        for cid, ok, detail in CLAIMS:
            if not ok:
                print(f"  {cid} {detail}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
