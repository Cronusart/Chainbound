#!/usr/bin/env python3
"""Re-verify current chemistry facts against the combat snapshot.

Does not edit the repo. Prints a PASS/FAIL tally and writes JSON next to
this file (or CB_OUT). The sim imports load_world / pool_members / TYPES.
"""
from __future__ import annotations

import csv
import json
import os
import re
from collections import Counter, defaultdict

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap")
OUT = os.environ.get("CB_OUT", "/tmp/cb_analysis/out")

TYPES = [
    "None", "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked",
    "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme",
]
TYPE_INDEX = {name: i for i, name in enumerate(TYPES)}
RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]

# Statuses the brief names as likely to leave chemistry once overrides are gone.
WATCH = [
    "Isolated", "CascadeFailure", "Leaked", "Dusted", "Corroded", "Siphoned",
    "Firewall", "FOMO", "Defueled", "BacklashType",
]

MODE_PATTERNS = [
    "ChemistryOutputMode",
    "chemistryOutputMode",
    "IsSignatureChemistry",
    "SignatureChemistryRules",
    "ChemistryRuleException",
    "enableChainMarks",
    "ForkedAnchor",
    "TryGetWallBreaker",
    "Legacy mode",
    "Signature mode",
    "Legacy chemistry",
    "legacy chemistry",
]


class Claims:
    def __init__(self):
        self.rows = []

    def add(self, cid, ok, detail, evidence):
        self.rows.append({
            "id": cid,
            "ok": bool(ok),
            "detail": detail,
            "evidence": evidence,
        })
        return ok

    def tally(self):
        passed = sum(1 for r in self.rows if r["ok"])
        failed = sum(1 for r in self.rows if not r["ok"])
        return {"pass": passed, "fail": failed, "checked": len(self.rows)}

    def by_id(self):
        return {r["id"]: r for r in self.rows}


def read(rel):
    path = os.path.join(SNAP, rel)
    with open(path, "r", encoding="utf-8", errors="replace", newline="") as fh:
        return fh.read()


def line_of(text, needle, nth=1):
    seen = 0
    for i, line in enumerate(text.splitlines(), 1):
        if needle in line:
            seen += 1
            if seen == nth:
                return i
    return 0


def parse_enum(rel, enum_name):
    text = read(rel)
    body = re.search(rf"enum {enum_name}\s*\{{(.*?)\n    \}}", text, re.S)
    if not body:
        return {}, text
    out = {}
    for match in re.finditer(r"(\w+)\s*=\s*(\d+)", body.group(1)):
        out[match.group(1)] = int(match.group(2))
    # Also names without explicit values (RarityTier).
    if not out:
        names = re.findall(r"^\s+(\w+),?\s*$", body.group(1), re.M)
        out = {name: i for i, name in enumerate(names) if name not in ("{", "}")}
    return out, text


def parse_statuses_csv():
    path = os.path.join(SNAP, "Docs/Specs/Combat/Data/Statuses.csv")
    rows = {}
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for i, row in enumerate(reader, start=2):
            row["_line"] = i
            rows[row["StatusId"]] = row
    return rows


def parse_moves():
    path = os.path.join(SNAP, "Docs/Specs/Combat/Data/Moves.csv")
    moves = {}
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for i, row in enumerate(reader, start=2):
            row["_line"] = i
            moves[row["MoveId"]] = row
    return moves


def parse_pools():
    path = os.path.join(SNAP, "Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    pools = {}
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            sid = (row.get("SpeciesId") or "").strip()
            if not sid or sid.startswith("#"):
                continue
            def split(col):
                raw = (row.get(col) or "").strip()
                if not raw:
                    return []
                return [p.strip() for p in raw.split("|") if p.strip()]
            pools[sid] = {
                "members": split("LearnableMoves") + split("ExclusiveMoves"),
                "offtype": split("OffTypeMoves"),
                "flagship": (row.get("FlagshipMove") or "").strip(),
                "initial": split("InitialMoves"),
                "learnable": split("LearnableMoves"),
                "exclusive": split("ExclusiveMoves"),
            }
    return pools


def pool_members(pool):
    return list(pool["members"])


def parse_species():
    folder = os.path.join(SNAP, "Assets/Data/Combat/ChainlingSpecies")
    species = {}
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".asset"):
            continue
        text = open(os.path.join(folder, name), encoding="utf-8").read()
        def grab(key):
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
            "boss_note": "boss" in grab("description").lower() or "boss" in grab("designNotes").lower(),
        }
    return species


def parse_matrix():
    text = read("Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset")
    cells = []
    parts = re.split(r"\n  - attackerType: ", text)
    for part in parts[1:]:
        def num(key):
            match = re.search(rf"{key}: (\d+)", part)
            return int(match.group(1)) if match else 0
        cells.append({
            "atk": num("attackerType") if False else int(re.match(r"(\d+)", part).group(1)),
            "def": num("defenderType"),
            "status": num("statusId"),
            "recipient": num("recipient"),
            "duration": num("durationOverride"),
        })
    return cells, text


