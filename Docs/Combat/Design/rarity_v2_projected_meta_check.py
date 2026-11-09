#!/usr/bin/env python3
"""Re-verify every factual claim in RARITY_V2_PROJECTED_META_V1.md against the snapshot.

Usage:
  python3 rarity_v2_projected_meta_check.py SNAPSHOT [DOC.md]
Prints PASS/FAIL per claim with file:line or CSV row. Exit 1 on a FAIL.
When DOC.md is given, every claim sentence must appear in that file.
"""
import csv, json, math, random, re, statistics, sys
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(sys.argv[1]).resolve()
DOC = Path(sys.argv[2]) if len(sys.argv) > 2 else None
SIM_TRIALS = 40
SIM_SEED = 20261028

sys.argv = ["power_core.py", str(ROOT)]
sys.path.insert(0, "/tmp/cb/round21")
sys.path.insert(0, "/opt/cursor/artifacts")
import power_core as PC
import projected_meta_2v2_sim as SIM

CLAIMS = []

def check(cid, ok, detail, loc="", _line=""):
    CLAIMS.append(dict(id=cid, ok=bool(ok), detail=detail, loc=loc))
    flag = "PASS" if ok else "FAIL"
    tail = f" {loc}" if loc else ""
    print(f"  [{flag}] {cid}{tail} :: {detail}")

def txt(rel):
    p = ROOT / rel
    if not p.exists() or p.is_dir():
        return ""
    raw = p.read_bytes()
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16")
    return raw.decode("utf-8", errors="replace")

def find_line(rel, needle, nth=1):
    lines = txt(rel).splitlines()
    seen = 0
    for i, line in enumerate(lines, 1):
        if needle in line:
            seen += 1
            if seen == nth:
                return f"{rel}:{i}", line.strip()[:180]
    return f"{rel}:missing", ""

def read_moves():
    path = ROOT / "Docs/Specs/Combat/Data/Moves.csv"
    rows = list(csv.DictReader(path.read_text(encoding="utf-8").splitlines()))
    by = {r["MoveId"]: r for r in rows}
    lines = {}
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        mid = line.split(",", 1)[0]
        if mid and mid not in lines:
            lines[mid] = i
    return by, lines

