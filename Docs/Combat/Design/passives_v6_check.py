#!/usr/bin/env python3
"""Re-verify every current-code claim for the passives v6 audit.

Reads the r61 snapshot at CB_SNAP. Does not edit it. Prints PASS/FAIL per
claim with file:line or CSV evidence. When the analysis and the sim output
are present, every check id, INV line, and sim headline line must appear
verbatim in the analysis.

  CB_SNAP=/tmp/cb_snap_r61 python3 passives_v6_check.py
"""

from __future__ import annotations

import csv
import os
import re
import sys

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap_r61")
DOC = os.environ.get("CB_DOC", "/opt/cursor/artifacts/PASSIVES_V6_ANALYSIS.md")
SIM_OUT = os.environ.get("CB_SIM_OUT", "/opt/cursor/artifacts/passives_v6_sim.out")

CLAIMS: list[tuple[str, bool, str]] = []
INV: list[str] = []

RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
TYPES = {
    0: "None", 1: "Node", 2: "Gas", 3: "Block", 4: "Encrypted", 5: "Burned",
    6: "Frozen", 7: "Forked", 8: "Mined", 9: "Staked", 10: "Compressed",
    11: "Bot", 12: "Glitched", 13: "Shard", 14: "Meme",
}
RANK = {name: i for i, name in enumerate(RARITY)}
V5_IDS = [
    "turn_start_ap_gain", "on_hit_momentum", "on_crit_bonus", "defensive_reflex",
    "sustain_regen", "deep_sustain", "status_resistance", "emergency_recovery",
    "precision_focus", "reactive_ping", "low_ap_surge", "low_ap_burst",
    "spite_counter", "desperation_surge", "fee_collector", "immutable_ledger",
    "firewall_passive", "conductive_counter", "patience_passive", "stake_refund",
    "streamlined_flow", "automated_pressure", "unstable_code", "parallel_passive",
    "shattered_armor", "double_or_nothing", "meme_momentum", "gecko_guard",
    "uplink", "kindling",
]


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
        if not name.endswith(".asset") or name == "SpeciesDatabase.asset":
            continue
        text = open(os.path.join(root, name), encoding="utf-8").read()

        def grab(key, default=None):
            match = re.search(rf"^\s*{key}: (.+)$", text, re.M)
            if not match:
                return default
            return match.group(1).strip().strip("'")

        sid = grab("speciesId")
        if not sid:
            continue
        out[sid] = {
            "file": f"Assets/Data/Combat/ChainlingSpecies/{name}",
            "name": grab("displayName", sid),
            "type": int(grab("primaryType", "0")),
            "secondary": int(grab("secondaryType", "0")),
            "rarity": int(grab("rarity", "-1")),
            "starter": int(grab("isStarter", "0")),
            "notes": grab("designNotes", "") or "",
        }
    return out


def can_hold(sid: str, species: dict, move_type_name: str, move_id: str, off_type: dict) -> bool:
    """SpeciesMoveEquipRules without entanglement. Meme primary holds any typed move."""
    if move_id in off_type.get(sid, []):
        return True
    if move_type_name in ("None", ""):
        return True
    move_type = next(k for k, v in TYPES.items() if v == move_type_name)
    if species["type"] == move_type:
        return True
    if species["type"] == 14:
        return True
    return False


