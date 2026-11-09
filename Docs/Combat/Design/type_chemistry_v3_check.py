#!/usr/bin/env python3
"""Re-verify current type-chart and chemistry facts against the combat snapshot.

Every claim is PASS or FAIL with a file:line or CSV row. The sim imports load_world().
Does not read Docs/GameTheory. Does not edit the repo.
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict

SNAP = os.environ.get(
    "CB_SNAPSHOT",
    "/tmp/cb_analysis/snapshot",
)

TYPES = [
    "None", "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked",
    "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme",
]
TYPE_INDEX = {n: i for i, n in enumerate(TYPES)}
CHEMISTRY_TYPES = TYPES[1:14]  # Node..Shard, Meme excluded from the 13
RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
RARITY_INDEX = {n: i for i, n in enumerate(RARITY)}

OUT = os.environ.get("CB_OUT", "/tmp/cb_analysis/out")


def read(rel):
    path = os.path.join(SNAP, rel)
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def find_line(text, needle, start=1):
    """1-based line of the first needle, or None."""
    idx = text.find(needle)
    if idx < 0:
        return None
    return start + text[:idx].count("\n")


class Claims:
    def __init__(self):
        self.rows = []

    def add(self, cid, ok, where, detail):
        self.rows.append({
            "id": cid,
            "ok": bool(ok),
            "where": where,
            "detail": detail,
        })

    def tally(self):
        n = len(self.rows)
        p = sum(1 for r in self.rows if r["ok"])
        return {"pass": p, "fail": n - p, "checked": n}


def parse_enum(text, enum_name):
    m = re.search(rf"enum {enum_name}\s*\{{(.*?)\n    \}}", text, re.S)
    if not m:
        return {}
    out = {}
    auto = 0
    for line in m.group(1).splitlines():
        line = line.split("//")[0].strip().rstrip(",")
        if not line or line.startswith("["):
            continue
        if "=" in line:
            name, val = line.split("=", 1)
            name = name.strip()
            val = int(val.strip())
            out[val] = name
            auto = val + 1
        else:
            out[auto] = line.strip()
            auto += 1
    return out


def parse_matrix(text):
    cells = []
    blocks = re.split(r"\n  - attackerType:", text)[1:]
    for b in blocks:
        atk = int(re.search(r"^ (\d+)", b).group(1))
        dfn = int(re.search(r"defenderType: (\d+)", b).group(1))
        sid = int(re.search(r"statusId: (\d+)", b).group(1))
        rec = int(re.search(r"recipient: (\d+)", b).group(1))
        parm = int(re.search(r"parameterType: (\d+)", b).group(1))
        dur = re.search(r"durationOverride: (\d+)", b)
        cells.append({
            "atk": atk,
            "def": dfn,
            "status": sid,
            "recipient": rec,
            "param": parm,
            "duration_override": int(dur.group(1)) if dur else 0,
        })
    return cells


def parse_signature(src):
    """Read SignatureChemistryRules from the C# source. Returns dicts, not a hand table."""
    sig = {}
    body = src.split("public static bool TryGetSignature", 1)[1].split("private static bool TryGetWallBreaker", 1)[0]
    for m in re.finditer(
        r"case ChainlingType\.(\w+): output = Output\(StatusId\.(\w+), ChemistryRecipient\.(\w+), (\d+)\); return true;",
        body,
    ):
        sig[m.group(1)] = {"status": m.group(2), "recipient": m.group(3), "duration": int(m.group(4))}
    walls = []
    wall_body = src.split("private static bool TryGetWallBreaker", 1)[1].split("private static ChemistryOutput Output", 1)[0]
    if "ChainlingType.Staked" in wall_body and "StatusId.Isolated" in wall_body:
        walls.append({"atk": ["Gas", "Burned"], "def": "Staked", "status": "Isolated", "recipient": "Defender", "duration": 1})
    if "ChainlingType.Block && attacker == ChainlingType.Mined" in wall_body and "StatusId.Shattered" in wall_body:
        walls.append({"atk": ["Mined"], "def": "Block", "status": "Shattered", "recipient": "Defender", "duration": 1})
    if "ChainlingType.Block && attacker == ChainlingType.Glitched" in wall_body and "StatusId.CascadeFailure" in wall_body:
        walls.append({"atk": ["Glitched"], "def": "Block", "status": "CascadeFailure", "recipient": "Defender", "duration": 0})
    forked = "defender == ChainlingType.Forked" in src and "StatusId.Anchored" in src.split("TryGetOutput", 1)[1].split("TryGetWallBreaker", 1)[0]
    return sig, walls, forked


def parse_moves(path):
    moves = {}
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader, start=2):
            row["_line"] = i
            moves[row["MoveId"]] = row
    return moves


def parse_pools(path):
    pools = {}
    with open(path, newline="", encoding="utf-8") as f:
        for i, line in enumerate(f, start=1):
            if not line.strip() or line.startswith("#") or line.startswith("SpeciesId"):
                continue
            parts = next(csv.reader([line]))
            while len(parts) < 6:
                parts.append("")
            sid, learn, excl, flag, initial, off = parts[:6]

            def split(s):
                return [x for x in s.split("|") if x]

            pools[sid] = {
                "line": i,
                "learnable": split(learn),
                "exclusive": split(excl),
                "flagship": flag.strip(),
                "initial": split(initial),
                "offtype": split(off),
            }
    return pools


def parse_species():
    folder = os.path.join(SNAP, "Assets/Data/Combat/ChainlingSpecies")
    species = {}
    for name in os.listdir(folder):
        if not name.endswith(".asset"):
            continue
        text = open(os.path.join(folder, name), encoding="utf-8").read()
        if "speciesId:" not in text or "baseMaxHP:" not in text:
            continue
        # Visual assets also have speciesId; require baseMaxHP which species defs have.
        def grab(key, default=None, cast=str):
            m = re.search(rf"^\s*{key}: (.+)$", text, re.M)
            if not m:
                return default
            return cast(m.group(1).strip())

        sid = grab("speciesId")
        species[sid] = {
            "file": f"Assets/Data/Combat/ChainlingSpecies/{name}",
            "name": grab("displayName", sid).strip("'"),
            "primary": grab("primaryType", 0, int),
            "secondary": grab("secondaryType", 0, int),
            "hp": grab("baseMaxHP", 0, int),
            "matk": grab("baseMeleeAtk", 0, int),
            "mdef": grab("baseMeleeDef", 0, int),
            "ratk": grab("baseRangedAtk", 0, int),
            "rdef": grab("baseRangedDef", 0, int),
            "spd": grab("baseSpeed", 0, int),
            "starter": grab("isStarter", 0, int) == 1,
            "rarity": grab("rarity", 0, int),
            "role": grab("combatRoleOverride", 0, int),
            "notes": grab("designNotes", ""),
        }
    return species


