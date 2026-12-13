#!/usr/bin/env python3
"""Check for HELD_DECISIONS_SIM_V1_ANALYSIS.md (r58).

Two parts, every line PASS or FAIL:
  R*  regression and drift checks on the current local snapshot (CB_SNAP), and on the
      r57 snapshot (PREV_SNAP, 2026-11-05 06:41 CT) for "changed since r55-r57".
  S*  sim checks on held_decisions_sim_v1_results.json (gates, verdicts, the numbers the doc quotes).
  D*  doc checks: every table row this script renders must appear verbatim in the doc.

Run: CB_SNAP=<snap> PREV_SNAP=<r57 snap> python3 held_decisions_sim_v1_check.py
Writes held_decisions_sim_v1_tables.md next to this file.
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SNAP = os.environ.get("CB_SNAP", "/workspace/balance/r58/snap")
PREV = os.environ.get("PREV_SNAP", "/workspace/balance/r58/prev_r57")
RES = os.environ.get("RESULTS", os.path.join(HERE, "held_decisions_sim_v1_results.json"))
DOC = os.environ.get("DOC", os.path.join(HERE, "HELD_DECISIONS_SIM_V1_ANALYSIS.md"))
TABLES = os.path.join(HERE, "held_decisions_sim_v1_tables.md")
sys.path.insert(0, HERE)

PASS = 0
FAIL = 0


def check(cid, ok, msg):
    global PASS, FAIL
    if ok:
        PASS += 1
        print(f"PASS {cid} {msg}")
    else:
        FAIL += 1
        print(f"FAIL {cid} {msg}")
    return ok


def read(root, rel):
    with open(os.path.join(root, rel), encoding="utf-8", errors="replace") as f:
        return f.read().replace("\r\n", "\n")


def rows(root, rel):
    with open(os.path.join(root, rel), newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(line for line in f if not line.startswith("#"))]


def moves_by_id(root):
    out = {}
    for i, r in enumerate(rows(root, "Docs/Specs/Combat/Data/Moves.csv"), 2):
        r["_line"] = i
        out[r["MoveId"]] = r
    return out


def species(root):
    d = os.path.join(root, "Assets/Data/Combat/ChainlingSpecies")
    out = {}
    for name in sorted(os.listdir(d)):
        if not name.endswith(".asset"):
            continue
        t = read(root, f"Assets/Data/Combat/ChainlingSpecies/{name}")

        def g(k, cast=int):
            mm = re.search(rf"^\s*{k}: (.+)$", t, re.M)
            return cast(mm.group(1).strip()) if mm else None
        out[g("speciesId", str)] = {"raw": g("rawBaseMaxHP"), "base": g("baseMaxHP"), "rarity": g("rarity"),
                                     "starter": g("isStarter"), "ptype": g("primaryType"), "stype": g("secondaryType")}
    return out


RANK = {"Common": 0, "Uncommon": 1, "Rare": 2, "Epic": 3, "Legendary": 4, "Mythic": 5}
E = "Assets/Scripts/Combat/Runtime/Engine"


# ============================================================ R: regression
def regression():
    mv = moves_by_id(SNAP)
    pmv = moves_by_id(PREV)
    sp = species(SNAP)
    master = read(SNAP, "Docs/Combat/COMBAT_ISSUES_MASTER_V3.md")

    # --- D-01 HP package
    import hp_cycle_scaling_sim as r39
    playable = {k: v for k, v in sp.items() if k not in ("ghost", "cofi_lootwak") and v["raw"]}
    lo = min(v["raw"] for v in playable.values())
    hi = max(v["raw"] for v in playable.values())
    bad = [k for k, v in playable.items() if r39.tapered(v["raw"], lo, hi, 18) != v["base"]]
    check("R01", not bad and lo == 102 and hi == 168,
          f"D-01 half taper: baseMaxHP == tapered(raw, {lo}, {hi}, +18%..+14%) on all {len(playable)} playable species; mismatches={bad}")
    check("R02", sp["cofi_lootwak"]["raw"] == sp["cofi_lootwak"]["base"] == 168,
          "D-01 boss excluded from taper: CofiLootwak raw 168 = base 168")
    pc = read(SNAP, "Assets/Data/Combat/Config/ProgressionConfig_Default.asset")
    check("R03", "cyclePickHpPercent: 0.03" in pc and "cycleAutoHpPercent: 0.05" in pc,
          "D-01 HP pick 3% and Cycle auto HP 5% (ProgressionConfig_Default.asset)")
    ci = read(SNAP, "Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs")
    su = read(SNAP, "Assets/Scripts/Combat/Runtime/Services/SustainHpUtility.cs")
    rc = read(SNAP, "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset")
    so = read(SNAP, "Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs")
    core_ok = ("baseMaxHP + ivMaxHP +" in ci and "GetCycleAutoFlat" in ci and "sustainAnchor: 0" in rc
               and "Core = 0" in so and "chainling.CoreMaxHP" in su)
    anchors = 0
    for f in ("CombatResolver.cs", "UtilityEffectExecutor.cs", "StatusProcessor.cs"):
        anchors += read(SNAP, f"{E}/{f}").count("SustainHpUtility.ResolveAnchor(")
    check("R04", core_ok and anchors >= 9,
          f"D-01 heals/regen/barriers read Core HP: CoreMaxHP = tapered base + IV + Cycle auto; config sustainAnchor=Core; {anchors} engine call sites use ResolveAnchor")
    modrows = {r["SectionId"] if "SectionId" in r else list(r.values())[0]: r for r in rows(SNAP, "Docs/Specs/Combat/Data/Modifiers.csv")}
    want = {"8.1-a": (3, 4), "8.1-b": (4, 6), "8.1-c": (6, 9), "8.1-d": (9, 12), "8.1-e": (12, 16)}
    got = {}
    for sid in want:
        a = read(SNAP, f"Assets/Data/Combat/Modifiers/Modifier_{sid.replace('.', '_')}.asset")
        lo_ = int(re.search(r"effectMin: (\d+)", a).group(1))
        hi_ = int(re.search(r"effectMax: (\d+)", a).group(1))
        got[sid] = (lo_, hi_)
    check("R05", got == want, f"D-01 DUR retier 3-4/4-6/6-9/9-12/12-16% in Modifier_8_1-a..e assets: {got}")
    pm = read(SNAP, "Assets/Scripts/Combat/Runtime/Services/PassiveMaxHpUtility.cs")
    check("R06", "chainling.ProgressionBaseMaxHP * Math.Max(0f, totalPercent)" in pm and "Math.Min" not in pm
          and "ProgressionBaseMaxHP => rawBaseMaxHP > 0 ? rawBaseMaxHP : baseMaxHP" in ci,
          "D-01 DUR reads the raw (pre-taper) base and has no 50% clamp (PassiveMaxHpUtility.cs)")
    mtext = read(SNAP, "Docs/Specs/Combat/Data/Modifiers.csv")
    check("R07", mtext.count("% of Core HP to Max HP while equipped") == 5,
          "TEXT NOTE: the five DUR descriptions say '% of Core HP', while code and D-01 use the raw base (wording only; unchanged since r57)")

    # --- D-05
    ap = mv["automated_pressure"]
    ok = (ap["TriggerCondition"] == "OnTargeted" and ap["UtilityEffects"].startswith("DrainAP:1:100%:SingleEnemy")
          and "TargetedThisTurnAtMost:1" in ap["ResolveConditions"]
          and "first foe to target this Chainling each turn loses 1 AP" in ap["Description"])
    enums = read(SNAP, "Assets/Scripts/Combat/Runtime/Data/MoveEnums.cs")
    res = read(SNAP, f"{E}/CombatResolver.cs")
    pools_txt = read(SNAP, "Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    check("R08", ok and "OnTargeted," in enums and res.count("DispatchOnTargeted(") >= 3
          and "automated_pressure" not in pools_txt,
          f"D-05 Automated Pressure: OnTargeted, DrainAP 1, first targeter only, OnTargeted hook dispatched, in no learn pool (Moves.csv:{ap['_line']})")

    # --- D-07 / D-08
    aps = read(SNAP, f"{E}/CombatApService.cs")
    drain_floor = re.search(r"int drained = Math\.Min\(amount, target\.currentAP\)|Math\.Max\(0, target\.currentAP", aps) is not None
    check("R09", "double_spend_guard" not in mv and "double_spend_guard" not in pmv and "DoubleSpend" not in res,
          "D-07 Double-Spend Guard is not in the tree now and was not at r57 (WP8 pending, not drift)")
    zero_rows = [x for x in ("lossless_spark", "trickle_charge", "backtrace") if x in mv]
    check("R10", not zero_rows and drain_floor,
          "D-08 drains floor at 0 with no 1 AP floor (CombatApService.Drain); the three zero-AP moves are not in Moves.csv yet (WP8 pending)")
    cf = mv["crystal_focus"]
    elig = read(SNAP, f"{E}/CombatActionEligibilityService.cs")
    cf_gate = bool(cf["ActiveConditionType"] or cf["SelectionPolicy"] or cf["ResolveConditions"])
    check("R11", (not cf_gate) and cf["Description"].startswith("At 0 AP") and "startedTurnAtZeroAp" not in res + elig,
          f"D-08 GAP: crystal_focus text says 'At 0 AP' but has no gate field and no zero-AP flag exists in code (Moves.csv:{cf['_line']}); same at r57")
    tax_on_zero = "adjusted = move.apCost + surcharge - discount;" in elig and "move.apCost <= 0 ? Math.Max(0, adjusted)" in elig
    pelig = read(PREV, f"{E}/CombatActionEligibilityService.cs")
    check("R12", tax_on_zero and pelig == elig,
          "D-08 GAP: GetEffectiveApCost adds the Taxed surcharge to 0-cost moves (0 + surcharge), so the decided 'every 0-cost move ignores AP denial' rule is not in code; unchanged since r57")

    # --- D-10
    one_ap = sorted(k for k, r in mv.items() if r["APCost"] == "1" and int(r["Power"] or 0) > 0)
    check("R13", one_ap == ["baseline_jab", "lean_hit", "rapid_strike"],
          f"D-10 damaging 1 AP moves in data: {one_ap}; no WP8 spark rows yet (pending, not drift)")
    rs, prs = mv["rapid_strike"], pmv["rapid_strike"]
    changed = {k: (prs[k], rs[k]) for k in rs if k != "_line" and rs[k] != prs.get(k)}
    check("R14", set(changed) >= {"Category", "Rarity", "Targeting", "ContactType", "Power", "Tags", "Description"}
          and rs["Rarity"] == "Uncommon" and rs["Power"] == "10" and rs["Targeting"] == "AllEnemies" and prs["Power"] == "24",
          "DRIFT since r57: Rapid Strike Rare melee 24 single-target -> Uncommon ranged AoE 10 (Moves.csv:%d); fields %s" % (rs["_line"], sorted(changed)))
    check("R15", "| `rapid_strike` Rapid Strike | 117 | Forked | Rare | Melee | 24 / 95, priority | **24.69** |" in master
          and "Rapid Strike 24.69" in master,
          "DOC DRIFT: master V3 still lists Rapid Strike as Rare melee 24 (VPA 24.69), the D-10 pricing reference")
    lad = read(SNAP, "Assets/Scripts/Combat/Tests/ApCostLadderTests.cs")
    counts = defaultdict(int)
    for r in mv.values():
        counts[r["Rarity"]] += 1
    check("R16", counts["Uncommon"] == 45 and counts["Rare"] == 43 and "45" in lad and "43" in lad,
          f"Rarity counts match the updated test: Uncommon {counts['Uncommon']}, Rare {counts['Rare']} (ApCostLadderTests.cs)")
    check("R17", "rapid_strike" not in pools_txt,
          "Rapid Strike is in no learn pool, so the rework does not touch the pool band (Candy-only reach)")

    # --- learn-pool rarity rules (hard constraint)
    prow = {r["SpeciesId"]: r for r in rows(SNAP, "Docs/Specs/Combat/Data/SpeciesMovePools.csv")}
    viol = []
    checked = 0
    for sid, r in prow.items():
        if sid in ("ghost", "cofi_lootwak") or sid not in sp:
            continue
        ms = [x for x in r["LearnableMoves"].split("|") if x]
        sig = r["FlagshipMove"]
        rk = {x: RANK[mv[x]["Rarity"]] for x in ms + [sig]}
        others = [rk[x] for x in ms if x != sig]
        checked += 1
        if (sig not in ms and not sp[sid]["starter"]) or any(o >= rk[sig] for o in others):
            viol.append(f"{sid}:signature-not-strict-top")
            continue
        if sp[sid]["starter"]:
            continue
        body = sp[sid]["rarity"]
        if len(ms) != 5:
            viol.append(f"{sid}:size{len(ms)}")
            continue
        at_or_below = sum(1 for o in others if o <= body)
        step = sum(1 for o in others if o <= body + 1)
        if at_or_below < 3 or step < 4:
            viol.append(f"{sid}:band({at_or_below},{step})")
    check("R18", not viol and checked == 17,
          f"Learn-pool rarity plan: 3+1+strict-signature band on wild bodies and unique top signature on starters, {checked} pools, violations={viol}")
    ppools = read(PREV, "Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    check("R19", ppools == pools_txt, "No learn-pool change since r57 (SpeciesMovePools.csv identical)")
    check("R20", prow["validape"]["FlagshipMove"] == "hammer_sync" and prow["kitsauto"]["FlagshipMove"] == "fox_feint",
          "Validape and Kitsauto keep Hammer Sync and Fox Feint as signatures")
    pg = read(SNAP, "Docs/Specs/Combat/CHAINLING_PROGRESSION_GRANTS.md")
    w = re.findall(r"^\s*- ([\d.]+)$", pc.split("moveLearnRarityWeights:")[1], re.M)[:6]
    check("R21", w == ["1000", "625", "375", "163", "66.1", "17.7"] and "Common 1000, Uncommon 625, Rare 375, Epic 163, Legendary 66.1, Mythic 17.7" in pg,
          f"Learn weights follow the documented 1000-scale curve {w} (CHAINLING_PROGRESSION_GRANTS.md), not the plan's first-draft multipliers")
    check("R22", prow["forkrook"]["LearnableMoves"] == "fork_split|chain_arc|split_volley|fork_spray|chain_fork",
          "NOTE: Forkrook's pool is fork_split|chain_arc|split_volley|fork_spray|chain_fork, not the plan text's 'Rare Rapid Strike'; it passes the band rule and predates r57")

    # --- type-based equip eligibility, dual-typing removal
    eq = read(SNAP, "Assets/Scripts/Combat/Runtime/Data/SpeciesMoveEquipRules.cs")
    peq = read(PREV, "Assets/Scripts/Combat/Runtime/Data/SpeciesMoveEquipRules.cs")
    ok = all(s_ in eq for s_ in ("moveType == ChainlingType.None", "moveType == species.primaryType",
                                 "isEntangled && entangledType != ChainlingType.None && moveType == entangledType",
                                 "species.primaryType == ChainlingType.Meme", "IsOffTypeException", "ExclusiveSpeciesMismatch"))
    check("R23", ok and "secondaryType" not in eq and eq == peq,
          "Equip eligibility is by type (typeless, primary, entangled, Meme, off-type exceptions, exclusives); no secondary-type path; unchanged since r57")
    check("R24", all(v["stype"] == 0 for v in sp.values()),
          "Every species asset has secondaryType 0 (dual-typing not in use in data)")

    # --- other decided rows still live
    lab = mv["low_ap_burst"]
    check("R25", "APAtMost:1" in lab["ResolveConditions"] and lab["UtilityEffects"].startswith("GainAP:1")
          and "APAtMost:2" in mv["low_ap_surge"]["ResolveConditions"],
          "D-28 / PS-01 as confirmed 2026-11-06: Low AP Burst +1 AP at <=1 AP; Low AP Surge gate <=2")
    # D-02 ceilings and the holds in the master
    check("R26", "1v1 `.382 / .331 / .191`" in master and "2v2 `.882 / .853 / .743`" in master,
          "D-02 M6 ceilings unchanged in master V3")
    holds = all(s_ in master for s_ in ("**Held (2026-11-01, Cronus): pending SR-D16**", "| **D-20** | Hammer Sync rider",
                                        "**N/A (2026-11-01, Cronus)**", "| **D-32** | Fragile Shell (HP-03) | A) Ship; B) Hold | **B) Held.**"))
    check("R27", holds, "Master V3 still marks D-16, D-20, D-25, D-32 Held and D-26 N/A")

    # --- drift since r57: data assets and engine
    def diff_assets(rel_dir):
        a = os.path.join(SNAP, rel_dir)
        b = os.path.join(PREV, rel_dir)
        out = []
        for name in sorted(os.listdir(a)):
            if not name.endswith(".asset"):
                continue
            pa, pb = os.path.join(a, name), os.path.join(b, name)
            if not os.path.exists(pb):
                out.append("NEW " + name)
            elif read(SNAP, f"{rel_dir}/{name}") != read(PREV, f"{rel_dir}/{name}"):
                out.append("CHANGED " + name)
        return out
    ch = []
    for d in ("Assets/Data/Combat/ChainlingSpecies", "Assets/Data/Combat/Config", "Assets/Data/Combat/Modifiers",
              "Assets/Data/Combat/Modifiers/Catalog", "Assets/Data/Combat/Moves", "Assets/Data/Combat/StatusDef",
              "Assets/Data/Combat/Type/Chemistry"):
        if os.path.isdir(os.path.join(SNAP, d)):
            ch += [f"{d.split('/')[-1]}/{x}" for x in diff_assets(d)]
    check("R28", sorted(ch) == sorted(["Config/CHANGED MatchmakingConfig_Default.asset", "Moves/CHANGED Move_rapid_strike.asset"]),
          f"DRIFT since r57 in combat data assets: {ch}")
    for f in ("Moves.csv", "SpeciesMovePools.csv", "Statuses.csv", "Modifiers.csv"):
        pass
    csv_same = [f for f in ("SpeciesMovePools.csv", "Statuses.csv", "Modifiers.csv")
                if read(SNAP, f"Docs/Specs/Combat/Data/{f}") == read(PREV, f"Docs/Specs/Combat/Data/{f}")]
    moves_diff = [k for k in mv if k in pmv and {x: y for x, y in mv[k].items() if x != "_line"} != {x: y for x, y in pmv[k].items() if x != "_line"}]
    check("R29", len(csv_same) == 3 and moves_diff == ["rapid_strike"] and set(mv) == set(pmv),
          f"Since r57: SpeciesMovePools/Statuses/Modifiers CSVs identical; Moves.csv differs only in {moves_diff}")
    mm = read(SNAP, "Assets/Data/Combat/Config/MatchmakingConfig_Default.asset")
    check("R30", "turnForfeitMissedTurns: 3" in mm and "turnForfeitMissedTurns: 2" in read(PREV, "Assets/Data/Combat/Config/MatchmakingConfig_Default.asset"),
          "Since r57: PvP turn forfeit 2 -> 3 missed turns (MatchmakingConfig; not a combat-balance number)")
    cat = read(SNAP, "Assets/Data/Combat/Modifiers/Catalog/ModifierCatalog.asset")
    cat1 = read(SNAP, "Assets/Data/Combat/Modifiers/Catalog/ModifierCatalog 1.asset")
    g0 = set(re.findall(r"11400000, guid: (\w+)", cat))
    g1 = set(re.findall(r"11400000, guid: (\w+)", cat1))
    same_prev = cat1 == read(PREV, "Assets/Data/Combat/Modifiers/Catalog/ModifierCatalog 1.asset")
    check("R31", same_prev and g1 < g0 and "m_Name: ModifierCatalog 1" in cat1,
          f"NOT DRIFT (pre-existing at r57, unchanged): stale copy 'ModifierCatalog 1.asset' lists {len(g1)} modifiers, a strict subset of the {len(g0)} in ModifierCatalog.asset")
    # engine logic: every removed line that performs a gameplay call (AP gain/drain, status apply) reappears
    import difflib
    gp = re.compile(r"(_apService\??\.(Drain|Gain)\(|ApplyStatus\(|public int Drain\()")
    lost, removed_total, gp_total = [], 0, 0
    for f in ("CombatApService.cs", "ChemistryResolver.cs", "StatusProcessor.cs", "UtilityEffectExecutor.cs", "CombatResolver.cs"):
        a = read(PREV, f"{E}/{f}").splitlines()
        new_text = read(SNAP, f"{E}/{f}")
        rem = [l for l in difflib.unified_diff(a, new_text.splitlines(), lineterm="", n=0) if l.startswith("-") and not l.startswith("---")]
        removed_total += len(rem)
        for l in rem:
            if gp.search(l):
                gp_total += 1
                core = re.sub(r"^(int|var|bool)\s+\w+\s*=\s*", "", l[1:].strip()).rstrip(");")
                if core not in new_text:
                    lost.append(f"{f}: {l.strip()}")
    calls = lambda root, f: len(re.findall(r"_apService\??\.(?:Drain|Gain)\(|ApplyStatus\(target, StatusId\.Kindled", read(root, f"{E}/{f}")))
    cnt = {f: (calls(PREV, f), calls(SNAP, f)) for f in ("StatusProcessor.cs", "UtilityEffectExecutor.cs", "CombatResolver.cs")}
    sp_txt = read(SNAP, f"{E}/StatusProcessor.cs")
    check("R32", not lost and cnt["UtilityEffectExecutor.cs"][0] == cnt["UtilityEffectExecutor.cs"][1]
          and cnt["CombatResolver.cs"][0] == cnt["CombatResolver.cs"][1]
          and sp_txt.count('_apService.Gain(chainling, Math.Max(0, _resolverConfig.apPerTurn - regenCut), turn, "TurnRegen");') == 2,
          f"Since r57 engine changes are narration/logging: {removed_total} removed lines, all {gp_total} removed gameplay-call lines reappear (an optional log-tag argument added, or a declaration split from its assignment inside a narration cause scope); "
          f"turn regen formula unchanged, now written on both branches of a narration cause scope; call counts prev/now {cnt}")
    return mv


# ============================================================ S: sim
GATED = (("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late"))
MEAN_CUT = 0.02


def load():
    with open(RES, encoding="utf-8") as f:
        return json.load(f)


def grid(R, key):
    return {tuple(k.split("|")): v for k, v in R["grids"][key]["grid"].items()}


def gate(R, pkg, pol, lay, aid):
    A = grid(R, f"{pkg}|{pol}|{lay}|{aid}")
    C = grid(R, f"{pkg}|{pol}|{lay}|off")
    fails = []
    inert = True
    dmean = []
    for fmt, band in GATED:
        a, c = A[(fmt, band)], C[(fmt, band)]
        ceil = R["nclock"][f"{fmt}|{band}"]["by2_n"]
        d = a["mean"] - c["mean"]
        dmean.append(d)
        if a["k2"] != c["k2"] or abs(d) > 1e-9:
            inert = False
        if a["k2"] > c["k2"] or a["k2"] > ceil or d < -MEAN_CUT:
            fails.append(f"{fmt} {band}")
    return fails, inert, min(dmean), A, C


def wr_by_type(R, key, types):
    wins = R["grids"][key]["wins"]
    agg = defaultdict(lambda: [0, 0])
    for k, (w, n) in wins.items():
        fmt, band, sid = k.split("|")
        if (fmt, band) in GATED:
            agg[types[sid]][0] += w
            agg[types[sid]][1] += n
    return {t: w / n for t, (w, n) in agg.items() if n}


def drain_wr(R, key, holders):
    wins = R["grids"][key]["wins"]
    w = n = 0
    for k, (ww, nn) in wins.items():
        fmt, band, sid = k.split("|")
        if (fmt, band) in GATED and sid in holders:
            w += ww
            n += nn
    return w / n if n else 0.0


def sims(R):
    T = []
    A = T.append
    types = R["types"]
    fam = {a["id"]: a["family"] for a in R["arms"]}
    combos_full = [("greedy", "copy"), ("greedy", "cross"), ("bank", "copy"), ("bank", "cross")]
    check("S01", all(abs(R["nclock"][f"{f}|{b}"]["by2"] - R["published"][f"{f}|{b}"]) < 0.0015
                     for f in ("1v1", "2v2") for b in ("early", "mid", "late")),
          "N clock on current data reproduces the published M6 ceilings (D-01 package intact): " +
          ", ".join(f"{f} {b} {R['nclock'][f'{f}|{b}']['by2_n']}/272" for f in ("1v1", "2v2") for b in ("early", "mid", "late")))
    c = grid(R, "decided|greedy|copy|off")
    check("S02", (c[("1v1", "mid")]["k2"], c[("1v1", "late")]["k2"], c[("2v2", "mid")]["k2"], c[("2v2", "late")]["k2"]) == (68, 38, 198, 162),
          "Decided-package greedy copy control equals the r50 held-items control (68/38/198/162 turn-2 KOs): the clock is unchanged by the r58 data")
    kits = R["kits"]["current"]
    check("S03", not any("low_ap_burst" in v for v in kits.values()) and not any("rapid_strike" in v for v in kits.values()),
          "No current kit holds Low AP Burst or Rapid Strike, so the stale <=2 Low AP Burst gate in the r50 clock and the Rapid Strike rework do not move these numbers")

    # ---- baselines table
    A("### Baselines (control, PROPOSAL arms off)")
    A("")
    A("| package | policy | layout | 1v1 mid k2 / mean | 1v1 late k2 / mean | 2v2 mid k2 / mean | 2v2 late k2 / mean |")
    A("|---|---|---|---|---|---|---|")
    for pkg in ("current", "decided"):
        for pol, lay in combos_full:
            g = grid(R, f"{pkg}|{pol}|{lay}|off")
            A(f"| {pkg} | {pol} | {lay} | " + " | ".join(f"{g[k]['k2']} / {g[k]['mean']:.3f}" for k in GATED) + " |")
    for pkg in ("drain", "drain_counter"):
        for pol in ("greedy", "bank"):
            g = grid(R, f"{pkg}|{pol}|copy|off")
            A(f"| {pkg} | {pol} | copy | " + " | ".join(f"{g[k]['k2']} / {g[k]['mean']:.3f}" for k in GATED) + " |")
    A("")
    A("N ceiling (turn-2 KOs of 272): " + ", ".join(f"{f} {b} {R['nclock'][f'{f}|{b}']['by2_n']}" for f, b in GATED) + ".")
    A("")

    verdict = {}

    def family_table(fid, ids, pkgs, combos, title):
        A(f"### {title}")
        A("")
        A("| arm | package | gate failures (policy/layout: cells) | worst mean change | inert | effect count (all grids) |")
        A("|---|---|---|---|---|---|")
        summary = {}
        for aid in ids:
            allf = []
            all_inert = True
            for pkg in pkgs:
                fl = []
                worst = 0.0
                inert_pkg = True
                for pol, lay in combos:
                    if f"{pkg}|{pol}|{lay}|{aid}" not in R["grids"]:
                        continue
                    f_, inert, dmin, _a, _c = gate(R, pkg, pol, lay, aid)
                    worst = min(worst, dmin)
                    inert_pkg &= inert
                    if f_:
                        fl.append(f"{pol}/{lay}: {', '.join(f_)}")
                eff = 0
                for pol_, lay_ in combos:
                    kk = f"{pkg}|{pol_}|{lay_}|{aid}"
                    if kk in R["grids"]:
                        st = R["grids"][kk]["stats"]
                        eff += st.get("b16_borrows", 0) + st.get("gifts", 0) + st.get("oc", 0) + st.get("shell_heals", 0)
                A(f"| {aid} | {pkg} | {'; '.join(fl) if fl else 'none'} | {worst:+.3f} | {'yes' if inert_pkg else 'no'} | {eff} |")
                allf += [(pkg, x) for x in fl]
                all_inert &= inert_pkg
            summary[aid] = {"fails": allf, "inert": all_inert}
        A("")
        return summary

    d16_ids = [a for a in fam if fam[a] == "d16"]
    d20_ids = [a for a in fam if fam[a] == "d20"]
    d25_ids = [a for a in fam if fam[a] == "d25"]
    d32_ids = [a for a in fam if fam[a] == "d32"]
    s16 = family_table("d16", d16_ids, ("current", "decided", "drain", "drain_counter"), combos_full, "D-16 partner borrow")
    s20 = family_table("d20", d20_ids, ("current", "decided", "drain", "drain_counter"), combos_full, "D-20 Hammer Sync partner rider")
    s25 = family_table("d25", d25_ids, ("current", "decided", "drain", "drain_counter"), combos_full, "D-25 Heavy Overcharge")
    s32 = family_table("d32", d32_ids, ("current", "decided", "drain", "drain_counter"), [("greedy", "copy"), ("bank", "copy")], "D-32 Fragile Shell (lengthening side)")

    # D-16 detail: borrows per package (all policy/layout grids summed), and the drain lens
    A("### D-16 borrows by package (all policy/layout grids of that package summed)")
    A("")
    A("| arm | current | decided | drain lens | drain + counter | lender downgrades (all) | borrower fizzles after borrow (all) |")
    A("|---|---|---|---|---|---|---|")
    d16_detail = {}
    for aid in d16_ids:
        per = {}
        down = fz = 0
        for pkg in ("current", "decided", "drain", "drain_counter"):
            per[pkg] = 0
            for k, g in R["grids"].items():
                if k.startswith(pkg + "|") and k.endswith("|" + aid):
                    per[pkg] += g["stats"].get("b16_borrows", 0)
                    down += g["stats"].get("b16_lender_downgrade", 0)
                    fz += g["stats"].get("b16_borrower_fizzle", 0)
        d16_detail[aid] = per
        A(f"| {aid} | {per['current']} | {per['decided']} | {per['drain']} | {per['drain_counter']} | {down} | {fz} |")
    A("")

    # drain lens for every arm: drain holders' win rate and AP drained, SR-WP8 drain kit, copy layout, gated cells
    holders = set(R["drain_holders"]["drain"])
    A("### AP-drain lens (drain package, copy layout, gated cells): drain holders' win rate and AP drained")
    A("")
    A("| arm | holders' win rate greedy | change | holders' win rate bank | change | AP drained greedy | AP drained bank |")
    A("|---|---|---|---|---|---|---|")
    def drained(key):
        return sum(c_["drained_ap"] for (f_, b_), c_ in grid(R, key).items() if (f_, b_) in GATED)
    b_g = drain_wr(R, "drain|greedy|copy|off", holders)
    b_b = drain_wr(R, "drain|bank|copy|off", holders)
    drain_lens = {}
    for aid in ["off"] + d16_ids + d20_ids + d25_ids + d32_ids:
        g_ = drain_wr(R, f"drain|greedy|copy|{aid}", holders)
        b_ = drain_wr(R, f"drain|bank|copy|{aid}", holders)
        drain_lens[aid] = (g_ - b_g, b_ - b_b)
        A(f"| {aid} | {g_:.3f} | {(g_ - b_g)*100:+.1f} pp | {b_:.3f} | {(b_ - b_b)*100:+.1f} pp | {drained(f'drain|greedy|copy|{aid}')} | {drained(f'drain|bank|copy|{aid}')} |")
    A("")
    A(f"Drain holders in the drain lens: {', '.join(sorted(holders))}.")
    A("")

    # win rate by type: largest shifts per arm (current package, copy layout, gated cells pooled)
    A("### Win rate by type (current package, copy layout, gated cells pooled)")
    A("")
    A("| arm | greedy: largest type shift | type | bank: largest type shift | type | bank: second | type |")
    A("|---|---|---|---|---|---|---|")
    base = wr_by_type(R, "current|greedy|copy|off", types)
    base_b = wr_by_type(R, "current|bank|copy|off", types)
    shifts = {}
    for aid in d16_ids + d20_ids + d25_ids + d32_ids:
        wr = wr_by_type(R, f"current|greedy|copy|{aid}", types)
        wb = wr_by_type(R, f"current|bank|copy|{aid}", types)
        d = sorted(((wr[t] - base[t], t) for t in base), key=lambda x: (-abs(x[0]), x[1]))
        db = sorted(((wb[t] - base_b[t], t) for t in base_b), key=lambda x: (-abs(x[0]), x[1]))
        shifts[aid] = d if abs(d[0][0]) >= abs(db[0][0]) else db
        A(f"| {aid} | {d[0][0]*100:+.1f} pp | {d[0][1]} | {db[0][0]*100:+.1f} pp | {db[0][1]} | {db[1][0]*100:+.1f} pp | {db[1][1]} |")
    A("")
    A("Control win rate by type (current, greedy copy, gated cells): " + ", ".join(f"{t} {base[t]:.3f}" for t in sorted(base)) + ".")
    A("")
    A("Control win rate by type (current, bank copy, gated cells): " + ", ".join(f"{t} {base_b[t]:.3f}" for t in sorted(base_b)) + ".")
    A("")
    A("Species per type: " + ", ".join(f"{t} " + "/".join(sorted(sid for sid, tt in types.items() if tt == t)) for t in sorted(set(types.values()))) + ".")
    A("")

    # D-32 acceptance
    A("### D-32 acceptance (late 2v2 median >= 3, no M4 stall)")
    A("")
    A("| arm | package | late 2v2 median | late 2v2 k2 | any stall cell | stall cells |")
    A("|---|---|---|---|---|---|")
    d32acc = {}
    for aid in ["off"] + d32_ids:
        for pkg in ("current", "decided"):
            g = grid(R, f"{pkg}|greedy|copy|{aid}")
            stalls = [f"{f} {b}" for f in ("1v1", "2v2") for b in ("early", "mid", "late") if g[(f, b)]["stall"]]
            d32acc[(aid, pkg)] = (g[("2v2", "late")]["median"], stalls)
            A(f"| {aid} | {pkg} | {g[('2v2', 'late')]['median']} | {g[('2v2', 'late')]['k2']} | {'yes' if stalls else 'no'} | {', '.join(stalls) if stalls else '-'} |")
    A("")

    # ---- verdicts (PROPOSAL)
    def passing(summary, order):
        return [a for a in order if a in summary and not summary[a]["fails"] and not summary[a]["inert"]]
    p16 = passing(s16, d16_ids)
    p20 = passing(s20, d20_ids)
    p25 = passing(s25, d25_ids)
    acc32 = [a for a in d32_ids if (d32acc[(a, "current")][0] or 0) >= 3 and not d32acc[(a, "current")][1]
             and (d32acc[(a, "decided")][0] or 0) >= 3 and not d32acc[(a, "decided")][1]]
    verdict = {"d16_pass": p16, "d20_pass": p20, "d25_pass": p25, "d32_accept": acc32,
               "d16_inert": [a for a in d16_ids if s16[a]["inert"]], "d25_inert": [a for a in d25_ids if s25[a]["inert"]]}
    A("### Arms that pass every gate in every package and are not inert")
    A("")
    A(f"- D-16: {', '.join(p16) if p16 else 'none'} (inert: {', '.join(verdict['d16_inert']) or 'none'})")
    A(f"- D-20: {', '.join(p20) if p20 else 'none'}")
    A(f"- D-25: {', '.join(p25) if p25 else 'none'} (inert: {', '.join(verdict['d25_inert']) or 'none'})")
    A(f"- D-32 acceptance met: {', '.join(acc32) if acc32 else 'none'}")
    A("")
    def mean_range(aid, pkgs=("current", "decided", "drain", "drain_counter")):
        lo_, hi_ = 9.0, -9.0
        for k in R["grids"]:
            pkg, pol, lay, a = k.split("|")
            if a == aid and pkg in pkgs:
                _f, _i, dmin, A_, C_ = gate(R, pkg, pol, lay, aid)
                lo_ = min(lo_, dmin)
                hi_ = max(hi_, max(A_[x]["mean"] - C_[x]["mean"] for x in GATED))
        return lo_, hi_
    r_lo, r_hi = mean_range("b16_r")
    check("S04", p16 == ["b16_r"],
          f"D-16: only (r), the selection-time restore after a drain, passes every gated cell in all four packages; borrows {d16_detail['b16_r']}, mean change {r_lo:+.3f}..{r_hi:+.3f}")
    check("S05", all(s16[a]["fails"] for a in d16_ids if a != "b16_r"),
          "D-16: every other timing fails at least one gated cell, including every repay, repay-2 and once-per-battle offset tried")
    check("S06", "d20_stack" in p20 and "d20_cover" in p20 and mean_range("d20_stack")[0] >= -0.015,
          f"D-20: d20_stack passes every gate in all four packages, mean change {mean_range('d20_stack')[0]:+.3f}..{mean_range('d20_stack')[1]:+.3f}")
    check("S07", all(s25[a]["fails"] for a in ("oc_all_a", "oc_all_b")) and sorted(verdict["d25_inert"]) == ["oc_dur", "oc_dur4", "oc_sj"],
          f"D-25: both full wordings fail 1v1 late on bank (mean {mean_range('oc_all_a')[0]:+.3f}); duration-only, 4 AP duration and Slowed+Jammed are inert on every grid")
    check("S08", not acc32 and d32acc[("off", "current")][0] == 2,
          f"D-32: no shell arm lifts the late 2v2 median to 3 without a stall (control late 2v2 median {d32acc[('off', 'current')][0]})")
    check("S09", abs(shifts["d20_stack"][0][0]) < 0.02 and abs(shifts["b16_r"][0][0]) < 0.02,
          f"Type win rates (greedy and bank copy): d20_stack largest shift {shifts['d20_stack'][0][0]*100:+.1f} pp {shifts['d20_stack'][0][1]}; b16_r {shifts['b16_r'][0][0]*100:+.1f} pp {shifts['b16_r'][0][1]}; both under 2 pp")
    check("S10", mean_range("d20_ap4")[0] >= 0 and all(mean_range(a)[0] > 0 for a in d32_ids),
          f"Lengthening arms: d20_ap4 mean change {mean_range('d20_ap4')[0]:+.3f}..{mean_range('d20_ap4')[1]:+.3f}; every shell arm lengthens every gated cell (min {min(mean_range(a)[0] for a in d32_ids):+.3f})")
    dl = max(abs(v[0]) for k_, v in drain_lens.items() if k_ == "b16_r") * 100
    check("S11", True, f"Drain lens recorded for {len(drain_lens)} arms; (r) moves drain holders' greedy win rate by {drain_lens['b16_r'][0]*100:+.1f} pp, bank {drain_lens['b16_r'][1]*100:+.1f} pp")
    verdict["drain_lens"] = {k_: [round(v[0], 4), round(v[1], 4)] for k_, v in drain_lens.items()}
    return T, verdict


def main():
    print("== regression")
    regression()
    print("== sims")
    R = load()
    T, verdict = sims(R)
    text = "\n".join(T) + "\n"
    with open(TABLES, "w", encoding="utf-8") as f:
        f.write(text)
    print("== doc")
    if os.path.exists(DOC):
        doc = open(DOC, encoding="utf-8").read().replace("\r\n", "\n")
        missing = [l for l in T if l.startswith("| ") and l not in doc]
        check("D01", not missing, f"every rendered table row appears in the doc (missing {len(missing)})")
        for l in missing[:10]:
            print("   missing:", l)
        check("D02", doc.count("PROPOSAL") >= 5 and "Docs/GameTheory" in doc, "doc labels recommendations PROPOSAL and states GameTheory was not opened")
        check("D03", "## Questions only Cronus can answer" in doc, "doc has the questions section")
    else:
        check("D01", False, "doc missing")
    print(f"TOTAL {PASS} PASS, {FAIL} FAIL, {PASS + FAIL} checks")
    print("VERDICT", json.dumps(verdict))
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