def main() -> int:
    moves = csv_rows("Docs/Specs/Combat/Data/Moves.csv")
    by_id = {row["MoveId"]: row for row in moves}
    passive_rows = [row for row in moves if row["Category"] == "Passive"]
    passive_ids = [row["MoveId"] for row in passive_rows]
    resolver = "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs"
    res_lines = lines_of(resolver)
    elig = "Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs"
    status_proc = "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs"
    util = "Assets/Scripts/Combat/Runtime/Engine/UtilityEffectExecutor.cs"
    equip = "Assets/Scripts/Combat/Runtime/Data/SpeciesMoveEquipRules.cs"
    slots = "Assets/Scripts/Combat/Runtime/Data/MoveLoadoutSlotRules.cs"
    instance = "Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs"
    damage = "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs"

    check("C01", len(passive_rows) == 30 and passive_ids == V5_IDS, f"Passive rows={len(passive_rows)} ids match the V5 thirty")
    hist: dict[str, int] = {}
    for row in passive_rows:
        hist[row["Rarity"]] = hist.get(row["Rarity"], 0) + 1
    hist_txt = " ".join(f"{name}:{hist.get(name, 0)}" for name in RARITY)
    check(
        "C02",
        [hist.get(name, 0) for name in RARITY] == [0, 2, 18, 3, 5, 2],
        f"rarity {hist_txt}",
    )
    check("C03", all(str(row["APCost"]) in ("0", "0.0") for row in passive_rows), "every passive APCost is 0")

    pools = csv_rows("Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    holders: dict[str, list[str]] = {pid: [] for pid in passive_ids}
    pool_moves: dict[str, list[str]] = {}
    flagship: dict[str, str] = {}
    off_type: dict[str, list[str]] = {}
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
        off_type[sid] = [p.strip() for p in (row.get("OffTypeMoves") or "").split("|") if p.strip()]
        for mid in ids:
            if mid in holders:
                holders[mid].append(sid)
    pooled = sorted(pid for pid, who in holders.items() if who)
    check(
        "C04",
        pooled == [
            "immutable_ledger", "kindling", "parallel_passive", "patience_passive",
            "status_resistance", "streamlined_flow", "uplink",
        ],
        f"pooled {pooled}",
    )

    species = species_assets()
    playable = sorted(sid for sid, sp in species.items() if sid not in ("ghost", "cofi_lootwak"))
    no_passive = [sid for sid in playable if not any(sid in who for who in holders.values())]
    check(
        "C05",
        no_passive == [
            "balloom", "deghoul", "forkrook", "gilarime", "keyper", "kitsauto",
            "kodiax", "kreechank", "marrowhead", "minefolk", "rattlestake",
        ],
        f"playable with no pooled passive: {no_passive}",
    )
    check(
        "C06",
        all(sp["secondary"] == 0 for sp in species.values()),
        f"secondary type is 0 on all {len(species)} species",
    )
    check(
        "C07",
        "public const int MaxPassiveMoves = 2;" in read(slots),
        f"two passive slots {slots}:{find_line(slots, 'MaxPassiveMoves = 2')}",
    )
    check(
        "C08",
        "moveType == ChainlingType.None" in read(equip)
        and "species.primaryType == ChainlingType.Meme" in read(equip)
        and "moveType == species.primaryType" in read(equip),
        f"typeless, primary match, or Meme primary {equip}:{find_line(equip, 'moveType == ChainlingType.None')}",
    )

    hold_lines = []
    for row in passive_rows:
        pid = row["MoveId"]
        all_hold = [sid for sid in sorted(species) if can_hold(sid, species[sid], row["BaseType"], pid, off_type)]
        play_hold = [sid for sid in all_hold if sid in playable]
        hold_lines.append(
            f"HOLD {pid} | {row['BaseType']} | learn={','.join(holders[pid]) or '-'} | "
            f"playable={len(play_hold)} | all={len(all_hold)}"
        )
    mined = [row["MoveId"] for row in passive_rows if row["BaseType"] == "Mined"]
    check("C09", mined == [], "no Mined passive row")
    meme_play = []
    for row in passive_rows:
        if row["BaseType"] != "Meme":
            continue
        meme_play.extend(
            sid for sid in playable if can_hold(sid, species[sid], "Meme", row["MoveId"], off_type)
        )
    check("C10", meme_play == [] and "ghost" in species and species["ghost"]["type"] == 14,
          "Meme passives equip on ghost only; no playable Meme body")
    check("C11", hist.get("Common", 0) == 0, "Common rarity has zero passive moves")

    type_ids = {}
    for row in passive_rows:
        type_ids.setdefault(row["BaseType"], []).append(row["MoveId"])
    missing_types = [TYPES[i] for i in range(1, 15) if TYPES[i] not in type_ids]
    check("C12", missing_types == ["Mined"], f"types with no passive identity: {missing_types}")

    code_blob = []
    root = os.path.join(SNAP, "Assets/Scripts")
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            if name.endswith(".cs"):
                code_blob.append(open(os.path.join(dirpath, name), encoding="utf-8", errors="replace").read())
    code = "\n".join(code_blob)
    check("C13", "double_spend_guard" not in code and "DoubleSpendGuard" not in code
          and "double_spend_guard" not in by_id, "Double-Spend Guard is absent from moves and scripts")
    absent = ["dry_fire", "script_cap", "cold_wallet", "pending_tx", "spark_post", "chip_post", "bedrock", "zero_balance"]
    check("C14", all(mid not in by_id for mid in absent), f"named unbuilt ids still absent: {absent}")

    eot_passive = find_line(resolver, "CheckPassiveTriggers(active, turn, PassiveTriggerPoint.EndOfTurn)")
    eot_status = find_line(resolver, "_statusProcessor.ProcessEndOfTurn(c, turn, turnTicks)")
    check("C20", 0 < eot_passive < eot_status, f"end-step passives {resolver}:{eot_passive} then status {resolver}:{eot_status}")
    bench = find_line(resolver, "TickBenchedRecharge(team, turn)")
    check("C21", bench > eot_status, f"bench recharge after the end step {resolver}:{bench}")
    pre = find_line(resolver, "ApplyFeeCollectorDrains(state)")
    trig = find_line(resolver, "ProcessStartOfTurnTriggersForTeam(state.team1, state.currentTurn)")
    regen_note = find_line(status_proc, "Turn-start passives run after this, so Low AP Surge sees the granted AP.")
    check("C22", 0 < trig < pre and regen_note > 0,
          f"regen note {status_proc}:{regen_note}; turn-start triggers {resolver}:{trig}; Fee Collector {resolver}:{pre}")
    chem = find_line(resolver, "ChemistryResult chemResult = _chemistry.Resolve(")
    mit = find_line(resolver, "ApplyDefensivePassiveMitigation(hitModifierContext, target, move, state.currentTurn)")
    dmg = find_line(resolver, "DamageCalculator.CalculateDamageDetailed(")
    kindle = find_line(resolver, "TryApplyKindling(state, attacker, target, state.currentTurn)")
    check("C23", 0 < chem < mit < dmg < kindle,
          f"hit order chemistry {chem} mitigation {mit} damage {dmg} kindling {kindle}")
    lived = find_line(resolver, "if (actualDelta > 0 && hpAfter > 0 && target.isAlive)")
    check("C24", 0 < lived < kindle and kindle - lived < 8, f"Kindling only if the foe lived {resolver}:{lived}")

    deep = by_id["deep_sustain"]
    sustain = by_id["sustain_regen"]
    check(
        "C30",
        deep["HealPercentMaxHP"] == sustain["HealPercentMaxHP"] == "3"
        and deep["TriggerCondition"] == sustain["TriggerCondition"] == "EndOfTurn"
        and deep["Rarity"] == sustain["Rarity"] == "Rare"
        and deep["Description"] == sustain["Description"]
        and not holders["deep_sustain"] and not holders["sustain_regen"],
        "Deep Sustain still copies Sustain Regen: 3% EndOfTurn Rare, same sentence, neither pooled",
    )

    dodge_line = find_line(resolver, "PassiveTriggerPoint.OnDodge, attacker, 0, move)")
    is_dodge = find_line(resolver, "bool isDodge = armedDodge || evaMult > accMult;")
    dodge_indent = len(res_lines[dodge_line - 1]) - len(res_lines[dodge_line - 1].lstrip())
    is_indent = len(res_lines[is_dodge - 1]) - len(res_lines[is_dodge - 1].lstrip())
    check(
        "C31",
        dodge_line > is_dodge and dodge_indent == is_indent,
        f"OnDodge {resolver}:{dodge_line} shares indent {dodge_indent} with isDodge {resolver}:{is_dodge}, so an accuracy miss still pings",
    )
    ping = by_id["reactive_ping"]
    check(
        "C32",
        "dodge" in ping["Description"].lower() and ping["TriggerCondition"] == "OnDodge"
        and not ping["UtilityEffects"] and not holders["reactive_ping"],
        "Reactive Ping card says dodge, trigger is OnDodge, no utility payload, unpooled",
    )

    meme_fn = find_line(resolver, "private bool ApplyMemeStage(")
    meme_set = find_line(resolver, "chainling.SetStage(stat, oldStage + stageDelta);", meme_fn)
    next_fn = find_line(resolver, "private void TryImmutableLedgerAp(", meme_fn)
    meme_gate = find_line(resolver, "FilterPositiveStage", meme_fn)
    check(
        "C33",
        meme_fn < meme_set < next_fn and (meme_gate == 0 or meme_gate > next_fn),
        f"ApplyMemeStage writes the stage with no Cipher Lock gate {resolver}:{meme_set}",
    )
    stage_gate = find_line(resolver, "clampedChange = BuffGate.FilterPositiveStage(")
    check(
        "C34",
        stage_gate > 0 and "MeleeAtk:2" in by_id["desperation_surge"]["StageChanges"]
        and "MeleeDef:2" in by_id["gecko_guard"]["StageChanges"],
        f"CSV stageChanges go through BuffGate {resolver}:{stage_gate}",
    )

    kindling = by_id["kindling"]
    check("C35", "Burn" in kindling["Description"] and "Kindled" not in kindling["Description"],
          f"kindling card: {kindling['Description']}")
    apply_kindled = find_line(resolver, "ApplyStatus(target, StatusId.Kindled, 1, attacker.instanceId, turn)")
    check("C36", apply_kindled > 0, f"engine applies Kindled for 1 turn {resolver}:{apply_kindled}")
    kindled_pct = find_line(status_proc, "ApplyEndOfTurnDamage(chainling, kindled, 0.06f")
    maxhp_dot = find_line(status_proc, "chainling.EffectiveMaxHP * damagePercent")
    burn_row = [row for row in csv_rows("Docs/Specs/Combat/Data/Statuses.csv") if row["StatusId"] == "Burn"]
    kindled_row = [row for row in csv_rows("Docs/Specs/Combat/Data/Statuses.csv") if row["StatusId"] == "Kindled"]
    check(
        "C37",
        kindled_pct > 0 and 0 < maxhp_dot < kindled_pct and burn_row == []
        and kindled_row and kindled_row[0]["EoTDamagePercent"] == "0.06",
        f"no Burn status; Kindled is 6% EffectiveMaxHP {status_proc}:{kindled_pct}",
    )

    unstable = by_id["unstable_code"]
    check(
        "C38",
        "can" in unstable["Description"].lower() and "100%" in unstable["UtilityEffects"]
        and unstable["TriggerCondition"] == "TurnStart" and not holders["unstable_code"],
        f"unstable_code says can; utility is {unstable['UtilityEffects']}",
    )

    flow = by_id["streamlined_flow"]
    floor_line = find_line(elig, "adjusted = move.apCost <= 0 ? Math.Max(0, adjusted) : Math.Max(1, adjusted);")
    check(
        "C39",
        "minimum 1" in flow["Description"]
        and "MoveAPDiscountWhileHPAbove:1:70" in flow["UtilityEffects"]
        and "ChangeStage:MeleeDef:-1" in flow["UtilityEffects"]
        and "HPAbovePercent:70" in flow["ResolveConditions"]
        and floor_line > 0,
        f"Def -1 is on the OnAction trigger; the 1 AP floor is separate {elig}:{floor_line}",
    )
    burst = by_id["low_ap_burst"]
    surge = by_id["low_ap_surge"]
    check(
        "C40",
        "APAtMost:2" in surge["ResolveConditions"] and "APAtMost:1" in burst["ResolveConditions"]
        and "APAtMost:2" not in burst["ResolveConditions"]
        and "2 AP or less" in surge["Description"] and "1 AP or less" in burst["Description"]
        and not holders["low_ap_surge"] and not holders["low_ap_burst"],
        "Surge gates at 2 AP after regen; Burst gates at 1. Both stay unpooled",
    )
    v5 = read("Docs/Combat/Design/PASSIVES_V5_ANALYSIS.md")
    check(
        "C75",
        "at 2 AP or less after regen" in v5 and "APAtMost:1" in burst["ResolveConditions"],
        "V5 recorded both gates at 2; the current Burst row is APAtMost:1",
    )
    wp6 = "Assets/Scripts/Combat/Tests/CombatIssuesMasterV3Wp6Tests.cs"
    check(
        "C76",
        "the gate is APAtMost:1" in read(wp6) and find_line(wp6, "Requested 2026-11-04") > 0,
        f"Wp6 test records the 2026-11-04 Burst retune {wp6}:{find_line(wp6, 'Requested 2026-11-04')}",
    )

    pressure = by_id["automated_pressure"]
    check(
        "C41",
        pressure["TriggerCondition"] == "OnTargeted" and "DrainAP:1" in pressure["UtilityEffects"]
        and "TargetedThisTurnAtMost:1" in pressure["ResolveConditions"]
        and pressure["BaseType"] == "Bot" and not holders["automated_pressure"],
        "Automated Pressure drains the first foe who targets the holder and is not in a pool",
    )
    fee = by_id["fee_collector"]
    fee_fn = find_line(resolver, "private void ApplyFeeCollectorDrains(")
    fee_gate = find_line(resolver, "if (foe == null || foe.currentAP <= holder.currentAP)", fee_fn)
    fee_speed = find_line(resolver, "ties go to the higher Speed", fee_fn)
    check(
        "C42",
        fee["BaseType"] == "Gas" and fee["TriggerCondition"] == "None" and not holders["fee_collector"]
        and fee_fn > 0 and fee_gate > fee_fn and fee_speed > fee_fn
        and "faster foe" in fee["Description"],
        f"Fee Collector drains a richer foe; speed breaks ties {resolver}:{fee_gate}",
    )
    gecko = by_id["gecko_guard"]
    check(
        "C43",
        gecko["BaseType"] == "Frozen" and gecko["TriggerOnce"].lower() == "true"
        and "MeleeDef:2" in gecko["StageChanges"] and "Speed:1" in gecko["StageChanges"]
        and gecko["HPThreshold"] == "50" and not holders["gecko_guard"],
        "Gecko Guard is once, Def +2 and Speed +1 below 50%, not in Gilarime's pool",
    )
    patience = by_id["patience_passive"]
    heal_line = find_line(resolver, "SustainHpUtility.ResolveAnchor(chainling, _resolverConfig) * 0.05f")
    check(
        "C44",
        "ChangeStage:MeleeDef:1:100%:Self:6" in patience["UtilityEffects"]
        and holders["patience_passive"] == ["hopoch"] and heal_line > 0,
        f"Patience Def cap 6, idle heal 5% of the sustain anchor {resolver}:{heal_line}",
    )
    spite_calls = [
        i for i, line in enumerate(res_lines, 1)
        if "TrySpiteCounter(" in line and "private void TrySpiteCounter" not in line
    ]
    check(
        "C45",
        len(spite_calls) == 1 and by_id["spite_counter"]["TriggerCondition"] == "None"
        and not holders["spite_counter"],
        f"Spite Counter has one call site {spite_calls} inside move-applied statuses",
    )
    check(
        "C46",
        find_line(resolver, "_rng.Check(0.60f") > 0 and by_id["double_or_nothing"]["Rarity"] == "Mythic"
        and by_id["double_or_nothing"]["BaseType"] == "Meme" and not holders["double_or_nothing"],
        f"Double-or-Nothing is a 60% coin {resolver}:{find_line(resolver, '_rng.Check(0.60f')}",
    )
    ledger_skip = find_line(resolver, "if (ledger && defender.hitsTakenThisTurn > 0)")
    hit_inc = find_line(resolver, "target.hitsTakenThisTurn++;")
    ledger_ap = find_line(resolver, "TryImmutableLedgerAp(target, state.currentTurn);")
    after = find_line(resolver, "PassiveTriggerPoint.AfterDamage, attacker, damage, move)")
    check(
        "C47",
        0 < ledger_skip and hit_inc < ledger_ap and holders["immutable_ledger"] == ["blockwyrm"],
        f"Ledger mitigation skips after the first hit {resolver}:{ledger_skip}; AP {resolver}:{ledger_ap}",
    )
    check(
        "C48",
        "attacker" in res_lines[find_line(resolver, "PassiveTriggerPoint.OnAttackMissed, target, 0, move)") - 1]
        and by_id["precision_focus"]["TriggerCondition"] == "OnMiss"
        and "when your attack misses" in by_id["precision_focus"]["Description"]
        and not holders["precision_focus"],
        "Precision Focus refunds the attacker who missed",
    )
    matrix = read("Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset")
    check("C49", len(re.findall(r"attackerType: 14\b", matrix)) == 0, "Meme has zero chemistry cells")
    def_id_clear = find_line(resolver, "move.utilityEffects != null && move.utilityEffects.Count > 0")
    check(
        "C50",
        def_id_clear > 0 and by_id["on_hit_momentum"]["UtilityEffects"].startswith("ChangeStage:"),
        f"a utility payload clears the hardcoded id branch {resolver}:{def_id_clear}",
    )
    resist_line = find_line(util, 'string.Equals(move.definitionId, "status_resistance"')
    longest = find_line(util, "_statusProcessor.CleanseLongestRemaining")
    check(
        "C51",
        resist_line > 0 and longest > resist_line and holders["status_resistance"] == ["hopoch"]
        and "50%" in by_id["status_resistance"]["UtilityEffects"]
        and "longest-lasting" in by_id["status_resistance"]["Description"],
        f"Status Resistance cleanses the longest debuff at 50% {util}:{longest}",
    )
    check(
        "C52",
        by_id["firewall_passive"]["DisplayName"] == "Cipher Screen"
        and "IncomingDamageMitigation:25%:Projectile" in by_id["firewall_passive"]["UtilityEffects"]
        and not holders["firewall_passive"],
        "Cipher Screen is the Encrypted 25% projectile cut and it is unpooled",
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
        "Turn Start AP Gain is +1 AP, Epic, typeless, unpooled",
    )
    check(
        "C58",
        "IncomingDamageMitigation:20%" in by_id["defensive_reflex"]["UtilityEffects"]
        and "NextMoveAPSurcharge:1" in by_id["defensive_reflex"]["UtilityEffects"]
        and "HitsTakenThisTurnAtMost:1" in by_id["defensive_reflex"]["ResolveConditions"]
        and not holders["defensive_reflex"],
        "Defensive Reflex mitigates every hit and the surcharge condition is the first hit",
    )
    check(
        "C92",
        0 < hit_inc < after and "count <= (int)condition.threshold" in read("Assets/Scripts/Combat/Runtime/Data/MoveResolveProfile.cs"),
        f"hitsTaken increments at {resolver}:{hit_inc} before AfterDamage at {resolver}:{after}; AtMost 1 still passes that first hit",
    )
    counter_line = find_line(resolver, 'defId == "conductive_counter" && other != null')
    window = " ".join(res_lines[counter_line - 1:counter_line + 5])
    check(
        "C59",
        counter_line > 0 and "ContactType.Contact" in window and "MarkOncePerTurn" in window
        and "0.15f" in window and not holders["conductive_counter"],
        f"Conductive Counter is contact, 15%, once a turn {resolver}:{counter_line}",
    )
    note_stage = find_line(resolver, "NoteUplinkAlly(source.instanceId, stageTarget.instanceId)")
    note_status = find_line(resolver, "NoteUplinkAlly(source.instanceId, statusTarget.instanceId)")
    stage_window = " ".join(res_lines[max(0, note_stage - 3):note_stage])
    check(
        "C60",
        note_stage > 0 and note_status > 0
        and "appliedStage > 0 && stageTarget != source" in stage_window
        and holders["uplink"] == ["validape"],
        f"Uplink pays an ally for a buff status {resolver}:{note_status} or a positive stage {resolver}:{note_stage}",
    )

    assets_dir = os.path.join(SNAP, "Assets/Data/Combat/Moves")
    missing_assets = [pid for pid in passive_ids if not os.path.exists(os.path.join(assets_dir, f"Move_{pid}.asset"))]
    cat4 = 0
    for name in os.listdir(assets_dir):
        if not name.endswith(".asset"):
            continue
        text = open(os.path.join(assets_dir, name), encoding="utf-8", errors="replace").read()
        if re.search(r"^\s*category: 4\s*$", text, re.M):
            cat4 += 1
    check("C61", missing_assets == [] and cat4 == 30, f"Move_ assets present; category Passive (4) count={cat4} missing={missing_assets}")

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
        at_or_below = [row for row in others if RANK[row["Rarity"]] <= body]
        if above or len(step) > 1 or len(at_or_below) < 3:
            band_fail.append(f"{sid}:above={above}:step={step}:low={len(at_or_below)}")
    check("C62", band_fail == [], f"wild band failures: {band_fail}")
    check("C63", starter_fail == [], f"starter top-rarity failures: {starter_fail}")
    check(
        "C64",
        "Signature is Patience" in species["hopoch"]["notes"] and flagship.get("hopoch") == "yield_spike",
        "Hopoch.asset still calls Patience the signature; the pool flagship is yield_spike",
    )
    check(
        "C65",
        flagship.get("kitsauto") == "fox_feint" and by_id["fox_feint"]["Rarity"] == "Epic"
        and "automated_pressure" not in pool_moves.get("kitsauto", []),
        "Kitsauto signature stays Fox Feint; Automated Pressure stays out",
    )
    anchor = read("Assets/Scripts/Combat/Runtime/Services/SustainHpUtility.cs")
    check("C66", "SustainAnchor.Max" in anchor and "CoreMaxHP" in anchor, "heals read CoreMaxHP unless the board is set to Max")
    check("C67", find_line(instance, "public int CoreMaxHP") > 0, f"CoreMaxHP {instance}:{find_line(instance, 'public int CoreMaxHP')}")

    once_add = find_line(resolver, "chainling.triggeredPassiveIds.Add(move.instanceId)")
    trigger_call = find_line(resolver, "bool applied = TriggerPassiveMove(")
    applied_skip = find_line(resolver, "if (!applied)", once_add)
    heal_guard = find_line(resolver, "if (move.healPercentMaxHP > 0 && chainling.currentHP > 0)")
    check(
        "C77",
        0 < trigger_call < once_add < applied_skip and heal_guard > 0
        and "triggerOncePerBattle" in res_lines[once_add - 2]
        and by_id["emergency_recovery"]["TriggerOnce"].lower() == "true"
        and by_id["emergency_recovery"]["HealPercentMaxHP"] == "15"
        and by_id["emergency_recovery"]["HPThreshold"] == "25",
        f"once flag is stored at {resolver}:{once_add} after TriggerPassiveMove and before the applied check at {resolver}:{applied_skip}; the heal at {resolver}:{heal_guard} requires current HP above 0",
    )

    add_block = find_line(instance, "public bool AddBlock(MitigationSource source, bool @override = false)")
    refuse = find_line(instance, "if (!@override)", add_block)
    armor_note = find_line(instance, "without disturbing ordinary mitigation such as Armor")
    extra = find_line(damage, "modifierContext.additionalMitigation")
    check(
        "C78",
        add_block > 0 and refuse > add_block and armor_note > 0 and extra > 0,
        f"one intact block {instance}:{refuse}; Armor stays ordinary mitigation {instance}:{armor_note}; passive mitigation multiplies in {damage}:{extra}",
    )
    wall_rows = []
    for row in moves:
        for part in (row.get("UtilityEffects") or "").split("|"):
            if part.startswith("WallHitRetaliation:"):
                wall_rows.append(f"{row['MoveId']}:{part}")
    check(
        "C79",
        wall_rows and all(":1:" in part or part.endswith(":1") for part in wall_rows),
        f"authored wall hit drains {wall_rows}",
    )
    mods = csv_rows("Docs/Specs/Combat/Data/Modifiers.csv")
    dur = [row["SectionId"] for row in mods if str(row.get("SectionId", "")).startswith("8.1-")]
    check(
        "C80",
        dur == ["8.1-a", "8.1-b", "8.1-c", "8.1-d", "8.1-e"]
        and "8.1-" in read("Assets/Scripts/Combat/Runtime/Services/PassiveMaxHpUtility.cs"),
        f"DUR MaxHP% modifiers {dur} read by PassiveMaxHpUtility",
    )
    check(
        "C81",
        "Bulwark Blow" in species["blockwyrm"]["notes"] and flagship.get("blockwyrm") == "immutable_ledger",
        "Blockwyrm.asset still names Bulwark Blow; the pool flagship is immutable_ledger",
    )
    check(
        "C82",
        "Shattered Armor" in species["marrowhead"]["notes"] and "shattered_armor" not in pool_moves.get("marrowhead", []),
        "Marrowhead.asset still lists Shattered Armor; the pool does not",
    )
    check(
        "C83",
        "Desperation Surge" in species["balloom"]["notes"] and "desperation_surge" not in pool_moves.get("balloom", []),
        "Balloom.asset names Desperation Surge; the pool does not",
    )
    shattered = by_id["shattered_armor"]
    check(
        "C84",
        "super-effective" in shattered["Description"].lower() and not shattered["UtilityEffects"]
        and find_line(resolver, 'string.Equals(move.definitionId, "shattered_armor"') > 0
        and not holders["shattered_armor"],
        "Shattered Armor is an id branch, super-effective only, unpooled",
    )
    stake = by_id["stake_refund"]
    check(
        "C85",
        stake["TriggerCondition"] == "OnBuffExpired" and "GainAP:1" in stake["UtilityEffects"]
        and stake["BaseType"] == "Staked" and stake["Rarity"] == "Epic" and not holders["stake_refund"],
        "Stake Refund is Epic Staked, +1 AP when a buff expires, unpooled",
    )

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
    check("C69", all(mid not in by_id for mid in ["double_spend_guard", "dry_fire", "script_cap"]),
          "the V5 ship list is still unbuilt")
    check(
        "C70",
        "landed hit" in by_id["meme_momentum"]["Description"]
        and "miss" in by_id["meme_momentum"]["Description"].lower()
        and not holders["meme_momentum"],
        "Meme Momentum's card already states the miss drain",
    )
    check("C86", len(playable) == 17 and len(species) == 19, f"playable {len(playable)} database {len(species)}")
    check("C87", flagship.get("hopoch") == "yield_spike" and "patience_passive" in pool_moves["hopoch"]
          and "status_resistance" in pool_moves["hopoch"], "Hopoch still learns both Patience and Status Resistance under Yield Spike")

    doc = open(DOC, encoding="utf-8").read() if os.path.exists(DOC) else ""
    sim_text = open(SIM_OUT, encoding="utf-8").read() if os.path.exists(SIM_OUT) else ""
    sim_lines = [
        line.strip() for line in sim_text.splitlines()
        if line.startswith(("SIM ", "GATE ", "JITTER ", "TRIG ", "CONTRIB ", "BASE ", "HOLD "))
    ]
    if doc:
        missing_ids = [cid for cid, _ok, _detail in CLAIMS if cid not in doc]
        check("C71", missing_ids == [], f"doc missing check ids: {missing_ids}")
        missing_sim = [line for line in sim_lines if line not in doc]
        check("C72", missing_sim == [], f"doc missing {len(missing_sim)} sim lines" + (f" first={missing_sim[0]}" if missing_sim else ""))
        missing_inv = [line for line in INV if line not in doc]
        check("C73", missing_inv == [], f"doc missing {len(missing_inv)} INV lines")
        missing_hold = [line for line in hold_lines if line not in doc]
        check("C88", missing_hold == [], f"doc missing {len(missing_hold)} HOLD lines")
        check("C74", doc.count("PROPOSAL") >= 5, "analysis labels proposals")
        check("C89", "No proposal changes a learn-pool membership" in doc, "doc keeps the learn-pool constraint")
    else:
        check("C71", False, f"analysis doc missing at {DOC}")
        check("C72", False, "sim lines not checked because the doc is absent")
        check("C73", False, "inventory not checked against a missing doc")
        check("C74", False, "doc absent")
        check("C88", False, "HOLD lines not checked")
        check("C89", False, "doc absent")

    passed = sum(1 for _cid, ok, _detail in CLAIMS if ok)
    failed = len(CLAIMS) - passed
    out_lines = [f"TALLY pass={passed} fail={failed} claims={len(CLAIMS)}"]
    for cid, ok, detail in CLAIMS:
        out_lines.append(f"{'PASS' if ok else 'FAIL'} {cid} {detail}")
    out_lines.append(f"INV_COUNT {len(INV)}")
    out_lines.extend(INV)
    out_lines.extend(hold_lines)
    out_lines.append(f"PLAYABLE {' '.join(playable)}")
    text = "\n".join(out_lines) + "\n"
    out_path = os.environ.get("CB_CHECK_OUT", "/opt/cursor/artifacts/passives_v6_check.out")
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write(text)
    sys.stdout.write(text)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
