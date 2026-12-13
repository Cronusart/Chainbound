#!/usr/bin/env python3
"""Re-verify type-matchup and chemistry claims against the r59 snapshot.

No repo edits. Every PASS/FAIL line is a claim the analysis may cite.
"""
from __future__ import annotations

import csv
import os
import re
import sys
from collections import Counter, defaultdict

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap_r59")
TYPES = {
    1: "Node", 2: "Gas", 3: "Block", 4: "Encrypted", 5: "Burned", 6: "Frozen",
    7: "Forked", 8: "Mined", 9: "Staked", 10: "Compressed", 11: "Bot",
    12: "Glitched", 13: "Shard", 14: "Meme",
}
TYPE_ID = {name: idx for idx, name in TYPES.items()}
RARITY = {"Common": 0, "Uncommon": 1, "Rare": 2, "Epic": 3, "Legendary": 4, "Mythic": 5}
RARITY_NAME = {v: k for k, v in RARITY.items()}
STARTERS = {"validape", "gilarime", "kitsauto"}
SKIP_POOL = {"ghost", "cofi_lootwak"}
SIG = {
    "Node": ("Pumped", "AttackerAlly", "1"),
    "Gas": ("Taxed", "Defender", "1"),
    "Block": ("Anchored", "Defender", "1"),
    "Encrypted": ("Jammed", "Defender", "1"),
    "Burned": ("Rugged", "Defender", "2"),
    "Frozen": ("Slowed", "Defender", "1"),
    "Forked": ("Splinter", "Attacker", "1"),
    "Mined": ("Pumped", "Attacker", "1"),
    "Staked": ("Drip", "Attacker", "2"),
    "Compressed": ("Discount", "Attacker", "1"),
    "Bot": ("Drained", "Defender", "1"),
    "Glitched": ("Exposed", "Defender", "1"),
    "Shard": ("Shattered", "Defender", "1"),
}
PROFILE_BEATS = {
    "Node": ["Frozen", "Forked", "Mined", "Compressed"],
    "Gas": ["Node", "Block", "Staked", "Bot"],
    "Block": ["Burned", "Forked", "Shard"],
    "Encrypted": ["Gas", "Burned", "Frozen", "Bot"],
    "Burned": ["Gas", "Frozen", "Mined", "Staked", "Compressed", "Bot", "Shard"],
    "Frozen": ["Gas", "Staked", "Bot", "Glitched", "Shard"],
    "Forked": ["Burned", "Mined", "Bot", "Glitched"],
    "Mined": ["Gas", "Block", "Encrypted", "Frozen", "Staked"],
    "Staked": ["Forked", "Compressed", "Shard"],
    "Compressed": ["Block", "Encrypted", "Frozen"],
    "Bot": ["Node", "Block", "Mined", "Staked", "Glitched"],
    "Glitched": ["Node", "Block", "Encrypted", "Burned"],
    "Shard": ["Node", "Encrypted", "Forked", "Mined", "Compressed", "Glitched"],
    "Meme": [],
}
# Key General statuses from COMBAT_TypeProfiles.md. Chemistry signatures are separate.
PROFILE_KEYS = {
    "Node": ("HODLed", "Immovable"),
    "Gas": ("GasSpike", "MEVExtracted"),
    "Block": ("HODLed", "Immovable", "FiftyOnePercentAttacked"),
    "Encrypted": ("EncryptedSeal", "MEVExtracted"),
    "Burned": ("BurnedTokens", "FUD"),
    "Frozen": ("FrozenAssets", "HODLed"),
    "Forked": ("Splinter",),
    "Mined": ("FOMO",),
    "Staked": ("HODLed", "Yield"),
    "Compressed": (),
    "Bot": ("BotSwarm", "MEVExtracted", "ThreadLock"),
    "Glitched": ("GlitchedMind", "ExploitMark"),
    "Shard": ("ShardPartition",),
    "Meme": ("Staggered", "Surging"),
}
WP8 = (
    "packed_shot", "ember_flick", "splinter_shot", "stake_tap", "quick_shot",
    "twin_tap", "core_drill", "lossless_spark", "trickle_charge", "backtrace",
    "double_spend_guard", "keepalive",
)


def read(path):
    with open(os.path.join(SNAP, path), encoding="utf-8") as handle:
        return handle.read()


def lines(path):
    return read(path).splitlines()


def line_of(path, needle, nth=1):
    hits = [i + 1 for i, line in enumerate(lines(path)) if needle in line]
    if len(hits) < nth:
        raise SystemExit(f"needle missing {path} {needle!r} nth={nth} hits={len(hits)}")
    return hits[nth - 1]


class Tally:
    def __init__(self):
        self.rows = []

    def add(self, cid, ok, where, detail):
        self.rows.append((cid, "PASS" if ok else "FAIL", where, detail))
        print(f"{cid} {'PASS' if ok else 'FAIL'} {where} {detail}")

    def summary(self):
        passed = sum(1 for row in self.rows if row[1] == "PASS")
        failed = sum(1 for row in self.rows if row[1] == "FAIL")
        print(f"TALLY {passed} PASS / {failed} FAIL / {len(self.rows)} checked")
        return failed