def parse_statuses(path):
    rows = {}
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader, start=2):
            row["_line"] = i
            rows[row["StatusId"]] = row
    return rows


def relation(matrix_set, atk, dfn):
    """Mono-type relation. matrix_set is set of (atk, def) advantage cells."""
    if (atk, dfn) in matrix_set:
        return 1
    if (dfn, atk) in matrix_set:
        return -1
    return 0


def load_world():
    status_enum_src = read("Assets/Scripts/Combat/Runtime/Data/StatusId.cs")
    status_by_id = parse_enum(status_enum_src, "StatusId")
    status_by_name = {v: k for k, v in status_by_id.items()}
    matrix_src = read("Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs")
    matrix_asset = read("Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset")
    cells = parse_matrix(matrix_asset)
    sig, walls, forked_anchor = parse_signature(matrix_src)
    moves = parse_moves(os.path.join(SNAP, "Docs/Specs/Combat/Data/Moves.csv"))
    pools = parse_pools(os.path.join(SNAP, "Docs/Specs/Combat/Data/SpeciesMovePools.csv"))
    species = parse_species()
    statuses = parse_statuses(os.path.join(SNAP, "Docs/Specs/Combat/Data/Statuses.csv"))
    config_asset = read("Assets/Data/Combat/Config/CombatResolverConfig_Default.asset")
    config_src = read("Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs")
    dmg_src = read("Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs")
    chem_src = read("Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs")
    resolver_src = read("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs")
    const_src = read("Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs")
    prog_asset = read("Assets/Data/Combat/Config/ProgressionConfig_Default.asset")
    prog_src = read("Assets/Scripts/Combat/Runtime/Data/ChainlingProgressionUtility.cs")
    v1 = read("Docs/Specs/Combat/COMBAT_Interaction_Matrix_v1.csv")
    v1d = read("Docs/Specs/Combat/COMBAT_Interaction_Matrix_v1_directions.csv")
    profiles = read("Docs/Specs/Combat/COMBAT_TypeProfiles.md")
    return {
        "status_by_id": status_by_id,
        "status_by_name": status_by_name,
        "cells": cells,
        "signature": sig,
        "walls": walls,
        "forked_anchor": forked_anchor,
        "moves": moves,
        "pools": pools,
        "species": species,
        "statuses": statuses,
        "texts": {
            "matrix_src": matrix_src,
            "config_asset": config_asset,
            "config_src": config_src,
            "dmg": dmg_src,
            "chem": chem_src,
            "resolver": resolver_src,
            "const": const_src,
            "prog_asset": prog_asset,
            "prog_src": prog_src,
            "v1": v1,
            "v1d": v1d,
            "profiles": profiles,
            "status_enum": status_enum_src,
            "matrix_asset": matrix_asset,
        },
    }


def asset_field(text, key):
    m = re.search(rf"^\s*{key}: (.+)$", text, re.M)
    return m.group(1).strip() if m else None


def v1_cells(v1_text, status_by_name):
    lines = [ln for ln in v1_text.splitlines() if ln and not ln.startswith("Core ")]
    header = next(csv.reader([lines[0]]))
    # header[0] is label, rest are type names
    cols = header[1:]
    out = {}
    for line in lines[1:]:
        row = next(csv.reader([line]))
        atk = row[0]
        for i, cell in enumerate(row[1:]):
            cell = cell.strip()
            if cell in ("", "-"):
                continue
            dfn = cols[i]
            # "Backlash Bot Dmg @Foe" / "Cascade Failure @Foe" / "Pumped @Self"
            if "@" not in cell:
                continue
            name, who = cell.rsplit("@", 1)
            name = name.strip()
            who = who.strip()
            alias = {
                "Backlash Bot Dmg": "BacklashType",
                "Cascade Failure": "CascadeFailure",
            }
            name = alias.get(name, name.replace(" ", ""))
            recipient = "Attacker" if who == "Self" else "Defender"
            out[(atk, dfn)] = {"status": name, "recipient": recipient}
    return out


def chart_summary(cells):
    adv = {(c["atk"], c["def"]) for c in cells}
    rows = []
    for t in range(1, 15):
        beats = sorted(d for a, d in adv if a == t)
        weak = sorted(a for a, d in adv if d == t)
        # offensive average vs 13 other chemistry types + self, Meme included as neutral
        offs = []
        takens = []
        for o in range(1, 15):
            rel = relation(adv, t, o)
            mult = 1.2 if rel > 0 else 0.8 if rel < 0 else 1.0
            offs.append(mult)
            rel_t = relation(adv, o, t)
            takens.append(1.2 if rel_t > 0 else 0.8 if rel_t < 0 else 1.0)
        name = TYPES[t]
        if name == "Meme":
            rows.append({
                "type": name, "beats": [], "weak": [], "net": None,
                "off_avg": 1.0, "taken_avg": 1.0, "beat_n": 0, "weak_n": 0,
            })
        else:
            rows.append({
                "type": name,
                "beats": [TYPES[d] for d in beats],
                "weak": [TYPES[a] for a in weak],
                "net": len(beats) - len(weak),
                "off_avg": round(sum(offs) / len(offs), 3),
                "taken_avg": round(sum(takens) / len(takens), 3),
                "beat_n": len(beats),
                "weak_n": len(weak),
            })
    mutual = [(TYPES[a], TYPES[d]) for a, d in adv if (d, a) in adv and a < d]
    self_cells = [(TYPES[a], TYPES[d]) for a, d in adv if a == d]
    return rows, mutual, self_cells, adv