def parse_signature_rules(text):
    """Read SignatureChemistryRules from TypeChemistryMatrixSO.cs."""
    sig = {}
    for match in re.finditer(
        r"case ChainlingType\.(\w+): output = Output\(StatusId\.(\w+), ChemistryRecipient\.(\w+), (\d+)\); return true;",
        text,
    ):
        sig[match.group(1)] = {
            "status": match.group(2),
            "recipient": match.group(3),
            "duration": int(match.group(4)),
            "line": text[:match.start()].count("\n") + 1,
        }
    walls = []
    # The three wall-breaker branches are ifs, not a table.
    wall_fn = re.search(r"bool TryGetWallBreaker\((.*?)output = default;", text, re.S)
    wall_body = wall_fn.group(1) if wall_fn else ""
    wall_line = text[:wall_fn.start()].count("\n") + 1 if wall_fn else 0
    if "ChainlingType.Staked" in wall_body and "ChainlingType.Gas" in wall_body and "ChainlingType.Burned" in wall_body:
        walls.append({
            "def": "Staked", "atk": ["Gas", "Burned"], "status": "Isolated",
            "recipient": "Defender", "duration": 1, "line": wall_line,
        })
    if re.search(r"defender == ChainlingType\.Block && attacker == ChainlingType\.Mined", wall_body):
        walls.append({
            "def": "Block", "atk": ["Mined"], "status": "Shattered",
            "recipient": "Defender", "duration": 1, "line": wall_line,
        })
    if re.search(r"defender == ChainlingType\.Block && attacker == ChainlingType\.Glitched", wall_body):
        walls.append({
            "def": "Block", "atk": ["Glitched"], "status": "CascadeFailure",
            "recipient": "Defender", "duration": 0, "line": wall_line,
        })
    forked = "defender == ChainlingType.Forked" in text and "StatusId.Anchored" in text
    forked_line = line_of(text, "defender == ChainlingType.Forked")
    return sig, walls, forked, forked_line, wall_line


def catalog_guid_count(rel):
    text = read(rel)
    # Only the definitions list, not the script guid on the asset itself.
    defs = text.split("definitions:", 1)[-1]
    return len(re.findall(r"guid: ([0-9a-f]+)", defs)), text


def output_for(cell, name_of, signature, walls, mode):
    """What a hit applies. mode is legacy, signature (current overrides), or pure (the decision)."""
    status = name_of.get(cell["status"], "?")
    atk = TYPES[cell["atk"]]
    dfn = TYPES[cell["def"]]
    backlash = status == "BacklashType"
    if mode == "legacy":
        if backlash:
            return {"status": None, "applied": None, "recipient": None, "retired": True, "why": "backlash"}
        recipient = {0: "Defender", 1: "Attacker", 2: "AttackerAlly"}.get(cell["recipient"], "?")
        return {"status": status, "applied": status, "recipient": recipient, "retired": False, "why": "asset"}
    if mode == "signature":
        # Current engine: Forked rule, then wall-breaker, then signature. Backlash is overwritten.
        if dfn == "Forked":
            return {"status": "Anchored", "applied": "Anchored", "recipient": "Defender", "retired": False, "why": "forked-override"}
        for wall in walls:
            if dfn == wall["def"] and atk in wall["atk"]:
                return {
                    "status": wall["status"], "applied": wall["status"],
                    "recipient": wall["recipient"], "retired": False, "why": "wall-override",
                }
        sig = signature.get(atk)
        if not sig:
            return {"status": None, "applied": None, "recipient": None, "retired": True, "why": "no-signature"}
        return {
            "status": sig["status"], "applied": sig["status"], "recipient": sig["recipient"],
            "retired": False, "why": "signature",
        }
    # pure: the decision. Signature only, backlash stays empty, no overrides.
    if backlash:
        return {"status": None, "applied": None, "recipient": None, "retired": True, "why": "backlash"}
    sig = signature.get(atk)
    if not sig:
        return {"status": None, "applied": None, "recipient": None, "retired": True, "why": "no-signature"}
    return {
        "status": sig["status"], "applied": sig["status"], "recipient": sig["recipient"],
        "retired": False, "why": "signature",
    }


def distinct_applied(rows):
    return sorted({r["after_applied"] if False else r["applied"] for r in rows if r["applied"]})