def load_species():
    root = os.path.join(SNAP, "Assets/Data/Combat/ChainlingSpecies")
    species = {}
    for name in os.listdir(root):
        if not name.endswith(".asset"):
            continue
        body = open(os.path.join(root, name), encoding="utf-8").read()

        def grab(key, cast=str):
            match = re.search(rf"^\s*{key}: (.+)$", body, re.M)
            return cast(match.group(1).strip()) if match else None

        sid = grab("speciesId")
        species[sid] = {
            "type": grab("primaryType", int),
            "sec": grab("secondaryType", int),
            "hp": grab("baseMaxHP", int),
            "raw": grab("rawBaseMaxHP", int),
            "rarity": grab("rarity", int),
            "file": name,
            "name": grab("displayName"),
        }
    return species


def load_moves():
    moves = {}
    path = os.path.join(SNAP, "Docs/Specs/Combat/Data/Moves.csv")
    with open(path, newline="", encoding="utf-8") as handle:
        for row_i, row in enumerate(csv.DictReader(handle), start=2):
            if row.get("MoveId") and not row["MoveId"].startswith("#"):
                row["_line"] = row_i
                moves[row["MoveId"]] = row
    return moves


def load_pools():
    pools, flags, off = {}, {}, {}
    path = os.path.join(SNAP, "Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            sid = (row.get("SpeciesId") or "").strip()
            if not sid or sid.startswith("#"):
                continue
            ids = []
            for col in ("LearnableMoves", "ExclusiveMoves", "FlagshipMove", "InitialMoves"):
                for part in (row.get(col) or "").split("|"):
                    part = part.strip()
                    if part and part not in ids:
                        ids.append(part)
            pools[sid] = ids
            flags[sid] = (row.get("FlagshipMove") or "").strip()
            off[sid] = (row.get("OffTypeMoves") or "").strip()
    return pools, flags, off


def load_matrix():
    text = read("Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset")
    cells = {}
    for block in re.split(r"\n  - attackerType: ", text)[1:]:
        atk = int(re.search(r"^(\d+)", block).group(1))
        dfn = int(re.search(r"defenderType: (\d+)", block).group(1))
        sid = int(re.search(r"statusId: (\d+)", block).group(1))
        cells[(atk, dfn)] = sid
    return cells


def main():
    tally = Tally()
    type_cs = "Assets/Scripts/Combat/Runtime/Data/ChainlingType.cs"
    text = read(type_cs)
    enum_ids = [int(n) for n in re.findall(r"= (\d+),", text)]
    tally.add("C01", enum_ids == list(range(0, 15)) and "Meme = 14" in text,
              f"{type_cs}:{line_of(type_cs, 'Meme = 14')}", f"enum ids {enum_ids}")

    matrix_path = "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset"
    cells = load_matrix()
    tally.add("C02", len(cells) == 57, f"{matrix_path}:16", f"cells {len(cells)}")
    meme_cells = [pair for pair in cells if 14 in pair]
    self_cells = [pair for pair in cells if pair[0] == pair[1]]
    mutual = [(a, d) for (a, d) in cells if a != d and (d, a) in cells]
    tally.add("C03", meme_cells == [], matrix_path, f"meme cells {len(meme_cells)}")
    tally.add("C04", self_cells == [], matrix_path, f"self cells {len(self_cells)}")
    tally.add("C05", mutual == [], matrix_path, f"mutual {len(mutual)}")
    backlash = sorted(pair for pair, sid in cells.items() if sid == 118)
    tally.add("C06", backlash == [(5, 11), (11, 8)], matrix_path,
              f"backlash status 118 {backlash}")

    cfg = "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset"
    cfg_text = read(cfg)
    tally.add("C07", "chemistryAdvantageFactor: 1.2" in cfg_text and "chemistryDisadvantageFactor: 0.8" in cfg_text,
              f"{cfg}:{line_of(cfg, 'chemistryAdvantageFactor')}", "factors 1.2 and 0.8")
    tally.add("C08", re.search(r"enableStab: 0\b", cfg_text) is not None,
              f"{cfg}:{line_of(cfg, 'enableStab')}", "stab off")
    tally.add("C09", re.search(r"enableChainMarks: 0\b", cfg_text) is not None,
              f"{cfg}:{line_of(cfg, 'enableChainMarks')}", "chain marks off")
    tally.add("C10", "splinterSingleTargetDamageMultiplier: 1.15" in cfg_text
              and "splinterDamageMultiplier: 0.65" in cfg_text,
              f"{cfg}:{line_of(cfg, 'splinterSingleTargetDamageMultiplier')}",
              "focus 1.15 stored; 0.65 stored and not applied by the resolver")

    sig_path = "Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs"
    sig_text = read(sig_path)
    sig_ok = all(
        f"ChainlingType.{name}: output = Output(StatusId.{status}, ChemistryRecipient.{who}, {dur})" in sig_text
        for name, (status, who, dur) in SIG.items()
    )
    tally.add("C11", sig_ok and "default:" in sig_text and "return false" in sig_text,
              f"{sig_path}:{line_of(sig_path, 'case ChainlingType.Bot')}",
              "13 signatures, Meme falls through")
    tally.add("C12", "StatusId.BacklashType" in sig_text and "ChemistryRuleException.Retired" in sig_text,
              f"{sig_path}:{line_of(sig_path, 'ChemistryRuleException.Retired')}",
              "backlash cell returns retired")
    tally.add("C13", "SignatureChemistryRules.TryGetSignature(attacker, out output)" in sig_text,
              f"{sig_path}:{line_of(sig_path, 'TryGetSignature(attacker')}",
              "fight lookup writes the signature, not the asset status")

    dmg = "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs"
    dmg_lines = lines(dmg)
    inherit_line = line_of(dmg, "return attacker.primaryType")
    window = "\n".join(dmg_lines[inherit_line - 12:inherit_line])
    tally.add("C14", "move.baseType != ChainlingType.None" in window and "return attacker.primaryType" in window,
              f"{dmg}:{inherit_line}", "typeless move inherits primary type")
    tally.add("C15", "markId == StatusId.ExploitMark || markId == StatusId.Exposed" in read(dmg)
              and "exploitMarkDamageMultiplier = 1.15f" in read("Assets/Scripts/Combat/Runtime/Data/MoveResolveProfile.cs"),
              f"{dmg}:{line_of(dmg, 'StatusId.Exposed')}", "Exposed shares Exploit Mark 1.15")

    resolver = "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs"
    chem_line = line_of(resolver, "_chemistry.Resolve(")
    calc_line = line_of(resolver, "DamageCalculator.CalculateDamageDetailed(")
    tally.add("C16", chem_line < calc_line, f"{resolver}:{chem_line}",
              f"chemistry resolve {chem_line} before damage {calc_line}")
    shatter = "Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs"
    sh_line = line_of(shatter, "case StatusId.Shattered:")
    sh_window = "\n".join(lines(shatter)[sh_line - 1:sh_line + 8])
    tally.add("C17", "currentHP -=" in sh_window, f"{shatter}:{sh_line}",
              "Shattered chip is applied inside chemistry resolve, before damage")
    focus_if = line_of(resolver, "if (hasSplinter && !anchored && targets.Count > 1)")
    focus_mul = line_of(resolver, "splinterSingleTargetDamageMultiplier")
    tally.add("C18", "A one-target move gets nothing and keeps Splinter" in read(resolver)
              and focus_mul > focus_if,
              f"{resolver}:{line_of(resolver, 'A one-target move gets nothing')}",
              "Splinter focuses a spread at +15% and does not create a splash")
    uses_065 = "splinterDamageMultiplier" in read(resolver)
    tally.add("C19", not uses_065, resolver,
              "resolver never reads splinterDamageMultiplier 0.65")

    # End-step order.
    passive_eot = line_of(resolver, "PassiveTriggerPoint.EndOfTurn")
    mit_line = line_of(resolver, "ProcessMitigationTimers(")
    bar_line = line_of(resolver, "ProcessBarrierTimers(")
    tick_line = line_of(resolver, "_statusProcessor.ProcessEndOfTurn(")
    buff_line = line_of(resolver, "PassiveTriggerPoint.OnBuffExpired")
    acc_line = line_of(resolver, "ProcessAccuracyTimers(")
    react_line = line_of(resolver, "ProcessReactiveApTimers(")
    armed_line = line_of(resolver, "TickArmedWindows(")
    bench = line_of(resolver, "TickBenchedRecharge(")
    tally.add("C20", passive_eot < mit_line < bar_line < tick_line,
              f"{resolver}:{passive_eot}",
              f"end step passive {passive_eot}, mitigation {mit_line}, barrier {bar_line}, status {tick_line}")
    tally.add("C21", tick_line < buff_line < acc_line < react_line < armed_line < bench,
              f"{resolver}:{buff_line}",
              f"after status: buff-expired {buff_line}, accuracy {acc_line}, reactive AP {react_line}, armed {armed_line}, bench recharge {bench}")

    proc = "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs"
    kindled_line = line_of(proc, "statusId != StatusId.Kindled")
    rugged_line = line_of(proc, "if (status.statusId == StatusId.Rugged)")
    decrement_line = line_of(proc, "Decrement durations")
    recharge_tick = line_of(proc, "if (status.statusId == StatusId.Recharging)")
    tally.add("C22", kindled_line < rugged_line < decrement_line < recharge_tick,
              f"{proc}:{kindled_line}",
              f"Kindled {kindled_line} before Rugged {rugged_line} before duration decrement {decrement_line}; recharge shares that decrement at {recharge_tick}")
    clock = "Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs"
    tally.add("C23", "IsTurnStartRegenCut" in read(clock) and "StatusId.Drained" in read(clock),
              f"{clock}:{line_of(clock, 'StatusId.Drained')}", "Drained is a regen cut")
    tally.add("C24", "StatusId.MEVExtracted" in read(clock),
              f"{clock}:{line_of(clock, 'StatusId.MEVExtracted')}", "MEV shares the regen-cut clock")
    const = "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs"
    tally.add("C25", "AP_PER_TURN = 2" in read(const) and "SIGNATURE_DRAINED_REGEN_CUT = 1" in read(const)
              and "SIGNATURE_BURN_TIER_ONE_PERCENT = 0.06f" in read(const)
              and "SIGNATURE_BURN_TIER_TWO_PERCENT = 0.12f" in read(const)
              and "SHATTERED_CURRENT_HP_DAMAGE = 0.08f" in read(const),
              f"{const}:{line_of(const, 'AP_PER_TURN')}",
              "regen 2, drained cut 1, burn 6/12, shatter chip 8%")

    # Hit-order modifiers vs chemistry: context is built before chemistry, on-hit passive after damage.
    build_line = line_of(resolver, "BuildDamageModifierContext(")
    on_hit = line_of(resolver, "PassiveTriggerPoint.OnHit")
    tally.add("C26", build_line < chem_line < calc_line < on_hit,
              f"{resolver}:{build_line}",
              f"modifier context {build_line}, chemistry {chem_line}, damage {calc_line}, on-hit passive {on_hit}")

    chem_src = read(shatter)
    score_up = "relationScore++" in chem_src and "relationScore--" in chem_src
    primary_first = "The primary defender type is evaluated first" in chem_src
    flat = "relationScore > 0" in chem_src and "ChemistryRelation.Neutral" in chem_src
    tally.add("C27", score_up and primary_first and flat,
              f"{shatter}:{line_of(shatter, 'relationScore++')}",
              "dual defender types sum to one flat relation; a resist cancels an advantage; the first advantage owns the reaction")

    species = load_species()
    sec_bad = sorted(sid for sid, sp in species.items() if sp["sec"] not in (0, None))
    tally.add("C28", sec_bad == [] and len(species) == 19,
              "Assets/Data/Combat/ChainlingSpecies",
              f"species {len(species)} secondary set {sec_bad}")
    playable = sorted(sid for sid, sp in species.items() if sp["hp"] > 0 and sid != "cofi_lootwak")
    tally.add("C29", len(playable) == 17, "Assets/Data/Combat/ChainlingSpecies",
              f"playable {len(playable)} {playable}")
    ghost = species["ghost"]
    tally.add("C30", ghost["type"] == 14 and ghost["hp"] == 0,
              "Assets/Data/Combat/ChainlingSpecies/Ghost.asset",
              f"ghost type {ghost['type']} hp {ghost['hp']}")
    by_type = Counter(TYPES[species[sid]["type"]] for sid in playable)
    expected_roster = {
        "Node": 1, "Gas": 2, "Block": 1, "Encrypted": 1, "Burned": 1, "Frozen": 1,
        "Forked": 1, "Mined": 2, "Staked": 2, "Compressed": 1, "Bot": 1,
        "Glitched": 1, "Shard": 2, "Meme": 0,
    }
    roster_ok = all(by_type[name] == count for name, count in expected_roster.items() if count) and "Meme" not in by_type
    tally.add("C31", roster_ok,
              "Assets/Data/Combat/ChainlingSpecies",
              f"playable per type {dict(by_type)}")

    # Chart coverage vs the profile, then species hit counts.
    beats = {}
    weak = {}
    for name, tid in TYPE_ID.items():
        beats[name] = [TYPES[d] for d in range(1, 15) if d != tid and (tid, d) in cells]
        weak[name] = [TYPES[a] for a in range(1, 15) if a != tid and (a, tid) in cells]
    chart_ok = beats == {k: v for k, v in PROFILE_BEATS.items()}
    # order-insensitive
    chart_ok = all(sorted(beats[k]) == sorted(PROFILE_BEATS[k]) for k in PROFILE_BEATS)
    tally.add("C32", chart_ok, matrix_path, "matrix beats match COMBAT_TypeProfiles role lists")

    def species_hit(names):
        return sum(by_type[n] for n in names)

    coverage_rows = []
    for name in TYPES.values():
        tid = TYPE_ID[name]
        dealt = taken = 0.0
        for dfn in range(1, 15):
            if tid == dfn:
                dealt += 1.0
                taken += 1.0
                continue
            if (tid, dfn) in cells:
                dealt += 1.2
            elif (dfn, tid) in cells:
                dealt += 0.8
            else:
                dealt += 1.0
            if (dfn, tid) in cells:
                taken += 1.2
            elif (tid, dfn) in cells:
                taken += 0.8
            else:
                taken += 1.0
        coverage_rows.append((name, len(beats[name]), len(weak[name]),
                              round(dealt / 14, 3), round(taken / 14, 3),
                              species_hit(beats[name]), species_hit(weak[name]), by_type[name]))
    print("DATA chart")
    for row in coverage_rows:
        print(f"CHART {row[0]} beats={row[1]} weak={row[2]} off={row[3]} taken={row[4]} "
              f"species_adv={row[5]} species_weak={row[6]} roster={row[7]}")
    burned = next(row for row in coverage_rows if row[0] == "Burned")
    compressed = next(row for row in coverage_rows if row[0] == "Compressed")
    tally.add("C33", burned[5] == 11 and compressed[5] == 3 and burned[1] == 7 and compressed[1] == 3,
              matrix_path,
              f"Burned advantages {burned[5]} playable species; Compressed advantages {compressed[5]}")

    equip = "Assets/Scripts/Combat/Runtime/Data/SpeciesMoveEquipRules.cs"
    equip_text = read(equip)
    tally.add("C34", "secondaryType" not in equip_text and "entangledType" in equip_text
              and "ChainlingType.Meme" in equip_text,
              f"{equip}:{line_of(equip, 'moveType == species.primaryType')}",
              "equip reads primary, entangled, and Meme primary; it does not read secondary")
    inst = "Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs"
    tally.add("C35", "if (secondaryType != ChainlingType.None)" in read(inst)
              and "return new[] { primaryType, secondaryType }" in read(inst)
              and "if (coatingType != ChainlingType.None)" in read(inst),
              f"{inst}:{line_of(inst, 'if (secondaryType != ChainlingType.None)')}",
              "chemistry types are coating, else primary plus secondary when set")
    stab_line = line_of(dmg, "attacker.secondaryType != ChainlingType.None")
    tally.add("C36", "enableStab" in read(dmg) and stab_line > line_of(dmg, "config.enableStab"),
              f"{dmg}:{stab_line}",
              "STAB would count secondary, and enableStab is off")
    pvp = "Assets/Scripts/Combat/Runtime/Services/PvpEligibilityEvaluator.cs"
    tally.add("C37", "AddType(types, species.SecondaryType)" in read(pvp),
              f"{pvp}:{line_of(pvp, 'AddType(types, species.SecondaryType)')}",
              "PvP type filter still unions secondary")
    rules = "Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatRulesetSO.cs"
    tally.add("C38", "allowed == secondaryType" in read(rules),
              f"{rules}:{line_of(rules, 'allowed == secondaryType')}",
              "ruleset eligibility still accepts secondary")
    db = "Assets/Scripts/Combat/Runtime/ScriptableObjects/SpeciesDatabaseSO.cs"
    tally.add("C39", "secondaryType == type" in read(db),
              f"{db}:{line_of(db, 'secondaryType == type')}",
              "species lookup still matches secondary")
    test = "Assets/Scripts/Combat/Tests/SpeciesMovePoolRulesTests.cs"
    tally.add("C40", "kodiax.secondaryType = ChainlingType.Gas" in read(test)
              and "Assert.IsFalse(CanEquip(kodiax, false, ChainlingType.None, gasOther, database).isValid)" in read(test),
              f"{test}:{line_of(test, 'kodiax.secondaryType')}",
              "fixture proves a Gas secondary does not equip a Gas move")
    chem_test = "Assets/Scripts/Combat/Tests/CombatChemistryReactionRedesignTests.cs"
    tally.add("C41", "defender.secondaryType = ChainlingType.Encrypted" in read(chem_test)
              and "Assert.AreEqual(1.2f, result.DamageMultiplier" in read(chem_test),
              f"{chem_test}:{line_of(chem_test, 'defender.secondaryType')}",
              "dual advantages collapse to one 1.2 and the primary reaction")

    runtime_hits = []
    root = os.path.join(SNAP, "Assets/Scripts")
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            if not name.endswith(".cs"):
                continue
            path = os.path.join(dirpath, name)
            body = open(path, encoding="utf-8", errors="replace").read()
            if "secondaryType" in body or "SecondaryType" in body:
                rel = os.path.relpath(path, SNAP).replace("\\", "/")
                runtime_hits.append(rel)
    runtime_hits.sort()
    print("DATA secondary_files")
    for rel in runtime_hits:
        print(f"SECFILE {rel}")
    required_readers = {
        "Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs",
        "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs",
        "Assets/Scripts/Combat/Runtime/Services/PvpEligibilityEvaluator.cs",
        "Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatRulesetSO.cs",
        "Assets/Scripts/Combat/Runtime/ScriptableObjects/SpeciesDatabaseSO.cs",
    }
    tally.add("C42", required_readers.issubset(set(runtime_hits))
              and "Assets/Scripts/Combat/Runtime/Data/SpeciesMoveEquipRules.cs" not in runtime_hits,
              "Assets/Scripts",
              f"secondary readers {len(runtime_hits)}")

    moves = load_moves()
    missing_wp8 = [mid for mid in WP8 if mid not in moves]
    tally.add("C43", len(moves) == 214 and missing_wp8 == list(WP8),
              "Docs/Specs/Combat/Data/Moves.csv:1",
              f"moves {len(moves)} wp8 still absent {missing_wp8}")
    rapid = moves["rapid_strike"]
    tally.add("C44", rapid["BaseType"] == "Forked" and rapid["Rarity"] == "Uncommon"
              and rapid["Power"] == "10" and rapid["APCost"] == "1" and "PRIOR" in (rapid.get("Tags") or "")
              and rapid["Targeting"] == "AllEnemies",
              f"Docs/Specs/Combat/Data/Moves.csv:{rapid['_line']}",
              "rapid_strike is Uncommon power 10 priority spread, not the older Rare power 24")
    gas_cloud = moves["gas_cloud"]
    gas_util = gas_cloud.get("UtilityEffects") or ""
    tally.add("C45", gas_cloud["BaseType"] == "Gas" and float(gas_cloud["Power"] or 0) == 0
              and "ChangeStage:Accuracy:-1" in gas_util and "ChangeStage:Evasion:-1" in gas_util,
              f"Docs/Specs/Combat/Data/Moves.csv:{gas_cloud['_line']}",
              "gas_cloud is 0-power Accuracy -1 and Evasion -1")
    relay = moves["relay_packet"]
    relay_payload = "".join(relay.get(k) or "" for k in ("UtilityEffects", "StatusEffects", "StageChanges", "HealPercentMaxHP"))
    tally.add("C46", relay["BaseType"] == "Node" and relay["Rarity"] == "Uncommon"
              and float(relay["Power"] or 0) == 0 and not relay_payload.strip(),
              f"Docs/Specs/Combat/Data/Moves.csv:{relay['_line']}",
              "relay_packet is a blank Node Uncommon")
    mev = moves["mev_extract"]
    tally.add("C47", "end step" in (mev.get("Description") or "") and "MEVExtracted:2" in (mev.get("StatusEffects") or ""),
              f"Docs/Specs/Combat/Data/Moves.csv:{mev['_line']}",
              "mev_extract still describes an end-step drain")
    script = moves["debuff_script"]
    tally.add("C48", "MeleeAtk:-1" in (script.get("StageChanges") or "")
              and "BotSwarm" not in (script.get("StatusEffects") or ""),
              f"Docs/Specs/Combat/Data/Moves.csv:{script['_line']}",
              "debuff_script is a permanent Atk and Def stage")
    hype = moves["hype_train"]
    tally.add("C49", hype["BaseType"] == "Meme" and hype["Power"] == "52"
              and not (hype.get("StatusEffects") or "").strip(),
              f"Docs/Specs/Combat/Data/Moves.csv:{hype['_line']}",
              "hype_train is an empty Meme Legendary power 52")

    pools, flags, off = load_pools()
    tally.add("C50", "rapid_strike" not in pools["forkrook"] and flags["forkrook"] == "fork_split",
              "Docs/Specs/Combat/Data/SpeciesMovePools.csv",
              f"forkrook {pools['forkrook']}")
    kits = set(pools["kitsauto"])
    tally.add("C51", kits == {"multi_thread_shot", "script_loop", "refined_striker", "fox_feint", "blade_flurry"}
              and "debuff_script" not in kits and "mev_extract" not in kits and "bot_swarm" not in kits,
              "Docs/Specs/Combat/Data/SpeciesMovePools.csv",
              f"kitsauto {pools['kitsauto']}")

    band_breaks = []
    for sid, ids in pools.items():
        if sid in SKIP_POOL:
            continue
        if any(mid not in moves for mid in ids):
            band_breaks.append(f"{sid} missing move")
            continue
        ranks = [(RARITY[moves[mid]["Rarity"]], mid) for mid in ids]
        flag = flags[sid]
        if sid in STARTERS:
            top = max(rank for rank, _mid in ranks)
            tops = [mid for rank, mid in ranks if rank == top]
            if not (len(tops) == 1 and tops[0] == flag):
                band_breaks.append(f"{sid} starter top {tops} flag {flag}")
            continue
        body = species[sid]["rarity"]
        if flag not in ids or len(ids) != 5:
            band_breaks.append(f"{sid} count {len(ids)} flag {flag}")
            continue
        sig = RARITY[moves[flag]["Rarity"]]
        others = [(rank, mid) for rank, mid in ranks if mid != flag]
        if any(rank >= sig for rank, _mid in others):
            band_breaks.append(f"{sid} signature not strict")
        if any(rank > body + 1 for rank, _mid in others):
            band_breaks.append(f"{sid} above one step")
        at_or_under = sum(1 for rank, _mid in others if rank <= body)
        if at_or_under < 3:
            band_breaks.append(f"{sid} body-or-lower {at_or_under}")
    tally.add("C52", band_breaks == [], "Docs/Specs/Combat/Data/SpeciesMovePools.csv",
              f"band breaks {band_breaks}")
    plan = "_plans/learn_pool_rarity_6d7ff36f.plan.md"
    plan_text = read(plan)
    tally.add("C53", "Existing moves only; no new move definitions." in plan_text
              and "There is no Staked Common" in plan_text
              and "Validape and Kitsauto already have a single top-rarity signature" in plan_text,
              f"{plan}:{line_of(plan, 'Existing moves only')}",
              "plan bars new moves, records no Staked Common, and leaves Validape and Kitsauto")

    in_pool = set()
    for sid, ids in pools.items():
        if sid in SKIP_POOL:
            continue
        in_pool.update(ids)
    catalog = defaultdict(Counter)
    pooled = defaultdict(Counter)
    for mid, row in moves.items():
        catalog[row["BaseType"]][row["Rarity"]] += 1
        if mid in in_pool:
            pooled[row["BaseType"]][row["Rarity"]] += 1
    print("DATA learn_pool")
    for name in ["None"] + list(TYPES.values()):
        cat = catalog[name]
        pool = pooled[name]
        print("POOL " + name + " " + " ".join(
            f"{RARITY_NAME[i][0]}c={cat[RARITY_NAME[i]]}/p={pool[RARITY_NAME[i]]}" for i in range(6)))
    tally.add("C54", catalog["Node"]["Common"] == 0 and catalog["Staked"]["Common"] == 0
              and pooled["Meme"].total() == 0
              and catalog["Compressed"]["Uncommon"] == 0 and catalog["Compressed"]["Epic"] == 0,
              "Docs/Specs/Combat/Data/Moves.csv",
              f"node commons {catalog['Node']['Common']} staked commons {catalog['Staked']['Common']} "
              f"meme in playable pools {pooled['Meme'].total()} compressed U/E "
              f"{catalog['Compressed']['Uncommon']}/{catalog['Compressed']['Epic']}")

    # Expected chip: power * mean hits, damaging moves only.
    def chip(row):
        power = float(row["Power"] or 0)
        hits = (float(row["HitMin"] or 1) + float(row["HitMax"] or 1)) / 2
        return power * hits

    def median(vals):
        vals = sorted(vals)
        return vals[len(vals) // 2]

    typed_common = [chip(row) for row in moves.values()
                    if row["Category"] in ("DamagingMelee", "DamagingRanged")
                    and row["BaseType"] != "None" and row["Rarity"] == "Common" and float(row["Power"] or 0) > 0]
    typeless_common = [chip(row) for row in moves.values()
                       if row["Category"] in ("DamagingMelee", "DamagingRanged")
                       and row["BaseType"] == "None" and row["Rarity"] == "Common" and float(row["Power"] or 0) > 0]
    typeless_rare = [(row["MoveId"], chip(row), row["APCost"]) for row in moves.values()
                     if row["Category"] in ("DamagingMelee", "DamagingRanged")
                     and row["BaseType"] == "None" and row["Rarity"] == "Rare" and float(row["Power"] or 0) > 0]
    tally.add("C55", len(typed_common) == 15 and len(typeless_common) == 13 and len(typeless_rare) == 2
              and median(typed_common) == 36 and median(typeless_common) == 26,
              "Docs/Specs/Combat/Data/Moves.csv",
              f"chip median typed common {median(typed_common)} n={len(typed_common)}; "
              f"typeless common {median(typeless_common)} n={len(typeless_common)}; rare typeless {typeless_rare}")

    blank = []
    for mid, row in moves.items():
        if row["Category"] == "Passive":
            continue
        power = float(row["Power"] or 0)
        payload = "".join(row.get(key) or "" for key in (
            "UtilityEffects", "StatusEffects", "StageChanges", "HealPercentMaxHP"))
        if power <= 0 and not payload.strip():
            blank.append(mid)
    tally.add("C56", set(blank) == {
        "position_swap", "ap_donation", "damage_intercept", "effect_relay",
        "ap_redistribution", "relay_packet",
    }, "Docs/Specs/Combat/Data/Moves.csv", f"blank rows {sorted(blank)}")

    statuses_path = os.path.join(SNAP, "Docs/Specs/Combat/Data/Statuses.csv")
    with open(statuses_path, newline="", encoding="utf-8") as handle:
        statuses = list(csv.DictReader(handle))
    by_status = {row["StatusId"]: row for row in statuses}
    tally.add("C57", len(statuses) == 61 and by_status["Splinter"]["EffectSummary"].startswith("Next damaging move spreads at 65%"),
              "Docs/Specs/Combat/Data/Statuses.csv:31",
              "61 statuses; Splinter summary still says 65% spread")
    tally.add("C58", by_status["Drained"]["Duration"] == "1" and by_status["Rugged"]["EoTDamagePercent"] == "0.0625"
              and by_status["BacklashType"]["EffectSummary"].startswith("Retired"),
              "Docs/Specs/Combat/Data/Statuses.csv:3",
              "Drained duration 1, Rugged catalog fraction 0.0625, Backlash summary says retired")

    producers = defaultdict(list)
    for mid, row in moves.items():
        for part in (row.get("StatusEffects") or "").split("|"):
            name = part.split(":")[0].strip()
            if name:
                producers[name].append((mid, row["BaseType"], mid in in_pool or mid in set().union(*pools.values())))
    any_pool = set()
    for ids in pools.values():
        any_pool.update(ids)

    def producer_types(status):
        return sorted({row["BaseType"] for mid, row in ((m, moves[m]) for m, _t, _p in producers[status])})

    print("DATA producers")
    gaps = []
    for type_name, keys in PROFILE_KEYS.items():
        for status in keys:
            rows = producers.get(status, [])
            own = [mid for mid, t, pooled_flag in ((m, moves[m]["BaseType"], m in any_pool) for m, _tt, _pp in rows)
                   if t == type_name]
            own_pool = [mid for mid in own if mid in any_pool]
            other = [f"{mid}/{moves[mid]['BaseType']}/{'pool' if mid in any_pool else 'candy'}"
                     for mid, _t, _p in rows if moves[mid]["BaseType"] != type_name]
            chem = status in {spec[0] for spec in SIG.values()} or status == "Splinter"
            print(f"PROD {type_name} {status} own={own or '-'} own_pool={own_pool or '-'} other={other or '-'} chem_sig={chem}")
            if not own and not chem:
                gaps.append(f"{type_name}:{status}")
    # FOMO, FUD, MEV, HODLed for Node, etc. are the gaps. Splinter is chemistry.
    expected_gaps = [
        "Node:HODLed", "Node:Immovable", "Gas:MEVExtracted", "Block:HODLed",
        "Encrypted:MEVExtracted", "Burned:FUD", "Frozen:HODLed", "Mined:FOMO",
        "Glitched:ExploitMark", "Meme:Staggered", "Meme:Surging",
    ]
    tally.add("C59", gaps == expected_gaps,
              "Docs/Specs/Combat/Data/Moves.csv",
              f"profile keys with no same-type move {gaps}")
    fud_types = [moves[mid]["BaseType"] for mid, _t, _p in producers["FUD"]]
    frozen_pool = [mid for mid, _t, _p in producers["FrozenAssets"] if mid in any_pool]
    tally.add("C60", fud_types == ["Encrypted"] and frozen_pool == ["partition_shot"]
              and moves["partition_shot"]["BaseType"] == "Shard"
              and "lock_assets" not in any_pool,
              f"Docs/Specs/Combat/Data/Moves.csv:{moves['verification_lock']['_line']}",
              "FUD move is Encrypted; Frozen Assets in a pool is Shard partition_shot")
    tally.add("C61", not producers["FOMO"] and "mev_extract" not in any_pool
              and "bot_swarm" not in any_pool and "thread_lock" not in any_pool
              and "fuel_surge" not in any_pool and "lock_assets" not in any_pool
              and "yield_spike" in pools["hopoch"],
              "Docs/Specs/Combat/Data/Moves.csv",
              "FOMO has no move; Bot keys, Gas Spike, and lock_assets are candy; HODLed is Hopoch's signature")

    prior_pool = []
    for sid, ids in pools.items():
        if sid in SKIP_POOL:
            continue
        for mid in ids:
            if "PRIOR" in (moves[mid].get("Tags") or ""):
                prior_pool.append(f"{sid}:{mid}:{moves[mid]['Category']}:{moves[mid]['Power']}")
    print("DATA prior_pool")
    for item in prior_pool:
        print(f"PRIOR {item}")
    damaging_prior = [item for item in prior_pool if ":Damaging" in item]
    tally.add("C62", damaging_prior == [
        "crackett:baseline_jab:DamagingMelee:16",
        "rattlestake:baseline_jab:DamagingMelee:16",
    ] or set(damaging_prior) == {
        "crackett:baseline_jab:DamagingMelee:16",
        "rattlestake:baseline_jab:DamagingMelee:16",
    }, "Docs/Specs/Combat/Data/SpeciesMovePools.csv",
              f"damaging priority in playable pools {damaging_prior}")

    off_rows = {sid: off[sid] for sid in off if off[sid]}
    tally.add("C63", off_rows == {
        "crackett": "cold_snap", "hopoch": "deep_reap", "marrowhead": "precision_strike",
        "kodiax": "solid_strike", "balloom": "recoil_strike",
    }, "Docs/Specs/Combat/Data/SpeciesMovePools.csv", f"off-type {off_rows}")

    # No server equip table in this snapshot.
    resolver_text = read(resolver)
    backed = all(token in resolver_text for token in (
        "position_swap", "ap_donation", "ap_redistribution", "damage_intercept",
        "effect_relay", "relay_packet",
    ))
    tally.add("C66", backed and "IsDefinition(move, \"relay_packet\")" in resolver_text,
              f"{resolver}:{line_of(resolver, 'IsDefinition(move, \"relay_packet\")')}",
              "the six CSV-blank moves already resolve by move id; relay_packet moves one General status")

    generated = []
    for dirpath, _dirs, files in os.walk(SNAP):
        for name in files:
            if "equip_rules" in name:
                generated.append(os.path.relpath(os.path.join(dirpath, name), SNAP))
    tally.add("C64", generated == [], SNAP, f"equip_rules files in snapshot {generated}")

    held = "Docs/Combat/COMBAT_ISSUES_MASTER_V3.md"
    held_text = read(held)
    tally.add("C65", "D-02" in held_text and "none of N's gain given back" in held_text
              and "Dual-type: Deferred for removal" in held_text,
              f"{held}:{line_of(held, 'Dual-type: Deferred')}",
              "D-02 keeps N; dual-type removal is deferred, not a reason to author a second type")

    return tally.summary()


if __name__ == "__main__":
    sys.exit(main())
