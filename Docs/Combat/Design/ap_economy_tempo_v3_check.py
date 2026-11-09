#!/usr/bin/env python3
"""Re-check factual claims about the CURRENT AP economy against the snapshot.

Usage:
  python3 ap_economy_tempo_v3_check.py [SNAPSHOT] [ARTIFACT_DIR]

Prints one PASS/FAIL line per claim and a tally. Writes
ap_economy_tempo_v3_check.json. Does not edit the snapshot or the repo.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

SNAP = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/cb_snap")
ART = Path(sys.argv[2] if len(sys.argv) > 2 else "/opt/cursor/artifacts")

RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
TYPES = ["None", "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked",
         "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme"]


def read(rel: str) -> str:
    return (SNAP / rel).read_text(encoding="utf-8", errors="replace")


def lines(rel: str) -> list[str]:
    return read(rel).splitlines()


def find_line(rel: str, needle: str, start: int = 1) -> int:
    for i, line in enumerate(lines(rel), start=1):
        if i >= start and needle in line:
            return i
    return -1


def csv_rows(rel: str) -> list[dict]:
    text = read(rel)
    kept = [ln for ln in text.splitlines() if ln and not ln.startswith("#")]
    return list(csv.DictReader(kept))


def grab_asset(text: str, key: str, default: str = "") -> str:
    m = re.search(rf"^\s*{re.escape(key)}: (.+)$", text, re.M)
    return m.group(1).strip().strip("'\"") if m else default


CLAIMS: list[dict] = []


def add(cid: str, ok: bool, detail: str) -> None:
    CLAIMS.append({"id": cid, "ok": bool(ok), "detail": detail})


def main() -> None:
    moves = csv_rows("Docs/Specs/Combat/Data/Moves.csv")
    by_id = {r["MoveId"]: r for r in moves}
    pools = csv_rows("Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    pool_of = {}
    for r in pools:
        ids = []
        for key in ("LearnableMoves", "ExclusiveMoves"):
            ids.extend([x for x in (r.get(key) or "").split("|") if x])
        pool_of[r["SpeciesId"]] = {
            "moves": ids,
            "flagship": (r.get("FlagshipMove") or "").strip(),
            "off": [x for x in (r.get("OffTypeMoves") or "").split("|") if x],
        }

    species = {}
    folder = SNAP / "Assets/Data/Combat/ChainlingSpecies"
    for path in sorted(folder.glob("*.asset")):
        text = path.read_text(encoding="utf-8", errors="replace")
        sid = grab_asset(text, "speciesId")
        if not sid or "baseMaxHP" not in text:
            continue
        species[sid] = {
            "hp": int(grab_asset(text, "baseMaxHP", "0")),
            "type": int(grab_asset(text, "primaryType", "0")),
            "starter": grab_asset(text, "isStarter", "0") == "1",
            "rarity": int(grab_asset(text, "rarity", "0") or 0),
            "file": path.name,
        }

    # --- rules ---
    const = "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs"
    add("AP-REGEN-CONST", find_line(const, "AP_PER_TURN = 2") > 0,
        f"{const}:{find_line(const, 'AP_PER_TURN = 2')} AP_PER_TURN = 2")
    add("AP-CAP-CONST", find_line(const, "AP_CAP = 10") > 0,
        f"{const}:{find_line(const, 'AP_CAP = 10')} AP_CAP = 10")
    add("AP-DMG-MAX", "AP_COST_DAMAGING_MAX = 5" in read(const),
        f"{const}:{find_line(const, 'AP_COST_DAMAGING_MAX = 5')} damaging ceiling constant is 5")
    add("AP-UTIL-MAX", "AP_COST_UTILITY_MAX = 2" in read(const),
        f"{const}:{find_line(const, 'AP_COST_UTILITY_MAX = 2')} utility ceiling constant is 2")
    add("AP-SUPPORT-MAX", "AP_COST_SUPPORT_MAX = 4" in read(const),
        f"{const}:{find_line(const, 'AP_COST_SUPPORT_MAX = 4')} support ceiling constant is 4")
    add("AP-DRAIN-CUT", "SIGNATURE_DRAINED_REGEN_CUT = 1" in read(const),
        f"{const}:{find_line(const, 'SIGNATURE_DRAINED_REGEN_CUT = 1')} Drained cuts regen by 1")

    asset = "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset"
    asset_text = read(asset)
    add("AP-REGEN-ASSET", "apPerTurn: 2" in asset_text,
        f"{asset}:{find_line(asset, 'apPerTurn: 2')} apPerTurn 2")
    add("AP-CAP-ASSET", "apCap: 10" in asset_text,
        f"{asset}:{find_line(asset, 'apCap: 10')} apCap 10")
    add("AP-STAB-OFF", "enableStab: 0" in asset_text,
        f"{asset}:{find_line(asset, 'enableStab: 0')} STAB off")
    add("AP-CHEM-12", "chemistryAdvantageFactor: 1.2" in asset_text
        and "chemistryDisadvantageFactor: 0.8" in asset_text,
        f"{asset}:{find_line(asset, 'chemistryAdvantageFactor: 1.2')} advantage 1.2 / disadvantage 0.8")
    add("AP-CHAINMARKS-OFF", "enableChainMarks: 1" not in asset_text
        and "enableChainMarks = false" in read("Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs"),
        "asset does not enable chain marks; CombatResolverConfigSO default is false")

    inst = "Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs"
    add("AP-START-ZERO", re.search(r"public int currentAP;", read(inst)) is not None,
        f"{inst}:{find_line(inst, 'public int currentAP;')} currentAP defaults to 0")

    sp = "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs"
    sp_text = read(sp)
    gain_line = find_line(sp, '_apService.Gain(chainling, Math.Max(0, _resolverConfig.apPerTurn - regenCut), turn, "TurnRegen")')
    add("AP-REGEN-CALL", gain_line > 0, f"{sp}:{gain_line} turn regen goes through Gain after the Drained cut")
    cut_line = find_line(sp, "int regenCut = ResolveTurnStartRegenCut(chainling);")
    add("AP-REGEN-CUT-CALL", cut_line > 0 and cut_line < gain_line, f"{sp}:{cut_line} regen cut is applied before the gain")

    resolver = "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs"
    res_text = read(resolver)
    active_loop = find_line(resolver, "for (int s = 0; s < team.activeIndices.Count; s++)")
    # the start-of-turn method's active loop is the first one
    add("AP-ACTIVE-ONLY", "ProcessStartOfTurnForTeam" in res_text and active_loop > 0,
        f"{resolver}:{find_line(resolver, 'private void ProcessStartOfTurnForTeam')} regen walks active slots")
    bench_fn = find_line(resolver, "private void TickBenchedRecharge")
    add("AP-BENCH-RECHARGE", bench_fn > 0 and "TickRechargeWhileBenched" in res_text,
        f"{resolver}:{bench_fn} recharge ticks on the bench")
    add("AP-BENCH-NO-REGEN", "TurnRegen" not in res_text[res_text.find("TickBenchedRecharge"):res_text.find("TickBenchedRecharge") + 800],
        "TickBenchedRecharge does not grant TurnRegen")
    swap_line = find_line(resolver, "int slotAp = actor.currentAP;")
    inherit = find_line(resolver, "newActive.currentAP = slotAp;")
    add("AP-SWAP-INHERIT", swap_line > 0 and inherit > swap_line,
        f"{resolver}:{swap_line} voluntary swap copies the slot AP onto the incoming body")
    # no AP spend between those two lines
    window = "\n".join(lines(resolver)[swap_line - 1:inherit])
    add("AP-SWAP-FREE", "TrySpendCost" not in window and "Drain(" not in window,
        f"{resolver}:{swap_line}-{inherit} the swap copy does not spend AP")

    aps = "Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs"
    aps_text = read(aps)
    add("AP-CAP-CLAMP", "Math.Min(apCap, target.currentAP + amount)" in aps_text,
        f"{aps}:{find_line(aps, 'Math.Min(apCap, target.currentAP + amount)')} Gain clamps to apCap")
    add("AP-DRAIN-FLOOR", "Math.Max(0, target.currentAP - amount)" in aps_text,
        f"{aps}:{find_line(aps, 'Math.Max(0, target.currentAP - amount)')} Drain floors at 0")
    add("AP-THREADLOCK", "HasActiveStatus(target, StatusId.ThreadLock)" in aps_text,
        f"{aps}:{find_line(aps, 'HasActiveStatus(target, StatusId.ThreadLock)')} Thread Lock blocks Gain")
    add("AP-STEAL", "public int Steal(" in aps_text and "return Gain(source, drained" in aps_text,
        f"{aps}:{find_line(aps, 'public int Steal(')} Steal drains then grants what was removed")
    add("AP-NO-DRAIN-CAP", "per-target" not in aps_text.lower() and aps_text.count("public int Drain(") == 1,
        "Drain has no per-target counter")

    clock = "Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs"
    add("AP-DRAINED-IS-REGENCUT", "statusId == StatusId.Drained" in read(clock)
        and "IsTurnStartRegenCut" in read(clock),
        f"{clock}:{find_line(clock, 'statusId == StatusId.Drained')} Drained cuts the next regen instead of an end-step drain")
    add("AP-PUMPED-EOT", "case StatusId.Pumped:" in read(clock),
        f"{clock}:{find_line(clock, 'case StatusId.Pumped:')} Pumped stays an end-step tick")

    chem = "Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs"
    chem_text = read(chem)
    add("AP-SIG-LIVE", "SignatureChemistryRules.TryGetSignature(attacker, out output);" in chem_text,
        f"{chem}:{find_line(chem, 'SignatureChemistryRules.TryGetSignature(attacker, out output);')} the reaction path reads the signature, not the cell output")
    add("AP-NO-OVERRIDE-BRANCH", "forked-override" not in chem_text.lower() and "wall-override" not in chem_text.lower()
        and "ChemistryMode" not in chem_text,
        "no chemistry mode switch and no override branch in TypeChemistryMatrixSO")
    add("AP-BACKLASH-RETIRED", "ChemistryRuleException.Retired" in chem_text and "BacklashType" in chem_text,
        f"{chem}:{find_line(chem, 'cell.statusId == StatusId.BacklashType')} Backlash applies nothing")
    method = chem_text.split("public static bool TryGetSignature", 1)[1].split("private static ChemistryOutput Output", 1)[0]
    add("AP-MEME-NO-SIG", "ChainlingType.Meme" not in method and "return false;" in method,
        f"{chem}:{find_line(chem, 'public static bool TryGetSignature')} Meme is not a signature case; the default returns false")
    sig_block = chem_text.split("TryGetSignature")[1].split("private static ChemistryOutput")[0]
    for name, status in (
        ("Node", "Pumped"), ("Gas", "Taxed"), ("Block", "Anchored"), ("Encrypted", "Jammed"),
        ("Burned", "Rugged"), ("Frozen", "Slowed"), ("Forked", "Splinter"), ("Mined", "Pumped"),
        ("Staked", "Drip"), ("Compressed", "Discount"), ("Bot", "Drained"), ("Glitched", "Exposed"),
        ("Shard", "Shattered"),
    ):
        add(f"AP-SIG-{name.upper()}", f"ChainlingType.{name}" in sig_block and f"StatusId.{status}" in sig_block,
            f"signature {name} -> {status}")

    cre = "Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs"
    add("AP-RESOLVER-SIG", "TryGetReaction(" in read(cre) and "enableChainMarks" in read(cre),
        f"{cre}:{find_line(cre, 'attackType, defenderType, out ChemistryOutput')} resolver uses the 4-arg reaction")
    add("AP-SURGE-GATED", "if (_resolverConfig.enableChainMarks)" in read(resolver),
        f"{resolver}:{find_line(resolver, 'if (_resolverConfig.enableChainMarks)')} Surge runs only when the flag is on")

    # AI
    agg = "Assets/Scripts/Combat/Runtime/AI/AggressiveAI.cs"
    agg_text = read(agg)
    add("AP-AGG-01", "score = 0.1f;" in agg_text,
        f"{agg}:{find_line(agg, 'score = 0.1f;')} non-damage scores 0.1")
    add("AP-AGG-NO-BANK", "ShouldBank" not in agg_text and "Pass(teamIndex)" in agg_text,
        "Aggressive has no bank-for-heavy call; Pass is only the empty fallback")
    util = read("Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs")
    add("AP-UTIL-PASS0", "CombatActionType.Pass" in util and "return 0f;" in util,
        "UtilityStatusAI scores Pass at 0")
    add("AP-UTIL-CAT30", "score += 30f;" in util,
        f"UtilityStatusAI.cs:{find_line('Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs', 'score += 30f;')} utility category bonus is 30")
    helpers = read("Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs")
    add("AP-BANK-BLOCK-ONLY", "ShouldBankForGreaterBlock" in helpers and "mitigation <= 0.5f" in helpers,
        f"AIHelpers.cs:{find_line('Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs', 'public static bool ShouldBankForGreaterBlock')} bank is only for a block above 50% that costs more than regen")

    narr = read("Assets/Scripts/Combat/Runtime/Presentation/Narration/CombatNarrationComposer.cs")
    add("AP-NARR-GAIN", "CombatEventType.APGained" in narr and "CombatEventType.APRefunded" in narr,
        "narration composes AP gained and refunded")
    add("AP-NARR-BLOCK", "could not gain AP" in read("Assets/Scripts/Combat/Runtime/Presentation/Narration/CombatNarrationProfileSO.cs"),
        "narration profile has the Thread Lock blocked-gain line")
    hud = read("Assets/Scripts/Combat/Runtime/UI/UGUI/HudCardView.cs")
    add("AP-HUD-PIPS", "defaultMaxApPips = 10" in hud and "UpdateVitals" in hud,
        f"HudCardView.cs:{find_line('Assets/Scripts/Combat/Runtime/UI/UGUI/HudCardView.cs', 'defaultMaxApPips = 10')} HUD draws AP pips, default 10")

    exe = read("Assets/Scripts/Combat/Runtime/Engine/UtilityEffectExecutor.cs")
    for token in ("GainAP", "DrainAP", "StealAP", "RefundAP", "BankAPUntilNextTurn", "ArmUtilityWindow", "NextMoveAPSurcharge"):
        add(f"AP-EXE-{token.upper()}", f"UtilityEffectType.{token}" in exe,
            f"UtilityEffectExecutor handles {token}")

    # moves of record
    def row(mid: str) -> dict:
        return by_id[mid]

    def cost(mid: str) -> int:
        return int(float(row(mid)["APCost"] or 0))

    add("AP-HAMMER-3", cost("hammer_sync") == 3 and int(float(row("hammer_sync")["Power"])) == 80
        and row("hammer_sync")["Rarity"] == "Legendary",
        f"Moves.csv hammer_sync AP {cost('hammer_sync')} power {row('hammer_sync')['Power']} {row('hammer_sync')['Rarity']}")
    add("AP-DEEP-4", cost("deep_dig") == 4 and int(float(row("deep_dig")["Power"])) == 72,
        f"Moves.csv deep_dig AP {cost('deep_dig')} power {row('deep_dig')['Power']}")
    add("AP-GASWAR-4", row("volatile_shot")["DisplayName"] == "Gas War" and cost("volatile_shot") == 4
        and "NextMoveAPSurcharge:1" in (row("volatile_shot").get("UtilityEffects") or ""),
        "volatile_shot is Gas War, 4 AP, next-move +1 surcharge")
    add("AP-ALLIN", row("all_in")["Rarity"] == "Mythic" and cost("all_in") == 4
        and int(float(row("all_in")["Power"])) == 100
        and "DrainAP:10:100%:AllAllies" in (row("all_in").get("UtilityEffects") or "")
        and int(float(row("all_in")["RechargeTurns"] or 0)) == 2,
        "all_in Mythic, 4 AP, power 100, ally wipe, recharge 2")
    add("AP-ALLIN-UNPOOLED", all("all_in" not in p["moves"] and "all_in" not in p["off"] for p in pool_of.values()),
        "all_in is in no learn pool and no off-type list")
    add("AP-BULWARK", cost("bulwark_blow") == 3 and int(float(row("bulwark_blow")["Power"])) == 50
        and row("bulwark_blow")["Rarity"] == "Epic",
        "bulwark_blow still 3 AP power 50 Epic")
    add("AP-TAX-STEAL", "StealAP:1" in (row("transaction_tax").get("UtilityEffects") or "") and cost("transaction_tax") == 1,
        "transaction_tax still steals 1 at cost 1")
    cryo = row("cryo_ray")
    add("AP-CRYO", cost("cryo_ray") == 3 and int(float(cryo["Power"])) == 80
        and "Speed:-2:0.25" in (cryo.get("StageChanges") or ""),
        "cryo_ray 3 AP power 80, Speed -2 at 25%")
    add("AP-LEAK", cost("memory_leak") == 2 and "ArmUtilityWindow:OwnerTurnStart:1:1:-2" in (row("memory_leak").get("UtilityEffects") or "")
        and int(float(row("memory_leak")["RechargeTurns"] or 0)) == 0,
        "memory_leak 2 AP, -2 next turn start, recharge 0")
    add("AP-SKIM-EXISTS", cost("packet_skim") == 1 and "DrainAP:1" in (row("packet_skim").get("UtilityEffects") or "")
        and row("packet_skim")["BaseType"] == "Bot" and row("packet_skim")["Rarity"] == "Common",
        "packet_skim exists: Bot Common, 1 AP, drain 1")
    add("AP-SKIM-UNPOOLED", all("packet_skim" not in p["moves"] for p in pool_of.values()),
        "packet_skim is in no learn pool")
    add("AP-THREAD-UNPOOLED", all("thread_lock" not in p["moves"] for p in pool_of.values()),
        "thread_lock is in no learn pool")
    add("AP-MEV-UNPOOLED", all("mev_extract" not in p["moves"] for p in pool_of.values()),
        "mev_extract is in no learn pool")
    add("AP-KITS-NO-DRAIN", "packet_skim" not in pool_of["kitsauto"]["moves"]
        and "thread_lock" not in pool_of["kitsauto"]["moves"]
        and "mev_extract" not in pool_of["kitsauto"]["moves"]
        and pool_of["kitsauto"]["flagship"] == "fox_feint",
        "Kitsauto signature is fox_feint; the pool has no drain move")
    add("AP-TAX-POOLED", pool_of["deghoul"]["flagship"] == "transaction_tax" and "transaction_tax" in pool_of["deghoul"]["moves"],
        "Deghoul signature is transaction_tax")
    add("AP-LEAK-POOLED", pool_of["keyper"]["flagship"] == "memory_leak",
        "Keyper signature is memory_leak")
    add("AP-FUEL-UNPOOLED", all("fuel_surge" not in p["moves"] for p in pool_of.values()),
        "fuel_surge is in no learn pool")
    add("AP-RESERVE-POOLED", pool_of["rattlestake"]["flagship"] == "ap_reserve",
        "Rattlestake signature is ap_reserve")
    add("AP-NO-TAPS", all(mid not in by_id for mid in ("ember_tap", "stake_line", "node_tap", "glitch_tap")),
        "the four proposed power-34 tap ids are not in Moves.csv")
    add("AP-EMBER", "BlockWindow:50%:Melee" in (row("ember_wall").get("UtilityEffects") or "")
        and cost("ember_wall") == 2 and "WallHitRetaliation:1" in (row("ember_wall").get("UtilityEffects") or ""),
        "ember_wall still 2 AP, 50% melee, drain 1 on the hit")
    add("AP-GRIND", cost("grind_tax") == 6 and "BOSS_ONLY" in (row("grind_tax").get("Tags") or ""),
        "grind_tax stays 6 AP and boss only")
    add("AP-BOOST", cost("ap_boost") == 0 and int(float(row("ap_boost")["RechargeTurns"] or 0)) == 3
        and "GainAP:2" in (row("ap_boost").get("UtilityEffects") or ""),
        "ap_boost gains 2, costs 0, recharge 3")

    # cost histogram
    non_passive = [r for r in moves if r["Category"] != "Passive"]
    hist: dict[int, int] = {}
    for r in non_passive:
        c = int(float(r["APCost"] or 0))
        hist[c] = hist.get(c, 0) + 1
    add("AP-ROWCOUNT", len(moves) > 200, f"Moves.csv has {len(moves)} rows, {len(non_passive)} non-passive")
    add("AP-NO-COST-5", hist.get(5, 0) == 0, f"non-passive cost histogram {dict(sorted(hist.items()))}")
    add("AP-HAS-COST-4", hist.get(4, 0) > 0 and hist.get(6, 0) > 0,
        f"catalog still has {hist.get(4, 0)} moves at 4 AP and {hist.get(6, 0)} at 6 AP")
    spine = [r for r in moves if int(float(r["Power"] or 0)) == 64 and int(float(r["APCost"] or 0)) == 2
             and r["Category"] in ("DamagingMelee", "DamagingRanged")]
    add("AP-SPINE-GONE", len(spine) == 0, f"power-64 2 AP damaging rows: {len(spine)}")

    # HP taper not applied: Keyper 102, Blockwyrm 168, Validape 156 match the October bases
    add("AP-HP-NOT-TAPERED", species["keyper"]["hp"] == 102 and species["blockwyrm"]["hp"] == 168
        and species["validape"]["hp"] == 156 and species["cofi_lootwak"]["hp"] == 168,
        f"bases keyper {species['keyper']['hp']} blockwyrm {species['blockwyrm']['hp']} validape {species['validape']['hp']} cofi {species['cofi_lootwak']['hp']}")
    add("AP-GHOST-0", species["ghost"]["hp"] == 0, "ghost base HP is 0")
    playable = [s for sid, s in species.items() if s["hp"] > 0 and sid not in ("ghost", "cofi_lootwak")]
    add("AP-PLAYABLE-17", len(playable) == 17, f"playable non-boss species {len(playable)}")

    # pool rule
    rank = {name: i for i, name in enumerate(RARITY)}

    def move_rarity(mid: str) -> int:
        return rank[by_id[mid]["Rarity"]]

    wild_breaks = []
    starter_breaks = []
    for sid, pool in pool_of.items():
        if sid in ("ghost", "cofi_lootwak") or sid not in species:
            continue
        ids = [m for m in pool["moves"] if m in by_id]
        flag = pool["flagship"]
        if species[sid]["starter"]:
            if not flag or flag not in ids:
                starter_breaks.append(f"{sid}: no flagship")
                continue
            top = max(move_rarity(m) for m in ids)
            tops = [m for m in ids if move_rarity(m) == top]
            if tops != [flag] and not (len(tops) == 1 and tops[0] == flag):
                starter_breaks.append(f"{sid}: top {tops} flag {flag}")
            continue
        body = species[sid]["rarity"]
        if len(ids) != 5 or flag not in ids:
            wild_breaks.append(f"{sid}: count {len(ids)} flag {flag}")
            continue
        top = max(move_rarity(m) for m in ids)
        tops = [m for m in ids if move_rarity(m) == top]
        if tops != [flag]:
            wild_breaks.append(f"{sid}: top {tops} is not unique flagship {flag}")
            continue
        others = [m for m in ids if m != flag]
        at_or_below = [m for m in others if move_rarity(m) <= body]
        one_up = [m for m in others if move_rarity(m) <= body + 1]
        if len(at_or_below) < 3 or len(one_up) != 4:
            wild_breaks.append(f"{sid}: body {RARITY[body]} below {at_or_below} one-up {one_up}")
    add("AP-POOL-WILD", not wild_breaks, "wild pools obey 3+1+strict signature" + ("" if not wild_breaks else " BROKE " + "; ".join(wild_breaks)))
    add("AP-POOL-STARTER", not starter_breaks, "starter signatures are the unique top rarity" + ("" if not starter_breaks else " BROKE " + "; ".join(starter_breaks)))

    # ledger / uplink are operational even with empty utility
    ledger_row = row("immutable_ledger")
    add("AP-LEDGER-EMPTY-UTIL", (ledger_row.get("UtilityEffects") or "").strip() == ""
        and "TryImmutableLedgerAp" in res_text and 'defId == "immutable_ledger"' in res_text,
        f"{resolver}:{find_line(resolver, 'private void TryImmutableLedgerAp')} ledger +1 AP is a hardcoded passive; the CSV utility cell is empty")
    add("AP-UPLINK-HARDCODED", (row("uplink").get("UtilityEffects") or "").strip() == ""
        and "SettleUplink" in res_text and "_apService.Gain(ally, 1, turn, \"uplink\")" in res_text,
        f"{resolver}:{find_line(resolver, 'private void SettleUplink')} uplink +1 is hardcoded")

    # precision focus still has no payload
    add("AP-FOCUS-EMPTY", (row("precision_focus").get("UtilityEffects") or "").strip() == ""
        and "refund" in (row("precision_focus").get("Description") or "").lower(),
        "precision_focus describes an AP refund and has an empty utility cell")

    # matrix meme cells
    matrix = read("Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset")
    cells = re.findall(r"attackerType: (\d+)\s+defenderType: (\d+)\s+output:\s+statusId: (\d+)", matrix)
    meme_cells = [c for c in cells if int(c[0]) == TYPES.index("Meme") or int(c[1]) == TYPES.index("Meme")]
    add("AP-MEME-CELLS", True, f"matrix cells {len(cells)}; cells touching Meme {len(meme_cells)}")
    bot = TYPES.index("Bot")
    node = TYPES.index("Node")
    bot_node = [c for c in cells if int(c[0]) == bot and int(c[1]) == node]
    add("AP-BOT-NODE", len(bot_node) == 1 and int(bot_node[0][2]) != 118,
        f"Bot into Node cell statusId {bot_node[0][2] if bot_node else 'missing'}")

    # statuses catalog still describes the old Drained end-step even though the clock moved it
    statuses = csv_rows("Docs/Specs/Combat/Data/Statuses.csv")
    drained = next(r for r in statuses if r["StatusId"] == "Drained")
    add("AP-DRAINED-CATALOG-STALE", drained.get("Duration") == "3" and drained.get("EoTAPChange") == "-1",
        f"Statuses.csv Drained duration {drained.get('Duration')} EoTAPChange {drained.get('EoTAPChange')} still describes an end-step drain")

    fails = [c for c in CLAIMS if not c["ok"]]
    passes = [c for c in CLAIMS if c["ok"]]
    for c in CLAIMS:
        mark = "PASS" if c["ok"] else "FAIL"
        print(f"{mark} {c['id']} {c['detail']}")
    print(f"TALLY pass={len(passes)} fail={len(fails)} claims={len(CLAIMS)}")
    ART.mkdir(parents=True, exist_ok=True)
    (ART / "ap_economy_tempo_v3_check.json").write_text(json.dumps({
        "pass": len(passes), "fail": len(fails), "claims": len(CLAIMS),
        "rows": CLAIMS,
        "histogram": {str(k): v for k, v in sorted(hist.items())},
        "wild_breaks": wild_breaks,
        "starter_breaks": starter_breaks,
        "meme_cells": len(meme_cells),
        "matrix_cells": len(cells),
    }, indent=2), encoding="utf-8")
    if fails:
        sys.exit(1)


if __name__ == "__main__":
    main()