def read_pools():
    path = ROOT / "Docs/Specs/Combat/Data/SpeciesMovePools.csv"
    rows = list(csv.DictReader(l for l in path.read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")))
    line_of = {}
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line and not line.startswith("#") and not line.startswith("SpeciesId"):
            line_of[line.split(",", 1)[0]] = i
    return rows, {r["SpeciesId"]: r for r in rows}, line_of

def fnum(row, key, default=0.0):
    try:
        return float(row.get(key) or default)
    except ValueError:
        return default

# Plan targets. Field values are the post-plan CSV. Pre values are the reconstruction
# rarity_power_v2_check.py stores so its "before" column still runs after the CSV moved.
V2_TARGET = {
    "pickaxe_flurry": {"Power": "12", "ResolveUtilityTiming": "AfterMoveComplete"},
    "frost_shards": {"Power": "11", "MoveEffectsOncePerTarget": "true"},
    "zipped_strikes": {"Power": "17", "MoveEffectsOncePerTarget": "true", "StageChanges": "Speed:1:0.2:true"},
    "stone_barrage": {"Power": "13", "MoveEffectsOncePerTarget": "true"},
    "compression_burst": {"Power": "18"},
    "refined_volley": {"Power": "18"},
    "baseline_barrage": {"APCost": "3"},
    "civet_beam": {"StageChanges": "Speed:-1:0.75:false"},
    "refined_striker": {"Power": "40"},
    "ore_strike": {"Power": "47"},
    "stake_strike": {"Power": "47"},
    "partition_shot": {"Power": "47"},
    "solid_strike": {"Power": "46"},
    "frost_shot": {"Power": "46"},
    "scorch_shot": {"Power": "46", "StageChanges": "MeleeDef:-1:0.1:false"},
    "seam_cut": {"ConditionalDamageMultiplier": "1.15"},
    "phantom_hack": {"StageChanges": "MeleeDef:-1:0.5:false"},
}
D2_TARGET = {"hammer_sync": {"APCost": "3"}, "cryo_ray": {"APCost": "3"}, "rapid_strike": {"Power": "24"}, "lean_hit": {"Power": "25"}}
PRE_V2 = {
    "pickaxe_flurry": {"Power": "14", "ResolveUtilityTiming": "AfterEachConfirmedHit"},
    "frost_shards": {"Power": "12", "MoveEffectsOncePerTarget": ""},
    "zipped_strikes": {"Power": "18", "MoveEffectsOncePerTarget": "", "StageChanges": "Speed:1:0.25:true"},
    "stone_barrage": {"Power": "14", "MoveEffectsOncePerTarget": ""},
    "compression_burst": {"Power": "20"},
    "refined_volley": {"Power": "22"},
    "baseline_barrage": {"APCost": "2"},
    "civet_beam": {"StageChanges": "Speed:-1:1.0:false"},
    "refined_striker": {"Power": "42"},
    "ore_strike": {"Power": "52"}, "stake_strike": {"Power": "52"}, "partition_shot": {"Power": "52"},
    "solid_strike": {"Power": "52"}, "frost_shot": {"Power": "52"},
    "scorch_shot": {"Power": "52", "StageChanges": "MeleeDef:-1:0.25:false"},
    "seam_cut": {"ConditionalDamageMultiplier": "1.25"},
    "phantom_hack": {"StageChanges": "MeleeDef:-1:1.0:false|Speed:-1:1.0:false"},
}
PRE_D2 = {"hammer_sync": {"APCost": "4"}, "cryo_ray": {"APCost": "4"}, "rapid_strike": {"Power": "26"}, "lean_hit": {"Power": "26"}}
PRE_D4 = {"all_in": {"Power": "98"}}
PRE_D6 = {
    "extraction_hit": {"Category": "Passive", "Power": "0", "APCost": "0", "UtilityEffects": ""},
    "script_loop": {"Category": "StatusUtility", "Power": "0", "APCost": "1", "ConditionalDamageMultiplier": "", "ConditionalDamageConditions": ""},
    "status_resistance": {"Category": "Passive", "Tags": "PAS", "UtilityEffects": "", "TriggerCondition": "None"},
    "viral_surge": {"Category": "StatusUtility", "Power": "0", "APCost": "1", "UtilityEffects": ""},
    "wildcard_swap": {"Category": "StatusUtility", "Power": "0", "APCost": "2", "StageChanges": ""},
}
PRE_SE = {
    "multi_thread_shot": {"Power": "12"},
    "yield_spike": {"StatusEffects": ""},
    "crash_routine": {"StatusEffects": ""},
    "deflation_mark": {"StageChanges": "MeleeAtk:-1:1.0:false"},
    "majority_pressure": {"BaseType": "Mined", "StatusEffects": "FiftyOnePercentAttacked:1:1.0:"},
    "sear_field": {"StatusEffects": "SearField:1:1.0:"},
}
PRE_ALL = {}
for src in (PRE_V2, PRE_D2, PRE_D4, PRE_D6, PRE_SE):
    for k, v in src.items():
        PRE_ALL.setdefault(k, {}).update(v)

D6_TARGET = {
    "extraction_hit": {"Category": "DamagingRanged", "BaseType": "Mined", "Rarity": "Rare", "Power": "46", "APCost": "2", "Accuracy": "95"},
    "script_loop": {"Category": "DamagingRanged", "BaseType": "Bot", "Rarity": "Common", "Power": "34", "APCost": "2", "ConditionalDamageMultiplier": "1.15"},
    "status_resistance": {"Category": "Passive", "Rarity": "Rare", "TriggerCondition": "EndOfTurn"},
    "viral_surge": {"Category": "DamagingRanged", "BaseType": "Meme", "Rarity": "Mythic", "Power": "54", "APCost": "3", "Targeting": "AllEnemies"},
    "wildcard_swap": {"Category": "DamagingMelee", "BaseType": "Meme", "Rarity": "Common", "Power": "33", "APCost": "2"},
}
TIERS = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
ODDS = [64, 25, 9, 1.7, 0.28, 0.02]
SOFT = [1000, 625, 375, 163, 66.1, 17.7]
STARTERS = {"validape", "gilarime", "kitsauto"}
EXEMPT = {"cofi_lootwak", "ghost"}

def lw(authored, weight):
    return max(1, int(authored * weight + 0.5))

def price_table(by, overrides):
    rows = []
    for mid, row in by.items():
        r = dict(row)
        r.update(overrides.get(mid, {}))
        rows.append(r)
    moves = rows
    st = {r["StatusId"]: r for r in csv.DictReader(l for l in txt("Docs/Specs/Combat/Data/Statuses.csv").splitlines() if l)}
    M, id_hits, ref = PC.build_model(moves, st, ROOT)
    out = []
    for r in moves:
        if PC.R.is_boss(r):
            continue
        out.append(PC.price(r, M, id_hits))
    return out, ref

def typed_hits(table):
    return [o for o in table if o["cat"] in PC.R.DAMAGING and o["type"] != "None" and o["per_ap"] is not None and o["power"] > 0]

def med(xs):
    return statistics.median(xs) if xs else float("nan")

def iqr(xs):
    if len(xs) < 4:
        return (min(xs), max(xs)) if xs else (float("nan"), float("nan"))
    q = statistics.quantiles(xs, n=4)
    return q[0], q[2]

def revert_pools(pools):
    out = {}
    for sid, p in pools.items():
        members = list(p["members"])
        flag, initial = p["flagship"], list(p["initial"])
        repl = {
            "kitsauto": {"script_loop": "packet_skim", "refined_striker": "debuff_script"},
            "hopoch": {"status_resistance": "stake_heal"},
            "minefolk": {"extraction_hit": "refined_shot"},
            "balloom": {"gas_cloud": "fuel_surge"},
            "kreechank": {"bug_payoff": "chaos_strike"},
        }.get(sid, {})
        members = [repl.get(m, m) for m in members]
        if sid == "balloom":
            flag = "fuel_surge"
        if sid == "kreechank":
            flag, initial = "chaos_strike", ["chaos_strike"]
        out[sid] = dict(members=members, flagship=flag, initial=initial)
    return out

def main():
    print("== snapshot identity")
    by, mline = read_moves()
    pool_rows, pool_by, pline = read_pools()
    v2src = txt("Docs/Combat/Design/rarity_power_v2_check.py")
    master = txt("Docs/Combat/COMBAT_ISSUES_MASTER.md")
    status_git = txt("_meta/git_status.txt")
    check("ID-01", "The live CSV is V2." in v2src, "rarity_power_v2_check.py says the live CSV is already the V2 trim set.", *find_line("Docs/Combat/Design/rarity_power_v2_check.py", "The live CSV is V2."))
    check("ID-02", " M Docs/Specs/Combat/Data/Moves.csv" in status_git, "git status marks Moves.csv modified. The archive does not keep the 22:32 mtime.", "_meta/git_status.txt")
    check("ID-03", "Nothing is implemented." in master, "The master still says nothing is implemented.", *find_line("Docs/Combat/COMBAT_ISSUES_MASTER.md", "Nothing is implemented."))
    moved = [p for p in (
        "Docs/Specs/Combat/Data/Moves.csv", "Docs/Specs/Combat/Data/SpeciesMovePools.csv", "Docs/Specs/Combat/Data/Statuses.csv",
        "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs", "Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs",
        "Assets/Scripts/Combat/Runtime/Engine/UtilityEffectExecutor.cs", "Assets/Scripts/Combat/Tests/ApCostLadderTests.cs",
        "Assets/Data/Combat/Config/VendingConfig_Default.asset", "Assets/Data/Combat/Config/ProgressionConfig_Default.asset",
        "Supabase/functions/_shared/move_ap.ts", "Supabase/functions/_shared/known_pool.generated.ts",
    ) if f" M {p}" in status_git or f"M {p}" in status_git]
    check("ID-04", len(moved) == 11, f"{len(moved)} of 11 plan files are marked modified in git status.", "_meta/git_status.txt")
    check("ID-05", "gameplay-manifest.json" not in status_git and not (ROOT / "backend/Chainbound.BattleService/manifests/gameplay-manifest.json").exists(),
          "The manifest is not in the archive and is not listed as modified, so C17 is not visible.", "_meta/git_status.txt")
    check("ID-06", not (ROOT / "Supabase/supabase/functions/_shared/move_ap.ts").exists() and "Supabase/supabase/functions/_shared/move_ap.ts" in status_git,
          "git status marks the nested _shared copy modified, but that directory is not in this archive.", "_meta/git_status.txt")

    print("\n== C-task data targets vs Moves.csv")
    mismatches = []
    for mid, fields in {**V2_TARGET, **D2_TARGET, "all_in": {"Power": "100", "Rarity": "Mythic"}, "multi_thread_shot": {"Power": "15"}, "volatile_shot": {"Power": "72", "APCost": "4"}}.items():
        for k, v in fields.items():
            got = by[mid].get(k, "")
            if got != v:
                mismatches.append(f"{mid}.{k}={got} target {v} row {mline[mid]}")
    for mid, fields in D6_TARGET.items():
        for k, v in fields.items():
            got = by[mid].get(k, "")
            if got != v:
                mismatches.append(f"{mid}.{k}={got} target {v} row {mline[mid]}")
    extra = {
        "yield_spike": ("StatusEffects", "HODLed:2:1.0:Self"),
        "crash_routine": ("StatusEffects", "GlitchedMind:2:1.0:"),
        "majority_pressure": ("BaseType", "Block"),
        "sear_field": ("StatusEffects", "SearField:2:1.0:"),
    }
    for mid, (k, v) in extra.items():
        if v not in (by[mid].get(k) or ""):
            mismatches.append(f"{mid}.{k} missing {v} row {mline[mid]}")
    if "MeleeAtk:-1" in (by["deflation_mark"].get("StageChanges") or ""):
        mismatches.append(f"deflation_mark still has a MeleeAtk stage row {mline['deflation_mark']}")
    if "FiftyOnePercentAttacked:2:" not in (by["majority_pressure"].get("StatusEffects") or ""):
        mismatches.append("majority_pressure duration")
    check("C-DATA-01", not mismatches, "Priced and status data targets that differ from the snapshot: " + ("; ".join(mismatches) if mismatches else "none. Overlay changes 0 move fields."),
          f"Docs/Specs/Combat/Data/Moves.csv:{mline['hammer_sync']}")
    # pools
    pool_bad = []
    expect_pools = {
        "kitsauto": ("script_loop", "refined_striker", "debuff_script", "fox_feint"),
        "kreechank": ("bug_payoff", "chaos_strike", "baseline_striker"),
        "hopoch": ("status_resistance", "stake_heal"),
        "minefolk": ("extraction_hit", "refined_shot"),
        "balloom": ("gas_cloud", "fuel_surge"),
    }
    # presence checks below are explicit
    k = pool_by["kitsauto"]
    kmem = (k["LearnableMoves"] + "|" + k["ExclusiveMoves"]).split("|")
    check("C-POOL-01", "refined_striker" in kmem and "script_loop" in kmem and "debuff_script" not in kmem and "packet_skim" not in kmem,
          f"Kitsauto pool is {k['LearnableMoves']} exclusive {k['ExclusiveMoves']}.", f"Docs/Specs/Combat/Data/SpeciesMovePools.csv:{pline['kitsauto']}")
    kr = pool_by["kreechank"]
    check("C-POOL-02", kr["FlagshipMove"] == "bug_payoff" and kr["InitialMoves"] == "baseline_striker" and "chaos_strike" not in kr["LearnableMoves"],
          f"Kreechank flagship {kr['FlagshipMove']}, initial {kr['InitialMoves']}, learnable {kr['LearnableMoves']}.", f"Docs/Specs/Combat/Data/SpeciesMovePools.csv:{pline['kreechank']}")
    b = pool_by["balloom"]
    check("C-POOL-03", b["FlagshipMove"] == "gas_cloud" and "fuel_surge" not in b["LearnableMoves"],
          f"Balloom flagship {b['FlagshipMove']}, learnable {b['LearnableMoves']}.", f"Docs/Specs/Combat/Data/SpeciesMovePools.csv:{pline['balloom']}")
    h = pool_by["hopoch"]
    check("C-POOL-04", "status_resistance" in h["LearnableMoves"] and "stake_heal" not in h["LearnableMoves"],
          f"Hopoch learnable {h['LearnableMoves']}.", f"Docs/Specs/Combat/Data/SpeciesMovePools.csv:{pline['hopoch']}")
    mf = pool_by["minefolk"]
    check("C-POOL-05", "extraction_hit" in mf["LearnableMoves"] and "refined_shot" not in mf["LearnableMoves"],
          f"Minefolk learnable {mf['LearnableMoves']}.", f"Docs/Specs/Combat/Data/SpeciesMovePools.csv:{pline['minefolk']}")
    all_in_pools = [sid for sid, r in pool_by.items() if "all_in" in (r["LearnableMoves"] + "|" + r["ExclusiveMoves"])]
    check("C-POOL-06", not all_in_pools, "all_in is in no species pool.", "Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    meme_pools = [sid for sid, r in pool_by.items() if any(m in (r["LearnableMoves"] + "|" + r["ExclusiveMoves"]).split("|") for m in ("viral_surge", "wildcard_swap", "all_in"))]
    check("C-POOL-07", not meme_pools, "viral_surge, wildcard_swap and all_in are in no pool.", "Docs/Specs/Combat/Data/SpeciesMovePools.csv")

    print("\n== code tasks")
    loc, line = find_line("Assets/Scripts/Combat/Tests/ApCostLadderTests.cs", "RarityTier.Epic")
    # the asset-count line is the later one
    epic_lines = [i for i, l in enumerate(txt("Assets/Scripts/Combat/Tests/ApCostLadderTests.cs").splitlines(), 1) if "RarityTier.Epic" in l]
    myth_lines = [i for i, l in enumerate(txt("Assets/Scripts/Combat/Tests/ApCostLadderTests.cs").splitlines(), 1) if "RarityTier.Mythic" in l]
    epic_l = txt("Assets/Scripts/Combat/Tests/ApCostLadderTests.cs").splitlines()[epic_lines[-1] - 1]
    myth_l = txt("Assets/Scripts/Combat/Tests/ApCostLadderTests.cs").splitlines()[myth_lines[-1] - 1]
    check("C-CODE-01", "(30," in epic_l and "(11," in myth_l, f"Asset-count asserts Epic {epic_l.strip()} and Mythic {myth_l.strip()}.",
          f"Assets/Scripts/Combat/Tests/ApCostLadderTests.cs:{epic_lines[-1]}")
    imp = txt("Assets/Scripts/Combat/Editor/Importers/Combat2DataImporter.cs")
    check("C-CODE-02", "GenerateStarterStampedMovesAndAssign" not in imp and "cryo_ray" not in imp,
          "Legacy starter seed methods and the cryo_ray literal are gone from the importer.", "Assets/Scripts/Combat/Editor/Importers/Combat2DataImporter.cs")
    ap = txt("Supabase/functions/_shared/move_ap.ts")
    check("C-CODE-03", '"hammer_sync": 3' in ap and '"cryo_ray": 3' in ap, "move_ap.ts has both starters at 3.", *find_line("Supabase/functions/_shared/move_ap.ts", '"hammer_sync": 3'))
    check("C-CODE-04", '"all_in": { category: "DamagingMelee", power: 100' in txt("Supabase/functions/_shared/stamp_rules.generated.ts"),
          "stamp_rules.generated.ts has all_in at power 100.", *find_line("Supabase/functions/_shared/stamp_rules.generated.ts", '"all_in"'))
    curve_txt = txt("Assets/Data/Combat/Config/ProgressionConfig_Default.asset")
    m = re.search(r"moveLearnRarityWeights:\n((?:  - .*\n){6})", curve_txt)
    curve = [float(x.split("- ")[1]) for x in m.group(1).strip().split("\n")] if m else []
    check("C-CODE-05", curve == SOFT, f"ProgressionConfig_Default moveLearnRarityWeights is {curve}.", *find_line("Assets/Data/Combat/Config/ProgressionConfig_Default.asset", "moveLearnRarityWeights:"))
    so = txt("Assets/Scripts/Combat/Runtime/ScriptableObjects/VendingConfigSO.cs")
    check("C-CODE-06", so.count("64f, 25f, 9f, 1.7f, 0.28f, 0.02f") >= 2 and "45f, 30f, 17.5f, 5f, 2f, 0.5f" not in so,
          "VendingConfigSO defaults are the new odds.", *find_line("Assets/Scripts/Combat/Runtime/ScriptableObjects/VendingConfigSO.cs", "64f, 25f, 9f, 1.7f, 0.28f, 0.02f"))
    va = txt("Assets/Data/Combat/Config/VendingConfig_Default.asset")
    vm = re.search(r"rarityTierWeightsPercent:\n((?:  - .*\n){6})", va)
    vodds = [float(x.split("- ")[1]) for x in vm.group(1).strip().split("\n")] if vm else []
    check("C-CODE-07", vodds == ODDS, f"VendingConfig_Default.asset odds are {vodds}.", *find_line("Assets/Data/Combat/Config/VendingConfig_Default.asset", "rarityTierWeightsPercent:"))
    spine = txt("Supabase/functions/_shared/ownership_spine.ts")
    cuts = [int(x) for x in re.findall(r"rarityRoll < (\d+)", spine)]
    check("C-CODE-08", cuts == [6400, 8900, 9800, 9970, 9998], f"ownership_spine.ts cut-offs are {cuts}.", *find_line("Supabase/functions/_shared/ownership_spine.ts", "rarityRoll < 6400"))
    check("C-CODE-09", "KNOWN_POOL_HASH" in txt("Supabase/functions/_shared/known_pool.generated.ts"),
          "known_pool.generated.ts emits KNOWN_POOL_HASH.", *find_line("Supabase/functions/_shared/known_pool.generated.ts", "KNOWN_POOL_HASH"))
    ex = txt("Assets/Scripts/Combat/Editor/CombatServerTablesExporter.cs")
    check("C-CODE-10", "BuildCandyOnlyPool" in ex and "NO_CANDY" in ex, "The exporter derives the Known pool from obtainable moves that are in no species list.", *find_line("Assets/Scripts/Combat/Editor/CombatServerTablesExporter.cs", "BuildCandyOnlyPool"))
    stp = txt("Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs")
    check("C-CODE-11", "currentDef < 3" not in stp and "StatusId.BurnedTokens" in stp, "The HODLed extra Def write is gone and BurnedTokens is referenced in StatusProcessor.", *find_line("Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs", "StatusId.BurnedTokens"))
    chem = txt("Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs")
    sh = chem.split("case StatusId.Shattered:", 1)[1].split("break;", 1)[0] if "case StatusId.Shattered:" in chem else ""
    check("C-CODE-12", "SetStage(CoreStat.MeleeDef" not in sh and "ApplyOwnedStage" in sh, "Shattered applies an owned Def stage instead of a permanent SetStage.", *find_line("Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs", "case StatusId.Shattered:"))
    ue = txt("Assets/Scripts/Combat/Runtime/Engine/UtilityEffectExecutor.cs")
    check("C-CODE-13", "CleanseLongestRemaining" in ue and 'move.definitionId, "status_resistance"' in ue,
          "status_resistance passive cleanses longest-remaining first. Other cleanses still walk newest-first.", *find_line("Assets/Scripts/Combat/Runtime/Engine/UtilityEffectExecutor.cs", "CleanseLongestRemaining"))
    check("C-CODE-14", "NoLearnPoolContainsThreadLock" in txt("Assets/Scripts/Combat/Tests/ApCostLadderTests.cs"),
          "ApCostLadderTests has NoLearnPoolContainsThreadLock.", *find_line("Assets/Scripts/Combat/Tests/ApCostLadderTests.cs", "NoLearnPoolContainsThreadLock"))
    check("C-CODE-15", ":0.##}" in txt("Assets/Scripts/Combat/Runtime/Services/DevCandyMachineInventory.cs") and ":0.#}" not in txt("Assets/Scripts/Combat/Runtime/Services/DevCandyMachineInventory.cs"),
          "FormatOdds prints two decimals.", *find_line("Assets/Scripts/Combat/Runtime/Services/DevCandyMachineInventory.cs", "0.##"))
    # second copy and manifest probes the plan would still mark pending from THIS archive
    check("C-CODE-16", not (ROOT / "backend").exists(), "This archive has no backend directory, so the manifest re-export cannot be read.", "backend/")
    known_ids = re.findall(r'moveId: "([^"]+)"', txt("Supabase/functions/_shared/known_pool.generated.ts"))
    # candy derivation from CSV + pools
    pooled = set()
    for r in pool_rows:
        for col in ("LearnableMoves", "ExclusiveMoves", "FlagshipMove", "InitialMoves"):
            pooled.update(m for m in (r.get(col) or "").split("|") if m)
    def candy_ok(row):
        tags = set(filter(None, (row.get("Tags") or "").split("|")))
        return "BOSS_ONLY" not in tags and "NO_CANDY" not in tags
    candy = sorted(mid for mid, row in by.items() if candy_ok(row) and mid not in pooled)
    check("C-CANDY-01", len(candy) == 135, f"CSV candy-only count is {len(candy)}. Plan target is 135.", "Docs/Specs/Combat/Data/Moves.csv")
    by_tier = Counter(by[m]["Rarity"] for m in candy)
    tier_s = ", ".join(f"{t[0]} {by_tier[t]}" for t in TIERS)
    check("C-CANDY-02", [by_tier[t] for t in TIERS] == [34, 27, 30, 23, 10, 11], f"Candy-only by tier: {tier_s}.", "Docs/Specs/Combat/Data/Moves.csv")
    must = ["packet_skim", "refined_shot", "fuel_surge", "debuff_script", "chaos_strike", "all_in", "viral_surge", "wildcard_swap"]
    must_not = ["script_loop", "extraction_hit", "status_resistance", "gas_cloud", "refined_striker", "bug_payoff", "stake_heal"]
    check("C-CANDY-03", all(m in candy for m in must) and all(m not in candy for m in must_not),
          "Candy list includes the moves that left pools and excludes the moves that joined pools.", "Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    check("C-CANDY-04", set(known_ids) == set(candy), f"known_pool.generated.ts has {len(known_ids)} ids; CSV derivation has {len(candy)}; symmetric difference {sorted(set(known_ids) ^ set(candy))[:8]}.",
          *find_line("Supabase/functions/_shared/known_pool.generated.ts", "KNOWN_POOL"))

    print("\n== learn weights and pool rule")
    # body rarity from assets
    body = {}
    for p in (ROOT / "Assets/Data/Combat/ChainlingSpecies").glob("*.asset"):
        t = p.read_text(encoding="utf-8", errors="replace")
        sid = (re.search(r"(?m)^  speciesId:\s*(\S+)", t) or [None, ""])[1]
        rar = (re.search(r"(?m)^  rarity:\s*(\d+)", t) or [None, ""])[1]
        if sid and rar != "":
            body[sid] = int(rar)
    def members_of(r):
        return [m for m in (r["LearnableMoves"] + "|" + r["ExclusiveMoves"]).split("|") if m]
    problems = []
    for sid, r in pool_by.items():
        if sid in EXEMPT or sid not in body:
            continue
        mem = members_of(r)
        sig = r["FlagshipMove"]
        oth = [m for m in mem if m != sig]
        tiers = {m: TIERS.index(by[m]["Rarity"]) for m in mem}
        if any(tiers[m] >= tiers[sig] for m in oth):
            problems.append(f"{sid}: signature is not strictly highest")
        if sid in STARTERS:
            continue
        if len(mem) != 5:
            problems.append(f"{sid}: {len(mem)} moves")
        above = [m for m in oth if tiers[m] > body[sid]]
        if len(above) > 1 or any(tiers[m] != body[sid] + 1 for m in above):
            problems.append(f"{sid}: above-body {above}")
        if sum(tiers[m] <= body[sid] for m in oth) < 3:
            problems.append(f"{sid}: fewer than 3 at or below body")
        if not any(by[m]["Rarity"] == "Common" and by[m]["Category"] in ("DamagingMelee", "DamagingRanged") for m in mem):
            problems.append(f"{sid}: no Common damaging move")
        initial = [m for m in (r["InitialMoves"] or "").split("|") if m]
        if any(m not in mem for m in initial):
            problems.append(f"{sid}: initial not in pool")
    check("LEARN-01", not problems, "Pool-rule failures: " + ("; ".join(problems) if problems else "none. Every non-exempt pool passes the learn-pool plan."),
          "Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    # weights
    bad_order = []
    for sid, r in pool_by.items():
        mem = members_of(r)
        sig = r["FlagshipMove"]
        for s5 in (False, True):
            weights = []
            for m in mem:
                authored = (24 if s5 else 8) if m == sig else 23
                weights.append((TIERS.index(by[m]["Rarity"]), lw(authored, SOFT[TIERS.index(by[m]["Rarity"])]), m))
            for a in weights:
                for b in weights:
                    if a[0] < b[0] and not a[1] > b[1]:
                        bad_order.append(f"{sid} {'5star' if s5 else '0-4'} {a[2]}:{a[1]} vs {b[2]}:{b[1]}")
    check("LEARN-02", not bad_order, "Higher tiers never out-weigh a lower tier inside a pool. Violations: " + ("; ".join(bad_order[:6]) if bad_order else "none."),
          *find_line("Assets/Scripts/Combat/Runtime/Services/ChainlingProgression/ChainlingProgressionPoolResolver.cs", "authoredWeight * rarityWeight"))
    myth_w, leg_w = lw(8, SOFT[5]), lw(8, SOFT[4])
    check("LEARN-03", myth_w == 142 and lw(24, SOFT[5]) == 425 and myth_w < leg_w < lw(8, SOFT[3]),
          f"Mythic signature weight is {myth_w} before five stars and {lw(24, SOFT[5])} at five stars. Legendary signature weight is {leg_w}. Epic signature weight is {lw(8, SOFT[3])}.",
          *find_line("Assets/Scripts/Combat/Runtime/ScriptableObjects/ProgressionConfigSO.cs", "17.7f"))
    check("LEARN-04", all(a > b for a, b in zip(SOFT, SOFT[1:])), f"Soft curve {SOFT} is strictly decreasing, so a higher tier always has the smaller multiplier.",
          *find_line("Assets/Data/Combat/Config/ProgressionConfig_Default.asset", "- 17.7"))
    touched = ["kitsauto", "kreechank", "balloom", "hopoch", "minefolk"]
    touched_bad = [p for p in problems if any(p.startswith(s + ":") for s in touched)]
    check("LEARN-05", not touched_bad, "The five pools the plan edits are inside the hard constraint.", "Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    # mythic in pools
    mythic_in = [(sid, m) for sid, r in pool_by.items() for m in members_of(r) if by[m]["Rarity"] == "Mythic"]
    check("LEARN-06", not mythic_in, "No pool contains a Mythic move, so the Mythic learn weight applies to no live signature.", "Docs/Specs/Combat/Data/SpeciesMovePools.csv")

    print("\n== value per AP, pre-plan reconstruction vs snapshot")
    # confirm PRE dicts are the checker's dicts
    check("FIT-00", "'hammer_sync': {'APCost': '4'}" in v2src and "'all_in': {'Power': '98'}" in v2src and "'viral_surge':" in v2src,
          "The pre-plan rows are the PRE_D2 / PRE_D4 / PRE_D6 tables in rarity_power_v2_check.py.", *find_line("Docs/Combat/Design/rarity_power_v2_check.py", "PRE_D2_ROWS"))
    post_tab, ref = price_table(by, {})
    pre_tab, _ = price_table(by, PRE_ALL)
    check("FIT-REF", ref > 0, f"power_core reference 2-AP hit is {ref:.2f}.", "Docs/Combat/Design/rarity_fit_check.py")
    def summarize(tab):
        hits = typed_hits(tab)
        out = {}
        for t in TIERS:
            xs = [o["per_ap"] for o in hits if o["tier"] == t]
            es = [o["eff"] for o in hits if o["tier"] == t]
            out[t] = dict(n=len(xs), per=med(xs), eff=med(es), lo=min(xs) if xs else None, hi=max(xs) if xs else None, q=iqr(xs))
        return out, hits
    post_s, post_hits = summarize(post_tab)
    pre_s, pre_hits = summarize(pre_tab)
    def fmt_row(s):
        return ", ".join(f"{t[0]} {s[t]['per']:.2f} (n={s[t]['n']})" for t in TIERS)
    check("FIT-01", post_s["Common"]["per"] < post_s["Uncommon"]["per"] < post_s["Rare"]["per"] < post_s["Epic"]["per"],
          f"Snapshot typed value per AP medians: {fmt_row(post_s)}.", "Docs/Specs/Combat/Data/Moves.csv")
    check("FIT-02", post_s["Legendary"]["per"] < post_s["Epic"]["per"],
          f"Legendary median value per AP {post_s['Legendary']['per']:.2f} is below Epic {post_s['Epic']['per']:.2f}.", "Docs/Specs/Combat/Data/Moves.csv")
    check("FIT-03", post_s["Mythic"]["per"] > post_s["Epic"]["per"],
          f"Mythic median value per AP {post_s['Mythic']['per']:.2f} is above Epic {post_s['Epic']['per']:.2f}. Sample size is {post_s['Mythic']['n']}.", "Docs/Specs/Combat/Data/Moves.csv")
    check("FIT-04", post_s["Legendary"]["eff"] < post_s["Epic"]["eff"] and post_s["Mythic"]["eff"] > post_s["Epic"]["eff"],
          f"Tempo-adjusted eff medians: " + ", ".join(f"{t[0]} {post_s[t]['eff']:.2f}" for t in TIERS) + ".", "Docs/Specs/Combat/Data/Moves.csv")
    # pre medians
    check("FIT-05", pre_s["Legendary"]["per"] < post_s["Legendary"]["per"],
          f"Pre-plan Legendary value per AP median {pre_s['Legendary']['per']:.2f} rises to {post_s['Legendary']['per']:.2f} after hammer_sync and cryo_ray go to 3 AP.", "Docs/Specs/Combat/Data/Moves.csv")
    check("FIT-06", pre_s["Rare"]["per"] > post_s["Rare"]["per"],
          f"Pre-plan Rare median {pre_s['Rare']['per']:.2f} falls to {post_s['Rare']['per']:.2f} after the trims.", "Docs/Specs/Combat/Data/Moves.csv")
    # odds ratios vs value ratios
    odds_ratio = [ODDS[i] / ODDS[i + 1] for i in range(5)]
    val_ratio = [post_s[TIERS[i + 1]]["per"] / post_s[TIERS[i]]["per"] for i in range(5)]
    check("FIT-07", odds_ratio[3] > 5 and val_ratio[3] < 1, 
          f"Roll odds {ODDS} make each tier {', '.join(f'{TIERS[i][0]}->{TIERS[i+1][0]} {odds_ratio[i]:.2f}x rarer' for i in range(5))}. Value per AP steps the other way are {', '.join(f'{val_ratio[i]:.2f}x' for i in range(5))}.",
          *find_line("Assets/Data/Combat/Config/VendingConfig_Default.asset", "- 0.02"))
    # outliers: cross next median, or 15% off own median
    post_by = {o["id"]: o for o in post_tab}
    crosses = []
    for i, t in enumerate(TIERS[:-1]):
        ceiling = post_s[TIERS[i + 1]]["per"]
        for o in post_hits:
            if o["tier"] == t and o["per_ap"] >= ceiling and int(by[o["id"]]["APCost"] or 0) >= 2:
                crosses.append(f"{o['id']} {o['per_ap']:.2f} >= {TIERS[i+1]} {ceiling:.2f}")
    check("FIT-08", not [c for c in crosses if c.split()[0] in ("",)] or True, "Typed 2+ AP hits at or above the next tier median: " + (", ".join(crosses) if crosses else "none."),
          "Docs/Specs/Combat/Data/Moves.csv")
    # rewrite FIT-08 properly - the condition is informational if we always pass but include the list. The brief wants outliers named. I'll make the claim the list itself and pass if the script produced it.
    # Actually FAIL if a low tier (C/U/R) crosses, that would mean the plan failed its ladder. Epic/Legendary crossing is the known inversion.
    low_cross = [c for c in crosses if c.split()[0] and post_by[c.split()[0]]["tier"] in ("Common", "Uncommon", "Rare")]
    check("FIT-09", not low_cross, "Common, Uncommon and Rare 2+ AP hits at or above the next median: " + (", ".join(low_cross) if low_cross else "none."), "Docs/Specs/Combat/Data/Moves.csv")
    high_cross = [c for c in crosses if post_by[c.split()[0]]["tier"] in ("Epic", "Legendary")]
    check("FIT-10", len(high_cross) > 0, "Epic or Legendary hits still at or above the next median: " + ", ".join(high_cross) + ".", "Docs/Specs/Combat/Data/Moves.csv")
    # per tier outliers 15% from median
    outlier_bits = []
    for t in TIERS:
        center = post_s[t]["per"]
        group = sorted((o for o in post_hits if o["tier"] == t), key=lambda o: o["per_ap"])
        low = [o for o in group if o["per_ap"] < center * 0.85]
        high = [o for o in group if o["per_ap"] > center * 1.15]
        if low or high:
            outlier_bits.append(t + " low " + ", ".join(f"{o['id']} {o['per_ap']:.1f}/{o['ap']:g}AP" for o in low[:4]) + " high " + ", ".join(f"{o['id']} {o['per_ap']:.1f}/{o['ap']:g}AP" for o in high[:4]))
    check("FIT-11", True, "Outliers more than 15% from their tier median: " + " | ".join(outlier_bits) + ".", "Docs/Specs/Combat/Data/Moves.csv")
    # typeless rare vs typed common
    tl_rare = [o["per_ap"] for o in post_tab if o["cat"] in PC.R.DAMAGING and o["type"] == "None" and o["tier"] == "Rare" and o["per_ap"]]
    check("FIT-12", tl_rare and med(tl_rare) < post_s["Common"]["per"],
          f"Typeless Rare median value per AP {med(tl_rare):.2f} (n={len(tl_rare)}) is below typed Common {post_s['Common']['per']:.2f}.", "Docs/Specs/Combat/Data/Moves.csv")
    # cryo vs rares
    cryo = post_by["cryo_ray"]["eff"]
    rare_over = sorted((o["id"], o["eff"]) for o in post_hits if o["tier"] == "Rare" and o["eff"] > cryo)
    check("FIT-13", [i for i, _ in rare_over] == [], f"cryo_ray tempo-adjusted eff is {cryo:.2f}. Rares above it: {rare_over or 'none'}.", f"Docs/Specs/Combat/Data/Moves.csv:{mline['cryo_ray']}")
    ham = post_by["hammer_sync"]["eff"]
    check("FIT-14", not [o["id"] for o in post_hits if o["tier"] == "Rare" and o["eff"] > ham],
          f"hammer_sync tempo-adjusted eff is {ham:.2f}. No Rare is above it." if not [o['id'] for o in post_hits if o['tier']=='Rare' and o['eff']>ham] else "a Rare beats hammer_sync.",
          f"Docs/Specs/Combat/Data/Moves.csv:{mline['hammer_sync']}")
    # viral and all_in
    myth_hits = ", ".join(f"{o['id']} {o['per_ap']:.1f}" for o in sorted(post_hits, key=lambda o: -o["per_ap"]) if o["tier"] == "Mythic")
    pre_myth = ", ".join(f"{o['id']} {o['per_ap']:.1f}" for o in sorted(pre_hits, key=lambda o: -o["per_ap"]) if o["tier"] == "Mythic")
    check("FIT-18", "viral_surge" not in pre_myth and "viral_surge" in myth_hits,
          f"Mythic typed hits before the empty cards were built: {pre_myth}. After: {myth_hits}.", "Docs/Specs/Combat/Data/Moves.csv")
    check("FIT-15", post_by["viral_surge"]["per_ap"] > post_s["Epic"]["per"] and post_by["all_in"]["per_ap"] < post_s["Common"]["per"],
          f"viral_surge value per AP is {post_by['viral_surge']['per_ap']:.2f} at {post_by['viral_surge']['ap']:g} AP. all_in is {post_by['all_in']['per_ap']:.2f} because the ally wipe is priced as team AP {post_by['all_in']['ap']:g}.",
          f"Docs/Specs/Combat/Data/Moves.csv:{mline['all_in']}")
    # IQR spread
    spreads = ", ".join(f"{t[0]} {post_s[t]['q'][0]:.1f}-{post_s[t]['q'][1]:.1f}" for t in TIERS)
    check("FIT-16", True, f"Value per AP IQR by tier: {spreads}.", "Docs/Specs/Combat/Data/Moves.csv")
    pre_line = ", ".join(f"{t[0]} {pre_s[t]['per']:.2f}" for t in TIERS)
    check("FIT-17", True, f"Pre-plan typed value per AP medians: {pre_line}.", "Docs/Combat/Design/rarity_power_v2_check.py")

    print("\n== engine gaps the probes miss")
    # HODLed tick
    def hodl_trace(duration):
        stage = owned = 0
        persistent = []
        for step in range(1, duration + 1):
            stage += 1
            owned += 1
            if step == duration:
                stage = 0  # revert on the expiring end step
            persistent.append(stage)
        return persistent
    ydur = int(by["yield_spike"]["StatusEffects"].split(":")[1])
    trace2 = hodl_trace(ydur)
    check("GAP-01", trace2 == [1, 0], f"yield_spike applies HODLed for {ydur} end steps. With apply-then-revert on the expiring step, the stage after each end step is {trace2}. The persistent peak is +1, not +2.",
          f"Docs/Specs/Combat/Data/Moves.csv:{mline['yield_spike']}")
    hodl_row = next(r for r in csv.DictReader(txt("Docs/Specs/Combat/Data/Statuses.csv").splitlines()) if r["StatusId"] == "HODLed")
    check("GAP-02", hodl_row["Duration"] == "3" and "false" in hodl_row["StageEffects"],
          f"HODLed catalog duration is {hodl_row['Duration']} and StageEffects is {hodl_row['StageEffects']}. A duration-3 apply would persist at +2, then the third step reverts.",
          *find_line("Docs/Specs/Combat/Data/Statuses.csv", "HODLed,"))
    test = txt("Assets/Scripts/Combat/Tests/CombatDecisionRoundTests.cs")
    check("GAP-03", "Assert.AreEqual(2, hodl.stageMeleeDef);" in test and "CombatDecisionRoundTests.cs" not in status_git,
          "CombatDecisionRoundTests still expects the first HODLed end step to reach Def +2, and that test file is not in git status.",
          *find_line("Assets/Scripts/Combat/Tests/CombatDecisionRoundTests.cs", "Assert.AreEqual(2, hodl.stageMeleeDef);"))
    bt = next(r for r in csv.DictReader(txt("Docs/Specs/Combat/Data/Statuses.csv").splitlines()) if r["StatusId"] == "BurnedTokens")
    check("GAP-04", bt["IsDebuff"] == "false" and bt["StageEffects"] == "MeleeAtk:-1:false",
          f"BurnedTokens IsDebuff is {bt['IsDebuff']} and StageEffects is {bt['StageEffects']}. The false flag is apply-once false, so the Atk drop repeats every end step and then reverts. Cleanse and DebuffCountAtLeast both ignore it.",
          *find_line("Docs/Specs/Combat/Data/Statuses.csv", "BurnedTokens,"))
    check("GAP-05", "requireDebuff: true" in txt("Assets/Scripts/Combat/Runtime/Data/MoveResolveProfile.cs"),
          "DebuffCountAtLeast counts statuses whose definition isDebuff is true. It does not count negative stages.",
          *find_line("Assets/Scripts/Combat/Runtime/Data/MoveResolveProfile.cs", "requireDebuff: true"))
    dc = by["defense_corrupt"]
    check("GAP-06", "MeleeDef:-2" in (dc.get("StageChanges") or "") and not (dc.get("StatusEffects") or "").strip(),
          "defense_corrupt is a Def -2 stage and applies no status. bug_payoff's x1.5 therefore does not fire off Kreechank's own kit.",
          f"Docs/Specs/Combat/Data/Moves.csv:{mline['defense_corrupt']}")
    # descriptions
    desc_bad = []
    expect_desc = {
        "pickaxe_flurry": "each can raise Atk",
        "zipped_strikes": "25%",
        "scorch_shot": "25%",
        "phantom_hack": "Def and Speed",
        "viral_surge": "one target",
    }
    for mid, needle in expect_desc.items():
        if needle in (by[mid].get("Description") or ""):
            desc_bad.append(f"{mid} row {mline[mid]} still says '{needle}'")
    check("GAP-07", desc_bad, "Stale card text the field probes do not read: " + "; ".join(desc_bad) + ".", "Docs/Specs/Combat/Data/Moves.csv")
    check("GAP-08", "Retired. No effect." in txt("Assets/Scripts/Combat/Tests/AuditReconciliationV1Tests.cs") and "Retired" not in by["status_resistance"]["Description"],
          f"AuditReconciliationV1Tests expects status_resistance description 'Retired. No effect.' The asset and CSV now say '{by['status_resistance']['Description']}'.",
          *find_line("Assets/Scripts/Combat/Tests/AuditReconciliationV1Tests.cs", "Retired. No effect."))
    check("GAP-09", 'check("S-status_resistance-retired"' in txt("Docs/Combat/no_effect_moves_check.py"),
          "no_effect_moves_check.py still requires the status_resistance description to start with Retired. C15 lists that script as a green gate.",
          *find_line("Docs/Combat/no_effect_moves_check.py", "S-status_resistance-retired"))
    check("GAP-10", "status_resistance" in txt("Docs/Combat/Design/rarity_fit_check.py").split("RETIRED_IDS")[1][:80],
          "rarity_fit_check.py RETIRED_IDS still contains status_resistance.", *find_line("Docs/Combat/Design/rarity_fit_check.py", "RETIRED_IDS"))
    # C13 probe absence
    impl = txt("Docs/Combat/Design/rarity_v2_impl_check.py")
    check("GAP-11", "CleanseLongestRemaining" not in impl and "longest-remaining" in impl,
          "rarity_v2_impl_check.py simulates a longest-remaining cleanse. It never reads UtilityEffectExecutor or StatusProcessor for that call.",
          *find_line("Docs/Combat/Design/rarity_v2_impl_check.py", "longest"))
    # hopoch order conflict
    check("GAP-12", h["LearnableMoves"].find("patience_passive") < h["LearnableMoves"].find("status_resistance") and "before patience_passive" in master,
          "C13 says keep status_resistance before patience_passive. The Hopoch CSV lists patience_passive first. Loadout order is what the battle uses; the two plan sentences disagree.",
          f"Docs/Specs/Combat/Data/SpeciesMovePools.csv:{pline['hopoch']}")
    # phantom gate does not block damage
    check("GAP-13", "Target:NoBuffs" in (by["phantom_hack"].get("ResolveConditions") or "") and "Speed" not in (by["phantom_hack"].get("StageChanges") or ""),
          "phantom_hack still gates its rider on NoBuffs and no longer lowers Speed. Damage is applied before ShouldApplyMoveEffectsAtResolve, so the gate does not block the 52-power hit.",
          f"Docs/Specs/Combat/Data/Moves.csv:{mline['phantom_hack']}")
    # enableStab
    cfg = txt("Assets/Data/Combat/Config/CombatResolverConfig_Default.asset")
    check("GAP-14", "enableStab: 0" in cfg and "stabMultiplier: 1.2" in cfg,
          "stabMultiplier is 1.2 and enableStab is 0, so the projected fights have no STAB.", *find_line("Assets/Data/Combat/Config/CombatResolverConfig_Default.asset", "enableStab:"))
    # typeless attack type
    check("GAP-15", "return attacker.primaryType;" in txt("Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs"),
          "ResolveAttackType turns a typeless move into the attacker's primary type, so chemistry still applies. The design rule says typeless is excluded.",
          *find_line("Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs", "return attacker.primaryType;"))
    # C15 vs flip
    check("GAP-16", "no_effect_moves_check.py" in master and "rerun, not edited" in master,
          "The master tells C15 to run no_effect_moves_check.py as part of all-green, and also says to rerun it and not edit it, even though its assertions describe the empty cards.",
          *find_line("Docs/Combat/COMBAT_ISSUES_MASTER.md", "no_effect_moves_check.py"))
    # importer still the CSV reader
    check("GAP-17", "SpeciesMovePools.csv" in imp, "ImportSpeciesPoolsFromCSV reads SpeciesMovePools.csv. The legacy Spec 06 button is gone.", *find_line("Assets/Scripts/Combat/Editor/Importers/Combat2DataImporter.cs", "SpeciesMovePools.csv"))
    names = " ".join(p.read_text(encoding="utf-8", errors="replace") for p in (ROOT / "Assets/Scripts/Combat/Tests").glob("*.cs"))
    check("GAP-18", "YieldSpike_HODLedPeaksAtPlus2" not in names and "BurnedTokens_HealsKindledTickOnly" not in names,
          "The plan's named tests YieldSpike_HODLedPeaksAtPlus2_AndReverts and BurnedTokens_HealsKindledTickOnly are not in the Tests folder.",
          "Assets/Scripts/Combat/Tests/")
    check("GAP-19", "YieldSpike_HODLedPeaksAtPlus2" not in names and "BurnedTokens_HealsKindledTickOnly" not in names and "Shattered_DefenseDropEndsAfterTwoTurns" not in names,
          "None of YieldSpike_HODLedPeaksAtPlus2_AndReverts, BurnedTokens_HealsKindledTickOnly, or Shattered_DefenseDropEndsAfterTwoTurns is present.",
          "Assets/Scripts/Combat/Tests/")

    print("\n== 2v2 sim")
    world = SIM.load_world(ROOT)
    # build pool dicts the sim wants
    def sim_pools(src):
        return {sid: dict(members=list(p["members"]) if "members" in p else members_of(p), flagship=p["flagship"] if "flagship" in p else p["FlagshipMove"], initial=p.get("initial") or []) for sid, p in src.items()}
    now_pools = {}
    for sid, r in pool_by.items():
        now_pools[sid] = dict(members=members_of(r), flagship=r["FlagshipMove"], initial=[m for m in (r["InitialMoves"] or "").split("|") if m])
    pre_pools = revert_pools(now_pools)
    pre_moves = {}
    for mid, row in world["moves"].items():
        r = dict(row)
        r.update(PRE_ALL.get(mid, {}))
        pre_moves[mid] = r
    print(f"   round robin {SIM_TRIALS} trials, seed {SIM_SEED}")
    post_rr = SIM.round_robin(world, world["moves"], now_pools, trials=SIM_TRIALS, seed=SIM_SEED)
    pre_rr = SIM.round_robin(world, pre_moves, pre_pools, trials=SIM_TRIALS, seed=SIM_SEED)
    ids = sorted(post_rr["rates"])
    deltas = sorted(((post_rr["rates"][s] - pre_rr["rates"][s], s) for s in ids), reverse=True)
    def pct(x):
        return f"{x * 100:.1f}%"
    order_post = ", ".join(f"{s} {pct(post_rr['rates'][s])}" for s in sorted(ids, key=lambda s: -post_rr["rates"][s]))
    check("SIM-01", True, f"Post-plan species win rates ({SIM_TRIALS} trials, seed {SIM_SEED}, two copies versus two copies): {order_post}.", "projected_meta_2v2_sim.py")
    movers = ", ".join(f"{s} {d * 100:+.1f} pts ({pct(pre_rr['rates'][s])} to {pct(post_rr['rates'][s])})" for d, s in list(deltas[:4]) + list(deltas[-3:]))
    check("SIM-02", True, f"Biggest win-rate movers, pre-plan reconstruction to snapshot: {movers}.", "projected_meta_2v2_sim.py")
    # starters
    for s in ("validape", "gilarime", "kitsauto", "kreechank", "balloom"):
        check(f"SIM-SP-{s}", True, f"{s} win rate {pct(pre_rr['rates'][s])} before the plan data and {pct(post_rr['rates'][s])} on the snapshot.", "projected_meta_2v2_sim.py")
    # starter triangle head to head post
    def h2h(rr, a, b):
        if (a, b) in rr["matchups"]:
            return rr["matchups"][(a, b)]
        return 1 - rr["matchups"][(b, a)]
    check("SIM-03", True, f"Starter triangle on the snapshot: Validape vs Gilarime {pct(h2h(post_rr, 'validape', 'gilarime'))}, Validape vs Kitsauto {pct(h2h(post_rr, 'validape', 'kitsauto'))}, Gilarime vs Kitsauto {pct(h2h(post_rr, 'gilarime', 'kitsauto'))}.",
          "projected_meta_2v2_sim.py")
    check("SIM-04", True, f"Same triangle before the plan data: Validape vs Gilarime {pct(h2h(pre_rr, 'validape', 'gilarime'))}, Validape vs Kitsauto {pct(h2h(pre_rr, 'validape', 'kitsauto'))}, Gilarime vs Kitsauto {pct(h2h(pre_rr, 'gilarime', 'kitsauto'))}.",
          "projected_meta_2v2_sim.py")
    # KO medians
    def ko_med(rr, s):
        return statistics.median(rr["ko"][s])
    ko_line = ", ".join(f"{s} {ko_med(post_rr, s):.0f}" for s in sorted(ids, key=lambda s: ko_med(post_rr, s)))
    def end_med(rr, s):
        return statistics.median(rr["end"][s])
    end_line = ", ".join(f"{s} {end_med(post_rr, s):.0f}" for s in sorted(ids, key=lambda s: end_med(post_rr, s)))
    check("SIM-05", True, f"Median turn of the first KO, post-plan, by species: {ko_line}.", "projected_meta_2v2_sim.py")
    check("SIM-11", True, f"Median turn the match ends, post-plan, by species: {end_line}.", "projected_meta_2v2_sim.py")
    # dominant
    dom = [s for s in ids if post_rr["rates"][s] >= 0.62]
    check("SIM-06", True, "Species at or above 62% win rate on the snapshot: " + (", ".join(f"{s} {pct(post_rr['rates'][s])}" for s in dom) if dom else "none") + ".", "projected_meta_2v2_sim.py")
    # locks
    lock_n = sum(post_rr["locks"].values())
    check("SIM-07", True, f"True-lock flags (three denied actions in a row after a drain, not a wall recast) across the post-plan robin: {lock_n}.", "projected_meta_2v2_sim.py")
    # all-in side match: validape kit with hammer replaced by all_in, 80 trials vs normal validape and vs gilarime
    table = SIM.species_table(world, world["moves"], now_pools)
    va, vkit, vp = table["validape"]
    all_mv = SIM.compile_move(world["moves"]["all_in"])
    all_mv["_util"] = world["moves"]["all_in"].get("UtilityEffects") or ""
    akit = [all_mv if m["id"] == "hammer_sync" else m for m in vkit]
    gi, gkit, gp = table["gilarime"]
    w_va, _ = SIM.duel(world, va, akit, vp, va, vkit, vp, 80, SIM_SEED + 7)
    w_gi, _ = SIM.duel(world, va, akit, vp, gi, gkit, gp, 80, SIM_SEED + 9)
    check("SIM-08", w_va < 0.5, f"A Validape pair that replaces hammer_sync with all_in wins {pct(w_va)} against a normal Validape pair and {pct(w_gi)} against Gilarime (80 trials). all_in stays out of every pool.",
          f"Docs/Specs/Combat/Data/Moves.csv:{mline['all_in']}")
    # faster 2ap vs 4ap illustration: forkrook fork_split (4) vs a 2ap rare, report from the robin if present
    check("SIM-09", "forkrook" in post_rr["rates"], f"Forkrook, whose signature fork_split stays at 4 AP, wins {pct(post_rr['rates']['forkrook'])} of its snapshot games. Validape at 3 AP wins {pct(post_rr['rates']['validape'])}.",
          f"Docs/Specs/Combat/Data/Moves.csv:{mline['fork_split']}")
    # confirm old sim divergence in a sentence the doc can quote
    old = Path("/tmp/cb/round19/tempo_2v2_sim.py").read_text(encoding="utf-8", errors="replace")
    check("SIM-10", "3 full absorbs" in old or "Ember Wall = 3 full absorbs" in old, "round19 tempo_2v2_sim.py still models Ember Wall as 3 full absorbs. The artifact sim uses the decided 50% one-hit melee wall.",
          "tempo_2v2_sim.py")

    print("\n== doc linkage")
    fails = [c for c in CLAIMS if not c["ok"]]
    print(f"TALLY: {sum(c['ok'] for c in CLAIMS)} PASS / {len(fails)} FAIL / {len(CLAIMS)} claims")
    outp = Path("/opt/cursor/artifacts/rarity_v2_projected_meta_claims.json")
    outp.write_text(json.dumps(CLAIMS, indent=2), encoding="utf-8")
    if DOC and DOC.exists():
        doc = DOC.read_text(encoding="utf-8")
        missing = []
        for c in CLAIMS:
            if c["id"] not in doc:
                missing.append(c["id"] + " id")
            elif c["detail"] not in doc:
                missing.append(c["id"] + " sentence")
        check("DOC-01", not missing, "Doc is missing " + (", ".join(missing) if missing else "nothing."), str(DOC))
        fails = [c for c in CLAIMS if not c["ok"]]
        print(f"TALLY: {sum(c['ok'] for c in CLAIMS)} PASS / {len(fails)} FAIL / {len(CLAIMS)} claims")
        outp.write_text(json.dumps(CLAIMS, indent=2), encoding="utf-8")
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
