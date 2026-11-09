#!/usr/bin/env python3
"""Re-verify every current-code claim in PASSIVES_V5_ANALYSIS.md.

Reads the snapshot at CB_SNAP (default /tmp/cb_snap). Does not edit it.
Prints PASS/FAIL per claim. With the analysis present, also requires every
check id to appear in the doc and every SIM/INV/TRIG line from the sim
output file to appear verbatim.

  CB_SNAP=/tmp/cb_snap python3 passives_v5_check.py
"""

from __future__ import annotations

import csv
import os
import re
import sys

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap")
DOC = os.environ.get(
    "CB_DOC", "/opt/cursor/artifacts/PASSIVES_V5_ANALYSIS.md"
)
SIM_OUT = os.environ.get(
    "CB_SIM_OUT", "/opt/cursor/artifacts/passives_v5_sim.out"
)

CLAIMS: list[tuple[str, bool, str]] = []
INV: list[str] = []

RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
TYPES = {
    0: "None", 1: "Node", 2: "Gas", 3: "Block", 4: "Encrypted", 5: "Burned",
    6: "Frozen", 7: "Forked", 8: "Mined", 9: "Staked", 10: "Compressed",
    11: "Bot", 12: "Glitched", 13: "Shard", 14: "Meme",
}
RANK = {name: i for i, name in enumerate(RARITY)}


def check(cid: str, ok: bool, detail: str) -> None:
    CLAIMS.append((cid, bool(ok), detail))


def read(rel: str) -> str:
    with open(os.path.join(SNAP, rel), encoding="utf-8", errors="replace") as handle:
        return handle.read()


def lines_of(rel: str) -> list[str]:
    return read(rel).splitlines()


def find_line(rel: str, needle: str, start: int = 1) -> int:
    for i, line in enumerate(lines_of(rel), 1):
        if i >= start and needle in line:
            return i
    return 0