def pool_members(pool):
    seen = []
    for mid in pool["learnable"] + pool["exclusive"] + ([pool["flagship"]] if pool["flagship"] else []):
        if mid and mid not in seen:
            seen.append(mid)
    return seen


def is_damaging(move):
    return move["Category"].startswith("Damaging")


def run_checks(world):
    C = Claims()
    T = world["texts"]
    cells = world["cells"]
    sid_name = world["status_by_id"]
    name_sid = world["status_by_name"]
    moves = world["moves"]
    species = world["species"]
    pools = world["pools"]
    statuses = world["statuses"]
    sig = world["signature"]

    # --- config ---
    asset = T["config_asset"]
    C.add("C-CFG-STAB", asset_field(asset, "enableStab") == "0",
          "CombatResolverConfig_Default.asset:enableStab", "enableStab is 0")
    C.add("C-CFG-STAB-MULT", asset_field(asset, "stabMultiplier") == "1.2",
          "CombatResolverConfig_Default.asset:stabMultiplier", "authored STAB multiplier 1.2")
    C.add("C-CFG-ADV", asset_field(asset, "chemistryAdvantageFactor") == "1.2",
          "CombatResolverConfig_Default.asset:chemistryAdvantageFactor", "advantage factor 1.2")
    C.add("C-CFG-DIS", asset_field(asset, "chemistryDisadvantageFactor") == "0.8",
          "CombatResolverConfig_Default.asset:chemistryDisadvantageFactor", "disadvantage factor 0.8")
    C.add("C-CFG-FACTOR", asset_field(asset, "progressionDamageFactor") == "1",
          "CombatResolverConfig_Default.asset:progressionDamageFactor", "progression damage factor 1")
    C.add("C-CFG-AP", asset_field(asset, "apPerTurn") == "2" and asset_field(asset, "apCap") == "10",
          "CombatResolverConfig_Default.asset:apPerTurn", "AP +2 cap 10")
    C.add("C-CFG-ROLL", asset_field(asset, "randomRollMin") == "0.85" and asset_field(asset, "randomRollMax") == "1",
          "CombatResolverConfig_Default.asset:randomRollMin", "roll 0.85-1.00")
    C.add("C-CFG-CRIT", asset_field(asset, "critMultiplierDefault") == "1.5",
          "CombatResolverConfig_Default.asset:critMultiplierDefault", "crit damage 1.5")
    C.add("C-CFG-FLOOR", asset_field(asset, "mitigationFloor") == "0.1",
          "CombatResolverConfig_Default.asset:mitigationFloor", "mitigation floor 0.10")
    C.add("C-CFG-RUGGED-CAP", asset_field(asset, "ruggedTickCap") == "15",
          "CombatResolverConfig_Default.asset:ruggedTickCap", "rugged tick cap 15")
    mode_in_asset = "chemistryOutputMode:" in asset
    C.add("C-CFG-MODE-ABSENT", not mode_in_asset,
          "CombatResolverConfig_Default.asset", "chemistryOutputMode is not serialized")
    marks_in_asset = "enableChainMarks:" in asset
    C.add("C-CFG-MARKS-ABSENT", not marks_in_asset,
          "CombatResolverConfig_Default.asset", "enableChainMarks is not serialized")
    src = T["config_src"]
    line = find_line(src, "public ChemistryOutputMode chemistryOutputMode = ChemistryOutputMode.Legacy;")
    C.add("C-CFG-MODE-DEFAULT", line is not None,
          f"CombatResolverConfigSO.cs:{line}", "code default is Legacy")
    line = find_line(src, "public bool enableChainMarks = false;")
    C.add("C-CFG-MARKS-DEFAULT", line is not None,
          f"CombatResolverConfigSO.cs:{line}", "chain marks default off")
    line = find_line(src, "public bool enableStab = false;")
    C.add("C-CFG-STAB-DEFAULT", line is not None,
          f"CombatResolverConfigSO.cs:{line}", "enableStab field default false")

    const = T["const"]
    line = find_line(const, "public const float STAB_MULTIPLIER = 1.2f;")
    C.add("C-CONST-STAB", line is not None, f"CombatConstants.cs:{line}", "STAB_MULTIPLIER 1.2")
    line = find_line(const, "SIGNATURE_BURN_TIER_ONE_PERCENT = 0.06f")
    C.add("C-CONST-BURN6", line is not None, f"CombatConstants.cs:{line}", "signature burn tier 1 is 6%")
    line = find_line(const, "SIGNATURE_BURN_TIER_TWO_PERCENT = 0.12f")
    C.add("C-CONST-BURN12", line is not None, f"CombatConstants.cs:{line}", "signature burn tier 2 is 12%")
    line = find_line(const, "RUGGED_TICK_CAP = 15")
    C.add("C-CONST-RUGGED", line is not None, f"CombatConstants.cs:{line}", "RUGGED_TICK_CAP 15")
    line = find_line(const, "public const int REBIRTH_MAX = 5;")
    C.add("C-CONST-REBIRTH", line is not None, f"CombatConstants.cs:{line}", "rebirth max 5")

    # --- attack type inheritance ---
    dmg = T["dmg"]
    line = find_line(dmg, "return attacker.primaryType;")
    fn = dmg[dmg.find("public static ChainlingType ResolveAttackType("):]
    inherits = "if (move.baseType != ChainlingType.None)" in fn and "return attacker.primaryType;" in fn
    C.add("C-INHERIT", inherits and line is not None,
          f"DamageCalculator.cs:{line}", "typeless move uses attacker.primaryType")
    stab_fn = dmg[dmg.find("private static float ResolveStabMultiplier("):dmg.find("private static void ApplyConsumedStatusDamageMultiplier")]
    C.add("C-STAB-NO-TYPELESS-GUARD",
          "move.baseType == ChainlingType.None" not in stab_fn,
          "DamageCalculator.cs:ResolveStabMultiplier",
          "STAB path does not exclude a typeless move before ResolveAttackType")
    C.add("C-STAB-NONE-EARLY",
          "if (attackType == ChainlingType.None)" in stab_fn,
          "DamageCalculator.cs:ResolveStabMultiplier",
          "STAB returns 1 only when the resolved attack type is None")
    resolver = T["resolver"]
    line = find_line(resolver, "ChainlingType attackType = DamageCalculator.ResolveAttackType(attacker, move, modifierContext);")
    C.add("C-RESOLVE-ATTACK-TYPE", line is not None,
          f"CombatResolver.cs:{line}", "hits resolve chemistry from ResolveAttackType")
    # chemistry resolve sits before CalculateDamageDetailed
    chem_at = resolver.find("_chemistry.Resolve(")
    dmg_at = resolver.find("CalculateDamageDetailed(")
    C.add("C-CHEM-BEFORE-DMG", chem_at > 0 and dmg_at > chem_at,
          "CombatResolver.cs", "chemistry Resolve appears before CalculateDamageDetailed")
    line = find_line(resolver, "one action per active slot")
    C.add("C-ONE-ACTION", line is not None, f"CombatResolver.cs:{line}", "resolver plans one action per active slot")
    line = find_line(resolver, "modifierContext.damageMultiplier *= _resolverConfig.splinterDamageMultiplier;")
    C.add("C-SPLINTER-65", line is not None and "else if (hasSplinter && !anchored && targets.Count > 1)" in resolver,
          f"CombatResolver.cs:{line}", "legacy splinter multiplies an already-spread move by splinterDamageMultiplier")
    line = find_line(resolver, "focuses {focusTarget.displayName}")
    C.add("C-FOCUS-SIG", "if (signatureChemistry)" in resolver and line is not None,
          f"CombatResolver.cs:{line}", "signature focus is inside the signatureChemistry branch")

    # --- matrix ---
    C.add("C-MATRIX-N", len(cells) == 57,
          "TypeChemistryMatrix.asset", f"{len(cells)} reaction cells")
    meme_cells = [c for c in cells if c["atk"] == 14 or c["def"] == 14]
    C.add("C-MEME-CELLS", len(meme_cells) == 0,
          "TypeChemistryMatrix.asset", f"Meme cells {len(meme_cells)}")
    self_cells = [c for c in cells if c["atk"] == c["def"]]
    C.add("C-NO-SELF", len(self_cells) == 0,
          "TypeChemistryMatrix.asset", f"self cells {len(self_cells)}")
    adv = {(c["atk"], c["def"]) for c in cells}
    mutual = [(a, d) for a, d in adv if (d, a) in adv]
    C.add("C-NO-MUTUAL", len(mutual) == 0,
          "TypeChemistryMatrix.asset", f"mutual pairs {len(mutual)}")
    rows, _, _, _ = chart_summary(cells)
    world["chart"] = rows
    # v1 match
    v1 = v1_cells(T["v1"], name_sid)
    mismatches = []
    asset_pairs = {}
    for c in cells:
        atk, dfn = TYPES[c["atk"]], TYPES[c["def"]]
        asset_pairs[(atk, dfn)] = {
            "status": sid_name.get(c["status"], str(c["status"])),
            "recipient": {0: "Defender", 1: "Attacker", 2: "AttackerAlly"}.get(c["recipient"], str(c["recipient"])),
        }
    for key, exp in v1.items():
        got = asset_pairs.get(key)
        if got is None or got["status"] != exp["status"] or got["recipient"] != exp["recipient"]:
            mismatches.append((key, exp, got))
    extra = [k for k in asset_pairs if k not in v1]
    C.add("C-ASSET-MATCHES-V1", len(mismatches) == 0 and len(extra) == 0 and len(v1) == 57,
          "COMBAT_Interaction_Matrix_v1.csv",
          f"v1 cells {len(v1)} mismatches {len(mismatches)} extra {len(extra)}")
    # directions
    dlines = [ln for ln in T["v1d"].splitlines() if ln and not ln.startswith("Core ")]
    header = next(csv.reader([dlines[0]]))[1:]
    dir_adv = set()
    for line in dlines[1:]:
        row = next(csv.reader([line]))
        for i, cell in enumerate(row[1:]):
            if cell.strip() == "ADV":
                dir_adv.add((row[0], header[i]))
    asset_dir = set(asset_pairs)
    C.add("C-ASSET-MATCHES-V1-DIR", dir_adv == asset_dir,
          "COMBAT_Interaction_Matrix_v1_directions.csv",
          f"direction cells {len(dir_adv)} asset {len(asset_dir)} symdiff {len(dir_adv ^ asset_dir)}")

    # profile beat lists
    profile_bad = []
    for row in rows:
        if row["type"] == "Meme":
            continue
        # pull the beats cell from the summary table line
        m = re.search(rf"\| \*\*{row['type']}\*\* \|[^|]*\|[^|]*\| ([^|]+) \|", T["profiles"])
        if not m:
            profile_bad.append(row["type"] + ":missing")
            continue
        text = m.group(1)
        listed = [] if text.strip() in ("TBD", "none", "—", "-") else [x.strip() for x in text.split(",") if x.strip() and x.strip() != "TBD"]
        if set(listed) != set(row["beats"]):
            profile_bad.append(f"{row['type']} doc={listed} asset={row['beats']}")
    C.add("C-PROFILE-BEATS", len(profile_bad) == 0,
          "COMBAT_TypeProfiles.md", "beat lists " + ("; ".join(profile_bad) if profile_bad else "match"))

    # signature
    C.add("C-SIG-N", len(sig) == 13, "TypeChemistryMatrixSO.cs:TryGetSignature", f"{len(sig)} signatures")
    C.add("C-SIG-NO-MEME", "Meme" not in sig, "TypeChemistryMatrixSO.cs:TryGetSignature", "Meme has no signature")
    C.add("C-SIG-BOT-DRAINED", sig.get("Bot", {}).get("status") == "Drained",
          "TypeChemistryMatrixSO.cs:TryGetSignature", f"Bot signature {sig.get('Bot')}")
    C.add("C-SIG-FORKED-ANCHOR", world["forked_anchor"],
          "TypeChemistryMatrixSO.cs:TryGetOutput", "advantage into Forked is Anchored before other rules")
    C.add("C-SIG-WALLS", len(world["walls"]) == 3,
          "TypeChemistryMatrixSO.cs:TryGetWallBreaker", f"{len(world['walls'])} wall-breaker rules")
    # Bot legacy outputs
    bot_cells = [c for c in cells if c["atk"] == TYPE_INDEX["Bot"]]
    bot_statuses = sorted({sid_name.get(c["status"], "?") for c in bot_cells})
    C.add("C-BOT-LEGACY-MIX", bot_statuses != ["Drained"],
          "TypeChemistryMatrix.asset", f"Bot legacy outputs {bot_statuses}")
    C.add("C-BOT-HAS-DRAINED", "Drained" in bot_statuses,
          "TypeChemistryMatrix.asset", "Bot legacy chart includes Drained")
    # every non-meme type has a signature
    missing_sig = [t for t in CHEMISTRY_TYPES if t not in sig]
    C.add("C-SIG-ALL-13", missing_sig == [],
          "TypeChemistryMatrixSO.cs:TryGetSignature", f"missing {missing_sig}")

    # species
    C.add("C-SPECIES-N", len(species) == 19, "ChainlingSpecies/*.asset", f"{len(species)} species defs")
    dual = [s for s, sp in species.items() if sp["secondary"] != 0]
    C.add("C-MONO", dual == [], "ChainlingSpecies/*.asset", f"secondary type set on {dual}")
    ghost = species.get("ghost")
    C.add("C-GHOST-MEME", ghost is not None and ghost["primary"] == 14 and ghost["hp"] == 0,
          "Ghost.asset", f"ghost type {ghost['primary'] if ghost else None} hp {ghost['hp'] if ghost else None}")
    cofi = species.get("cofi_lootwak")
    C.add("C-COFI-BOSS", cofi is not None and "boss" in cofi["notes"].lower() and cofi["hp"] == 168,
          "CofiLootwak.asset", f"notes {cofi['notes'] if cofi else None} hp {cofi['hp'] if cofi else None}")
    playable = [s for s, sp in species.items() if s not in ("ghost", "cofi_lootwak")]
    C.add("C-PLAYABLE-17", len(playable) == 17, "ChainlingSpecies", f"playable {len(playable)}")
    world["playable"] = playable

    # pools vs assets
    pool_ids = set(pools)
    species_ids = set(species)
    C.add("C-POOL-ROWS", pool_ids == species_ids - {"ghost"},
          "SpeciesMovePools.csv", f"pools {sorted(pool_ids)} missing {sorted((species_ids - {'ghost'}) - pool_ids)}")
    # ghost has no pool row
    C.add("C-GHOST-NO-POOL", "ghost" not in pools, "SpeciesMovePools.csv", "no ghost row")

    # learn-pool band
    band_breaks = []
    for sid, pool in pools.items():
        if sid in ("ghost", "cofi_lootwak"):
            continue
        sp = species.get(sid)
        if sp is None:
            band_breaks.append(sid + ":no species")
            continue
        members = pool_members(pool)
        if len(members) != 5:
            band_breaks.append(f"{sid}:count {len(members)}")
            continue
        rarities = []
        unknown = False
        for mid in members:
            mv = moves.get(mid)
            if mv is None:
                band_breaks.append(f"{sid}:{mid} missing")
                unknown = True
                break
            rarities.append(RARITY_INDEX[mv["Rarity"]])
        if unknown:
            continue
        flag = pool["flagship"]
        if flag not in members:
            band_breaks.append(f"{sid}:flagship {flag} not in pool")
            continue
        flag_r = RARITY_INDEX[moves[flag]["Rarity"]]
        others = [RARITY_INDEX[moves[m]["Rarity"]] for m in members if m != flag]
        if any(r >= flag_r for r in others):
            band_breaks.append(f"{sid}:signature not unique top ({moves[flag]['Rarity']})")
        if sp["starter"]:
            continue
        body = sp["rarity"]
        # The non-signature slot may sit at the body tier or one step above.
        # Zero one-step moves is legal: that slot sat at the body tier.
        # The signature only has to be strictly the highest move in the pool.
        too_high = [r for r in others if r > body + 1]
        one_step = [r for r in others if r == body + 1]
        at_or_below = [r for r in others if r <= body]
        if too_high or len(one_step) > 1 or len(at_or_below) < 3:
            band_breaks.append(
                f"{sid}:body {RARITY[body]} below {len(at_or_below)} one-step {len(one_step)} too-high {len(too_high)}"
            )
    C.add("C-POOL-BAND", band_breaks == [],
          "SpeciesMovePools.csv", "breaks: " + ("; ".join(band_breaks) if band_breaks else "none"))
    world["band_breaks"] = band_breaks

    # progression
    prog = T["prog_asset"]
    weight_block = re.search(r"moveLearnRarityWeights:\n((?:\s*-\s*[0-9.]+\n)+)", prog)
    nums = [float(x) for x in re.findall(r"-\s*([0-9.]+)", weight_block.group(1))] if weight_block else []
    C.add("C-LEARN-WEIGHTS", nums == [1000.0, 625.0, 375.0, 163.0, 66.1, 17.7],
          "ProgressionConfig_Default.asset:moveLearnRarityWeights", f"{nums}")
    C.add("C-CYCLE-HP",
          asset_field(prog, "cycleAutoHpPercent") == "0.05" and asset_field(prog, "cyclePickHpPercent") == "0.05"
          and asset_field(prog, "cycleAutoHpFlat") == "0",
          "ProgressionConfig_Default.asset", "cycle HP is 5% of base, flat 0")
    C.add("C-CYCLE-STAT",
          asset_field(prog, "cycleAutoStatFlat") == "1" and asset_field(prog, "cyclePickStatFlat") == "1"
          and asset_field(prog, "cycleAutoStatPercent") == "0",
          "ProgressionConfig_Default.asset", "cycle stat is +1 flat, 0 percent")
    line = find_line(T["prog_src"], "return Math.Max(1, speciesBase + baseIv + autoFlat + pickFlat);")
    C.add("C-PROG-SUM", line is not None, f"ChainlingProgressionUtility.cs:{line}",
          "progressed stat is base + IV + cycle auto + cycle pick")
    line = find_line(T["prog_src"], "public static float GetStatScaleMultiplier")
    scale_body = T["prog_src"][T["prog_src"].find("GetStatScaleMultiplier"):T["prog_src"].find("GetCycleAutoFlat")]
    C.add("C-STARS-NO-SCALE", "return 1f;" in scale_body or "return 1;" in scale_body,
          f"ChainlingProgressionUtility.cs:{line}", "star scale returns 1")

    # statuses catalog vs enum for chemistry outputs
    used_status_ids = {c["status"] for c in cells}
    missing_def = []
    for sid in used_status_ids:
        name = sid_name.get(sid, str(sid))
        if name not in statuses:
            missing_def.append(name)
    C.add("C-CHEM-STATUS-DEFS", missing_def == [],
          "Statuses.csv", f"matrix statuses missing defs {missing_def}")

    # backlash retired in code
    chem = T["chem"]
    line = find_line(chem, "RetiredReaction")
    C.add("C-BACKLASH-RETIRED", line is not None and "ChemistryRuleException.Retired" in chem,
          f"ChemistryResolver.cs:{line}", "retired cells keep advantage and apply nothing")
    line = find_line(T["matrix_src"], "if (legacy.statusId == StatusId.BacklashType)")
    C.add("C-BACKLASH-EXCEPTION", line is not None,
          f"TypeChemistryMatrixSO.cs:{line}", "BacklashType sets ChemistryRuleException.Retired")

    # crit chance literal
    line = find_line(dmg, ": 0.0625f;")
    C.add("C-CRIT-CHANCE", line is not None, f"DamageCalculator.cs:{line}", "base crit chance 0.0625")

    # move parity: count assets
    move_dir = os.path.join(SNAP, "Assets/Data/Combat/Moves")
    asset_ids = set()
    if os.path.isdir(move_dir):
        for root, _, files in os.walk(move_dir):
            for fn in files:
                if not fn.endswith(".asset"):
                    continue
                text = open(os.path.join(root, fn), encoding="utf-8", errors="replace").read()
                m = re.search(r"^\s*moveId: (\S+)", text, re.M)
                if m:
                    asset_ids.add(m.group(1))
    missing_assets = sorted(set(moves) - asset_ids)
    extra_assets = sorted(asset_ids - set(moves))
    C.add("C-MOVE-ASSETS", missing_assets == [] and len(asset_ids) == len(moves),
          "Assets/Data/Combat/Moves",
          f"csv {len(moves)} assets {len(asset_ids)} missing {missing_assets[:8]} extra {len(extra_assets)}")

    # power/ap parity sample: compare a few definition fields if present
    power_mismatch = []
    ap_mismatch = []
    if os.path.isdir(move_dir):
        for root, _, files in os.walk(move_dir):
            for fn in files:
                if not fn.endswith(".asset"):
                    continue
                text = open(os.path.join(root, fn), encoding="utf-8", errors="replace").read()
                m = re.search(r"^\s*moveId: (\S+)", text, re.M)
                if not m or m.group(1) not in moves:
                    continue
                mv = moves[m.group(1)]
                bp = re.search(r"^\s*power: (\d+)", text, re.M)
                ap = re.search(r"^\s*apCost: (\d+)", text, re.M)
                if bp and int(bp.group(1)) != int(mv["Power"]):
                    power_mismatch.append(m.group(1))
                if ap and int(ap.group(1)) != int(mv["APCost"]):
                    ap_mismatch.append(m.group(1))
    C.add("C-MOVE-POWER-PARITY", power_mismatch == [],
          "Moves.csv vs move assets", f"power mismatches {power_mismatch[:12]}")
    C.add("C-MOVE-AP-PARITY", ap_mismatch == [],
          "Moves.csv vs move assets", f"ap mismatches {ap_mismatch[:12]}")

    # typed vs typeless static facts (numbers computed here, claimed)
    ladder = typed_typeless_ladder(moves)
    world["ladder"] = ladder
    C.add("C-TYPELESS-N", ladder["typeless_damaging_n"] > 0,
          "Moves.csv", f"typeless damaging moves {ladder['typeless_damaging_n']}")
    # rare typeless median expected power vs typed common median
    C.add("C-LADDER-COMPUTED", ladder["typed_common_single_median"] is not None,
          "Moves.csv", "typed common single-hit median computed")

    # coverage / identity facts
    ident = type_identity(world)
    world["identity"] = ident
    C.add("C-MEME-NO-PLAYABLE", ident["meme_playable"] == 0,
          "ChainlingSpecies", "no playable Meme species")
    # Bot damaging pool moves exist
    C.add("C-BOT-SPECIES", "kitsauto" in ident["species_by_type"].get("Bot", []),
          "Kitsauto.asset", "Bot is carried by Kitsauto")

    # V2 chart nets still true?
    v2_nets = {
        "Node": 0, "Gas": 0, "Block": -2, "Encrypted": 0, "Burned": 3, "Frozen": 0,
        "Forked": 0, "Mined": 0, "Staked": -2, "Compressed": -1, "Bot": 0,
        "Glitched": 0, "Shard": 2,
    }
    net_now = {r["type"]: r["net"] for r in rows if r["type"] != "Meme"}
    C.add("C-V2-NETS", net_now == v2_nets,
          "TypeChemistryMatrix.asset", f"nets now {net_now}")

    # cinder still 3 AP, pulse still typeless 26, no staked common
    cinder = moves.get("cinder_burst")
    C.add("C-CINDER-AP", cinder is not None and int(cinder["APCost"]) == 3 and cinder["BaseType"] == "Burned",
          f"Moves.csv:{cinder['_line'] if cinder else '?'}", "cinder_burst is Burned AP 3")
    pulse = moves.get("baseline_shot")
    C.add("C-PULSE", pulse is not None and pulse["BaseType"] == "None" and int(pulse["Power"]) == 26 and int(pulse["APCost"]) == 2,
          f"Moves.csv:{pulse['_line'] if pulse else '?'}", "baseline_shot typeless power 26 AP 2")
    staked_common = [
        m["MoveId"] for m in moves.values()
        if m["BaseType"] == "Staked" and m["Rarity"] == "Common" and is_damaging(m)
    ]
    node_common = [
        m["MoveId"] for m in moves.values()
        if m["BaseType"] == "Node" and m["Rarity"] == "Common" and is_damaging(m)
    ]
    glitched_common = [
        m["MoveId"] for m in moves.values()
        if m["BaseType"] == "Glitched" and m["Rarity"] == "Common" and is_damaging(m)
    ]
    burned_common_2 = [
        m["MoveId"] for m in moves.values()
        if m["BaseType"] == "Burned" and m["Rarity"] == "Common" and is_damaging(m) and int(m["APCost"]) == 2
    ]
    world["holes"] = {
        "staked_common_damaging": staked_common,
        "node_common_damaging": node_common,
        "glitched_common_damaging": glitched_common,
        "burned_common_2ap": burned_common_2,
    }
    C.add("C-NO-STAKED-COMMON", staked_common == [], "Moves.csv", f"staked common damaging {staked_common}")
    C.add("C-NO-NODE-COMMON", node_common == [], "Moves.csv", f"node common damaging {node_common}")
    C.add("C-NO-GLITCHED-COMMON", glitched_common == [], "Moves.csv", f"glitched common damaging {glitched_common}")
    C.add("C-NO-BURNED-COMMON-2", burned_common_2 == [], "Moves.csv", f"burned common 2 AP {burned_common_2}")

    rattlestake_pool = pool_members(pools["rattlestake"])
    rattle_typed = [m for m in rattlestake_pool if moves[m]["BaseType"] not in ("None", "") and is_damaging(moves[m])]
    C.add("C-RATTLE-NO-TYPED", rattle_typed == [],
          f"SpeciesMovePools.csv:{pools['rattlestake']['line']}", f"typed damaging in pool {rattle_typed}")

    # status output counts
    counts = Counter(sid_name.get(c["status"], str(c["status"])) for c in cells)
    world["status_counts"] = dict(counts)
    C.add("C-STATUS-SUM", sum(counts.values()) == 57, "TypeChemistryMatrix.asset", f"sum {sum(counts.values())}")

    # durations from catalog for matrix statuses
    dur = {}
    for name, row in statuses.items():
        dur[name] = {
            "class": row["Class"],
            "duration": int(float(row["Duration"])) if row["Duration"] else 0,
            "summary": row["EffectSummary"],
            "eot": row["EoTDamagePercent"],
            "ap": row["EoTAPChange"],
            "line": row["_line"],
        }
    world["status_meta"] = dur
    C.add("C-JAMMED-DUR", dur.get("Jammed", {}).get("duration") == 2 and "Accuracy -1" in dur.get("Jammed", {}).get("summary", ""),
          f"Statuses.csv:{dur.get('Jammed', {}).get('line')}", "Jammed duration 2 accuracy -1")
    C.add("C-DRAINED-CATALOG", dur.get("Drained", {}).get("ap") == "-1" and dur.get("Drained", {}).get("duration") == 3,
          f"Statuses.csv:{dur.get('Drained', {}).get('line')}", "Drained catalog is EoT -1 for 3")
    C.add("C-EXPOSED-DEF", "Exposed" in dur and "15%" in dur["Exposed"]["summary"],
          f"Statuses.csv:{dur.get('Exposed', {}).get('line')}", "Exposed exists and says +15%")
    C.add("C-TAXED-DEF", "Taxed" in dur, f"Statuses.csv:{dur.get('Taxed', {}).get('line')}", "Taxed row exists")
    C.add("C-DISCOUNT-DEF", "Discount" in dur, f"Statuses.csv:{dur.get('Discount', {}).get('line')}", "Discount row exists")

    # shattered catalog says instant but resolver writes a duration instance
    line = find_line(chem, "StatusId.Shattered, StatusClass.Duration, StatusOrigin.ChemistryOnly, 2, sourceId")
    C.add("C-SHATTER-LEGACY-2", line is not None,
          f"ChemistryResolver.cs:{line}", "legacy Shattered adds a duration-2 instance")
    C.add("C-SHATTER-CSV-INSTANT", dur.get("Shattered", {}).get("class") == "Instant" and dur.get("Shattered", {}).get("duration") == 0,
          f"Statuses.csv:{dur.get('Shattered', {}).get('line')}", "Shattered CSV class Instant duration 0")

    # defueled does not walk ownedStageDeltas
    defueled_body = chem[chem.find("case StatusId.Defueled:"):chem.find("case StatusId.Defueled:") + 1800]
    C.add("C-DEFUELED-HOLE", "ownedStageDeltas" not in defueled_body and "temporaryStageDelta" in defueled_body,
          "ChemistryResolver.cs:Defueled", "Defueled reverts temporaryStageDelta and does not mention ownedStageDeltas")

    # prime flag off path
    line = find_line(resolver, "if (_resolverConfig.enableChainMarks)")
    C.add("C-CHAIN-MARKS-GATE", line is not None, f"CombatResolver.cs:{line}", "chain marks run only when the flag is on")

    world["claims"] = C.rows
    world["tally"] = C.tally()
    return C


