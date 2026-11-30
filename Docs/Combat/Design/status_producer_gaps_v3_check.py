#!/usr/bin/env python3
"""Re-verify status-producer facts against the combat snapshot.

    CB_SNAP=/tmp/chainbound_snapshot python3 status_producer_gaps_v3_check.py

Sim lines are checked when /tmp/status_sim_run.out is present (written by
status_producer_gaps_v3_sim.py). Every FAIL is a real mismatch. This script
does not read Docs/GameTheory.
"""
from __future__ import annotations

import csv
import os
import re
import sys
from collections import defaultdict

SNAP = os.environ.get("CB_SNAP", "/tmp/chainbound_snapshot")
SIM_OUT = os.environ.get("CB_SIM_OUT", "/tmp/status_sim_run.out")

CLAIMS = []


def claim(cid, ok, detail):
    CLAIMS.append((cid, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'} {cid} {detail}")


def read(path):
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read()


def line_of(path, needle, nth=1):
    text = read(path) if not path.startswith(SNAP) else read(path)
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


def load_csv(name):
    path = os.path.join(SNAP, "Docs/Specs/Combat/Data", name)
    rows = []
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = next(iter(row))
            if not row.get(key) or str(row.get(key)).startswith("#"):
                # DictReader uses the real header. Comment rows have SpeciesId or MoveId starting with #.
                pass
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
    meme_false = "Meme" not in out and "return false" in block
    return out, meme_false, path


def parse_assets_status():
    root = os.path.join(SNAP, "Assets/Data/Combat/StatusDef")
    out = {}
    for name in os.listdir(root):
        if not name.startswith("StatusDef_") or not name.endswith(".asset"):
            continue
        text = read(os.path.join(root, name))
        match = re.search(r"statusId:\s*(\d+)", text)
        if not match:
            continue
        dur = re.search(r"defaultDuration:\s*(\d+)", text)
        summary = re.search(r"effectSummary:\s*(.+)", text)
        out[int(match.group(1))] = {
            "file": name,
            "duration": int(dur.group(1)) if dur else None,
            "summary": summary.group(1).strip() if summary else "",
        }
    return out


def parse_move_assets():
    root = os.path.join(SNAP, "Assets/Data/Combat/Moves")
    out = {}
    if not os.path.isdir(root):
        return out
    for name in os.listdir(root):
        if not name.endswith(".asset"):
            continue
        text = read(os.path.join(root, name))
        mid = re.search(r"moveId:\s*(\S+)", text)
        if not mid:
            continue
        effects = []
        for chunk in re.split(r"\n\s+- statusId:", text)[1:]:
            sid = re.match(r"\s*(\d+)", chunk)
            dur = re.search(r"duration:\s*(\d+)", chunk)
            if sid and int(sid.group(1)) != 0:
                effects.append((int(sid.group(1)), int(dur.group(1)) if dur else None))
            if "utilityEffects:" in chunk or "stageChanges:" in chunk:
                break
        out[mid.group(1)] = effects
    return out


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
    if os.path.isdir(os.path.join(SNAP, "Docs/GameTheory")):
        claim("GT-01", False, "GameTheory directory exists in the snapshot; this check did not open it")
    else:
        claim("GT-01", True, "no Docs/GameTheory in the snapshot; not read")

    statuses = load_csv("Statuses.csv")
    moves = load_csv("Moves.csv")
    pools = load_csv("SpeciesMovePools.csv")
    enum, enum_path = parse_enum()
    signature, meme_false, sig_path = parse_signature()
    assets = parse_assets_status()
    by_name = {row["StatusId"]: row for row in statuses}
    enum_only = sorted(name for name in enum if name != "None" and name not in by_name)
    csv_only = sorted(name for name in by_name if name not in enum)

    claim("INV-01", len(statuses) == 61, f"Statuses.csv rows={len(statuses)} file=Docs/Specs/Combat/Data/Statuses.csv")
    claim("INV-02", len(enum) == 69, f"StatusId members including None={len(enum)} {rel(enum_path)}")
    claim("INV-03", enum_only == [
        "BridgedOut", "CompressedData", "DustStorm", "ForkedChain", "MemeSurge", "NodeRelay", "Reinforced",
    ], "enum-only " + ",".join(enum_only))
    claim("INV-04", not csv_only, "csv ids missing from enum: " + ",".join(csv_only))
    claim("INV-05", len(assets) == len(statuses), f"status assets={len(assets)} csv={len(statuses)}")

    claim("SIG-01", signature.get("Node") == ("Pumped", "AttackerAlly", 1), f"Node signature {signature.get('Node')} {rel(sig_path)}")
    claim("SIG-02", signature.get("Bot") == ("Drained", "Defender", 1), f"Bot signature {signature.get('Bot')}")
    claim("SIG-03", signature.get("Glitched") == ("Exposed", "Defender", 1), f"Glitched signature {signature.get('Glitched')}")
    claim("SIG-04", signature.get("Shard") == ("Shattered", "Defender", 1), f"Shard signature {signature.get('Shard')}")
    claim("SIG-05", signature.get("Gas") == ("Taxed", "Defender", 1), f"Gas signature {signature.get('Gas')}")
    claim("SIG-06", meme_false and len(signature) == 13, f"signature count={len(signature)} meme_has_none={meme_false}")

    matrix_path = os.path.join(SNAP, "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset")
    matrix_text = read(matrix_path)
    cells = re.findall(r"statusId:\s*(\d+)", matrix_text)
    filled = [int(x) for x in cells if int(x) != 0]
    backlash = sum(1 for x in filled if x == enum.get("BacklashType"))
    claim("MAT-01", len(filled) == 57 and backlash == 2,
          f"matrix non-zero statusId fields={len(filled)} of which BacklashType={backlash}; the fight lookup does not apply those cells")
    claim("MAT-02", backlash == 2, f"BacklashType cells={backlash}")
    three_arg = line_of(sig_path, "SignatureChemistryRules.TryGetSignature(attacker, out output)")
    claim("MAT-03", three_arg is not None, f"fight lookup overwrites the cell with the signature {rel(sig_path)}:{three_arg}")

    # Deprecated / dormant split from the catalog sentence, not from memory.
    deprecated = []
    dormant_chem = []
    for row in statuses:
        name = row["StatusId"]
        blob = f"{row['DisplayName']} {row['EffectSummary']}"
        if "Deprecated" in blob or blob.startswith("Retired") or "no longer authored" in blob or "Retired." in blob:
            deprecated.append(name)
        elif row["Origin"] == "ChemistryOnly" and name not in {sig[0] for sig in signature.values()}:
            dormant_chem.append(name)
    claim("DEP-01", "Rekt" in deprecated and "Offline" in deprecated and "Relay" in deprecated and "Unsealed" in deprecated,
          "deprecated includes Rekt, Offline, Unsealed, Relay; n=" + str(len(deprecated)))
    claim("DEP-02", set(dormant_chem) == {
        "Leaked", "Defueled", "FOMO", "Siphoned", "Dusted", "Corroded", "CascadeFailure", "Isolated", "Firewall",
    }, "signature-superseded chemistry " + ",".join(dormant_chem))

    # Pools.
    in_pool = set()
    off_type = set()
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
                off_type.add(part)
        pool_by_species[sid] = ids
        flagship[sid] = (row.get("FlagshipMove") or "").strip()

    moves_by_id = {row["MoveId"]: row for row in moves}
    claim("POOL-01", "thread_lock" not in in_pool and "mev_extract" not in in_pool and "packet_skim" not in in_pool,
          "Kitsauto-adjacent denial stays out of every learn list")
    claim("POOL-02", flagship.get("kitsauto") == "fox_feint" and "debuff_script" not in pool_by_species.get("kitsauto", []),
          "kitsauto flagship=fox_feint members=" + "|".join(pool_by_species.get("kitsauto", [])))
    claim("POOL-03", "fuel_surge" not in pool_by_species.get("balloom", []) and flagship.get("balloom") == "gas_cloud",
          "balloom flagship=gas_cloud fuel_surge_in_pool=False")
    claim("POOL-04", "yield_spike" in pool_by_species.get("hopoch", []) and flagship.get("hopoch") == "yield_spike",
          "hopoch flagship=yield_spike")
    claim("POOL-05", "lock_assets" not in in_pool and "partition_shot" in pool_by_species.get("marrowhead", []),
          "Frozen Assets granted producer is marrowhead partition_shot; lock_assets unpooled")
    claim("POOL-06", "hype_train" not in in_pool and "crash_routine" not in in_pool and "bot_swarm" not in in_pool,
          "hype_train, crash_routine, bot_swarm are in no learn list")

    # Species.
    species = {}
    root = os.path.join(SNAP, "Assets/Data/Combat/ChainlingSpecies")
    for name in os.listdir(root):
        if not name.endswith(".asset") or name.startswith("Visual"):
            continue
        text = read(os.path.join(root, name))
        sid_m = re.search(r"speciesId:\s*(\S+)", text)
        if not sid_m:
            continue
        species[sid_m.group(1)] = {
            "type": int(re.search(r"primaryType:\s*(\d+)", text).group(1)),
            "rarity": int(re.search(r"rarity:\s*(\d+)", text).group(1)),
            "base": int(re.search(r"baseMaxHP:\s*(\d+)", text).group(1)),
            "raw": int(re.search(r"rawBaseMaxHP:\s*(\d+)", text).group(1)),
            "starter": int(re.search(r"isStarter:\s*(\d+)", text).group(1)),
        }
    keyper = species["keyper"]
    block = species["blockwyrm"]
    claim("HP-01", keyper["raw"] == 102 and keyper["base"] == 120, f"keyper raw={keyper['raw']} base={keyper['base']}")
    claim("HP-02", block["raw"] == 168 and block["base"] == 192, f"blockwyrm raw={block['raw']} base={block['base']}")
    meme_species = [sid for sid, sp in species.items() if sp["type"] == 14]
    claim("HP-03", meme_species == ["ghost"] and species["ghost"]["base"] == 0,
          "only primary-type Meme species is ghost, baseMaxHP=" + str(species["ghost"]["base"]))
    prog = os.path.join(SNAP, "Assets/Data/Combat/Config/ProgressionConfig_Default.asset")
    claim("HP-04", "cyclePickHpPercent: 0.03" in read(prog), f"cyclePickHpPercent 0.03 {rel(prog)}:{line_of(prog, 'cyclePickHpPercent')}")
    cfg = os.path.join(SNAP, "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset")
    cfg_text = read(cfg)
    claim("HP-05", "sustainAnchor: 0" in cfg_text, f"sustainAnchor 0=Core {rel(cfg)}:{line_of(cfg, 'sustainAnchor')}")

    # Engine facts.
    clock = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs")
    proc = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs")
    inst = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Data/StatusInstance.cs")
    clock_text = read(clock)
    proc_text = read(proc)
    claim("MEV-01", "return statusId == StatusId.Drained || statusId == StatusId.MEVExtracted" in clock_text,
          f"MEV is a regen cut {rel(clock)}:{line_of(clock, 'MEVExtracted')}")
    claim("MEV-02", "IsTurnStartRegenCut(status.statusId)" in proc_text,
          f"end-step AP skips regen-cut ids {rel(proc)}:{line_of(proc, 'IsTurnStartRegenCut')}")
    claim("MEV-03", "SIGNATURE_DRAINED_REGEN_CUT" in proc_text, "regen cut amount is the shared constant of 1")
    mev_row = moves_by_id["mev_extract"]
    claim("MEV-04", "end step" in mev_row["Description"] and "MEVExtracted:2" in mev_row["StatusEffects"],
          "move text says end step; token MEVExtracted:2; " + mev_row["Description"][:80])
    claim("MEV-05", by_name["MEVExtracted"]["EffectSummary"] == "Drain 1 AP per turn",
          "catalog summary=" + by_name["MEVExtracted"]["EffectSummary"])
    chip = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs")
    claim("MEV-06", "NEXT REGEN CUT TO +1" in read(chip), f"chip says regen cut {rel(chip)}:{line_of(chip, 'NEXT REGEN CUT')}")
    drained = by_name["Drained"]
    claim("DRN-01", drained["Duration"] == "1" and drained["EoTAPChange"] == "0" and "regen" in drained["EffectSummary"],
          f"Drained duration={drained['Duration']} eot={drained['EoTAPChange']} summary={drained['EffectSummary']}")

    hodl_move = moves_by_id["yield_spike"]
    claim("HODL-01", "HODLed:3:1.0:Self" in hodl_move["StatusEffects"], "yield_spike token " + hodl_move["StatusEffects"])
    claim("HODL-02", "up to +2" in hodl_move["Description"], "yield_spike description mentions up to +2")
    claim("HODL-03", "max +2" in by_name["HODLed"]["EffectSummary"], "catalog " + by_name["HODLed"]["EffectSummary"])
    claim("HODL-04", "StatusId.HODLed" not in proc_text, "StatusProcessor has no HODLed special case; the repeating stage is the body")
    stage_at = line_of(proc, "Per-turn stage effects")
    tick_at = line_of(proc, "Decrement durations")
    claim("HODL-05", stage_at is not None and tick_at is not None and stage_at < tick_at,
          f"stage write line {stage_at} is before duration tick line {tick_at}; the expiring tick reverts in that same end")

    debuff = moves_by_id["debuff_script"]
    swarm = moves_by_id["bot_swarm"]
    claim("BOT-01", "MeleeAtk:-1" in debuff["StageChanges"] and not debuff["StatusEffects"],
          "debuff_script stages=" + debuff["StageChanges"] + " status empty")
    claim("BOT-02", swarm["StatusEffects"] == "BotSwarm:1:1.0:" and swarm["Rarity"] == "Epic" and swarm["BaseType"] == "Bot",
          f"bot_swarm {swarm['Rarity']} {swarm['BaseType']} {swarm['StatusEffects']}")
    claim("BOT-03", debuff["Rarity"] == "Common" and debuff["BaseType"] == "Bot" and "debuff_script" not in in_pool,
          "debuff_script is Bot Common and in no learn list")

    hype = moves_by_id["hype_train"]
    claim("HYPE-01", not hype["StatusEffects"] and hype["BaseType"] == "Meme" and hype["Rarity"] == "Legendary" and hype["Power"] == "52",
          f"hype_train type={hype['BaseType']} rarity={hype['Rarity']} power={hype['Power']} status empty")

    # Producers.
    producers = defaultdict(list)
    for row in moves:
        for bits in tokens(row.get("StatusEffects") or ""):
            producers[bits[0]].append(("move", row["MoveId"], row["BaseType"], row["Rarity"], bits[1] if len(bits) > 1 else ""))
        for bits in tokens(row.get("UtilityEffects") or ""):
            if bits[0] == "ApplyChemistryStatus" and len(bits) > 1:
                producers[bits[1]].append(("utility", row["MoveId"], row["BaseType"], row["Rarity"], bits[2] if len(bits) > 2 else ""))
        if int(float(row.get("RechargeTurns") or 0)) > 0 and row["Category"] != "Passive":
            producers["Recharging"].append(("recharge", row["MoveId"], row["BaseType"], row["Rarity"], row["RechargeTurns"]))
    producers["Kindled"].append(("passive-code", "kindling", "Burned", "Uncommon", "1"))
    producers["DamageIntercept"].append(("move-id", "damage_intercept", "None", "Uncommon", "1"))
    producers["DamageIntercept"].append(("move-id", "signal_redirect", "Node", "Uncommon", "1"))
    producers["Staggered"].append(("modifier", "6.1-c", "None", "Rare", "1"))
    producers["Surging"].append(("modifier", "6.2-c", "None", "Legendary", "1"))
    producers["Slowed"].append(("modifier", "6.6-a", "None", "Rare", "1"))
    for type_name, (status, who, dur) in signature.items():
        producers[status].append(("signature", type_name, type_name, "chemistry", str(dur)))

    def pool_state(mid):
        if mid in in_pool:
            return "learn"
        if mid in off_type:
            return "offtype"
        return "unpooled"

    # Reachability class per catalog status.
    lines_out = []
    reachable = []
    candy_only = []
    wrong_or_cross = []
    no_producer = []
    for row in statuses:
        name = row["StatusId"]
        prods = producers.get(name, [])
        learn_prods = []
        for kind, mid, typ, rar, dur in prods:
            if kind == "signature":
                learn_prods.append(f"signature:{mid}")
            elif kind == "modifier":
                continue
            elif kind == "passive-code" and pool_state("kindling") == "learn":
                learn_prods.append("kindling")
            elif kind == "move-id" and pool_state(mid) == "learn":
                learn_prods.append(mid)
            elif kind in ("move", "utility", "recharge") and pool_state(mid) == "learn":
                learn_prods.append(mid)
        modifier = [mid for kind, mid, *_ in prods if kind == "modifier"]
        move_types = sorted({typ for kind, mid, typ, *_ in prods if kind in ("move", "utility", "move-id") and typ not in ("None", "")})
        if name in deprecated:
            klass = "deprecated"
        elif name in dormant_chem:
            klass = "dormant-chemistry"
        elif not prods:
            klass = "no-producer"
            no_producer.append(name)
        elif learn_prods:
            klass = "learn-reachable"
            reachable.append(name)
        elif modifier and not any(kind in ("move", "utility", "move-id", "signature", "passive-code") for kind, *_ in prods):
            klass = "modifier-only"
        else:
            klass = "candy-or-unpooled"
            candy_only.append(name)
        # Cross-type: a learn producer whose move type is not the profile owner and not the signature's own type.
        lines_out.append((name, klass, ",".join(learn_prods) or "-", ",".join(move_types) or "-", ",".join(modifier) or "-"))

    claim("GAP-01", "FOMO" in dormant_chem and not producers.get("FOMO"),
          "FOMO has no signature and no move producer")
    claim("GAP-02", any(p[0] == "signature" for p in producers["Splinter"]) and "Splinter" not in dormant_chem,
          "Splinter is Forked's signature, not a dormant row")
    claim("GAP-03", "HODLed" in reachable, "HODLed learn producers " + ",".join(
        mid for kind, mid, *_ in producers["HODLed"] if pool_state(mid) == "learn" or kind == "signature"))
    claim("GAP-04", "Yield" in candy_only, "Yield producers are unpooled: " + ",".join(
        mid for kind, mid, *_ in producers["Yield"]))
    claim("GAP-05", "GlitchedMind" in candy_only, "GlitchedMind producer " + ",".join(
        f"{mid}:{pool_state(mid)}" for kind, mid, *_ in producers["GlitchedMind"]))
    claim("GAP-06", "GasSpike" in candy_only, "GasSpike producer fuel_surge pool=" + pool_state("fuel_surge"))
    claim("GAP-07", "FrozenAssets" in reachable, "FrozenAssets reaches through partition_shot")
    claim("GAP-08", "BotSwarm" in candy_only and "ThreadLock" in candy_only and "MEVExtracted" in candy_only,
          "Bot's three profile keys are candy-only")
    claim("GAP-09", "Surging" not in reachable, "Surging learn producers none; modifier 6.2-c and unpooled risk_spike")

    # Band check. Starters need a unique top rarity. Wild bodies need 3+1+strict signature.
    # Ghost and Cofi are outside the rule.
    band_bad = []
    for sid, ids in sorted(pool_by_species.items()):
        if sid in ("ghost", "cofi_lootwak"):
            continue
        sp = species.get(sid)
        if not sp:
            band_bad.append(f"{sid}:no-species")
            continue
        ranks = []
        missing = []
        for mid in ids:
            row = moves_by_id.get(mid)
            if not row:
                missing.append(mid)
                continue
            ranks.append((RARITY.index(row["Rarity"]), mid, row["Rarity"]))
        if missing:
            band_bad.append(f"{sid}:missing:{'|'.join(missing)}")
            continue
        flag = flagship[sid]
        sig = [r for r, mid, _ in ranks if mid == flag]
        if not sig:
            band_bad.append(f"{sid}:flagship-not-in-list")
            continue
        sig_r = sig[0]
        others = [(r, mid, name) for r, mid, name in ranks if mid != flag]
        if any(r >= sig_r for r, _, _ in others):
            band_bad.append(f"{sid}:signature-not-strict")
            continue
        if sp["starter"]:
            continue
        body = sp["rarity"]
        low = [mid for r, mid, _ in others if r <= body]
        step = [mid for r, mid, _ in others if r == body + 1]
        high = [mid for r, mid, _ in others if r > body + 1]
        if high or len(low) < 3 or len(step) > 1 or len(others) != 4:
            band_bad.append(f"{sid}:body={RARITY[body]} low={len(low)} step={len(step)} high={high}")
    claim("BAND-01", not band_bad, "wild/starter band violations: " + ("; ".join(band_bad) if band_bad else "none"))

    # Empty payload moves.
    empty = []
    for row in moves:
        if row["Category"] == "Passive":
            continue
        if float(row["Power"] or 0) != 0:
            continue
        if (row["UtilityEffects"] or "").strip() or (row["StatusEffects"] or "").strip():
            continue
        if (row["StageChanges"] or "").strip() or float(row["HealPercentMaxHP"] or 0) != 0:
            continue
        empty.append(f"{row['MoveId']}:{row['BaseType']}:{row['Rarity']}:{pool_state(row['MoveId'])}")
    claim("EMPTY-01", "hype_train" not in {e.split(':')[0] for e in empty},
          "hype_train has power so it is not an empty row; empty count=" + str(len(empty)))
    print("EMPTY " + "; ".join(empty))

    # Profile keys vs on-type learn producer.
    profile_path = os.path.join(SNAP, "Docs/Specs/Combat/COMBAT_TypeProfiles.md")
    profile_text = read(profile_path)
    profile_gaps = []
    for type_name, keys in PROFILE_KEYS.items():
        row_ok = type_name in profile_text
        for key in keys:
            on_type_learn = False
            for kind, mid, typ, *_ in producers.get(key, []):
                if kind == "signature" and mid == type_name:
                    on_type_learn = True
                if kind in ("move", "utility", "move-id", "passive-code") and typ == type_name and (
                    pool_state(mid) == "learn" or (kind == "passive-code" and pool_state("kindling") == "learn")
                ):
                    on_type_learn = True
            if not on_type_learn:
                profile_gaps.append(f"{type_name}:{key}")
    claim("PROF-01", row_ok if PROFILE_KEYS else True, f"type profile file present {rel(profile_path)}")
    print("PROFILE_GAPS " + "; ".join(profile_gaps))
    claim("PROF-02", "Mined:FOMO" in profile_gaps and "Bot:BotSwarm" in profile_gaps and "Meme:Surging" in profile_gaps,
          "profile keys with no on-type learn producer include FOMO, BotSwarm, Surging")

    # Asset vs CSV for the moves this round talks about.
    move_assets = parse_move_assets()
    ys = move_assets.get("yield_spike", [])
    claim("ASSET-01", (enum["HODLed"], 3) in ys, f"yield_spike asset effects={ys}")
    bs = move_assets.get("bot_swarm", [])
    claim("ASSET-02", (enum["BotSwarm"], 1) in bs, f"bot_swarm asset effects={bs}")

    # Consumers that exist in runtime.
    resolver = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs")
    dmg = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs")
    claim("CON-01", line_of(resolver, "StatusId.GlitchedMind") is not None, f"GlitchedMind read {rel(resolver)}:{line_of(resolver, 'StatusId.GlitchedMind')}")
    claim("CON-02", line_of(dmg, "StatusId.ExploitMark") is not None and line_of(dmg, "StatusId.Exposed") is not None,
          f"ExploitMark and Exposed share the damage read {rel(dmg)}:{line_of(dmg, 'StatusId.Exposed')}")
    claim("CON-03", line_of(proc, "healBurnedTokensApplier: true") is not None,
          f"Burned Tokens heals burn ticks {rel(proc)}:{line_of(proc, 'healBurnedTokensApplier: true')}")
    claim("CON-04", "CleanseMostRecentDebuffForRest" in read(resolver) or "CleanseMostRecent" in read(resolver),
          f"Rest cleanse {rel(resolver)}:{line_of(resolver, 'CleanseMostRecent')}")
    next_action = read(inst)
    claim("CON-05", "StatusId.Broadcast" in next_action and "StatusId.Anchored" in next_action and "StatusId.Taxed" in next_action,
          f"Broadcast, Anchored, Taxed hold through the grant {rel(inst)}:{line_of(inst, 'IsNextActionStatus')}")
    resolver_text = read(resolver)
    claim("ENG-01", 'IsDefinition(move, "damage_intercept")' in resolver_text and 'IsDefinition(move, "effect_relay")' in resolver_text,
          f"CSV-empty rows still run by move id {rel(resolver)}:{line_of(resolver, 'damage_intercept')}")
    claim("ENG-02", 'move.definitionId == "position_swap"' in resolver_text,
          f"position_swap is an engine swap, not a status {rel(resolver)}:{line_of(resolver, 'position_swap')}")

    # No held-item status applier in combat runtime.
    runtime = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime")
    held_hits = []
    for dirpath, _dirs, files in os.walk(runtime):
        for fname in files:
            if not fname.endswith(".cs"):
                continue
            text = read(os.path.join(dirpath, fname))
            if re.search(r"held item|HeldItem", text, re.I):
                held_hits.append(fname)
    claim("HELD-01", not held_hits, "combat runtime held-item status appliers: " + ",".join(held_hits))

    # Inventory print.
    print("INVENTORY status class learn_producers move_types modifiers")
    for name, klass, learn, types, mods in lines_out:
        print(f"ROW {name} {klass} learn={learn} types={types} mod={mods}")
    print(f"CLASS_COUNTS learn={len(reachable)} candy={len(candy_only)} dormant={len(dormant_chem)} deprecated={len(deprecated)} noproducer={len(no_producer)}")

    # Sim file, if the clock has been run.
    if os.path.exists(SIM_OUT):
        sim = read(SIM_OUT)
        claim("SIM-01", "NCLK_OK True" in sim, "published package-N counts reproduced")
        claim("SIM-02", "HODL2_FAILS 0" in sim, "cutting HODLed to duration 2 does not fail the gate; see the timing note before editing")
        claim("SIM-03", "FOMO_FREE_FAILS 4" in sim, "a free FOMO on the attacker fails every gated cell")
        claim("SIM-04", "REC hodl=HODL_KEEP_3" in sim, "recommendation keeps HODLed duration 3")
        for needle in ("NCLK 1v1 mid", "BOT_TIMED_OPEN_FAILS", "BOT_PERM_OPEN_FAILS", "HYPE_SURGE_FAILS", "HYPE_RECHARGE_FAILS", "JITTER_FAIL_ARMS", "CASTS "):
            hit = [line for line in sim.splitlines() if line.startswith(needle) or needle in line and line.startswith(("NCLK", "BOT", "HYPE", "JITTER", "CASTS", "REC", "DUSTED", "UTILITY", "PRIO"))]
        # Echo the decision lines so the out file stands alone.
        for line in sim.splitlines():
            if line.startswith((
                "NCLK ", "PRIO ", "HODL2 ", "CASTS ", "DUSTED_FREE ", "FOMO_FREE ",
                "BOTSWARM_FREE ", "UTILITY_OPEN ", "BOT_TIMED_OPEN ", "BOT_PERM_OPEN ",
                "HYPE_", "JITTER ", "JITTER_FAIL", "REC ", "BOARD ", "ANCHOR ", "VALUE ",
                "MEV_TEXT", "PLAYABLE",
            )) or line.startswith("NCLK_OK") or "_FAILS" in line[:40]:
                print("SIMLINE " + line)
    else:
        claim("SIM-01", False, f"missing sim output {SIM_OUT}")

    passed = sum(1 for _c, ok, _d in CLAIMS if ok)
    failed = sum(1 for _c, ok, _d in CLAIMS if not ok)
    print(f"TALLY {passed} PASS / {failed} FAIL / {len(CLAIMS)} claims")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