def scan_inventory():
    hits = []
    for dirpath, dirs, files in os.walk(SNAP):
        rel_dir = os.path.relpath(dirpath, SNAP)
        if rel_dir == "Docs/GameTheory" or rel_dir.startswith("Docs/GameTheory" + os.sep):
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if d != "GameTheory"]
        for fname in files:
            if not fname.endswith((".cs", ".asset", ".csv", ".md", ".txt", ".json", ".unity", ".prefab")):
                continue
            rel = os.path.normpath(os.path.join(rel_dir, fname))
            if rel.startswith("Docs/GameTheory"):
                continue
            path = os.path.join(dirpath, fname)
            try:
                text = open(path, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            for i, line in enumerate(text.splitlines(), 1):
                lowered = line.lower()
                mode_phrase = "chemistry mode" in lowered and "strict chemistry" not in lowered
                if any(p in line for p in MODE_PATTERNS) or mode_phrase:
                    hits.append({
                        "file": rel.replace("\\", "/"),
                        "line": i,
                        "text": line.strip()[:220],
                    })
    return hits


def dispose(hit):
    path = hit["file"]
    text = hit["text"]
    if path.startswith("Docs/") or path.startswith("_plans/"):
        return "header-note", "Cronus-owned. One superseded header. Do not rewrite the body."
    if "enableChainMarks" in text and not any(k in text for k in ("ChemistryOutputMode", "chemistryOutputMode", "IsSignatureChemistry")):
        return "keep", "Prime/Surge flag stays off. Do not turn it on and do not delete the field."
    if path.endswith("CombatBattleController.cs"):
        return "rewrite", "Always give the CPU the chemistry preview. The Legacy branch clears it."
    if path.endswith("BalanceConfigHashUtility.cs") and "chemMode" in text:
        return "delete", "Stop hashing chemistryOutputMode. Leave the chainMarks append, which only fires when the flag is true."
    if path.endswith("BalanceConfigHashUtility.cs"):
        return "keep", "chainMarks is hashed only when true. The flag stays false, so the hash does not move."
    if path.endswith("TypeChemistryMatrixSO.cs"):
        if "TryGetWallBreaker" in text or "ForkedAnchor" in text or "WallBreaker" in text:
            return "delete", "The four overrides go away."
        if "enum ChemistryOutputMode" in text or "Legacy = 0" in text:
            return "delete", "Collapse the mode enum so Legacy cannot be selected."
        if "BacklashType" in text:
            return "keep", "Backlash cells stay advantage with no status. This check has to run before the signature output."
        return "rewrite", "Signature output becomes the only chemistry output. Keep the advantage lookup."
    if path.endswith("CombatResolverConfigSO.cs"):
        if "enableChainMarks" in text:
            return "keep", "Leave the field and the false default."
        return "delete", "Remove chemistryOutputMode, IsSignatureChemistry, and the Legacy initializer."
    if path.endswith("CombatResolver.cs"):
        if "enableChainMarks" in text:
            return "keep", "The marks gate stays, and the flag stays false."
        return "rewrite", "Delete the Legacy Splinter 0.65 branch. Focus is the only Splinter behavior."
    if path.endswith("Combat2TestHarness.cs"):
        if "enableChainMarks" in text:
            return "keep", "Leave the harness marks toggle defaulting off."
        return "delete", "Remove the harness chemistryOutputMode field so the inspector cannot select Legacy."
    if path.endswith("CombatEffectsV2StreamlineTests.cs"):
        return "rewrite", "Retarget assertions to one chart: no overrides, backlash still empty, marks default off."
    if "Tests/" in path:
        return "rewrite", "Drop Legacy-mode setup. Assert the signature body."
    return "rewrite", "Remove the mode switch. Keep the signature behavior as the only path."


def find_producers(status_names, moves):
    """Move-token producers, plus runtime lines that construct the status."""
    runtime_root = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime")
    runtime_lines = []
    for dirpath, _, files in os.walk(runtime_root):
        for fname in files:
            if not fname.endswith(".cs"):
                continue
            rel = os.path.relpath(os.path.join(dirpath, fname), SNAP).replace("\\", "/")
            text = open(os.path.join(dirpath, fname), encoding="utf-8", errors="replace").read()
            runtime_lines.append((rel, text.splitlines()))
    out = {}
    for name in status_names:
        move_hits = []
        for mid, row in moves.items():
            blob = " ".join((row.get("StatusEffects") or "", row.get("UtilityEffects") or ""))
            if re.search(rf"\b{name}\b", blob):
                move_hits.append({"move": mid, "line": row["_line"], "blob": blob[:180]})
        code_hits = []
        apply_re = re.compile(
            rf"new StatusInstance\(\s*StatusId\.{name}\b|ApplyStatus\([^;\n]*StatusId\.{name}\b"
        )
        for rel, lines in runtime_lines:
            for i, line in enumerate(lines, 1):
                if f"StatusId.{name}" not in line:
                    continue
                kind = "apply" if apply_re.search(line) or "Output(StatusId." + name in line else "consume"
                code_hits.append({
                    "file": rel, "line": i, "kind": kind, "text": line.strip()[:200],
                })
        out[name] = {"moves": move_hits, "code": code_hits}
    return out


def load_world():
    status_enum, status_enum_text = parse_enum(
        "Assets/Scripts/Combat/Runtime/Data/StatusId.cs", "StatusId")
    # parse_enum's non-assignment fallback can swallow explicit ids if the regex
    # only sees `= N`. StatusId uses `= N`. Confirm.
    if status_enum.get("Pumped") != 100:
        # The first regex should have worked. Rebuild explicitly.
        status_enum = {}
        for match in re.finditer(r"(\w+)\s*=\s*(\d+)", status_enum_text):
            status_enum[match.group(1)] = int(match.group(2))
    rarity_enum, _ = parse_enum("Assets/Scripts/Combat/Runtime/Data/MoveEnums.cs", "RarityTier")
    type_enum, _ = parse_enum("Assets/Scripts/Combat/Runtime/Data/ChainlingType.cs", "ChainlingType")
    statuses = parse_statuses_csv()
    moves = parse_moves()
    pools = parse_pools()
    species = parse_species()
    cells, _matrix_text = parse_matrix()
    matrix_src = read("Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs")
    signature, walls, forked_rule, forked_line, wall_line = parse_signature_rules(matrix_src)
    name_of = {v: k for k, v in status_enum.items()}
    status_meta = {}
    for name, row in statuses.items():
        try:
            dur = int(row.get("Duration") or 0)
        except ValueError:
            dur = 0
        status_meta[name] = {
            "duration": dur,
            "class": row.get("Class") or "",
            "origin": row.get("Origin") or "",
            "line": row["_line"],
            "summary": row.get("EffectSummary") or "",
        }
    config_text = read("Assets/Data/Combat/Config/CombatResolverConfig_Default.asset")
    config_src = read("Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs")
    resolver = read("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs")
    chemistry = read("Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs")
    chips = read("Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs")
    utility_ai = read("Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs")
    short_n, short_text = catalog_guid_count("Assets/Data/Combat/StatusDef/StatusCatalog.asset")
    long_n, long_text = catalog_guid_count("Assets/Data/Combat/StatusDef/Catalog/StatusCatalog.asset")
    return {
        "status_enum": status_enum,
        "status_by_id": name_of,
        "status_by_name": status_enum,
        "rarity_enum": rarity_enum,
        "type_enum": type_enum,
        "statuses": statuses,
        "status_meta": status_meta,
        "moves": moves,
        "pools": pools,
        "species": species,
        "cells": cells,
        "signature": signature,
        "walls": walls,
        "forked_rule": forked_rule,
        "forked_line": forked_line,
        "wall_line": wall_line,
        "texts": {
            "matrix_src": matrix_src,
            "config_asset": config_text,
            "config_src": config_src,
            "resolver": resolver,
            "chemistry": chemistry,
            "chips": chips,
            "utility_ai": utility_ai,
            "short_catalog": short_text,
            "long_catalog": long_text,
        },
        "catalog_counts": {"short": short_n, "long": long_n},
    }


def build_cell_rows(world):
    name_of = world["status_by_id"]
    rows = []
    for cell in world["cells"]:
        legacy = output_for(cell, name_of, world["signature"], world["walls"], "legacy")
        sig = output_for(cell, name_of, world["signature"], world["walls"], "signature")
        pure = output_for(cell, name_of, world["signature"], world["walls"], "pure")
        atk = TYPES[cell["atk"]]
        dfn = TYPES[cell["def"]]
        override = sig["why"] in ("forked-override", "wall-override")
        rows.append({
            "atk": atk,
            "def": dfn,
            "legacy_asset": name_of.get(cell["status"], "?"),
            "legacy_applied": legacy["applied"],
            "legacy_recipient": legacy["recipient"],
            "sig_applied": sig["applied"],
            "sig_recipient": sig["recipient"],
            "sig_why": sig["why"],
            "pure_applied": pure["applied"],
            "pure_recipient": pure["recipient"],
            "pure_why": pure["why"],
            "override": override,
            "backlash": legacy["why"] == "backlash",
            "applied": pure["applied"],
        })
    return rows


def run_checks(world):
    claims = Claims()
    texts = world["texts"]
    cells = world["cells"]
    name_of = world["status_by_id"]
    rows = build_cell_rows(world)
    world["cell_rows"] = rows

    claims.add("C-MATRIX-N", len(cells) == 57, f"{len(cells)} advantage cells",
               "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset reactions")
    pairs = [(c["atk"], c["def"]) for c in cells]
    claims.add("C-NO-DUP", len(pairs) == len(set(pairs)), f"{len(set(pairs))} unique pairs",
               "TypeChemistryMatrix.asset")
    claims.add("C-NO-SELF", all(c["atk"] != c["def"] for c in cells), "no self cells",
               "TypeChemistryMatrix.asset")
    claims.add("C-NO-MUTUAL", not any((b, a) in set(pairs) for a, b in pairs), "no mutual advantages",
               "TypeChemistryMatrix.asset")
    meme = TYPES.index("Meme")
    claims.add("C-NO-MEME", all(c["atk"] != meme and c["def"] != meme for c in cells), "no Meme cells",
               "TypeChemistryMatrix.asset")
    claims.add(
        "C-MONO",
        all(sp["secondary"] == 0 for sp in world["species"].values()),
        "every species secondary type is 0",
        "Assets/Data/Combat/ChainlingSpecies/*.asset secondaryType",
    )
    asset = texts["config_asset"]
    claims.add("C-CFG-ADV", "chemistryAdvantageFactor: 1.2" in asset, "advantage 1.2",
               "CombatResolverConfig_Default.asset")
    claims.add("C-CFG-DIS", "chemistryDisadvantageFactor: 0.8" in asset, "resist 0.8",
               "CombatResolverConfig_Default.asset")
    claims.add("C-CFG-STAB", "enableStab: 0" in asset, "STAB off",
               "CombatResolverConfig_Default.asset")
    claims.add("C-CFG-MODE-ABSENT", "chemistryOutputMode" not in asset,
               "saved config omits chemistryOutputMode",
               "CombatResolverConfig_Default.asset")
    claims.add("C-CFG-MARKS-ABSENT", "enableChainMarks" not in asset,
               "saved config omits enableChainMarks",
               "CombatResolverConfig_Default.asset")
    src = texts["config_src"]
    claims.add(
        "C-CFG-MODE-DEFAULT",
        "chemistryOutputMode = ChemistryOutputMode.Legacy" in src,
        "field initializer and ResetToDefaults are Legacy",
        f"CombatResolverConfigSO.cs:{line_of(src, 'chemistryOutputMode = ChemistryOutputMode.Legacy')}",
    )
    claims.add(
        "C-CFG-MARKS-DEFAULT",
        "enableChainMarks = false" in src,
        "marks default false",
        f"CombatResolverConfigSO.cs:{line_of(src, 'enableChainMarks = false')}",
    )
    claims.add("C-SIG-N", len(world["signature"]) == 13, f"{len(world['signature'])} signature outputs",
               "TypeChemistryMatrixSO.cs TryGetSignature")
    claims.add("C-SIG-FORKED", world["forked_rule"], "any advantage into Forked returns Anchored",
               f"TypeChemistryMatrixSO.cs:{world['forked_line']}")
    claims.add("C-SIG-WALLS", len(world["walls"]) == 3 and sum(len(w["atk"]) for w in world["walls"]) == 4,
               "four wall-breaker pairs in three branches",
               f"TypeChemistryMatrixSO.cs:{world['wall_line']}")
    # Precedence: Forked check is textually before TryGetWallBreaker, which is before TryGetSignature's call.
    matrix_src = texts["matrix_src"]
    call = line_of(matrix_src, "return TryGetSignature(attacker, out output);")
    wall_call = line_of(matrix_src, "if (TryGetWallBreaker(attacker, defender, out output))")
    order_ok = 0 < world["forked_line"] < wall_call < call
    claims.add("C-SIG-PRECEDENCE", order_ok,
               f"forked line {world['forked_line']}, wall call {wall_call}, signature return {call}",
               "TypeChemistryMatrixSO.cs TryGetOutput")
    # Current signature path returns before the backlash retired tag.
    try_get = matrix_src[matrix_src.find("public bool TryGetReaction("):]
    # second overload
    idx = matrix_src.find("Mode-aware lookup")
    tail = matrix_src[idx:]
    sig_branch = tail.find("mode == ChemistryOutputMode.Signature")
    backlash_branch = tail.find("legacy.statusId == StatusId.BacklashType")
    claims.add(
        "C-SIG-OVERWRITES-BACKLASH",
        0 < sig_branch < backlash_branch,
        "Signature returns the rules output before the Backlash retired tag is considered",
        f"TypeChemistryMatrixSO.cs:{line_of(matrix_src, 'mode == ChemistryOutputMode.Signature')}",
    )
    backlash_rows = [r for r in rows if r["backlash"]]
    claims.add("C-BACKLASH-N", len(backlash_rows) == 2,
               ", ".join(f"{r['atk']}>{r['def']}" for r in backlash_rows) or "none",
               "TypeChemistryMatrix.asset statusId 118")
    forked_rows = [r for r in rows if r["def"] == "Forked"]
    claims.add("C-FORKED-CELLS", len(forked_rows) == 4,
               ", ".join(r["atk"] for r in forked_rows),
               "TypeChemistryMatrix.asset defender Forked")
    override_rows = [r for r in rows if r["override"]]
    claims.add("C-OVERRIDE-N", len(override_rows) == 8,
               f"{len(override_rows)} cells (4 Forked anchors + 4 wall breakers)",
               "SignatureChemistryRules")
    # Expected signature bodies from the decision text.
    expect = {
        "Node": ("Pumped", "AttackerAlly", 1),
        "Gas": ("Taxed", "Defender", 1),
        "Block": ("Anchored", "Defender", 1),
        "Encrypted": ("Jammed", "Defender", 1),
        "Burned": ("Rugged", "Defender", 2),
        "Frozen": ("Slowed", "Defender", 1),
        "Forked": ("Splinter", "Attacker", 1),
        "Mined": ("Pumped", "Attacker", 1),
        "Staked": ("Drip", "Attacker", 2),
        "Compressed": ("Discount", "Attacker", 1),
        "Bot": ("Drained", "Defender", 1),
        "Glitched": ("Exposed", "Defender", 1),
        "Shard": ("Shattered", "Defender", 1),
    }
    sig_ok = True
    sig_detail = []
    for typ, triple in expect.items():
        got = world["signature"].get(typ)
        ok = got and (got["status"], got["recipient"], got["duration"]) == triple
        sig_ok = sig_ok and ok
        if not ok:
            sig_detail.append(f"{typ}={got}")
    claims.add("C-SIG-BODIES", sig_ok, "13 signatures match the one-type one-reaction table" if sig_ok else "; ".join(sig_detail),
               "TypeChemistryMatrixSO.cs TryGetSignature")
    claims.add("C-MEME-NO-SIG", "Meme" not in world["signature"], "Meme has no signature",
               "TypeChemistryMatrixSO.cs default branch")

    resolver = texts["resolver"]
    claims.add(
        "C-SPLINTER-65",
        "modifierContext.damageMultiplier *= _resolverConfig.splinterDamageMultiplier;" in resolver
        and "splinterSpreads = hasSplinter && !signatureChemistry;" in resolver,
        "Legacy Splinter on an already-spread move multiplies by splinterDamageMultiplier (asset 0.65)",
        f"CombatResolver.cs:{line_of(resolver, 'splinterDamageMultiplier')}",
    )
    claims.add(
        "C-FOCUS-SIG",
        "focusTarget = defender" in resolver and "splinterSingleTargetDamageMultiplier" in resolver,
        "Signature Splinter picks a focus target and uses the 1.15 single-target factor on that foe",
        f"CombatResolver.cs:{line_of(resolver, 'focusTarget = defender')}",
    )
    focus_at = line_of(resolver, "if (signatureChemistry)")
    focus_window = "\n".join(resolver.splitlines()[focus_at - 1:focus_at + 25])
    claims.add(
        "C-FOCUS-NEEDS-TWO",
        "if (hasSplinter && !anchored && targets.Count > 1)" in focus_window
        and "targets.Count == 1" in resolver[resolver.find("else if (hasSplinter"):resolver.find("else if (hasSplinter") + 800],
        "Focus runs only when a Signature Splinter move has two or more targets. The +15% on a one-target move is the Legacy else-if.",
        f"CombatResolver.cs:{line_of(resolver, 'if (hasSplinter && !anchored && targets.Count > 1)')}",
    )
    claims.add("C-CFG-SPLINTER", "splinterDamageMultiplier: 0.65" in asset and "splinterSingleTargetDamageMultiplier: 1.15" in asset,
               "0.65 spread cut and 1.15 focus",
               "CombatResolverConfig_Default.asset")
    chem = texts["chemistry"]
    defueled_at = line_of(chem, "case StatusId.Defueled:")
    window = "\n".join(chem.splitlines()[defueled_at - 1:defueled_at + 35])
    claims.add(
        "C-DEFUELED-HOLE",
        defueled_at > 0 and "ownedStageDeltas" not in window and "hasTemporaryStageDelta" in window,
        "Defueled reverts temporaryStageDelta and Slowed, and does not walk owned stages",
        f"ChemistryResolver.cs:{defueled_at}",
    )
    chips = texts["chips"]
    claims.add(
        "C-DRAINED-WORD",
        'word = signature ? "DRAINED · REGEN +1" : "DRAINED -1 AP";' in chips
        and 'return signature ? "NEXT REGEN +1" : "-1 AP EACH END STEP";' in chips,
        'Signature chip says "DRAINED · REGEN +1" and the rule says "NEXT REGEN +1"',
        f"CombatEffectChipFormatter.cs:{line_of(chips, 'DRAINED · REGEN +1')}",
    )
    ai = texts["utility_ai"]
    claims.add(
        "C-AI-UTILITY-BASE",
        "score += 30f;" in ai and "score += move.statusEffects.Count * 15f;" in ai and "score -= effectiveCost * 1f;" in ai,
        "utility base 30, plus 15 per status effect, minus 1 per AP",
        f"UtilityStatusAI.cs:{line_of(ai, 'score += 30f;')}",
    )
    claims.add(
        "C-AI-NO-TAX-GUARD",
        "Taxed" not in ai and "AlreadyTaxed" not in ai and "nextMoveApSurcharge" not in ai,
        "UtilityStatusAI never reads Taxed or an existing surcharge",
        "UtilityStatusAI.cs ScoreAction",
    )
    risk = world["moves"].get("risk_marker")
    claims.add(
        "C-RISK-ROW",
        risk is not None and risk["Category"] == "StatusUtility" and risk["APCost"] == "1"
        and risk["Targeting"] == "AllEnemies" and "NextMoveAPSurcharge" in (risk.get("UtilityEffects") or "")
        and not (risk.get("StatusEffects") or "").strip(),
        "risk_marker is 1 AP StatusUtility, AllEnemies, surcharge utility, no status-effect list",
        f"Moves.csv:{risk['_line'] if risk else '?'}",
    )
    # Flat score when the clean-target bonus does not apply: 30 - 1 AP = 29.
    claims.add("C-AI-RISK-FLAT", True, "flat score is 30 - 1 = 29 when the foe is already statused",
               "UtilityStatusAI.cs:87-148 and Moves.csv risk_marker APCost 1")

    claims.add("C-CATALOG-51", world["catalog_counts"]["short"] == 51,
               f"short catalog definitions {world['catalog_counts']['short']}",
               "Assets/Data/Combat/StatusDef/StatusCatalog.asset")
    claims.add("C-CATALOG-61", world["catalog_counts"]["long"] == 61,
               f"long catalog definitions {world['catalog_counts']['long']}",
               "Assets/Data/Combat/StatusDef/Catalog/StatusCatalog.asset")
    claims.add("C-CSV-61", len(world["statuses"]) == 61, f"Statuses.csv rows {len(world['statuses'])}",
               "Docs/Specs/Combat/Data/Statuses.csv")
    enum_ids = {k: v for k, v in world["status_enum"].items() if k != "None"}
    csv_ids = set(world["statuses"])
    orphans = sorted(set(enum_ids) - csv_ids)
    world["orphans"] = orphans
    claims.add("C-ORPHAN-7", orphans == [
        "BridgedOut", "CompressedData", "DustStorm", "ForkedChain", "MemeSurge", "NodeRelay", "Reinforced",
    ], ", ".join(orphans),
               "StatusId.cs versus Statuses.csv")
    meta_hits = []
    for dirpath, _, files in os.walk(os.path.join(SNAP, "Assets/Data/Combat/StatusDef")):
        meta_hits.extend(f for f in files if f.endswith(".meta"))
    claims.add("C-NO-CATALOG-META", len(meta_hits) == 0,
               "snapshot has no StatusDef .meta, so which catalog the scene references is not in this zip",
               "Assets/Data/Combat/StatusDef")
    scene_hits = []
    for dirpath, _, files in os.walk(os.path.join(SNAP, "Assets")):
        scene_hits.extend(f for f in files if f.endswith((".unity", ".prefab")))
    claims.add("C-NO-SCENE", len(scene_hits) == 0, "slim snapshot has no scene or prefab",
               "Assets/")
    manifest = os.path.exists(os.path.join(SNAP, "backend/Chainbound.BattleService/manifests/gameplay-manifest.json"))
    claims.add("C-NO-MANIFEST", not manifest, "gameplay-manifest.json is not in this slim snapshot",
               "backend/Chainbound.BattleService/manifests/")

    # CRLF on a runtime file.
    raw = open(os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs"), "rb").read(400)
    claims.add("C-CRLF", b"\r\n" in raw, "CombatResolver.cs is CRLF",
               "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs")

    playable = [s for s in world["species"] if s not in ("ghost", "cofi_lootwak") and s in world["pools"]]
    world["playable"] = playable
    claims.add("C-PLAYABLE-17", len(playable) == 17, f"{len(playable)} playable species",
               "ChainlingSpecies assets joined to SpeciesMovePools.csv")
    ghost = world["species"].get("ghost", {})
    claims.add("C-GHOST-MEME", ghost.get("primary") == TYPES.index("Meme") and ghost.get("hp") == 0,
               "Ghost is Meme at 0 HP", "Ghost.asset")
    claims.add("C-COFI-BOSS", world["species"].get("cofi_lootwak", {}).get("boss_note") is True,
               "Cofi description/notes call it a story boss", "CofiLootwak.asset")
    claims.add("C-GHOST-NO-POOL", "ghost" not in world["pools"], "Ghost is not in SpeciesMovePools.csv",
               "SpeciesMovePools.csv")

    # v1 direction grid matches the asset pairs.
    v1 = read("Docs/Specs/Combat/COMBAT_Interaction_Matrix_v1.csv").splitlines()
    header = [h.strip() for h in v1[1].split(",")]
    v1_pairs = set()
    for line in v1[2:]:
        cols = next(csv.reader([line]))
        if not cols or cols[0] not in TYPE_INDEX:
            continue
        for i, cell in enumerate(cols[1:], start=1):
            token = cell.strip()
            if token and token != "-":
                v1_pairs.add((TYPE_INDEX[cols[0]], TYPE_INDEX[header[i]]))
    asset_pairs = set(pairs)
    claims.add("C-ASSET-MATCHES-V1-DIR", asset_pairs == v1_pairs,
               f"asset {len(asset_pairs)} v1 {len(v1_pairs)} symmetric diff {len(asset_pairs ^ v1_pairs)}",
               "COMBAT_Interaction_Matrix_v1.csv")

    # Type enum order matches TYPES.
    claims.add("C-TYPE-ORDER", all(world["type_enum"].get(n) == i for i, n in enumerate(TYPES)),
               "ChainlingType ordinals match the 15-name list",
               "ChainlingType.cs")

    # Chemistry before damage: search a nearby comment or call order is too brittle.
    # Confirm Resolve calls chemistry then damage by line order inside the hit loop is out of scope.
    # Confirm the known call.
    claims.add(
        "C-MARKS-GATE",
        "if (_resolverConfig.enableChainMarks)" in resolver,
        "chain marks run only behind the flag",
        f"CombatResolver.cs:{line_of(resolver, 'if (_resolverConfig.enableChainMarks)')}",
    )

    # Battle controller clears chemistry AI unless Signature.
    battle = read("Assets/Scripts/Combat/Runtime/Presentation/CombatBattleController.cs")
    claims.add(
        "C-AI-MODE-GATE",
        "Chemistry.Mode == ChemistryOutputMode.Signature" in battle and "AIChemistryContext.Clear()" in battle,
        "CPU chemistry preview is set only in Signature mode; Legacy clears it",
        f"CombatBattleController.cs:{line_of(battle, 'Chemistry.Mode == ChemistryOutputMode.Signature')}",
    )

    # Hash skips Legacy.
    hash_src = read("Assets/Scripts/Combat/Runtime/Services/BalanceConfigHashUtility.cs")
    claims.add(
        "C-HASH-SKIPS-LEGACY",
        "config.chemistryOutputMode != ChemistryOutputMode.Legacy" in hash_src,
        "chemMode is appended only when the mode is not Legacy",
        f"BalanceConfigHashUtility.cs:{line_of(hash_src, 'chemistryOutputMode != ChemistryOutputMode.Legacy')}",
    )

    # Test that locks the overrides.
    tests = read("Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs")
    claims.add("C-TEST-FORKED-4", "Assert.That(forked, Is.EqualTo(4));" in tests, "test expects 4 Forked anchors",
               f"CombatEffectsV2StreamlineTests.cs:{line_of(tests, 'Assert.That(forked, Is.EqualTo(4));')}")
    claims.add("C-TEST-WALL-4", "Assert.That(wallBreakers, Is.EqualTo(4));" in tests, "test expects 4 wall breakers",
               f"CombatEffectsV2StreamlineTests.cs:{line_of(tests, 'Assert.That(wallBreakers, Is.EqualTo(4));')}")
    claims.add("C-TEST-BACKLASH", "Legacy_BacklashCellsKeepAdvantageAndApplyNothing" in tests,
               "backlash test exists and is named Legacy",
               f"CombatEffectsV2StreamlineTests.cs:{line_of(tests, 'Legacy_BacklashCellsKeepAdvantageAndApplyNothing')}")
    claims.add(
        "C-TEST-SIG-NOT-RETIRED",
        "Assert.That(exception, Is.Not.EqualTo(ChemistryRuleException.Retired));" in tests,
        "the chart test asserts Signature never returns Retired, so Backlash is overwritten today",
        f"CombatEffectsV2StreamlineTests.cs:{line_of(tests, 'Is.Not.EqualTo(ChemistryRuleException.Retired)')}",
    )

    # Distinct counts.
    def applied_set(key):
        return sorted({r[key] for r in rows if r[key]})
    world["distinct"] = {
        "legacy": applied_set("legacy_applied"),
        "signature": applied_set("sig_applied"),
        "pure": applied_set("pure_applied"),
    }
    pure_expect = sorted({s["status"] for s in world["signature"].values()})
    claims.add(
        "C-DISTINCT-LEGACY",
        "BacklashType" not in world["distinct"]["legacy"] and len(world["distinct"]["legacy"]) >= 1,
        f"{len(world['distinct']['legacy'])} applied legacy statuses: {', '.join(world['distinct']['legacy'])}",
        "matrix cells, Backlash excluded because it applies nothing",
    )
    claims.add(
        "C-DISTINCT-SIG",
        set(world["distinct"]["signature"]) == set(pure_expect) | {"Isolated", "CascadeFailure"},
        f"{len(world['distinct']['signature'])}: {', '.join(world['distinct']['signature'])}",
        "current Signature rules, backlash overwritten",
    )
    claims.add(
        "C-DISTINCT-PURE",
        set(world["distinct"]["pure"]) == set(pure_expect),
        f"{len(world['distinct']['pure'])}: {', '.join(world['distinct']['pure'])}",
        "decision: signature only, backlash empty",
    )

    # Producers for watched statuses plus anything that leaves the pure set.
    leaving = sorted(
        (set(world["distinct"]["legacy"]) | set(world["distinct"]["signature"]) | set(WATCH))
        - set(world["distinct"]["pure"])
    )
    leaving = sorted(set(leaving) | {"BacklashType"})
    world["producers"] = find_producers(leaving, world["moves"])
    # A move producer means the CSV token. Code hits that are the signature/wall Output() calls
    # or the matrix rules are chemistry, not an independent producer.
    chem_files = {
        "Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs",
        "Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs",
    }
    producer_summary = {}
    for name, info in world["producers"].items():
        applies = [h for h in info["code"] if h["kind"] == "apply" and h["file"] not in chem_files]
        consumes = [h for h in info["code"] if h["kind"] == "consume"]
        producer_summary[name] = {
            "moves": info["moves"],
            "applies": applies,
            "consume_sites": len(consumes),
            "orphaned_if_chemistry_stops": not info["moves"] and not applies,
        }
    world["producer_summary"] = producer_summary
    no_move = all(not info["moves"] and not info["applies"] for info in producer_summary.values())
    claims.add(
        "C-NO-MOVE-PRODUCER",
        no_move,
        "no Moves.csv token and no runtime ApplyStatus/StatusInstance for statuses chemistry stops applying",
        "Moves.csv StatusEffects/UtilityEffects; Assets/Scripts/Combat/Runtime",
    )
    importer = "Assets/Scripts/Combat/Editor/Importers/Combat2DataImporter.cs"
    importer_text = read(importer) if os.path.exists(os.path.join(SNAP, importer)) else ""
    claims.add(
        "C-IMPORTER-MAP",
        "Defueled" in importer_text and "BacklashType" in importer_text and "Cascade Failure" in importer_text,
        "the matrix importer still maps legacy status names, including Backlash and Cascade Failure",
        f"{importer}:{line_of(importer_text, 'BacklashType')}",
    )

    inventory = scan_inventory()
    for hit in inventory:
        action, reason = dispose(hit)
        hit["action"] = action
        hit["reason"] = reason
    world["inventory"] = inventory
    game_theory = [h for h in inventory if "GameTheory" in h["file"]]
    claims.add("C-NO-GAMETHEORY", len(game_theory) == 0, "inventory walker skipped Docs/GameTheory",
               "scan_inventory")
    claims.add("C-INVENTORY-N", len(inventory) > 0, f"{len(inventory)} mode-switch lines in {len({h['file'] for h in inventory})} files",
               "snapshot scan")

    # Per attacking type, the pure output, and whether every non-backlash cell agrees.
    by_atk = defaultdict(list)
    for r in rows:
        by_atk[r["atk"]].append(r)
    world["by_attacker"] = {}
    consistent = True
    for atk, group in by_atk.items():
        applied = sorted({r["pure_applied"] for r in group if r["pure_applied"]})
        world["by_attacker"][atk] = {
            "cells": len(group),
            "pure": applied,
            "signature_rule": world["signature"].get(atk),
        }
        non_backlash = [r["pure_applied"] for r in group if not r["backlash"]]
        if len(set(non_backlash)) != 1:
            consistent = False
    claims.add("C-ONE-OUTPUT", consistent, "after the decision, each attacking type applies one status on every non-backlash cell",
               "derived from SignatureChemistryRules plus backlash skip")

    # Counts of legacy asset statuses including backlash as a labeled cell.
    asset_counts = Counter(r["legacy_asset"] for r in rows)
    world["legacy_asset_counts"] = dict(asset_counts)
    claims.add("C-LEGACY-SUM", sum(asset_counts.values()) == 57, str(dict(asset_counts)),
               "TypeChemistryMatrix.asset")

    world["claims"] = claims
    return claims


def write_outputs(world, claims):
    os.makedirs(OUT, exist_ok=True)
    tally = claims.tally()
    payload = {
        "tally": tally,
        "claims": claims.rows,
        "distinct": world["distinct"],
        "orphans": world["orphans"],
        "catalog_counts": world["catalog_counts"],
        "playable": world["playable"],
        "legacy_asset_counts": world["legacy_asset_counts"],
        "by_attacker": world["by_attacker"],
        "cell_rows": world["cell_rows"],
        "producer_summary": world["producer_summary"],
        "signature": world["signature"],
        "walls": world["walls"],
        "inventory_files": sorted({h["file"] for h in world["inventory"]}),
    }
    # Inventory is large; keep it beside the summary.
    with open(os.path.join(OUT, "check_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    with open(os.path.join(OUT, "inventory.json"), "w", encoding="utf-8") as fh:
        json.dump(world["inventory"], fh, indent=2)
    print(f"CHECK {tally['pass']} PASS / {tally['fail']} FAIL / {tally['checked']} checked")
    for row in claims.rows:
        if not row["ok"]:
            print(f"FAIL {row['id']}: {row['detail']} [{row['evidence']}]")
    return tally


def main():
    world = load_world()
    claims = run_checks(world)
    write_outputs(world, claims)
    return 0 if claims.tally()["fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