def typed_typeless_ladder(moves):
    def pack(pred):
        rows = []
        for m in moves.values():
            if not is_damaging(m):
                continue
            if not pred(m):
                continue
            power = int(m["Power"])
            hmin = int(m["HitMin"] or 1)
            hmax = int(m["HitMax"] or 1)
            hits = (hmin + hmax) / 2
            rows.append({
                "id": m["MoveId"],
                "rarity": m["Rarity"],
                "type": m["BaseType"],
                "ap": int(m["APCost"]),
                "power": power,
                "hits": hits,
                "expected_power": power * hits,
                "acc": int(m["Accuracy"] or 0),
                "target": m["Targeting"],
                "cat": m["Category"],
                "line": m["_line"],
            })
        return rows

    typed = pack(lambda m: m["BaseType"] not in ("None", ""))
    typeless = pack(lambda m: m["BaseType"] in ("None", ""))

    def median(vals):
        if not vals:
            return None
        s = sorted(vals)
        n = len(s)
        mid = n // 2
        if n % 2:
            return s[mid]
        return (s[mid - 1] + s[mid]) / 2

    by = {}
    for rarity in RARITY:
        t = [r for r in typed if r["rarity"] == rarity]
        u = [r for r in typeless if r["rarity"] == rarity]
        t_single = [r for r in t if r["hits"] == 1 and r["target"] == "SingleEnemy"]
        u_single = [r for r in u if r["hits"] == 1 and r["target"] == "SingleEnemy"]
        by[rarity] = {
            "typed_n": len(t),
            "typeless_n": len(u),
            "typed_median_expected": median([r["expected_power"] for r in t]),
            "typeless_median_expected": median([r["expected_power"] for r in u]),
            "typed_single_median_power": median([r["power"] for r in t_single]),
            "typeless_single_median_power": median([r["power"] for r in u_single]),
            "typed_2ap_single_median": median([r["power"] for r in t_single if r["ap"] == 2]),
            "typeless_2ap_single_median": median([r["power"] for r in u_single if r["ap"] == 2]),
        }

    # violations: a typeless move whose expected power exceeds every typed move of the same rarity and AP
    # and the design rule: typed should beat typeless. Flag typeless whose expected power is strictly above
    # the median typed move of the same rarity and same AP (single or multi, expected power).
    violations = []
    for u in typeless:
        peers = [t for t in typed if t["rarity"] == u["rarity"] and t["ap"] == u["ap"] and t["target"] == u["target"]]
        if not peers:
            continue
        med = median([t["expected_power"] for t in peers])
        best = max(t["expected_power"] for t in peers)
        if u["expected_power"] > med:
            violations.append({
                "id": u["id"],
                "rarity": u["rarity"],
                "ap": u["ap"],
                "expected": u["expected_power"],
                "typed_peer_median": med,
                "typed_peer_best": best,
                "above_best": u["expected_power"] > best,
                "line": u["line"],
            })

    rare_typeless = [u for u in typeless if u["rarity"] == "Rare"]
    typed_common = [t for t in typed if t["rarity"] == "Common"]
    tc_single = [t["power"] for t in typed_common if t["hits"] == 1 and t["ap"] == 2 and t["target"] == "SingleEnemy"]
    return {
        "by_rarity": by,
        "typeless_damaging_n": len(typeless),
        "typed_damaging_n": len(typed),
        "typed_common_single_median": median(tc_single),
        "violations_above_same_rarity_median": violations,
        "rare_typeless": rare_typeless,
        "typed_common_2ap_single_powers": sorted(tc_single),
    }


