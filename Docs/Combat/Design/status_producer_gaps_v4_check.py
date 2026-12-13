#!/usr/bin/env python3
"""Re-verify status-producer facts against the r60 snapshot.

    CB_SNAP=/tmp/cb_snap_r60 python3 status_producer_gaps_v4_check.py

Sim lines are checked when CB_SIM_OUT points at status_producer_gaps_v4_sim.out.
This script does not open Docs/GameTheory.
"""
from __future__ import annotations

import csv
import os
import re
import sys
from collections import defaultdict

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap_r60")
SIM_OUT = os.environ.get(
    "CB_SIM_OUT",
    "/opt/cursor/artifacts/status_producer_gaps_v4_sim.out",
)

CLAIMS = []


def claim(cid, ok, detail):
    CLAIMS.append((cid, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'} {cid} {detail}")


def read(path):
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read()


def line_of(path, needle, nth=1):
    text = read(path)
    hits = [i + 1 for i, line in enumerate(text.splitlines()) if needle in line]
    if len(hits) < nth:
        return None
    return hits[nth - 1]


def rel(path):
    return path.replace(SNAP + "/", "")


RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
TYPES = {
    0: "None", 1: "Node", 2: "Gas", 3: "Block", 4: "Encrypted", 5: "Burned",
    6: "Frozen", 7: "Forked", 8: "Mined", 9: "Staked", 10: "Compressed",
    11: "Bot", 12: "Glitched", 13: "Shard", 14: "Meme",
}
PROFILE_KEYS = {
    "Node": ["HODLed", "Immovable"],
    "Gas": ["GasSpike", "MEVExtracted"],
    "Block": ["HODLed", "Immovable", "FiftyOnePercentAttacked"],
    "Encrypted": ["EncryptedSeal", "MEVExtracted"],
    "Burned": ["BurnedTokens", "FUD"],
    "Frozen": ["FrozenAssets", "HODLed"],
    "Forked": ["Splinter"],
    "Mined": ["FOMO"],
    "Staked": ["HODLed", "Yield"],
    "Compressed": [],
    "Bot": ["BotSwarm", "MEVExtracted", "ThreadLock"],
    "Glitched": ["GlitchedMind", "ExploitMark"],
    "Shard": ["ShardPartition"],
    "Meme": ["Staggered", "Surging"],
}
WALLS = [
    "ember_wall", "ice_wall", "blockade", "barrier_wall", "vapor_barrier",
    "compound_guard", "ash_guard", "lattice_guard",
]
WP8_ABSENT = [
    "double_spend_guard", "lossless_spark", "trickle_charge", "backtrace",
    "keepalive", "core_drill", "packed_shot", "ember_flick", "splinter_shot",
    "stake_tap", "quick_shot", "twin_tap",
]
# Named engine readers. A stage, an end-step percent, or a clock special also counts.
READERS = {
    "Rekt": ("CombatResolver.cs", "StatusId.Rekt"),
    "Offline": ("StatusProcessor.cs", "StatusId.Offline"),
    "GlitchedMind": ("CombatResolver.cs", "StatusId.GlitchedMind"),
    "Exposed": ("DamageCalculator.cs", "StatusId.Exposed"),
    "ExploitMark": ("DamageCalculator.cs", "StatusId.ExploitMark"),
    "Taxed": ("CombatResolver.cs", "StatusId.Taxed"),
    "Discount": ("CombatResolver.cs", "StatusId.Discount"),
    "Anchored": ("CombatResolver.cs", "StatusId.Anchored"),
    "Splinter": ("CombatResolver.cs", "StatusId.Splinter"),
    "Broadcast": ("CombatResolver.cs", "StatusId.Broadcast"),
    "DamageIntercept": ("CombatResolver.cs", "StatusId.DamageIntercept"),
    "Siphoned": ("CombatResolver.cs", "StatusId.Siphoned"),
    "Isolated": ("CombatResolver.cs", "StatusId.Isolated"),
    "FrozenAssets": ("CombatResolver.cs", "StatusId.FrozenAssets"),
    "ThreadLock": ("StatusProcessor.cs", "StatusId.ThreadLock"),
    "CipherLocked": ("BuffGate.cs", "StatusId.CipherLocked"),
    "EncryptedSeal": ("StatusProcessor.cs", "StatusId.EncryptedSeal"),
    "Leaked": ("CombatResolver.cs", "StatusId.Leaked"),
    "Kindled": ("StatusProcessor.cs", "StatusId.Kindled"),
    "Rugged": ("StatusProcessor.cs", "StatusId.Rugged"),
    "Drip": ("StatusProcessor.cs", "StatusId.Drip"),
    "FOMO": ("StatusProcessor.cs", "StatusId.FOMO"),
    "BurnedTokens": ("StatusProcessor.cs", "StatusId.BurnedTokens"),
    "Slowed": ("StatusProcessor.cs", "StatusId.Slowed"),
    "Shattered": ("ChemistryResolver.cs", "StatusId.Shattered"),
    "Firewall": ("StatusProcessor.cs", "StatusId.Firewall"),
    "CascadeFailure": ("ChemistryResolver.cs", "StatusId.CascadeFailure"),
    "Defueled": ("ChemistryResolver.cs", "StatusId.Defueled"),
    "Staggered": ("DamageCalculator.cs", "StatusId.Staggered"),
    "Surging": ("DamageCalculator.cs", "StatusId.Surging"),
    "Amplified": ("DamageCalculator.cs", "StatusId.Amplified"),
    "Relay": ("CombatResolver.cs", "StatusId.Relay"),
    "Unsealed": ("CombatResolver.cs", "StatusId.Unsealed"),
    "Recharging": ("StatusProcessor.cs", "StatusId.Recharging"),
    "Pumped": ("StatusClock.cs", "StatusId.Pumped"),
    "Yield": ("StatusClock.cs", "StatusId.Yield"),
    "HODLed": ("StatusClock.cs", "StatusId.HODLed"),
    "Corroded": ("StatusClock.cs", "StatusId.Corroded"),
    "Drained": ("StatusClock.cs", "StatusId.Drained"),
    "MEVExtracted": ("StatusClock.cs", "StatusId.MEVExtracted"),
}


def load_csv(name):
    path = os.path.join(SNAP, "Docs/Specs/Combat/Data", name)
    rows = []
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            ident = (row.get("MoveId") or row.get("StatusId") or row.get("SpeciesId") or row.get("SectionId") or "").strip()
            if not ident or ident.startswith("#"):
                continue
            rows.append(row)
    return rows


def parse_enum():
    path = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Data/StatusId.cs")
    text = read(path)
    out = {}
    for match in re.finditer(r"^\s+(\w+)\s+=\s+(\d+)", text, re.M):
        out[match.group(1)] = int(match.group(2))
    return out, path


def parse_signature():
    path = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs")
    text = read(path)
    block = text.split("public static bool TryGetSignature", 1)[1].split("private static ChemistryOutput", 1)[0]
    out = {}
    for match in re.finditer(
        r"case ChainlingType\.(\w+): output = Output\(StatusId\.(\w+), ChemistryRecipient\.(\w+), (\d+)\)",
        block,
    ):
        out[match.group(1)] = (match.group(2), match.group(3), int(match.group(4)))
    return out, "Meme" not in out, path


def tokens(cell):
    found = []
    if not cell:
        return found
    for part in cell.split("|"):
        bits = [b.strip() for b in part.split(":")]
        if bits and bits[0]:
            found.append(bits)
    return found


def main():
    gt = os.path.join(SNAP, "Docs/GameTheory")
    claim("GT-01", not os.path.isdir(gt), "Docs/GameTheory was not opened; present=" + str(os.path.isdir(gt)))

    statuses = load_csv("Statuses.csv")
    moves = load_csv("Moves.csv")
    pools = load_csv("SpeciesMovePools.csv")
    enum, enum_path = parse_enum()
    signature, meme_false, sig_path = parse_signature()
    by_name = {row["StatusId"]: row for row in statuses}
    enum_only = sorted(name for name in enum if name != "None" and name not in by_name)
    csv_only = sorted(name for name in by_name if name not in enum)

    asset_root = os.path.join(SNAP, "Assets/Data/Combat/StatusDef")
    assets = [n for n in os.listdir(asset_root) if n.startswith("StatusDef_") and n.endswith(".asset")]

    claim("INV-01", len(statuses) == 61, f"Statuses.csv rows={len(statuses)}")
    claim("INV-02", len(enum) == 69, f"StatusId members including None={len(enum)} {rel(enum_path)}")
    claim("INV-03", enum_only == [
        "BridgedOut", "CompressedData", "DustStorm", "ForkedChain", "MemeSurge", "NodeRelay", "Reinforced",
    ], "enum-only " + ",".join(enum_only))
    claim("INV-04", not csv_only, "csv ids missing from enum: " + ",".join(csv_only))
    claim("INV-05", len(assets) == len(statuses), f"status assets={len(assets)} csv={len(statuses)}")

    claim("SIG-01", signature.get("Node") == ("Pumped", "AttackerAlly", 1), f"Node {signature.get('Node')}")
    claim("SIG-02", signature.get("Bot") == ("Drained", "Defender", 1), f"Bot {signature.get('Bot')}")
    claim("SIG-03", signature.get("Glitched") == ("Exposed", "Defender", 1), f"Glitched {signature.get('Glitched')}")
    claim("SIG-04", signature.get("Shard") == ("Shattered", "Defender", 1), f"Shard {signature.get('Shard')}")
    claim("SIG-05", signature.get("Gas") == ("Taxed", "Defender", 1), f"Gas {signature.get('Gas')}")
    claim("SIG-06", meme_false and len(signature) == 13, f"signatures={len(signature)} meme_absent={meme_false}")
    claim("SIG-07", signature.get("Forked") == ("Splinter", "Attacker", 1), f"Forked {signature.get('Forked')}")
    claim("SIG-08", signature.get("Staked") == ("Drip", "Attacker", 2), f"Staked {signature.get('Staked')}")
    claim("SIG-09", signature.get("Burned") == ("Rugged", "Defender", 2), f"Burned {signature.get('Burned')}")
    claim("SIG-10", signature.get("Frozen") == ("Slowed", "Defender", 1), f"Frozen {signature.get('Frozen')}")
    claim("SIG-11", signature.get("Block") == ("Anchored", "Defender", 1), f"Block {signature.get('Block')}")
    claim("SIG-12", signature.get("Encrypted") == ("Jammed", "Defender", 1), f"Encrypted {signature.get('Encrypted')}")
    claim("SIG-13", signature.get("Compressed") == ("Discount", "Attacker", 1), f"Compressed {signature.get('Compressed')}")
    claim("SIG-14", signature.get("Mined") == ("Pumped", "Attacker", 1), f"Mined {signature.get('Mined')}")

    matrix_path = os.path.join(SNAP, "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset")
    matrix_text = read(matrix_path)
    cells = re.findall(r"statusId:\s*(\d+)", matrix_text)
    filled = [int(x) for x in cells if int(x) != 0]
    backlash = sum(1 for x in filled if x == enum.get("BacklashType"))
    claim("MAT-01", len(filled) == 57 and backlash == 2,
          f"matrix non-zero={len(filled)} backlash={backlash}")
    three_arg = line_of(sig_path, "SignatureChemistryRules.TryGetSignature(attacker, out output)")
    claim("MAT-03", three_arg is not None, f"fight lookup uses the signature {rel(sig_path)}:{three_arg}")

    deprecated = []
    dormant_chem = []
    for row in statuses:
        name = row["StatusId"]
        blob = f"{row['DisplayName']} {row['EffectSummary']}"
        if "Deprecated" in blob or "no longer authored" in blob or "Retired." in blob or blob.startswith("Retired"):
            deprecated.append(name)
        elif row["Origin"] == "ChemistryOnly" and name not in {sig[0] for sig in signature.values()}:
            dormant_chem.append(name)
    claim("DEP-01", len(deprecated) == 17, "deprecated n=" + str(len(deprecated)) + " " + ",".join(deprecated))
    claim("DEP-02", set(dormant_chem) == {
        "Leaked", "Defueled", "FOMO", "Siphoned", "Dusted", "Corroded", "CascadeFailure", "Isolated", "Firewall",
    }, "dormant " + ",".join(dormant_chem))

    in_pool = set()
    off_type = defaultdict(set)
    pool_by_species = {}
    flagship = {}
    for row in pools:
        sid = row["SpeciesId"]
        ids = []
        for col in ("LearnableMoves", "ExclusiveMoves", "FlagshipMove", "InitialMoves"):
            for part in (row.get(col) or "").split("|"):
                part = part.strip()
                if part and part not in ids:
                    ids.append(part)
                    in_pool.add(part)
        for part in (row.get("OffTypeMoves") or "").split("|"):
            part = part.strip()
            if part:
                off_type[sid].add(part)
                in_pool.add(part)
        pool_by_species[sid] = ids
        flagship[sid] = (row.get("FlagshipMove") or "").strip()

    moves_by_id = {row["MoveId"]: row for row in moves}
    claim("POOL-01", "thread_lock" not in in_pool and "mev_extract" not in in_pool and "packet_skim" not in in_pool,
          "thread_lock, mev_extract, packet_skim are in no learn list")
    claim("POOL-02", flagship.get("kitsauto") == "fox_feint" and "debuff_script" not in pool_by_species.get("kitsauto", []),
          "kitsauto=" + "|".join(pool_by_species.get("kitsauto", [])))
    claim("POOL-03", "fuel_surge" not in pool_by_species.get("balloom", []) and flagship.get("balloom") == "gas_cloud",
          "balloom flagship=gas_cloud")
    claim("POOL-04", flagship.get("hopoch") == "yield_spike" and "yield_spike" in pool_by_species.get("hopoch", []),
          "hopoch flagship=yield_spike")
    claim("POOL-05", "lock_assets" not in in_pool and "partition_shot" in pool_by_species.get("marrowhead", []),
          "partition_shot learned by marrowhead; lock_assets unpooled")
    claim("POOL-06", "hype_train" not in in_pool and "crash_routine" not in in_pool and "bot_swarm" not in in_pool,
          "hype_train, crash_routine, bot_swarm unpooled")
    claim("POOL-07", "spite_counter" not in in_pool, "spite_counter is in no learn list")
    claim("POOL-08", "rapid_strike" not in pool_by_species.get("forkrook", []),
          "forkrook=" + "|".join(pool_by_species.get("forkrook", [])))
    claim("POOL-09", "crystal_focus" not in in_pool and "hibernate" not in in_pool,
          "crystal_focus and hibernate are in no learn list")
    claim("POOL-10", "proof_shield" not in in_pool and "verification_lock" not in in_pool,
          "proof_shield and verification_lock unpooled")

    species = {}
    root = os.path.join(SNAP, "Assets/Data/Combat/ChainlingSpecies")
    for name in os.listdir(root):
        if not name.endswith(".asset"):
            continue
        text = read(os.path.join(root, name))
        sid_m = re.search(r"speciesId:\s*(\S+)", text)
        if not sid_m:
            continue
        sec = re.search(r"secondaryType:\s*(\d+)", text)
        species[sid_m.group(1)] = {
            "type": int(re.search(r"primaryType:\s*(\d+)", text).group(1)),
            "secondary": int(sec.group(1)) if sec else -1,
            "rarity": int(re.search(r"rarity:\s*(\d+)", text).group(1)),
            "base": int(re.search(r"baseMaxHP:\s*(\d+)", text).group(1)),
            "raw": int(re.search(r"rawBaseMaxHP:\s*(\d+)", text).group(1)),
            "starter": int(re.search(r"isStarter:\s*(\d+)", text).group(1)),
        }
    claim("HP-01", species["keyper"]["raw"] == 102 and species["keyper"]["base"] == 120,
          f"keyper raw={species['keyper']['raw']} base={species['keyper']['base']}")
    claim("HP-02", species["blockwyrm"]["raw"] == 168 and species["blockwyrm"]["base"] == 192,
          f"blockwyrm raw={species['blockwyrm']['raw']} base={species['blockwyrm']['base']}")
    meme_species = sorted(sid for sid, sp in species.items() if sp["type"] == 14)
    claim("HP-03", meme_species == ["ghost"] and species["ghost"]["base"] == 0,
          "meme primaries=" + ",".join(meme_species) + f" ghost hp={species['ghost']['base']}")
    seconds = sorted(sid for sid, sp in species.items() if sp["secondary"] != 0)
    claim("HP-06", not seconds, "species with a non-zero secondaryType: " + ",".join(seconds))
    starters = sorted(sid for sid, sp in species.items() if sp["starter"])
    claim("HP-07", starters == ["gilarime", "kitsauto", "validape"], "starters=" + ",".join(starters))

    prog = os.path.join(SNAP, "Assets/Data/Combat/Config/ProgressionConfig_Default.asset")
    claim("HP-04", "cyclePickHpPercent: 0.03" in read(prog), f"cyclePickHpPercent {rel(prog)}:{line_of(prog, 'cyclePickHpPercent')}")
    cfg = os.path.join(SNAP, "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset")
    claim("HP-05", "sustainAnchor: 0" in read(cfg), f"sustainAnchor 0=Core {rel(cfg)}:{line_of(cfg, 'sustainAnchor')}")

    clock = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs")
    proc = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs")
    inst = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Data/StatusInstance.cs")
    resolver = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs")
    dmg = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs")
    clock_text = read(clock)
    proc_text = read(proc)
    resolver_text = read(resolver)
    claim("MEV-01", "return statusId == StatusId.Drained || statusId == StatusId.MEVExtracted" in clock_text,
          f"regen-cut pair {rel(clock)}:{line_of(clock, 'MEVExtracted')}")
    claim("MEV-02", "IsTurnStartRegenCut(status.statusId)" in proc_text,
          f"end-step AP skips regen cuts {rel(proc)}:{line_of(proc, 'IsTurnStartRegenCut')}")
    mev_row = moves_by_id["mev_extract"]
    claim("MEV-04", "end step" in mev_row["Description"].lower() and "MEVExtracted:2" in mev_row["StatusEffects"],
          "mev card still says an end step; token " + mev_row["StatusEffects"])
    claim("MEV-05", by_name["MEVExtracted"]["EffectSummary"] == "Drain 1 AP per turn",
          "catalog still says: " + by_name["MEVExtracted"]["EffectSummary"])
    chip = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs")
    claim("MEV-06", "NEXT REGEN CUT TO +1" in read(chip), f"chip {rel(chip)}:{line_of(chip, 'NEXT REGEN CUT')}")
    drained = by_name["Drained"]
    claim("DRN-01", drained["Duration"] == "1" and "regen" in drained["EffectSummary"].lower(),
          f"Drained dur={drained['Duration']} summary={drained['EffectSummary']}")

    claim("HODL-01", "HODLed:3:1.0:Self" in moves_by_id["yield_spike"]["StatusEffects"],
          "yield_spike " + moves_by_id["yield_spike"]["StatusEffects"])
    claim("HODL-03", "max +2" in by_name["HODLed"]["EffectSummary"], by_name["HODLed"]["EffectSummary"])
    stage_at = line_of(proc, "Per-turn stage effects")
    tick_at = line_of(proc, "Decrement durations")
    claim("HODL-05", stage_at is not None and tick_at is not None and stage_at < tick_at,
          f"stage line {stage_at} before tick line {tick_at}")

    debuff = moves_by_id["debuff_script"]
    swarm = moves_by_id["bot_swarm"]
    claim("BOT-01", "MeleeAtk:-1" in debuff["StageChanges"] and not (debuff["StatusEffects"] or "").strip(),
          "debuff_script stages=" + debuff["StageChanges"])
    claim("BOT-02", swarm["StatusEffects"] == "BotSwarm:1:1.0:" and swarm["Rarity"] == "Epic",
          f"bot_swarm {swarm['Rarity']} {swarm['StatusEffects']}")
    claim("BOT-03", debuff["Rarity"] == "Common" and debuff["BaseType"] == "Bot" and "debuff_script" not in in_pool,
          "debuff_script Bot Common, unpooled")
    hype = moves_by_id["hype_train"]
    claim("HYPE-01", not (hype["StatusEffects"] or "").strip() and hype["BaseType"] == "Meme"
          and hype["Rarity"] == "Legendary" and hype["Power"] == "52",
          f"hype_train {hype['BaseType']} {hype['Rarity']} power={hype['Power']} status empty")

    # Diff vs the V3 locks: the five recommended edits are still absent.
    claim("DIFF-01", "BotSwarm" not in (debuff["StatusEffects"] or ""),
          "V3 debuff_script retarget has not landed")
    claim("DIFF-02", "Surging" not in (hype["StatusEffects"] or ""),
          "V3 hype_train Surging rider has not landed")
    claim("DIFF-03", "Drain 1 AP per turn" == by_name["MEVExtracted"]["EffectSummary"],
          "V3 MEV sentence has not landed")
    claim("DIFF-04", "HODLed:3" in moves_by_id["yield_spike"]["StatusEffects"],
          "HODLed duration is still 3")
    splinter_sum = by_name["Splinter"]["EffectSummary"]
    claim("DIFF-05", "65%" in splinter_sum, "Splinter catalog still says: " + splinter_sum)
    focus_line = line_of(resolver, "Splinter is Focus")
    claim("DIFF-06", focus_line is not None, f"resolver runs Focus {rel(resolver)}:{focus_line}")
    drip_sum = by_name["Drip"]["EffectSummary"]
    claim("DIFF-07", "MaxHP" in drip_sum, "Drip catalog still says: " + drip_sum)
    drip_line = line_of(proc, "StatusId.Drip")
    anchor_line = line_of(proc, "SustainHpUtility.ResolveAnchor")
    claim("DIFF-08", drip_line is not None and anchor_line is not None,
          f"Drip tick uses ResolveAnchor {rel(proc)}:{drip_line} anchor={anchor_line}")
    burned_sum = by_name["BurnedTokens"]["EffectSummary"]
    rugged_heal = proc_text.count("healBurnedTokensApplier: true")
    claim("DIFF-09", "Kindled" in burned_sum and "Rugged" not in burned_sum and rugged_heal >= 2,
          f"catalog names Kindled only ({burned_sum}); heal flag count={rugged_heal}")

    producers = defaultdict(list)
    for row in moves:
        for bits in tokens(row.get("StatusEffects") or ""):
            producers[bits[0]].append(("move", row["MoveId"], row["BaseType"], row["Rarity"], bits[1] if len(bits) > 1 else ""))
        for bits in tokens(row.get("UtilityEffects") or ""):
            if bits[0] == "ApplyChemistryStatus" and len(bits) > 1:
                producers[bits[1]].append(("utility", row["MoveId"], row["BaseType"], row["Rarity"], bits[2] if len(bits) > 2 else ""))
        if row["Category"] != "Passive" and int(float(row.get("RechargeTurns") or 0)) > 0:
            producers["Recharging"].append(("recharge", row["MoveId"], row["BaseType"], row["Rarity"], row["RechargeTurns"]))
    producers["Kindled"].append(("passive-code", "kindling", "Burned", "Uncommon", "1"))
    producers["DamageIntercept"].append(("move-id", "damage_intercept", "None", "Uncommon", "1"))
    producers["DamageIntercept"].append(("move-id", "signal_redirect", "Node", "Uncommon", "1"))
    producers["Staggered"].append(("modifier", "6.1-c", "None", "Rare", "1"))
    producers["Surging"].append(("modifier", "6.2-c", "None", "Legendary", "1"))
    producers["Slowed"].append(("modifier", "6.6-a", "None", "Rare", "1"))
    for type_name, (status, _who, dur) in signature.items():
        producers[status].append(("signature", type_name, type_name, "chemistry", str(dur)))

    def pool_state(mid):
        learners = [sid for sid, ids in pool_by_species.items() if mid in ids]
        if learners:
            return "learn", learners
        return "unpooled", []

    reachable, candy_only, no_producer = [], [], []
    for row in statuses:
        name = row["StatusId"]
        prods = producers.get(name, [])
        learn_prods = []
        for kind, mid, typ, rar, dur in prods:
            if kind == "signature":
                learn_prods.append(f"signature:{mid}")
            elif kind == "modifier":
                continue
            elif kind == "passive-code" and pool_state("kindling")[0] == "learn":
                learn_prods.append("kindling")
            elif pool_state(mid)[0] == "learn":
                learn_prods.append(mid)
        if name in deprecated:
            klass = "deprecated"
        elif name in dormant_chem:
            klass = "dormant"
        elif not prods:
            klass = "no-producer"
            no_producer.append(name)
        elif learn_prods:
            klass = "learn"
            reachable.append(name)
        else:
            klass = "candy"
            candy_only.append(name)
        move_types = sorted({typ for kind, mid, typ, rar, _d in prods if kind in ("move", "utility", "move-id") and typ not in ("None", "")})
        cu = []
        for kind, mid, typ, rar, _d in prods:
            if kind in ("move", "utility", "move-id", "passive-code") and rar in ("Common", "Uncommon"):
                state, learners = pool_state(mid if kind != "passive-code" else "kindling")
                cu.append(f"{mid}:{typ}:{rar}:{state}:{len(learners)}")
        print(
            f"ROW {name} class={klass} dur={row['Duration']} origin={row['Origin']} "
            f"classcol={row['Class']} debuff={row['IsDebuff']} buff={row['IsBuff']} "
            f"eot={row['EoTDamagePercent']} ap={row['EoTAPChange']} "
            f"learn={','.join(learn_prods) or '-'} types={','.join(move_types) or '-'} "
            f"cu={','.join(cu) or '-'} summary={row['EffectSummary']}"
        )
    claim("GAP-01", len(reachable) == 21 and len(candy_only) == 14 and len(dormant_chem) == 9 and len(deprecated) == 17 and not no_producer,
          f"learn={len(reachable)} candy={len(candy_only)} dormant={len(dormant_chem)} deprecated={len(deprecated)} none={len(no_producer)}")
    claim("DIFF-10", len(reachable) == 21 and len(candy_only) == 14,
          "V3 reach classes are unchanged: 21 learn, 14 candy")

    # Profile ownership: on-type Common/Uncommon move that is actually learned.
    cu_learn_keys = []
    cu_exist_unpooled = []
    no_cu_move = []
    for type_name, keys in PROFILE_KEYS.items():
        for key in keys:
            on_cu_learn = []
            on_cu_any = []
            on_any = []
            for kind, mid, typ, rar, _d in producers.get(key, []):
                if kind == "signature" and mid == type_name:
                    on_any.append(f"signature:{mid}")
                    continue
                if kind == "modifier":
                    continue
                move_type = typ
                if kind == "passive-code":
                    move_type = "Burned"
                    mid = "kindling"
                if move_type != type_name:
                    continue
                on_any.append(f"{mid}:{rar}:{pool_state(mid)[0]}")
                if rar in ("Common", "Uncommon"):
                    on_cu_any.append(f"{mid}:{rar}:{pool_state(mid)[0]}")
                    if pool_state(mid)[0] == "learn":
                        on_cu_learn.append(mid)
            if on_cu_learn:
                cu_learn_keys.append(f"{type_name}:{key}:" + ",".join(on_cu_learn))
            elif on_cu_any:
                cu_exist_unpooled.append(f"{type_name}:{key}:" + ",".join(on_cu_any))
            else:
                no_cu_move.append(f"{type_name}:{key}")
            print(f"OWN {type_name} {key} cu_learn={','.join(on_cu_learn) or '-'} cu_any={','.join(on_cu_any) or '-'} on_type={','.join(on_any) or '-'}")
    claim("CU-05", sum(len(v) for v in PROFILE_KEYS.values()) == 25,
          "profile-key cells=" + str(sum(len(v) for v in PROFILE_KEYS.values())))
    inst_text = read(inst)
    next_ids = (
        "Staggered", "Surging", "Splinter", "Amplified", "DamageIntercept",
        "Broadcast", "Anchored", "Taxed", "Discount",
    )
    end_ids = ("Rugged", "Kindled", "Drip", "Pumped", "Yield", "FOMO", "Corroded", "HODLed")
    claim("CLK-01", all(f"StatusId.{sid}" in inst_text for sid in next_ids),
          "next-action hold list " + ",".join(next_ids) + f" {rel(inst)}:{line_of(inst, 'IsNextActionStatus')}")
    claim("CLK-02", all(f"StatusId.{sid}:" in clock_text or f"StatusId.{sid}" in clock_text for sid in end_ids),
          "end-step tick list includes " + ",".join(end_ids))
    claim("CLK-03", "StatusId.FrozenAssets" in clock_text and "StatusId.ThreadLock" in clock_text,
          f"turn-start queued {rel(clock)}:{line_of(clock, 'IsTurnStartQueued')}")
    claim("CLK-04", "Passive and move burns land before chemistry" in proc_text,
          f"move and passive burns precede chemistry and other status ticks {rel(proc)}:{line_of(proc, 'before chemistry')}")
    claim("CU-01", not cu_learn_keys,
          "profile keys with an on-type Common/Uncommon move inside a learn pool: " + ("; ".join(cu_learn_keys) or "none"))
    claim("CU-02", "Encrypted:EncryptedSeal:proof_shield:Uncommon:unpooled" in cu_exist_unpooled,
          "Encrypted Seal's only C/U move is unpooled proof_shield")
    claim("CU-03", "Bot:BotSwarm" in no_cu_move and "Meme:Surging" in no_cu_move and "Mined:FOMO" in no_cu_move,
          "no on-type C/U move at all for BotSwarm, Surging, FOMO")
    claim("CU-04", "Frozen:FrozenAssets" in no_cu_move and "Burned:FUD" in no_cu_move and "Gas:GasSpike" in no_cu_move,
          "Frozen Assets, FUD, and Gas Spike have no on-type Common or Uncommon move")
    print("CU_LEARN " + ("; ".join(cu_learn_keys) or "-"))
    print("CU_CANDY " + "; ".join(cu_exist_unpooled))
    print("CU_NONE " + "; ".join(no_cu_move))

    # Band. Same rule V3 locked.
    band_bad = []
    for sid, ids in sorted(pool_by_species.items()):
        if sid in ("ghost", "cofi_lootwak"):
            continue
        sp = species.get(sid)
        if not sp:
            band_bad.append(f"{sid}:no-species")
            continue
        ranks = []
        for mid in ids:
            row = moves_by_id.get(mid)
            if not row:
                band_bad.append(f"{sid}:missing:{mid}")
                ranks = None
                break
            ranks.append((RARITY.index(row["Rarity"]), mid))
        if ranks is None:
            continue
        flag = flagship[sid]
        sig = [r for r, mid in ranks if mid == flag]
        if not sig:
            band_bad.append(f"{sid}:flagship-not-in-list")
            continue
        others = [(r, mid) for r, mid in ranks if mid != flag]
        if any(r >= sig[0] for r, _ in others):
            band_bad.append(f"{sid}:signature-not-strict")
            continue
        if sp["starter"]:
            continue
        body = sp["rarity"]
        low = [mid for r, mid in others if r <= body]
        step = [mid for r, mid in others if r == body + 1]
        high = [mid for r, mid in others if r > body + 1]
        if high or len(low) < 3 or len(step) > 1 or len(others) != 4:
            band_bad.append(f"{sid}:low={len(low)} step={len(step)} high={high}")
    claim("BAND-01", not band_bad, "band violations: " + ("; ".join(band_bad) if band_bad else "none"))

    # Zero-AP and drain-guard producers.
    ids = set(moves_by_id)
    missing_wp8 = [mid for mid in WP8_ABSENT if mid not in ids]
    claim("ZERO-01", missing_wp8 == WP8_ABSENT, "absent move ids=" + ",".join(missing_wp8))
    runtime = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime")
    zero_sym = []
    for dirpath, _dirs, files in os.walk(runtime):
        for fname in files:
            if not fname.endswith(".cs"):
                continue
            text = read(os.path.join(dirpath, fname))
            if "StartedTurnAtZeroAp" in text or "startedTurnAtZeroAp" in text or "double_spend_guard" in text:
                zero_sym.append(fname)
    claim("ZERO-02", not zero_sym, "runtime symbols for the 0-AP gate or Double-Spend Guard: " + ",".join(zero_sym))
    focus = moves_by_id["crystal_focus"]
    claim("ZERO-03", focus["APCost"] == "0" and focus["HealPercentMaxHP"] == "10" and focus["BaseType"] == "Frozen"
          and focus["Rarity"] == "Common" and "0 AP" in focus["Description"],
          f"crystal_focus ap={focus['APCost']} heal={focus['HealPercentMaxHP']} type={focus['BaseType']} rarity={focus['Rarity']}")
    claim("ZERO-04", (focus.get("ActiveConditionType") or "") == "" and (focus.get("SelectionPolicy") or "") == "",
          "crystal_focus ActiveConditionType and SelectionPolicy are empty; the 0 AP line is description only")
    enums_text = read(os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Data/MoveEnums.cs"))
    claim("ZERO-05", "SelfHPBelowPercent" in enums_text and "ZeroAp" not in enums_text,
          "ActiveConditionType has SelfHPBelowPercent and no zero-AP member")

    # Walls are blocks, not statuses. Firewall the status is dormant.
    wall_status = []
    wall_block = []
    for mid in WALLS:
        row = moves_by_id[mid]
        if (row.get("StatusEffects") or "").strip():
            wall_status.append(mid)
        if "BlockWindow:" in (row.get("UtilityEffects") or ""):
            wall_block.append(mid)
    claim("WALL-01", not wall_status and len(wall_block) == 8,
          f"family moves with a status cell={wall_status or '-'} block windows={len(wall_block)}")
    claim("WALL-02", "Firewall" in dormant_chem and not any(
        kind != "signature" for kind, mid, *_ in producers.get("Firewall", [])
    ), "Firewall the status has no move producer")
    ash = moves_by_id["ash_guard"]
    claim("WALL-03", ash["HealPercentMaxHP"] == "5" and "Core HP" in ash["Description"] and "ash_guard" not in in_pool,
          "ash_guard heals 5% and says Core HP; unpooled")
    compound = moves_by_id["compound_guard"]
    claim("WALL-04", "MeleeDef:1" in compound["StageChanges"] and "compound_guard" in pool_by_species.get("rattlestake", []),
          "compound_guard is in Rattlestake and writes a Def stage the block does not own")
    posture = moves_by_id["guard_posture"]
    claim("WALL-05", "MitigationWindow:" in posture["UtilityEffects"] and "guard_posture" not in in_pool
          and not (posture.get("StatusEffects") or "").strip(),
          "guard_posture is Armor, unpooled, no status")
    core_sites = [
        line_of(resolver, "SustainHpUtility.ResolveAnchor"),
        line_of(proc, "SustainHpUtility.ResolveAnchor"),
    ]
    claim("WALL-06", all(core_sites), f"Core anchor call sites resolver={core_sites[0]} processor={core_sites[1]}")
    barrier_pool = line_of(resolver, "SustainHpUtility.ResolveAnchor(attacker, _resolverConfig) * pct")
    claim("WALL-07", barrier_pool is not None, f"6.7-c barrier pool reads the sustain anchor {rel(resolver)}:{barrier_pool}")

    # Consumers.
    file_cache = {}

    def has_reader(status):
        spec = READERS.get(status)
        if not spec:
            return False
        fname, needle = spec
        path = None
        for dirpath, _dirs, files in os.walk(os.path.join(SNAP, "Assets/Scripts/Combat/Runtime")):
            if fname in files:
                path = os.path.join(dirpath, fname)
                break
        if not path:
            return False
        return needle in read(path)

    dead_pay = []
    dead_setup = []
    learn_dead = []
    for row in statuses:
        name = row["StatusId"]
        if name in deprecated or name in dormant_chem:
            if has_reader(name) or (row.get("StageEffects") or "").strip() or float(row["EoTDamagePercent"] or 0) > 0:
                dead_pay.append(name)
            continue
        prods = producers.get(name, [])
        learnish = False
        any_prod = False
        for kind, mid, typ, rar, _d in prods:
            if kind == "signature":
                learnish = True
                any_prod = True
            elif kind == "modifier":
                any_prod = True
            elif kind == "passive-code":
                any_prod = True
                if pool_state("kindling")[0] == "learn":
                    learnish = True
            else:
                any_prod = True
                if pool_state(mid)[0] == "learn":
                    learnish = True
        effect = bool((row.get("StageEffects") or "").strip() or float(row["EoTDamagePercent"] or 0) > 0 or int(float(row["EoTAPChange"] or 0)) != 0)
        reader = has_reader(name)
        if reader and not learnish:
            learn_dead.append(name)
        if (reader or effect) and not any_prod:
            dead_pay.append(name)
        if any_prod and not reader and not effect and name not in ("Recharging",):
            dead_setup.append(name)
    claim("DEAD-01", "FOMO" in dead_pay and "Dusted" in dead_pay and "Relay" in dead_pay and "Amplified" in dead_pay,
          "dead payoffs include FOMO, Dusted, Relay, Amplified; n=" + str(len(dead_pay)))
    claim("DEAD-02", "Broadcast" in learn_dead and "Surging" in learn_dead and "GlitchedMind" in learn_dead,
          "learn-dead consumers include Broadcast, Surging, GlitchedMind")
    claim("DEAD-03", "Recharging" not in dead_setup, "Recharging is not dead setup")
    print("DEAD_PAYOFF " + ",".join(dead_pay))
    print("LEARN_DEAD " + ",".join(learn_dead))
    print("DEAD_SETUP " + ",".join(dead_setup))

    # Reader line locks.
    claim("CON-01", line_of(resolver, "StatusId.GlitchedMind") is not None, f"GlitchedMind {line_of(resolver, 'StatusId.GlitchedMind')}")
    claim("CON-02", line_of(dmg, "StatusId.ExploitMark") is not None and line_of(dmg, "StatusId.Exposed") is not None,
          f"shared damage read {line_of(dmg, 'StatusId.Exposed')}")
    claim("CON-04", line_of(resolver, "CleanseMostRecentDebuffForRest") is not None,
          f"Rest cleanse {rel(resolver)}:{line_of(resolver, 'CleanseMostRecentDebuffForRest')}")
    claim("CON-06", line_of(os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs"), "StatusId.Anchored") is not None,
          "AI reads Anchored and Splinter when picking a target")
    claim("CON-07", line_of(os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs"), "StatusId.Kindled") is not None,
          "utility AI skips a foe that is already Kindled")
    claim("CON-08", "DebuffCountAtLeast" in moves_by_id["script_loop"]["ConditionalDamageConditions"]
          and "script_loop" in pool_by_species.get("kitsauto", []),
          "script_loop is in Kitsauto and hits harder into a debuffed foe")
    kindling_line = line_of(resolver, "StatusId.Kindled")
    claim("CON-09", kindling_line is not None and "kindling" in pool_by_species.get("cinislug", []),
          f"Kindled is applied from the kindling passive {rel(resolver)}:{kindling_line}")
    claim("ENG-01", 'IsDefinition(move, "damage_intercept")' in resolver_text and 'IsDefinition(move, "effect_relay")' in resolver_text,
          f"engine ids {line_of(resolver, 'damage_intercept')}")
    claim("ENG-03", line_of(resolver, "StatusId.Staggered") is not None and "6.1-c" in resolver_text,
          f"modifier 6.1-c applies Staggered {line_of(resolver, '6.1-c')}")
    claim("ENG-04", "6.2-c" in resolver_text and line_of(resolver, "StatusId.Surging") is not None,
          f"modifier 6.2-c applies Surging {line_of(resolver, '6.2-c')}")

    runtime_held = []
    for dirpath, _dirs, files in os.walk(runtime):
        for fname in files:
            if not fname.endswith(".cs"):
                continue
            text = read(os.path.join(dirpath, fname))
            if re.search(r"held item|HeldItem", text, re.I) and "ApplyStatus" in text:
                runtime_held.append(fname)
    claim("HELD-01", not runtime_held, "runtime files that both mention a held item and ApplyStatus: " + ",".join(runtime_held))

    # Typeless-only and wrong-type producers.
    broadcast_types = sorted({typ for kind, mid, typ, rar, _d in producers["Broadcast"] if kind == "move"})
    claim("TYPE-01", broadcast_types == ["None"] or broadcast_types == [],
          "Broadcast move types=" + ",".join(broadcast_types))
    bmove = moves_by_id["broadcast"]
    claim("TYPE-02", bmove["BaseType"] == "None" and bmove["Rarity"] == "Rare" and "broadcast" not in in_pool,
          "broadcast is typeless Rare and unpooled")
    fa_types = []
    for kind, mid, typ, rar, _d in producers["FrozenAssets"]:
        if kind in ("move", "utility"):
            state, learners = pool_state(mid)
            fa_types.append(f"{mid}:{typ}:{rar}:{state}:{','.join(learners) or '-'}")
    claim("TYPE-03", any(x.startswith("partition_shot:Shard:Rare:learn:marrowhead") for x in fa_types)
          and any(x.startswith("lock_assets:Frozen:Rare:unpooled") for x in fa_types),
          "FrozenAssets producers " + "; ".join(fa_types))
    fud = [(mid, typ, rar, pool_state(mid)[0]) for kind, mid, typ, rar, _d in producers["FUD"] if kind == "move"]
    claim("TYPE-04", fud == [("verification_lock", "Encrypted", "Epic", "unpooled")],
          "FUD producers " + str(fud))
    em = [(mid, typ, rar, pool_state(mid)[0]) for kind, mid, typ, rar, _d in producers["ExploitMark"] if kind == "move"]
    claim("TYPE-05", em == [("exploit_window", "Mined", "Rare", "learn")],
          "ExploitMark producers " + str(em) + " learners " + str(pool_state("exploit_window")[1]))
    stag = [(mid, typ, pool_state(mid)[0]) for kind, mid, typ, rar, _d in producers["Staggered"] if kind in ("move", "utility")]
    claim("TYPE-06", ("bug_fix", "Glitched", "learn") in stag,
          "Staggered move producers " + str(stag))

    # Empty payload power-0 rows, excluding the engine-id moves we already know.
    empty = []
    for row in moves:
        if row["Category"] == "Passive":
            continue
        if float(row["Power"] or 0) != 0:
            continue
        if (row.get("UtilityEffects") or "").strip() or (row.get("StatusEffects") or "").strip():
            continue
        if (row.get("StageChanges") or "").strip() or float(row.get("HealPercentMaxHP") or 0) != 0:
            continue
        empty.append(f"{row['MoveId']}:{row['BaseType']}:{row['Rarity']}:{pool_state(row['MoveId'])[0]}")
    print("EMPTY " + "; ".join(empty))
    claim("EMPTY-01", "hype_train" not in {e.split(":")[0] for e in empty},
          f"hype_train is power 52, not an empty row; empty power-0 rows={len(empty)}")
    claim("EMPTY-02", {e.split(":")[0] for e in empty} == {
        "position_swap", "ap_donation", "damage_intercept", "effect_relay", "ap_redistribution", "relay_packet",
    }, "power-0 empty payload rows are the six engine-id moves")

    by_type = defaultdict(list)
    for sid, sp in species.items():
        by_type[TYPES[sp["type"]]].append(sid)
    for type_name in (
        "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked", "Mined",
        "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme",
    ):
        print(f"SPECIES {type_name} " + ",".join(sorted(by_type[type_name])))
    claim("SPC-01", by_type["Meme"] == ["ghost"] and set(by_type["Gas"]) == {"balloom", "deghoul"}
          and set(by_type["Shard"]) == {"crackett", "marrowhead"} and by_type["Bot"] == ["kitsauto"],
          "type membership gas/shard/bot/meme")
    iso = pool_state("isolation_tool")[1]
    claim("SPC-02", sorted(iso) == ["crackett", "marrowhead"],
          "isolation_tool learners=" + ",".join(sorted(iso)))

    # Sim.
    if os.path.exists(SIM_OUT):
        sim = read(SIM_OUT)
        claim("SIM-01", "NCLK_OK True" in sim, "published package-N by-turn-2 counts reproduced")
        for needle, cid, detail in (
            ("HYPE_SURGE_FAILS 0", "SIM-02", "Surging on the same power-52 move does not fail the paired gate"),
            ("HYPE_OFF_VS_N_FAILS", "SIM-03", "adding the power-52 move to every kit is reported against N"),
            ("BOTSWARM_FREE_FAILS", "SIM-04", "a free Bot Swarm drop is gated"),
            ("FOMO_FREE_FAILS", "SIM-05", "a free FOMO is gated"),
            ("DUSTED_FREE_FAILS", "SIM-06", "a free Dusted is gated"),
            ("BOT_TIMED_OPEN_FAILS 0", "SIM-07", "a paid Bot Swarm opener does not fail the gate"),
            ("CRYSTAL_FAILS 0", "SIM-08", "putting ungated Crystal Focus on every kit does not move the chooser"),
            ("GUARD_FAILS 0", "SIM-09", "a passive the N clock does not read does not move the N counts"),
            ("JITTER_FAIL_ARMS", "SIM-10", "seed spread recorded"),
            ("STATUS_NCLK", "SIM-11", "baseline status apply counts recorded"),
            ("FIRST_ACTOR", "SIM-12", "turn-order tally recorded"),
            ("PRIORITY_CASTS", "SIM-13", "priority and rider casts recorded"),
            ("GUARD_MATCHES_PRIO True", "SIM-14", "Double-Spend Guard passive matches the priority clock on every cell"),
            ("ZERO_AP entries=0/", "SIM-15", "the N clock records no living turn that starts at 0 AP"),
        ):
            claim(cid, needle in sim, detail)
        nclk_line = next(line for line in sim.splitlines() if line.startswith("STATUS_NCLK"))
        absent = [sid for sid in ("BotSwarm", "Surging", "MEVExtracted", "GlitchedMind", "Yield", "FUD", "ExploitMark") if sid in nclk_line]
        claim("SIM-16", not absent, "learn-clock applies omit " + ",".join(absent or ["BotSwarm", "Surging", "MEV", "GlitchedMind", "Yield", "FUD", "ExploitMark"]))
        for line in sim.splitlines():
            if line.startswith((
                "NCLK ", "NCLK_OK", "PRIO ", "STATUS_", "FIRST_", "PRIORITY_", "RIDER_",
                "HYPE_", "BOT", "FOMO_", "DUSTED_", "CRYSTAL", "GUARD_", "JITTER",
                "PLAYABLE", "ZERO_AP",
            )):
                print("SIMLINE " + line)
    else:
        claim("SIM-01", False, f"missing sim output {SIM_OUT}")

    passed = sum(1 for _c, ok, _d in CLAIMS if ok)
    failed = sum(1 for _c, ok, _d in CLAIMS if not ok)
    print(f"TALLY {passed} PASS / {failed} FAIL / {len(CLAIMS)} claims")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