def csv_rows(rel: str) -> list[dict]:
    out = []
    with open(os.path.join(SNAP, rel), newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = next(iter(row))
            if not row.get(key) or str(row[key]).startswith("#"):
                continue
            out.append(row)
    return out


def species_assets() -> dict:
    root = os.path.join(SNAP, "Assets/Data/Combat/ChainlingSpecies")
    out = {}
    for name in sorted(os.listdir(root)):
        if not name.endswith(".asset"):
            continue
        text = open(os.path.join(root, name), encoding="utf-8").read()

        def grab(key, default=None):
            match = re.search(rf"^\s*{key}: (.+)$", text, re.M)
            if not match:
                return default
            return match.group(1).strip()

        sid = grab("speciesId")
        if not sid:
            continue
        out[sid] = {
            "file": f"Assets/Data/Combat/ChainlingSpecies/{name}",
            "name": grab("displayName", sid),
            "type": int(grab("primaryType", "0")),
            "secondary": int(grab("secondaryType", "0")),
            "hp": int(grab("baseMaxHP", "0")),
            "raw_hp": int(grab("rawBaseMaxHP", grab("baseMaxHP", "0"))),
            "rarity": int(grab("rarity", "-1")),
            "starter": int(grab("isStarter", "0")),
            "notes": grab("designNotes", "") or "",
            "spd": int(grab("baseSpeed", "0")),
        }
    return out


def main() -> int:
    moves = csv_rows("Docs/Specs/Combat/Data/Moves.csv")
    by_id = {row["MoveId"]: row for row in moves}
    passive_rows = [row for row in moves if row["Category"] == "Passive"]
    passive_ids = [row["MoveId"] for row in passive_rows]

    check("C01", len(passive_rows) == 30, f"Passive rows={len(passive_rows)} Moves.csv")
    hist: dict[str, int] = {}
    for row in passive_rows:
        hist[row["Rarity"]] = hist.get(row["Rarity"], 0) + 1
    hist_txt = " ".join(f"{name}:{hist.get(name, 0)}" for name in RARITY)
    check(
        "C02",
        hist.get("Common", 0) == 0
        and hist.get("Uncommon", 0) == 2
        and hist.get("Rare", 0) == 18
        and hist.get("Epic", 0) == 3
        and hist.get("Legendary", 0) == 5
        and hist.get("Mythic", 0) == 2,
        f"rarity {hist_txt}",
    )
    costs = {row["MoveId"]: row["APCost"] for row in passive_rows}
    check("C03", all(str(v) in ("0", "0.0") for v in costs.values()), "every passive APCost is 0")

    pools = csv_rows("Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    holders: dict[str, list[str]] = {pid: [] for pid in passive_ids}
    pool_moves: dict[str, list[str]] = {}
    flagship: dict[str, str] = {}
    for row in pools:
        sid = row["SpeciesId"].strip()
        ids = []
        for col in ("LearnableMoves", "ExclusiveMoves"):
            for part in (row.get(col) or "").split("|"):
                part = part.strip()
                if part and part not in ids:
                    ids.append(part)
        pool_moves[sid] = ids
        flagship[sid] = (row.get("FlagshipMove") or "").strip()
        for mid in ids:
            if mid in holders:
                holders[mid].append(sid)
    pooled = sorted(pid for pid, sids in holders.items() if sids)
    expect_pooled = {
        "uplink", "kindling", "streamlined_flow", "parallel_passive",
        "immutable_ledger", "patience_passive", "status_resistance",
    }
    check("C04", set(pooled) == expect_pooled, f"pooled={pooled}")

    species = species_assets()
    playable = [
        sid for sid, sp in species.items()
        if sp["hp"] > 0 and sid not in ("ghost", "cofi_lootwak")
    ]
    no_passive = sorted(
        sid for sid in playable
        if not any(sid in holders[pid] for pid in passive_ids)
    )
    check(
        "C05",
        no_passive == sorted([
            "balloom", "deghoul", "forkrook", "gilarime", "keyper", "kitsauto",
            "kodiax", "kreechank", "marrowhead", "minefolk", "rattlestake",
        ]),
        f"no pooled passive: {no_passive}",
    )
    check(
        "C06",
        all(sp["secondary"] == 0 for sp in species.values()),
        f"secondaryType nonzero={[sid for sid, sp in species.items() if sp['secondary']]}",
    )

    rules = read("Assets/Scripts/Combat/Runtime/Data/MoveLoadoutSlotRules.cs")
    check(
        "C07",
        "MaxPassiveMoves = 2" in rules,
        f"MoveLoadoutSlotRules.cs:{find_line('Assets/Scripts/Combat/Runtime/Data/MoveLoadoutSlotRules.cs', 'MaxPassiveMoves = 2')}",
    )
    resolver = "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs"
    check(
        "C08",
        "Passive move" in read(resolver) and "cannot be used as an action" in read(resolver),
        f"{resolver}:{find_line(resolver, 'cannot be used as an action')}",
    )
    cfg = read("Assets/Data/Combat/Config/CombatResolverConfig_Default.asset")
    check("C09", re.search(r"sustainAnchor:\s*0\b", cfg) is not None, "sustainAnchor: 0 (Core) CombatResolverConfig_Default.asset")
    prog = read("Assets/Data/Combat/Config/ProgressionConfig_Default.asset")
    check("C10", re.search(r"cyclePickHpPercent:\s*0\.03\b", prog) is not None, "cyclePickHpPercent: 0.03")
    check("C11", re.search(r"apPerTurn:\s*2\b", cfg) is not None and re.search(r"apCap:\s*10\b", cfg) is not None, "apPerTurn 2 apCap 10")

    absent = [
        "double_spend_guard", "dry_fire", "script_cap", "escrow_seal",
        "cold_wallet", "pending_tx", "spark_post", "chip_post", "ledger_floor",
        "keepalive",
    ]
    missing = [mid for mid in absent if mid not in by_id]
    check("C12", missing == absent, f"absent from Moves.csv: {missing}")
    cs_blob = []
    root = os.path.join(SNAP, "Assets/Scripts")
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            if name.endswith(".cs"):
                cs_blob.append(open(os.path.join(dirpath, name), encoding="utf-8", errors="replace").read())
    code = "\n".join(cs_blob)
    check("C13", "double_spend_guard" not in code and "DoubleSpendGuard" not in code, "no engine symbol for Double-Spend Guard")
    check(
        "C14",
        not any("fragile" in sp["notes"].lower() and "shell" in sp["notes"].lower() for sp in species.values()),
        "no species designNotes name a fragile shell",
    )

    eot_passive = find_line(resolver, "CheckPassiveTriggers(active, turn, PassiveTriggerPoint.EndOfTurn)")
    eot_status = find_line(resolver, "_statusProcessor.ProcessEndOfTurn(c, turn, turnTicks)")
    check("C20", 0 < eot_passive < eot_status, f"EoT passives {resolver}:{eot_passive} then status {resolver}:{eot_status}")
    bench = find_line(resolver, "TickBenchedRecharge(team, turn)")
    check("C21", bench > eot_status, f"bench recharge {resolver}:{bench}")
    pre = find_line(resolver, "ApplyFeeCollectorDrains(state)")
    trig = find_line(resolver, "ProcessStartOfTurnTriggersForTeam(state.team1, state.currentTurn)")
    check("C22", 0 < trig < pre, f"turn-start triggers {resolver}:{trig} then Fee Collector {resolver}:{pre}")
    chem = find_line(resolver, "ChemistryResult chemResult = _chemistry.Resolve(")
    mit = find_line(resolver, "ApplyDefensivePassiveMitigation(hitModifierContext, target, move, state.currentTurn)")
    dmg = find_line(resolver, "DamageCalculator.CalculateDamageDetailed(")
    kindle = find_line(resolver, "TryApplyKindling(state, attacker, target, state.currentTurn)")
    check(
        "C23",
        0 < chem < mit < dmg < kindle,
        f"hit order chemistry {chem} mitigation {mit} damage {dmg} kindling {kindle}",
    )
    lived = find_line(resolver, "if (actualDelta > 0 && hpAfter > 0 && target.isAlive)")
    check("C24", 0 < lived < kindle and kindle - lived < 5, f"kindling only if the foe lived {resolver}:{lived}")

    deep = by_id["deep_sustain"]
    sustain = by_id["sustain_regen"]
    check(
        "C30",
        deep["HealPercentMaxHP"] == sustain["HealPercentMaxHP"] == "3"
        and deep["TriggerCondition"] == sustain["TriggerCondition"] == "EndOfTurn"
        and deep["Rarity"] == sustain["Rarity"] == "Rare"
        and deep["Description"] == sustain["Description"]
        and not holders["deep_sustain"] and not holders["sustain_regen"],
        f"both heal {deep['HealPercentMaxHP']}% Core text identical, neither pooled",
    )

    res_lines = lines_of(resolver)
    dodge_line = find_line(resolver, "PassiveTriggerPoint.OnDodge, attacker, 0, move)")
    is_dodge = find_line(resolver, "bool isDodge = armedDodge || evaMult > accMult;")
    dodge_indent = len(res_lines[dodge_line - 1]) - len(res_lines[dodge_line - 1].lstrip())
    is_indent = len(res_lines[is_dodge - 1]) - len(res_lines[is_dodge - 1].lstrip())
    check(
        "C31",
        dodge_line > is_dodge and dodge_indent == is_indent,
        f"OnDodge call {resolver}:{dodge_line} indent {dodge_indent} equals the isDodge line {resolver}:{is_dodge}, so a miss that is not a dodge still pings",
    )
    ping = by_id["reactive_ping"]
    check(
        "C32",
        "dodge" in ping["Description"].lower() and ping["TriggerCondition"] == "OnDodge" and not holders["reactive_ping"],
        f"card says dodge; trigger {ping['TriggerCondition']}; unpooled",
    )

    meme_fn = find_line(resolver, "private bool ApplyMemeStage(")
    meme_set = find_line(resolver, "chainling.SetStage(stat, oldStage + stageDelta);", meme_fn)
    meme_gate = find_line(resolver, "FilterPositiveStage", meme_fn)
    next_fn = find_line(resolver, "private void TryImmutableLedgerAp(", meme_fn)
    check(
        "C33",
        meme_fn < meme_set < next_fn and (meme_gate == 0 or meme_gate > next_fn),
        f"ApplyMemeStage sets the stage with no Cipher Lock gate {resolver}:{meme_set}",
    )
    stage_gate = find_line(resolver, "clampedChange = BuffGate.FilterPositiveStage(", find_line(resolver, "private bool TriggerPassiveMove("))
    check(
        "C34",
        stage_gate > 0 and "desperation_surge" in by_id and "MeleeAtk:2" in by_id["desperation_surge"]["StageChanges"]
        and "MeleeDef:2" in by_id["gecko_guard"]["StageChanges"],
        f"passive stageChanges go through BuffGate {resolver}:{stage_gate}; desperation and gecko use that column",
    )

    kindling = by_id["kindling"]
    check(
        "C35",
        "Burn" in kindling["Description"] and "Kindled" not in kindling["Description"],
        f"kindling card: {kindling['Description']}",
    )
    apply_kindled = find_line(resolver, 'ApplyStatus(target, StatusId.Kindled, 1, attacker.instanceId, turn)')
    check("C36", apply_kindled > 0, f"engine applies Kindled for 1 turn {resolver}:{apply_kindled}")
    status_proc = "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs"
    kindled_pct = find_line(status_proc, 'ApplyEndOfTurnDamage(chainling, kindled, 0.06f')
    maxhp_dot = find_line(status_proc, "chainling.EffectiveMaxHP * damagePercent")
    check(
        "C37",
        kindled_pct > 0 and 0 < maxhp_dot < kindled_pct,
        f"Kindled chip is 6% of EffectiveMaxHP {status_proc}:{kindled_pct} via {status_proc}:{maxhp_dot}",
    )

    unstable = by_id["unstable_code"]
    check(
        "C38",
        "can" in unstable["Description"].lower()
        and "100%" in unstable["UtilityEffects"]
        and unstable["TriggerCondition"] == "TurnStart"
        and not holders["unstable_code"],
        f"unstable_code utility {unstable['UtilityEffects']}",
    )

    flow = by_id["streamlined_flow"]
    elig = "Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs"
    floor_line = find_line(elig, "adjusted = move.apCost <= 0 ? Math.Max(0, adjusted) : Math.Max(1, adjusted);")
    check(
        "C39",
        "minimum 1" in flow["Description"]
        and "MoveAPDiscountWhileHPAbove:1:70" in flow["UtilityEffects"]
        and "ChangeStage:MeleeDef:-1" in flow["UtilityEffects"]
        and floor_line > 0,
        f"discount and def drop are one OnAction trigger; 1 AP floor {elig}:{floor_line}",
    )
    check(
        "C40",
        "APAtMost:2" in by_id["low_ap_surge"]["ResolveConditions"]
        and "APAtMost:2" in by_id["low_ap_burst"]["ResolveConditions"]
        and not holders["low_ap_surge"] and not holders["low_ap_burst"],
        "low AP pair gates at 2 after regen and stays out of every pool",
    )

    pressure = by_id["automated_pressure"]
    check(
        "C41",
        pressure["TriggerCondition"] == "OnTargeted"
        and "DrainAP:1" in pressure["UtilityEffects"]
        and "TargetedThisTurnAtMost:1" in pressure["ResolveConditions"]
        and pressure["BaseType"] == "Bot"
        and not holders["automated_pressure"],
        f"automated_pressure {pressure['TriggerCondition']} {pressure['UtilityEffects']}",
    )
    fee = by_id["fee_collector"]
    fee_fn = find_line(resolver, "private void ApplyFeeCollectorDrains(")
    fee_gate = find_line(resolver, "if (foe == null || foe.currentAP <= holder.currentAP)", fee_fn)
    check(
        "C42",
        fee["BaseType"] == "Gas" and fee["TriggerCondition"] == "None" and not holders["fee_collector"]
        and fee_fn > 0 and fee_gate > fee_fn,
        f"Fee Collector is a special turn-start drain {resolver}:{fee_fn} gate {resolver}:{fee_gate}",
    )
    gecko = by_id["gecko_guard"]
    check(
        "C43",
        gecko["BaseType"] == "Frozen" and gecko["TriggerOnce"] == "true"
        and "MeleeDef:2" in gecko["StageChanges"] and "Speed:1" in gecko["StageChanges"]
        and gecko["HPThreshold"] == "50" and not holders["gecko_guard"],
        "gecko_guard once, Def +2 and Speed +1 below 50% HP, not in Gilarime's pool",
    )
    patience = by_id["patience_passive"]
    heal_line = find_line(resolver, "SustainHpUtility.ResolveAnchor(chainling, _resolverConfig) * 0.05f")
    check(
        "C44",
        "ChangeStage:MeleeDef:1:100%:Self:6" in patience["UtilityEffects"]
        and holders["patience_passive"] == ["hopoch"]
        and heal_line > 0,
        f"patience Def cap 6, idle heal 5% of the sustain anchor {resolver}:{heal_line}",
    )
    spite_calls = [
        i for i, line in enumerate(res_lines, 1) if "TrySpiteCounter(" in line and "private void TrySpiteCounter" not in line
    ]
    check(
        "C45",
        spite_calls == [find_line(resolver, "TrySpiteCounter(statusTarget, source, effect.statusId")]
        and by_id["spite_counter"]["TriggerCondition"] == "None"
        and not holders["spite_counter"],
        f"Spite Counter call sites {spite_calls}; chemistry does not call it",
    )
    check(
        "C46",
        "_rng.Check(0.60f" in read(resolver) and by_id["double_or_nothing"]["Rarity"] == "Mythic"
        and not holders["double_or_nothing"] and by_id["double_or_nothing"]["BaseType"] == "Meme",
        f"double_or_nothing 60% gain {resolver}:{find_line(resolver, '_rng.Check(0.60f')}",
    )
    ledger_skip = find_line(resolver, "if (ledger && defender.hitsTakenThisTurn > 0)")
    hit_inc = find_line(resolver, "target.hitsTakenThisTurn++;")
    ledger_ap = find_line(resolver, "TryImmutableLedgerAp(target, state.currentTurn);")
    check(
        "C47",
        0 < ledger_skip and hit_inc < ledger_ap and "immutable_ledger" in holders
        and holders["immutable_ledger"] == ["blockwyrm"],
        f"ledger mitigation reads the hit count {resolver}:{ledger_skip}; AP grant {resolver}:{ledger_ap}",
    )
    miss_call = find_line(resolver, "PassiveTriggerPoint.OnAttackMissed, target, 0, move)")
    check(
        "C48",
        "attacker" in res_lines[miss_call - 1] and by_id["precision_focus"]["TriggerCondition"] == "OnMiss"
        and "when your attack misses" in by_id["precision_focus"]["Description"]
        and not holders["precision_focus"],
        f"precision focus refunds the attacker who missed {resolver}:{miss_call}",
    )

    matrix = read("Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset")
    meme_cells = len(re.findall(r"attackerType: 14\b", matrix))
    check("C49", meme_cells == 0, f"Meme attacker cells in TypeChemistryMatrix.asset: {meme_cells}")

    def_id_clear = find_line(resolver, "move.utilityEffects != null && move.utilityEffects.Count > 0")
    check(
        "C50",
        def_id_clear > 0 and by_id["on_hit_momentum"]["UtilityEffects"].startswith("ChangeStage:"),
        f"a passive with a utility payload skips the hardcoded id branch {resolver}:{def_id_clear}",
    )
    resist_line = find_line(
        "Assets/Scripts/Combat/Runtime/Engine/UtilityEffectExecutor.cs",
        'string.Equals(move.definitionId, "status_resistance"',
    )
    longest = find_line(
        "Assets/Scripts/Combat/Runtime/Engine/UtilityEffectExecutor.cs",
        "_statusProcessor.CleanseLongestRemaining",
    )
    check(
        "C51",
        resist_line > 0 and longest > resist_line
        and holders["status_resistance"] == ["hopoch"]
        and "longest-lasting" in by_id["status_resistance"]["Description"],
        f"status resistance cleanses the longest debuff UtilityEffectExecutor.cs:{longest}",
    )
    check(
        "C52",
        by_id["firewall_passive"]["DisplayName"] == "Cipher Screen"
        and "IncomingDamageMitigation:25%:Projectile" in by_id["firewall_passive"]["UtilityEffects"]
        and not holders["firewall_passive"],
        "Cipher Screen is the Encrypted projectile mitigation passive and it is unpooled",
    )
    check("C53", holders["kindling"] == ["cinislug"], "kindling holder cinislug")
    check("C54", holders["parallel_passive"] == ["crackett"], "parallel holder crackett")
    check("C55", holders["streamlined_flow"] == ["humpacked"], "streamlined holder humpacked")
    check("C56", holders["uplink"] == ["validape"], "uplink holder validape")
    check(
        "C57",
        "GainAP:1" in by_id["turn_start_ap_gain"]["UtilityEffects"]
        and by_id["turn_start_ap_gain"]["Rarity"] == "Epic"
        and by_id["turn_start_ap_gain"]["BaseType"] == "None"
        and not holders["turn_start_ap_gain"],
        "turn_start_ap_gain is +1 AP every turn start, Epic, typeless, unpooled",
    )
    check(
        "C58",
        "IncomingDamageMitigation:20%" in by_id["defensive_reflex"]["UtilityEffects"]
        and "HitsTakenThisTurnAtMost:1" in by_id["defensive_reflex"]["ResolveConditions"]
        and not holders["defensive_reflex"],
        "defensive reflex mitigates every hit and taxes the first hit; unpooled",
    )
    counter_line = find_line(resolver, 'defId == "conductive_counter" && other != null')
    counter_window = " ".join(res_lines[counter_line - 1:counter_line + 2])
    check(
        "C59",
        counter_line > 0 and "ContactType.Contact" in counter_window and "MarkOncePerTurn" in counter_window
        and not holders["conductive_counter"]
        and by_id["conductive_counter"]["BaseType"] == "Forked",
        f"conductive counter is contact, once a turn {resolver}:{counter_line}",
    )
    note_stage = find_line(resolver, "NoteUplinkAlly(source.instanceId, stageTarget.instanceId)")
    note_status = find_line(resolver, "NoteUplinkAlly(source.instanceId, statusTarget.instanceId)")
    check(
        "C60",
        note_stage > 0 and note_status > 0 and "appliedStage > 0 && stageTarget != source" in res_lines[note_stage - 2],
        f"uplink pays an ally for a buff status {resolver}:{note_status} or a positive stage {resolver}:{note_stage}",
    )

    assets_dir = os.path.join(SNAP, "Assets/Data/Combat/Moves")
    missing_assets = [
        pid for pid in passive_ids
        if not os.path.exists(os.path.join(assets_dir, f"Move_{pid}.asset"))
    ]
    check("C61", missing_assets == [], f"missing Move_ assets: {missing_assets}")

    # Learn-pool band. Ghost and Cofi are outside the rule. Starters only need a unique top rarity.
    band_fail = []
    starter_fail = []
    for sid, ids in pool_moves.items():
        sp = species.get(sid)
        if sp is None or sid in ("ghost", "cofi_lootwak"):
            continue
        known = []
        unknown = []
        for mid in ids:
            row = by_id.get(mid)
            if row is None:
                unknown.append(mid)
            else:
                known.append(row)
        sig = flagship.get(sid, "")
        sig_row = by_id.get(sig)
        if sp["starter"]:
            if sig_row is None:
                starter_fail.append(f"{sid}:no-sig")
                continue
            top = RANK[sig_row["Rarity"]]
            tied = [row["MoveId"] for row in known if row["MoveId"] != sig and RANK[row["Rarity"]] == top]
            if tied or unknown:
                starter_fail.append(f"{sid}:ties={tied}:unknown={unknown}")
            continue
        if unknown or sig_row is None or len(ids) != 5:
            band_fail.append(f"{sid}:size={len(ids)}:unknown={unknown}")
            continue
        body = sp["rarity"]
        others = [row for row in known if row["MoveId"] != sig]
        if any(RANK[row["Rarity"]] >= RANK[sig_row["Rarity"]] for row in others):
            band_fail.append(f"{sid}:sig-not-strict")
            continue
        above = [row["MoveId"] for row in others if RANK[row["Rarity"]] > body + 1]
        step = [row["MoveId"] for row in others if RANK[row["Rarity"]] == body + 1]
        at_or_below = [row["MoveId"] for row in others if RANK[row["Rarity"]] <= body]
        if above or len(step) > 1 or len(at_or_below) < 3:
            band_fail.append(f"{sid}:above={above}:step={step}:low={len(at_or_below)}")
    check("C62", band_fail == [], f"wild band failures: {band_fail}")
    check("C63", starter_fail == [], f"starter top-rarity failures: {starter_fail}")
    check(
        "C64",
        "Signature is Patience" in species["hopoch"]["notes"] and flagship.get("hopoch") == "yield_spike",
        "Hopoch.asset designNotes still call Patience the signature; SpeciesMovePools.csv flagship is yield_spike",
    )
    check(
        "C65",
        flagship.get("kitsauto") == "fox_feint" and by_id["fox_feint"]["Rarity"] == "Epic"
        and "automated_pressure" not in pool_moves.get("kitsauto", []),
        "Kitsauto signature stays Fox Feint; Automated Pressure stays out of that pool",
    )
    anchor_default = read("Assets/Scripts/Combat/Runtime/Services/SustainHpUtility.cs")
    check(
        "C66",
        "SustainAnchor.Max" in anchor_default and "CoreMaxHP" in anchor_default,
        "heals read CoreMaxHP unless the board is set to Max",
    )
    core_prop = find_line("Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs", "public int CoreMaxHP")
    check("C67", core_prop > 0, f"CoreMaxHP { 'Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs' }:{core_prop}")

    # Inventory lines the analysis must repeat.
    for row in passive_rows:
        pid = row["MoveId"]
        who = ",".join(holders[pid]) if holders[pid] else "-"
        payload = row["UtilityEffects"] or row["StageChanges"] or (
            f"heal{row['HealPercentMaxHP']}" if row["HealPercentMaxHP"] else "engine-id"
        )
        payload = payload.replace("|", "/")
        INV.append(
            f"INV {pid} | {row['DisplayName']} | {row['BaseType']} | {row['Rarity']} | "
            f"{row['TriggerCondition']} | {who} | {payload}"
        )
    check("C68", len(INV) == 30, f"inventory lines {len(INV)}")

    # Proposed ids that recent rounds named and this snapshot still does not contain.
    proposed_absent = [
        "double_spend_guard", "dry_fire", "script_cap", "cold_wallet",
        "pending_tx", "spark_post", "chip_post",
    ]
    check("C69", all(mid not in by_id for mid in proposed_absent), "r47/r52 passive proposals are still unbuilt")
    check(
        "C70",
        by_id["meme_momentum"]["Description"].startswith("Passive - a landed hit")
        and "miss" in by_id["meme_momentum"]["Description"].lower()
        and not holders["meme_momentum"],
        "meme momentum's card already states the miss drain; the move is unpooled",
    )

    doc = ""
    if os.path.exists(DOC):
        doc = open(DOC, encoding="utf-8").read()
    sim_text = ""
    if os.path.exists(SIM_OUT):
        sim_text = open(SIM_OUT, encoding="utf-8").read()
    sim_lines = [
        line.strip() for line in sim_text.splitlines()
        if line.startswith(("NCLK ", "CTRL ", "ARM ", "GATE ", "JITTER ", "TRIG ", "SLOT ", "ALLOW "))
    ]
    if doc:
        missing_ids = [cid for cid, _ok, _detail in CLAIMS if cid not in doc]
        check("C71", missing_ids == [], f"doc missing check ids: {missing_ids}")
        missing_sim = [line for line in sim_lines if line not in doc]
        check("C72", missing_sim == [], f"doc missing {len(missing_sim)} sim lines" + (f" first={missing_sim[0]}" if missing_sim else ""))
        missing_inv = [line for line in INV if line not in doc]
        check("C73", missing_inv == [], f"doc missing {len(missing_inv)} INV lines")
        check("C74", "PROPOSAL" in doc, "analysis labels proposals")
    else:
        check("C71", False, f"analysis doc missing at {DOC}")
        check("C72", False, f"sim output missing check because doc is absent")
        check("C73", False, "inventory not checked against a missing doc")
        check("C74", False, "doc absent")

    passed = sum(1 for _cid, ok, _detail in CLAIMS if ok)
    failed = len(CLAIMS) - passed
    out_lines = [f"TALLY pass={passed} fail={failed} claims={len(CLAIMS)}"]
    for cid, ok, detail in CLAIMS:
        out_lines.append(f"{'PASS' if ok else 'FAIL'} {cid} {detail}")
    out_lines.append(f"INV_COUNT {len(INV)}")
    out_lines.extend(INV)
    if sim_lines:
        out_lines.append(f"SIM_LINES {len(sim_lines)}")
    text = "\n".join(out_lines) + "\n"
    out_path = os.environ.get("CB_CHECK_OUT", "/opt/cursor/artifacts/passives_v5_check.out")
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write(text)
    sys.stdout.write(text)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
