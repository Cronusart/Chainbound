#!/usr/bin/env python3
"""Re-verify current type-chart and chemistry facts against the combat snapshot.

Every claim is PASS or FAIL with a file:line or CSV row. Does not read
Docs/GameTheory. Does not edit the repo. The sim reads the JSON this writes.
"""
from __future__ import annotations

import csv
import json
import os
import re
from collections import Counter

SNAP = os.environ.get("CB_SNAPSHOT", os.environ.get("CB_SNAP", "/tmp/chainbound_snap"))
OUT = os.environ.get("CB_OUT", "/opt/cursor/artifacts")

TYPES = {
    0: "None", 1: "Node", 2: "Gas", 3: "Block", 4: "Encrypted", 5: "Burned",
    6: "Frozen", 7: "Forked", 8: "Mined", 9: "Staked", 10: "Compressed",
    11: "Bot", 12: "Glitched", 13: "Shard", 14: "Meme",
}
SIG_EXPECT = {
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
DUR_EXPECT = {"a": (3, 4), "b": (4, 6), "c": (6, 9), "d": (9, 12), "e": (12, 16)}
WP8_ABSENT = [
    "packed_shot", "ember_flick", "splinter_shot", "stake_tap", "quick_shot",
    "twin_tap", "core_drill", "double_spend_guard", "keepalive", "lossless_spark",
    "trickle_charge", "backtrace",
]


def read(rel):
    path = os.path.join(SNAP, rel)
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def find_line(text, needle):
    idx = text.find(needle)
    if idx < 0:
        return None
    return 1 + text[:idx].count("\n")


def where(rel, line, extra=""):
    if line is None:
        return rel
    return f"{rel}:{line}" + (f" {extra}" if extra else "")


class Claims:
    def __init__(self):
        self.rows = []

    def add(self, cid, ok, loc, detail):
        self.rows.append({"id": cid, "ok": bool(ok), "where": loc, "detail": detail})

    def tally(self):
        n = len(self.rows)
        p = sum(1 for r in self.rows if r["ok"])
        return {"pass": p, "fail": n - p, "checked": n}


def parse_matrix(text):
    cells = []
    blocks = re.split(r"\n  - attackerType: ", text)[1:]
    for b in blocks:
        atk = int(re.search(r"^(\d+)", b).group(1))
        dfn = int(re.search(r"defenderType: (\d+)", b).group(1))
        sid = int(re.search(r"statusId: (\d+)", b).group(1))
        cells.append((atk, dfn, sid))
    return cells


def parse_signature(text):
    out = {}
    for m in re.finditer(
        r"case ChainlingType\.(\w+): output = Output\(StatusId\.(\w+), ChemistryRecipient\.(\w+), (\d+)\); return true;",
        text,
    ):
        out[m.group(1)] = (m.group(2), m.group(3), int(m.group(4)))
    return out


def parse_species():
    folder = os.path.join(SNAP, "Assets/Data/Combat/ChainlingSpecies")
    species = {}
    for name in os.listdir(folder):
        if not name.endswith(".asset"):
            continue
        text = open(os.path.join(folder, name), encoding="utf-8").read()
        if "speciesId:" not in text or "baseMaxHP:" not in text:
            continue

        def grab(key, default=None, cast=str):
            m = re.search(rf"^\s*{key}: (.+)$", text, re.M)
            if not m:
                return default
            return cast(m.group(1).strip())

        sid = grab("speciesId")
        species[sid] = {
            "file": f"Assets/Data/Combat/ChainlingSpecies/{name}",
            "name": grab("displayName", sid),
            "primary": grab("primaryType", 0, int),
            "secondary": grab("secondaryType", 0, int),
            "hp": grab("baseMaxHP", 0, int),
            "raw": grab("rawBaseMaxHP", 0, int),
            "matk": grab("baseMeleeAtk", 0, int),
            "mdef": grab("baseMeleeDef", 0, int),
            "ratk": grab("baseRangedAtk", 0, int),
            "rdef": grab("baseRangedDef", 0, int),
            "spd": grab("baseSpeed", 0, int),
        }
    return species


def half_taper_hp(raw, lo, hi):
    pos = 0.0 if hi == lo else (raw - lo) / (hi - lo)
    taper = 0.18 + (0.14 - 0.18) * pos
    return round(raw * (1.0 + taper))


def chart_rows(cells):
    adv = {(a, d) for a, d, _ in cells}
    rows = []
    for tid in range(1, 15):
        name = TYPES[tid]
        beats = [TYPES[d] for a, d, _ in cells if a == tid]
        weak = [TYPES[a] for a, d, _ in cells if d == tid and (tid, a) not in adv]
        off = []
        taken = []
        for other in range(1, 15):
            if (tid, other) in adv:
                off.append(1.2)
            elif (other, tid) in adv:
                off.append(0.8)
            else:
                off.append(1.0)
            if (other, tid) in adv:
                taken.append(1.2)
            elif (tid, other) in adv:
                taken.append(0.8)
            else:
                taken.append(1.0)
        rows.append({
            "type": name,
            "beats": beats,
            "weak": weak,
            "net": len(beats) - len(weak),
            "off_avg": sum(off) / len(off),
            "taken_avg": sum(taken) / len(taken),
            "signature": SIG_EXPECT.get(name),
        })
    return rows


def run_checks():
    C = Claims()
    facts = {}

    matrix_rel = "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset"
    matrix = read(matrix_rel)
    cells = parse_matrix(matrix)
    facts["cell_count"] = len(cells)
    C.add("C4-MATRIX-57", len(cells) == 57, matrix_rel, f"{len(cells)} advantage cells")

    meme_cells = [c for c in cells if c[0] == 14 or c[1] == 14]
    C.add("C4-NO-MEME", not meme_cells, matrix_rel, f"meme cells {len(meme_cells)}")
    self_cells = [c for c in cells if c[0] == c[1]]
    C.add("C4-NO-SELF", not self_cells, matrix_rel, f"self cells {len(self_cells)}")
    keys = [(a, d) for a, d, _ in cells]
    mutual = [k for k in keys if (k[1], k[0]) in keys]
    C.add("C4-NO-MUTUAL", not mutual, matrix_rel, f"mutual pairs {len(mutual)}")

    status_counts = Counter(sid for _, _, sid in cells)
    facts["asset_status_counts"] = {str(k): v for k, v in sorted(status_counts.items())}
    backlash = status_counts.get(118, 0)
    C.add("C4-ASSET-BACKLASH", backlash == 2, matrix_rel, f"BacklashType cells {backlash}")

    so_rel = "Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs"
    so = read(so_rel)
    sig = parse_signature(so)
    facts["signature"] = {k: list(v) for k, v in sig.items()}
    sig_ok = sig == SIG_EXPECT and "Meme" not in sig
    sig_line = find_line(so, "case ChainlingType.Bot:")
    C.add("C4-SIG-TABLE", sig_ok, where(so_rel, sig_line), f"parsed {len(sig)} attacker signatures")
    C.add("C4-SIG-BOT", sig.get("Bot") == ("Drained", "Defender", 1), where(so_rel, sig_line),
          f"Bot -> {sig.get('Bot')}")
    sig_fn = so[so.find("public static bool TryGetSignature"):so.find("private static ChemistryOutput Output")]
    meme_false = "default:" in sig_fn and "return false;" in sig_fn
    C.add("C4-MEME-NO-SIG", meme_false and "Meme" not in sig,
          where(so_rel, find_line(sig_fn, "output = default;") and find_line(so, "output = default;")),
          "Meme and unknown types return false")

    uses_sig = "SignatureChemistryRules.TryGetSignature(attacker, out output);" in so
    ignores = "otherwise not read" in so
    C.add("C4-LIVE-IS-SIGNATURE", uses_sig and ignores,
          where(so_rel, find_line(so, "SignatureChemistryRules.TryGetSignature(attacker, out output);")),
          "advantage cells apply the attacker signature; authored status is not the output")
    retired_line = find_line(so, "cell.statusId == StatusId.BacklashType")
    C.add("C4-BACKLASH-RETIRED", retired_line is not None and "ChemistryRuleException.Retired" in so,
          where(so_rel, retired_line), "Backlash keeps the advantage and applies nothing")

    cfg_rel = "Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs"
    cfg = read(cfg_rel)
    mode_field = "chemistryOutputMode" in cfg
    C.add("C4-NO-MODE-FIELD", not mode_field, cfg_rel,
          "chemistryOutputMode field is gone; there is no Legacy switch left on the config")
    marks_line = find_line(cfg, "public bool enableChainMarks = false;")
    stab_line = find_line(cfg, "public bool enableStab = false;")
    C.add("C4-MARKS-DEFAULT", marks_line is not None, where(cfg_rel, marks_line), "enableChainMarks defaults false")
    C.add("C4-STAB-DEFAULT", stab_line is not None, where(cfg_rel, stab_line), "enableStab defaults false")

    asset_rel = "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset"
    asset = read(asset_rel)
    C.add("C4-FACTORS", "chemistryAdvantageFactor: 1.2" in asset and "chemistryDisadvantageFactor: 0.8" in asset,
          where(asset_rel, find_line(asset, "chemistryAdvantageFactor: 1.2")), "advantage 1.2, resist 0.8")
    C.add("C4-STAB-OFF", "enableStab: 0" in asset, where(asset_rel, find_line(asset, "enableStab: 0")), "saved stab off")
    C.add("C4-MARKS-OFF", "enableChainMarks: 0" in asset, where(asset_rel, find_line(asset, "enableChainMarks: 0")),
          "saved chain marks off")
    C.add("C4-SPLINTER-BOTH",
          "splinterDamageMultiplier: 0.65" in asset and "splinterSingleTargetDamageMultiplier: 1.15" in asset,
          where(asset_rel, find_line(asset, "splinterSingleTargetDamageMultiplier: 1.15")),
          "asset still stores 0.65 and the live focus 1.15")

    dmg_rel = "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs"
    dmg = read(dmg_rel)
    inherit_line = find_line(dmg, "return attacker.primaryType;")
    fn_start = dmg.find("public static ChainlingType ResolveAttackType(\n")
    fn = dmg[fn_start:fn_start + 700]
    inherits = "if (move.baseType != ChainlingType.None)" in fn and "return attacker.primaryType;" in fn
    C.add("C4-INHERIT", inherits, where(dmg_rel, inherit_line),
          "a typeless move resolves as the attacker's primary type")
    exposed_line = find_line(dmg, "markId == StatusId.Exposed")
    C.add("C4-EXPOSED-BODY", exposed_line is not None, where(dmg_rel, exposed_line),
          "Exposed shares the x1.15 taken-damage body")

    res_rel = "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs"
    res = read(res_rel)
    chem_line = find_line(res, "ChemistryResult chemResult = _chemistry.Resolve(")
    dmg_call = find_line(res, "int damage = DamageCalculator.CalculateDamageDetailed(")
    mod_line = find_line(res, "DamageModifierContext modifierContext = BuildDamageModifierContext(")
    mit_line = find_line(res, "ApplyDefensivePassiveMitigation(hitModifierContext, target, move, state.currentTurn);")
    eot_line = find_line(res, "ProcessEndOfTurnForTeam(state.team0, state.currentTurn, turnTicks);")
    action_line = find_line(res, "one action per active slot")
    order_ok = all(x is not None for x in (mod_line, chem_line, mit_line, dmg_call, eot_line)) and (
        mod_line < chem_line < mit_line < dmg_call
    )
    C.add("C4-HIT-ORDER", order_ok, where(res_rel, chem_line),
          f"modifier {mod_line} then chemistry {chem_line} then passive mitigation {mit_line} then damage {dmg_call}")
    # First EOT in ExecuteTurn is after the action queue. The line we found is that call.
    queue_line = find_line(res, "var actionQueue = BuildActionQueue(state, actions0, actions1);")
    C.add("C4-EOT-AFTER-MOVES", queue_line is not None and eot_line is not None and queue_line < eot_line,
          where(res_rel, eot_line), f"action queue {queue_line} then end-of-turn status {eot_line}")
    C.add("C4-ONE-ACTION", action_line is not None, where(res_rel, action_line),
          "turn entry builds one action per active slot")

    chem_rel = "Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs"
    chem = read(chem_rel)
    shatter_line = find_line(chem, "case StatusId.Shattered:")
    C.add("C4-SHATTER-ON-RESOLVE", shatter_line is not None and "defender.currentHP -=" in chem[chem.find("case StatusId.Shattered:"):chem.find("case StatusId.Shattered:") + 900],
          where(chem_rel, shatter_line),
          "Shattered chips current HP and writes the Def stage inside Resolve, which runs before CalculateDamage")
    cascade_line = find_line(chem, "if (id == StatusId.CascadeFailure)")
    C.add("C4-CASCADE-HANDLER", cascade_line is not None, where(chem_rel, cascade_line),
          "Cascade Failure handler remains; the signature table never selects it")

    clock_rel = "Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs"
    clock = read(clock_rel)
    cut_line = find_line(clock, "return statusId == StatusId.Drained || statusId == StatusId.MEVExtracted;")
    C.add("C4-DRAINED-REGEN", cut_line is not None, where(clock_rel, cut_line),
          "Drained cuts the next turn-start regen and is not an end-step AP drain")

    proc_rel = "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs"
    proc = read(proc_rel)
    skip_line = find_line(proc, "!StatusClock.IsTurnStartRegenCut(status.statusId)")
    bench_line = find_line(proc, "public void TickRechargeWhileBenched")
    C.add("C4-DRAINED-SKIPS-EOT-AP", skip_line is not None, where(proc_rel, skip_line),
          "end-step AP change is skipped for regen-cut statuses")
    C.add("C4-RECHARGE-BENCH", bench_line is not None and "Recharging" in proc[proc.find("TickRechargeWhileBenched"):proc.find("TickRechargeWhileBenched") + 500],
          where(proc_rel, bench_line), "recharge keeps ticking on the bench")

    ai_rel = "Assets/Scripts/Combat/Runtime/AI/AIChemistryContext.cs"
    ai = read(ai_rel)
    formula_line = find_line(ai, "float score = (preview.damageMultiplier - 1f) * perAp * 2f;")
    div_line = find_line(ai, "Math.Max(1, effectiveCost)")
    C.add("C4-AI-CHEM", formula_line is not None and "+= 6f" in ai and "+= 4f" in ai,
          where(ai_rel, formula_line), "(multiplier - 1) * perAp * 2, then +6 ally/foe or +4 self")
    C.add("C4-AI-ZERO-DIVISOR", div_line is not None, where(ai_rel, div_line),
          "0 AP chemistry still divides by 1")

    util_rel = "Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs"
    util = read(util_rel)
    zero_line = find_line(util, "score += effectiveCost > 0")
    C.add("C4-UTIL-ZERO-COST", zero_line is not None and ": 0f;" in util[util.find("effectiveCost > 0"):util.find("effectiveCost > 0") + 180],
          where(util_rel, zero_line), "Utility damage term is 0 when the scored cost is 0")
    help_rel = "Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs"
    help = read(help_rel)
    per_line = find_line(help, "if (insc.apCost <= 0) return 0f;")
    C.add("C4-DAMAGE-PER-AP-ZERO", per_line is not None, where(help_rel, per_line),
          "DamagePerAP of a 0-cost move is 0")

    moves_rel = "Docs/Specs/Combat/Data/Moves.csv"
    moves = read(moves_rel)
    missing = [mid for mid in WP8_ABSENT if mid not in moves]
    C.add("C4-WP8-NOT-IN-CATALOG", missing == WP8_ABSENT, moves_rel,
          f"settled WP8 ids absent from Moves.csv ({len(missing)}/{len(WP8_ABSENT)})")
    crystal = "crystal_focus" in moves
    C.add("C4-CRYSTAL-EXISTS", crystal, moves_rel, "crystal_focus is already a catalog move")

    species = parse_species()
    facts["species_n"] = len(species)
    playable = {k: v for k, v in species.items() if k not in ("ghost", "cofi_lootwak") and v["hp"] > 0}
    raws = sorted(v["raw"] for v in playable.values())
    lo, hi = raws[0], raws[-1]
    facts["raw_lo"] = lo
    facts["raw_hi"] = hi
    mismatches = []
    for sid, sp in playable.items():
        expect = half_taper_hp(sp["raw"], lo, hi)
        if sp["hp"] != expect:
            mismatches.append(f"{sid} stored {sp['hp']} formula {expect} raw {sp['raw']}")
    C.add("C4-HP-N-STORED", not mismatches and lo == 102 and hi == 168,
          "Assets/Data/Combat/ChainlingSpecies",
          f"playable {len(playable)} raw {lo}..{hi}; mismatches {mismatches[:4]}")
    ghost = species.get("ghost")
    C.add("C4-GHOST-MEME", ghost is not None and ghost["primary"] == 14 and ghost["hp"] == 0,
          ghost["file"] if ghost else "Ghost.asset",
          f"type {ghost['primary'] if ghost else None} hp {ghost['hp'] if ghost else None}")
    cofi = species.get("cofi_lootwak")
    C.add("C4-COFI-UNTAPERED", cofi is not None and cofi["hp"] == cofi["raw"] == 168,
          cofi["file"] if cofi else "cofi",
          f"hp {cofi['hp'] if cofi else None} raw {cofi['raw'] if cofi else None}")
    second = [sid for sid, sp in playable.items() if sp["secondary"] != 0]
    C.add("C4-MONO", not second, "ChainlingSpecies", f"playable secondary types set: {second}")

    prog_rel = "Assets/Data/Combat/Config/ProgressionConfig_Default.asset"
    prog = read(prog_rel)
    C.add("C4-PICK-3", "cyclePickHpPercent: 0.03" in prog and "cycleAutoHpPercent: 0.05" in prog,
          where(prog_rel, find_line(prog, "cyclePickHpPercent: 0.03")),
          "HP pick 3% of pre-taper base; cycle auto HP stays 5%")
    const_rel = "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs"
    const = read(const_rel)
    C.add("C4-PICK-CONST", "CYCLE_PICK_HP_PERCENT = 0.03f" in const, where(const_rel, find_line(const, "CYCLE_PICK_HP_PERCENT")),
          "constant matches the asset")
    dur_rel = "Assets/Scripts/Combat/Runtime/Services/PassiveMaxHpUtility.cs"
    dur = read(dur_rel)
    C.add("C4-DUR-NO-CLAMP", "MAX_PASSIVE_MAX_HP" not in dur and "ProgressionBaseMaxHP" in dur,
          where(dur_rel, find_line(dur, "ProgressionBaseMaxHP")),
          "DUR percent uses the raw base and the 50% clamp symbol is gone")
    dur_ok = True
    dur_detail = []
    for letter, (mn, mx) in DUR_EXPECT.items():
        path = f"Assets/Data/Combat/Modifiers/Modifier_8_1-{letter}.asset"
        text = read(path)
        ok = f"effectMin: {mn}" in text and f"effectMax: {mx}" in text
        dur_ok = dur_ok and ok
        dur_detail.append(f"{letter}:{mn}-{mx}" if ok else f"{letter}:BAD")
    C.add("C4-DUR-RETIER", dur_ok, "Assets/Data/Combat/Modifiers/Modifier_8_1-a.asset", " ".join(dur_detail))

    master_rel = "Docs/Combat/COMBAT_ISSUES_MASTER_V3.md"
    master = read(master_rel)
    gate = "1v1 `.382 / .331 / .191`" in master and "2v2 `.882 / .853 / .743`" in master
    C.add("C4-D02-GATE", gate, where(master_rel, find_line(master, "1v1 `.382 / .331 / .191`")),
          "published M6 ceiling is the N by-turn-2 share")
    C.add("C4-D10-CANDY", "none of the new moves go into species learn pools" in master,
          where(master_rel, find_line(master, "none of the new moves go into species learn pools")),
          "WP8 moves are Candy-only; pools stay")

    equip_rel = "Assets/Scripts/Combat/Runtime/Data/SpeciesMoveEquipRules.cs"
    equip = read(equip_rel)
    C.add("C4-EQUIP-TYPE", "primaryType" in equip and "entangled" in equip.lower() or "Entangled" in equip,
          where(equip_rel, find_line(equip, "primaryType")),
          "equip looks at primary, entangled, and Meme, not a second typing")

    test_rel = "Assets/Scripts/Combat/Tests/CombatChemistryReactionRedesignTests.cs"
    test = read(test_rel)
    ign = find_line(test, "Signature-only chemistry never outputs CascadeFailure")
    C.add("C4-CASCADE-UNREACHABLE", ign is not None, where(test_rel, ign),
          "the Cascade Failure resolver test is ignored because signature never emits it")

    pools_rel = "Docs/Specs/Combat/Data/SpeciesMovePools.csv"
    pools = read(pools_rel)
    C.add("C4-GHOST-NO-POOL", "ghost" not in pools.lower().split("speciesid")[0] and not re.search(r"(?m)^ghost,", pools),
          pools_rel, "ghost is not a learn-pool row" if not re.search(r"(?m)^ghost,", pools) else "ghost row present")
    # stricter
    ghost_row = any(line.startswith("ghost,") for line in pools.splitlines())
    C.rows[-1]["ok"] = not ghost_row
    C.rows[-1]["detail"] = "ghost row present" if ghost_row else "no ghost row"

    status_rel = "Docs/Specs/Combat/Data/Statuses.csv"
    status = read(status_rel)
    drained_row = next((line for line in status.splitlines() if line.startswith("Drained,")), "")
    C.add("C4-DRAINED-CSV", "Next turn AP regen is reduced by 1" in drained_row, status_rel,
          drained_row[:140])

    plan = os.path.join(SNAP, "_plans/learn_pool_rarity_6d7ff36f.plan.md")
    C.add("C4-LEARN-PLAN", os.path.isfile(plan), "_plans/learn_pool_rarity_6d7ff36f.plan.md",
          "learn-pool rarity plan is present and was not opened for a rule change")

    facts["chart"] = chart_rows(cells)
    facts["playable"] = sorted(playable)
    facts["tally"] = C.tally()
    return C, facts


def main():
    os.makedirs(OUT, exist_ok=True)
    claims, facts = run_checks()
    payload = {"tally": claims.tally(), "claims": claims.rows, "facts": facts}
    path = os.path.join(OUT, "type_chemistry_v4_check.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    t = claims.tally()
    print(f"CHECK {t['pass']} PASS / {t['fail']} FAIL / {t['checked']} checked")
    for row in claims.rows:
        if not row["ok"]:
            print("FAIL", row["id"], row["where"], row["detail"])
    print("wrote", path)
    return 0 if t["fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
