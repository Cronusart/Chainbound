#!/usr/bin/env python3
"""Re-check PASSIVES_AND_STATUSES_V4 claims against the snapshot.

Usage:
  python3 passives_statuses_v4_check.py            # PASS/FAIL, tally
  python3 passives_statuses_v4_check.py --emit     # fact lines the analysis must contain

Every current-code claim is a check() line. Sim lines are recomputed by
passives_statuses_v4_sim.py and must appear verbatim in the analysis.
"""

from __future__ import annotations

import csv
import os
import re
import sys

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap")
DOC = os.environ.get(
    "CB_DOC", "/opt/cursor/artifacts/PASSIVES_AND_STATUSES_V4_ANALYSIS.md"
)
SIM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "passives_statuses_v4_sim.py")

CLAIMS = []


def check(cid: str, ok: bool, detail: str) -> None:
    CLAIMS.append((cid, bool(ok), detail))


def read(rel: str) -> str:
    path = os.path.join(SNAP, rel)
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def lines(rel: str) -> list[str]:
    return read(rel).splitlines()


def find_line(rel: str, needle: str) -> int:
    for i, line in enumerate(lines(rel), 1):
        if needle in line:
            return i
    return 0


def csv_rows(rel: str) -> list[dict]:
    out = []
    with open(os.path.join(SNAP, rel), newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = next(iter(row))
            if not row.get(key) or str(row[key]).startswith("#"):
                continue
            out.append(row)
    return out


def species_assets() -> dict:
    root = os.path.join(SNAP, "Assets/Data/Combat/ChainlingSpecies")
    out = {}
    for name in os.listdir(root):
        if not name.endswith(".asset"):
            continue
        text = open(os.path.join(root, name), encoding="utf-8").read()

        def grab(key, default=None):
            m = re.search(rf"^\s*{key}: (.+)$", text, re.M)
            if not m:
                return default
            return m.group(1).strip()

        sid = grab("speciesId")
        if not sid:
            continue
        out[sid] = {
            "file": name,
            "hp": int(grab("baseMaxHP", "0")),
            "type": int(grab("primaryType", "0")),
            "rarity": int(grab("rarity", "-1")),
        }
    return out


def main() -> int:
    emit = "--emit" in sys.argv
    moves = csv_rows("Docs/Specs/Combat/Data/Moves.csv")
    statuses = csv_rows("Docs/Specs/Combat/Data/Statuses.csv")
    pools = []
    with open(os.path.join(SNAP, "Docs/Specs/Combat/Data/SpeciesMovePools.csv"), newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            sid = (row.get("SpeciesId") or "").strip()
            if sid and not sid.startswith("#"):
                pools.append(row)

    by_id = {m["MoveId"]: m for m in moves}
    passives = [m for m in moves if m["Category"] == "Passive"]
    pooled = {}
    for row in pools:
        ids = []
        for col in ("LearnableMoves", "ExclusiveMoves", "FlagshipMove", "InitialMoves"):
            for part in (row.get(col) or "").split("|"):
                part = part.strip()
                if part:
                    ids.append(part)
        pooled[row["SpeciesId"]] = ids
    in_some_pool = {mid for ids in pooled.values() for mid in ids}

    passive_ids = [m["MoveId"] for m in passives]
    pooled_passives = sorted(pid for pid in passive_ids if pid in in_some_pool)
    no_passive_species = sorted(
        sid for sid, ids in pooled.items()
        if sid not in ("ghost", "cofi_lootwak") and not any(by_id.get(i, {}).get("Category") == "Passive" for i in ids)
    )

    status_enum = read("Assets/Scripts/Combat/Runtime/Data/StatusId.cs")
    enum_ids = re.findall(r"^\s+([A-Za-z0-9]+)\s+=\s+(\d+)", status_enum, re.M)
    enum_names = [n for n, _ in enum_ids if n != "None"]
    csv_names = [s["StatusId"] for s in statuses]
    assets = [
        n[len("StatusDef_"):-len(".asset")]
        for n in os.listdir(os.path.join(SNAP, "Assets/Data/Combat/StatusDef"))
        if n.startswith("StatusDef_") and n.endswith(".asset")
    ]

    sig_src = read("Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs")
    sig_block = sig_src.split("public static bool TryGetSignature", 1)[1].split("private static ChemistryOutput Output", 1)[0]
    sig_statuses = re.findall(r"StatusId\.([A-Za-z0-9]+)", sig_block)
    matrix = read("Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset")
    cell_status = [int(x) for x in re.findall(r"statusId: (\d+)", matrix)]
    backlash_n = sum(1 for s in cell_status if s == 118)

    resolver = read("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs")
    eot = resolver.split("private void ProcessEndOfTurnForTeam", 1)[1].split("private void TickBenchedRecharge", 1)[0]
    eot_passive = eot.find("PassiveTriggerPoint.EndOfTurn")
    eot_status = eot.find("ProcessEndOfTurn(")
    onmiss = resolver.split("CheckPassiveTriggers(attacker", 1)[1][:500]

    species = species_assets()
    playable_hp = sorted(sp["hp"] for sid, sp in species.items() if sp["hp"] > 0 and sid != "cofi_lootwak")

    # Producers
    producers = {name: [] for name in csv_names}
    for m in moves:
        for part in (m.get("StatusEffects") or "").split("|"):
            if not part.strip():
                continue
            sid = part.split(":")[0].strip()
            if sid in producers:
                producers[sid].append(m["MoveId"])
    if any(m["MoveId"] == "kindling" for m in passives):
        producers.setdefault("Kindled", []).append("kindling")
    for m in moves:
        if int(float(m.get("RechargeTurns") or 0)) > 0 and m["Category"] != "Passive":
            producers.setdefault("Recharging", []).append(m["MoveId"])

    runtime_engine = ""
    engine_root = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Engine")
    for dirpath, _, files in os.walk(os.path.join(SNAP, "Assets/Scripts/Combat/Runtime")):
        for fn in files:
            if fn.endswith(".cs") and fn != "StatusId.cs":
                runtime_engine += open(os.path.join(dirpath, fn), encoding="utf-8", errors="replace").read() + "\n"

    def consumer_count(name: str) -> int:
        return len(re.findall(rf"StatusId\.{name}\b", runtime_engine))

    signature_set = set(sig_statuses)
    deprecated = []
    operational = []
    ungranted = []
    dead = []
    for row in statuses:
        name = row["StatusId"]
        display = row["DisplayName"]
        prod = list(producers.get(name, []))
        pooled_prod = [p for p in prod if p in in_some_pool or p == "kindling"]
        is_dep = "Deprecated" in display or "no producer" in (row.get("EffectSummary") or "").lower()
        if is_dep:
            deprecated.append(name)
        elif name in signature_set or name == "Recharging" or pooled_prod:
            operational.append(name)
        elif prod:
            ungranted.append(name)
        else:
            dead.append(name)

    enum_only = sorted(set(enum_names) - set(csv_names))
    csv_only = sorted(set(csv_names) - set(enum_names))

    # ---- claims ----
    check("PV4-PASSIVE-N", len(passives) == 30, f"passive rows {len(passives)}")
    check("PV4-PASSIVE-POOLED", pooled_passives == [
        "immutable_ledger", "kindling", "parallel_passive", "patience_passive",
        "status_resistance", "streamlined_flow", "uplink",
    ], "pooled " + ",".join(pooled_passives))
    check("PV4-NO-PASSIVE-SPECIES", len(no_passive_species) == 11, "playable without a passive " + ",".join(no_passive_species))
    cofi_ids = pooled.get("cofi_lootwak", [])
    check("PV4-COFI-NO-PASSIVE", not any(by_id.get(i, {}).get("Category") == "Passive" for i in cofi_ids),
          "boss Cofi also has no passive")
    check("PV4-INTERCEPT", find_line("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
                                     'IsDefinition(move, "damage_intercept")') > 0
          and "damage_intercept" not in in_some_pool and "signal_redirect" not in in_some_pool,
          "Damage Intercept is applied by move id and neither move is pooled")
    check("PV4-LOWAP", "APAtMost:1" in by_id["low_ap_surge"]["ResolveConditions"]
          and "APAtMost:1" in by_id["low_ap_burst"]["ResolveConditions"], "both gates still APAtMost:1")
    check("PV4-LOWAP-TEXT", "Speed +3" in by_id["low_ap_burst"]["Description"], "burst still Speed +3")
    check("PV4-ONMISS-BOTH", "PassiveTriggerPoint.OnMiss" in onmiss and onmiss.count("OnMiss") >= 1
          and find_line("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
                        "CheckPassiveTriggers(target, state.currentTurn, PassiveTriggerPoint.OnMiss") > 0,
          "both sides of a miss")
    trig = resolver.split("private bool TriggerPassiveMove", 1)[1].split("private void CheckPassiveTriggers", 1)[0]
    stage_loop = trig.split("move.stageChanges", 1)[1].split("move.statusEffects", 1)[0]
    check("PV4-CIPHER-SKIP", "SetStage(" in stage_loop and "BuffGate" not in stage_loop,
          "passive stageChanges skip BuffGate")
    check("PV4-BOT-STAT", "RandomStageChange" in by_id["automated_pressure"]["UtilityEffects"],
          "automated pressure is a random stat drop")
    check("PV4-KINDLE-TEXT", "6%" in by_id["kindling"]["Description"] and "Burn" in by_id["kindling"]["Description"]
          and "Kindled" not in by_id["kindling"]["Description"], "kindling card says Burn 6%")
    check("PV4-MEME-TEXT", "lose 1 AP" not in by_id["meme_momentum"]["Description"].lower()
          and "miss" in by_id["meme_momentum"]["Description"].lower(), "meme momentum still omits the AP drain")
    check("PV4-FLOW-TEXT", "minimum" not in by_id["streamlined_flow"]["Description"].lower(),
          "streamlined flow card omits the floor of 1")
    check("PV4-FIREWALL-NAME", by_id["firewall_passive"]["DisplayName"] == "Firewall Passive", "display name unchanged")
    check("PV4-PATIENCE-CAP", ":6:" in by_id["patience_passive"]["UtilityEffects"], "patience cap token still 6")
    check("PV4-CRIT-TRIGGER", by_id["on_crit_bonus"]["TriggerCondition"] == "None"
          and not (by_id["on_crit_bonus"].get("UtilityEffects") or "").strip(), "on crit still an id branch")
    check("PV4-GECKO", by_id["gecko_guard"]["RechargeTurns"] == "999" and "gecko_guard" not in in_some_pool,
          "gecko guard recharge 999 and unpooled")
    check("PV4-MEME-UNPOOLED", "double_or_nothing" not in in_some_pool and "meme_momentum" not in in_some_pool,
          "meme passives unpooled")
    check("PV4-FEE-UNPOOLED", "fee_collector" not in in_some_pool, "fee collector unpooled")
    check("PV4-ORDER-EOT", 0 <= eot_passive < eot_status, f"passive at {eot_passive} status at {eot_status} in the method")
    bench = find_line("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", "TickBenchedRecharge(team, turn);")
    check("PV4-ORDER-BENCH", bench > 0, f"bench recharge call CombatResolver.cs:{bench}")
    check("PV4-ORDER-BENCH-SKIP", "chainling.isActive" in resolver.split("void TickBenchedRecharge", 1)[1][:600],
          "bench tick skips the active fighter")

    check("PV4-SIG-LIVE", "SignatureChemistryRules.TryGetSignature(attacker, out output);" in sig_src,
          "3-arg TryGetReaction replaces the cell with the signature")
    check("PV4-SIG-N", len(sig_statuses) == 13, "signature cases " + ",".join(sig_statuses))
    check("PV4-SIG-MEME", "default:" in sig_block and "return false" in sig_block, "Meme and unknown return false")
    check("PV4-BACKLASH", backlash_n == 2 and "ChemistryRuleException.Retired" in sig_src, f"backlash cells {backlash_n}")
    check("PV4-MATRIX-N", len(cell_status) == 57, f"matrix cells {len(cell_status)}")
    check("PV4-NO-MODE", "chemistryOutputMode" not in read("Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs"),
          "legacy chemistry mode field is gone")
    check("PV4-PRIME-OFF", "enableChainMarks = false" in read("Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs"),
          "Prime/Surge default off")
    check("PV4-HP-LIVE", species["keyper"]["hp"] == 102 and species["blockwyrm"]["hp"] == 168,
          f"keyper {species['keyper']['hp']} blockwyrm {species['blockwyrm']['hp']}")
    check("PV4-NO-TAP-MOVES", "ember_tap" not in by_id and "node_tap" not in by_id, "cost-curve tap moves absent")
    check("PV4-WALL-60", "60%" in by_id["blockade"]["Description"] and "BlockWindow:60%" in by_id["blockade"]["UtilityEffects"],
          "blockade still 60%")
    check("PV4-AP2", "AP_PER_TURN = 2" in read("Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs"), "regen still +2")

    check("PV4-HODL-PROD", "HODLed" in (by_id["yield_spike"].get("StatusEffects") or "")
          and "yield_spike" in pooled.get("hopoch", []), "Hopoch signature grants HODLed")
    check("PV4-DEBUFF-OUT", "debuff_script" not in in_some_pool
          and "MeleeAtk:-1" in (by_id["debuff_script"].get("StageChanges") or ""),
          "debuff_script still a permanent stage and not in a pool")
    check("PV4-BOTSWARM-1", "BotSwarm:1" in (by_id["bot_swarm"].get("StatusEffects") or "")
          and "bot_swarm" not in in_some_pool, "bot swarm duration 1 and unpooled")
    check("PV4-HYPE-EMPTY", not (by_id["hype_train"].get("StatusEffects") or "").strip(), "hype train has no status")
    check("PV4-GLITCH-PROD", "GlitchedMind" in (by_id["crash_routine"].get("StatusEffects") or "")
          and "crash_routine" not in in_some_pool, "crash routine applies Glitched Mind and is unpooled")
    check("PV4-BURN-HEAL", "healBurnedTokensApplier" in read("Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs"),
          "Burned Tokens heals the applier of Burn and Kindled")
    swap = resolver.split("ResolveSwap", 1)[1][:2500]
    check("PV4-IMMOVABLE-SWAP", "FrozenAssets" in read("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs")
          and "StatusId.Immovable" not in swap, "swap block is Frozen Assets, not Immovable")
    check("PV4-IMMOVABLE-TEXT", by_id["immovable_stance"]["Description"].startswith("Melee Def +2"),
          "card says the Def, not swap immunity")
    check("PV4-DRAINED-CUT", "IsTurnStartRegenCut" in read("Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs")
          and "SIGNATURE_DRAINED_REGEN_CUT = 1" in read("Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs"),
          "Drained cuts regen by 1")
    check("PV4-THREAD-GAP", "threadLockBlockedUntilTurn = turn + 2" in read("Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs"),
          "Thread Lock still leaves a turn between locks")
    check("PV4-BURN-6", "SIGNATURE_BURN_TIER_ONE_PERCENT = 0.06f" in read("Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs"),
          "signature burn is 6% then 12%")
    check("PV4-STATUS-N", len(statuses) == 61, f"status csv rows {len(statuses)}")
    check("PV4-ENUM-ONLY", len(enum_only) == 7, "enum only " + ",".join(enum_only))
    check("PV4-CSV-ONLY", csv_only == [], "csv ids missing from the enum: " + ",".join(csv_only))

    ai = read("Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs")
    check("PV4-AI-KINDLE", 'HasEquippedPassive(actor, "kindling")' in ai, "utility AI scores Kindling")
    check("PV4-AI-UPLINK", 'HasEquippedPassive(actor, "uplink")' in ai, "utility AI scores Uplink")
    ai_all = ""
    for fn in os.listdir(os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/AI")):
        if fn.endswith(".cs"):
            ai_all += open(os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/AI", fn), encoding="utf-8").read()
    check("PV4-AI-NO-CLEANSE", "Cleanse" not in ai_all and "patience_passive" not in ai_all
          and "immutable_ledger" not in ai_all, "AI does not name cleanse, Patience, or Ledger")
    check("PV4-AI-ANCHOR", "StatusId.Anchored" in read("Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs")
          and "StatusId.Splinter" in read("Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs"),
          "targeting knows Anchored and Splinter")
    check("PV4-AI-ESTIMATE", "no chemistry" in read("Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs"),
          "EstimateDamage ignores defense and chemistry")

    drain = read("Assets/Scripts/Combat/Runtime/Engine/UtilityEffectExecutor.cs").split("void DrainAp", 1)[1].split("private void ApplyChemistryStatus", 1)[0]
    check("PV4-DRAIN-RANDOM", "ResolveUtilityTarget(source, target, effect);" in drain and "RandomEnemy" not in drain.split("ResolveUtilityTarget(source, target, effect);", 1)[0][-200:],
          "single-target drain still ignores a random foe")

    # Sim block
    import importlib.util
    spec = importlib.util.spec_from_file_location("pv4sim", SIM)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sim_lines = [ln for ln in mod.run() if ln.startswith(("SIM ", "STRIP ", "SHELL", "FORMULA", "PLAYABLE"))]
    doc = open(DOC, encoding="utf-8").read() if os.path.exists(DOC) else ""
    missing_sim = [ln for ln in sim_lines if ln not in doc]
    check("PV4-SIM-BLOCK", not missing_sim, f"sim lines missing from the analysis: {len(missing_sim)}")

    passed = sum(1 for _, ok, _ in CLAIMS if ok)
    failed = sum(1 for _, ok, _ in CLAIMS if not ok)
    tally = f"CHECK_TALLY: {passed} PASS / {failed} FAIL / {len(CLAIMS)} claims"

    if emit:
        print(tally)
        print("FACT passive_n", len(passives))
        print("FACT pooled_passives", ",".join(pooled_passives))
        print("FACT no_passive_species", ",".join(no_passive_species))
        print("FACT playable_hp_min", playable_hp[0], "playable_hp_max", playable_hp[-1], "n", len(playable_hp))
        print("FACT status_csv", len(statuses), "enum", len(enum_names), "assets", len(assets))
        print("FACT enum_only", ",".join(enum_only))
        print("FACT operational", ",".join(operational))
        print("FACT ungranted", ",".join(ungranted))
        print("FACT dead", ",".join(dead))
        print("FACT deprecated", ",".join(deprecated))
        print("FACT signature", ",".join(sig_statuses))
        print("FACT matrix_cells", len(cell_status), "backlash", backlash_n)
        print("FACT shell_from_sim_header_follows")
        for ln in sim_lines:
            print(ln)
        return 0

    print(tally)
    for cid, ok, detail in CLAIMS:
        print(f"{'PASS' if ok else 'FAIL'} {cid} {detail}")
    if missing_sim:
        print("--- missing sim lines ---")
        for ln in missing_sim[:8]:
            print(ln)
    if doc and tally not in doc:
        print("FAIL PV4-TALLY-DOC analysis is missing the tally line above")
        return 1
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