def type_identity(world):
    moves = world["moves"]
    pools = world["pools"]
    species = world["species"]
    cells = world["cells"]
    by_type = defaultdict(list)
    for sid, sp in species.items():
        by_type[TYPES[sp["primary"]]].append(sid)
    # moves per type per rarity
    move_counts = {}
    for t in TYPES[1:]:
        buckets = {r: {"damaging": 0, "other": 0, "ids": []} for r in RARITY}
        for m in moves.values():
            if m["BaseType"] != t:
                continue
            b = buckets[m["Rarity"]]
            if is_damaging(m):
                b["damaging"] += 1
            else:
                b["other"] += 1
            b["ids"].append(m["MoveId"])
        move_counts[t] = buckets

    # which pool can press each advantage cell
    adv = {(TYPES[c["atk"]], TYPES[c["def"]]): c for c in cells}
    producers = {}
    for (atk, dfn), cell in adv.items():
        pressers = []
        for sid, pool in pools.items():
            sp = species.get(sid)
            if sp is None:
                continue
            members = pool_members(pool) + pool["offtype"]
            for mid in members:
                mv = moves.get(mid)
                if mv is None or not is_damaging(mv):
                    continue
                mtype = mv["BaseType"]
                # live inheritance: typeless uses species type
                resolved = sp and TYPES[sp["primary"]] if mtype in ("None", "") else mtype
                if resolved == atk:
                    # defender species of that type exists?
                    pressers.append({"species": sid, "move": mid, "move_type": mtype, "inherited": mtype in ("None", "")})
        # unique moves
        move_ids = sorted({p["move"] for p in pressers if not p["inherited"]})
        inherited_ids = sorted({p["move"] for p in pressers if p["inherited"]})
        species_ids = sorted({p["species"] for p in pressers})
        producers[(atk, dfn)] = {
            "typed_moves": move_ids,
            "typeless_inherited_moves": inherited_ids,
            "species": species_ids,
        }
    dead = []
    single = []
    for key, info in producers.items():
        if not info["typed_moves"] and not info["typeless_inherited_moves"]:
            dead.append(key)
        elif len(info["typed_moves"]) == 1 and not info["typeless_inherited_moves"]:
            single.append({"cell": key, "move": info["typed_moves"][0]})
        elif len(info["typed_moves"]) == 0 and len(info["typeless_inherited_moves"]) >= 1:
            single.append({"cell": key, "move": "INHERIT:" + ",".join(info["typeless_inherited_moves"])})
    return {
        "species_by_type": {k: sorted(v) for k, v in by_type.items()},
        "move_counts": move_counts,
        "producers": {f"{a}>{d}": v for (a, d), v in producers.items()},
        "dead_cells": [f"{a}>{d}" for a, d in dead],
        "single_move_cells": single,
        "meme_playable": len([s for s in by_type.get("Meme", []) if s not in ("ghost",)]),
    }


def main():
    os.makedirs(OUT, exist_ok=True)
    world = load_world()
    claims = run_checks(world)
    tally = claims.tally()
    # drop bulky texts before json
    dump = {
        "tally": tally,
        "claims": claims.rows,
        "chart": world["chart"],
        "signature": world["signature"],
        "walls": world["walls"],
        "forked_anchor": world["forked_anchor"],
        "status_counts": world["status_counts"],
        "holes": world["holes"],
        "band_breaks": world["band_breaks"],
        "ladder": world["ladder"],
        "identity_species": world["identity"]["species_by_type"],
        "dead_cells": world["identity"]["dead_cells"],
        "single_move_cells": world["identity"]["single_move_cells"],
        "playable": world["playable"],
    }
    path = os.path.join(OUT, "type_chemistry_v3_checks.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(dump, f, indent=2)
    print(f"CHECK {tally['pass']} PASS / {tally['fail']} FAIL / {tally['checked']} checked")
    for row in claims.rows:
        if not row["ok"]:
            print(f"FAIL {row['id']} {row['where']} {row['detail']}")
    print(f"wrote {path}")
    return 0 if tally["fail"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
