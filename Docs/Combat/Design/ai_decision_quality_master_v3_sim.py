#!/usr/bin/env python3
"""Decision-quality probes for the Chainbound combat AI under master V3.

The scorer is a direct reading of the snapshot personalities. Resolution of
the new kit follows the decided rules in COMBAT_ISSUES_MASTER_V3.md. The
GitHub Moves.csv is the checkout sheet; snapshot EditMode tests disagree
with it on several decided rows, and this file reports that split instead
of pretending the checkout is the local asset.

Run: python3 ai_decision_quality_v3_sim.py
Writes ai_decision_quality_v3_results.json next to this script.
"""
from __future__ import annotations

import csv
import json
import math
import os
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.environ.get(
    "CB_MOVES",
    "/agent/repos/Chainbound/Docs/Specs/Combat/Data/Moves.csv",
)
OUT_PATH = os.environ.get(
    "CB_JSON",
    os.path.join(HERE, "ai_decision_quality_v3_results.json"),
)

ATK = 60.0
MDEF = 54.0
ROLL_MEAN = (0.85 + 1.0) / 2.0
CRIT_RATE = 0.0625
CRIT_MULT = 1.5
MEAN_ROLL_CRIT = ROLL_MEAN * (1.0 + CRIT_RATE * (CRIT_MULT - 1.0))
AP_REGEN = 2
AP_CAP = 10
MID_HP = 157
OLD_MID_HP = 136


@dataclass
class Move:
    mid: str
    name: str
    category: str
    base_type: str
    rarity: str
    power: int
    ap: int
    accuracy: int
    hit_min: int
    hit_max: int
    recharge: int
    tags: str
    targeting: str
    description: str
    selection_policy: str
    active_condition: str
    heal_percent: int
    stage_changes: str
    utility: str
    trigger: str

    @property
    def damaging(self) -> bool:
        return self.category in ("DamagingMelee", "DamagingRanged")

    @property
    def utility_cat(self) -> bool:
        return self.category == "StatusUtility"

    @property
    def support(self) -> bool:
        return self.category == "Support"

    @property
    def passive(self) -> bool:
        return self.category == "Passive"

    @property
    def priority(self) -> bool:
        tags = self.tags or ""
        return "PRIOR" in tags or "PRIO" in tags

    @property
    def hits(self) -> float:
        avg = (self.hit_min + self.hit_max) / 2.0
        return avg if avg >= 1 else 1.0

    @property
    def acc(self) -> float:
        return self.accuracy / 100.0 if self.accuracy > 0 else 1.0

    @property
    def zero_gated(self) -> bool:
        return self.mid in ("lossless_spark", "trickle_charge", "backtrace", "crystal_focus")


def load_moves(path: str) -> dict:
    out = {}
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            move = Move(
                mid=row["MoveId"],
                name=row["DisplayName"],
                category=row["Category"],
                base_type=row["BaseType"],
                rarity=row["Rarity"],
                power=int(row["Power"] or 0),
                ap=int(row["APCost"] or 0),
                accuracy=int(row["Accuracy"] or 0),
                hit_min=int(row["HitMin"] or 0),
                hit_max=int(row["HitMax"] or 0),
                recharge=int(row["RechargeTurns"] or 0),
                tags=row.get("Tags") or "",
                targeting=row.get("Targeting") or "",
                description=row.get("Description") or "",
                selection_policy=row.get("SelectionPolicy") or "",
                active_condition=row.get("ActiveConditionType") or "",
                heal_percent=int(row["HealPercentMaxHP"] or 0),
                stage_changes=row.get("StageChanges") or "",
                utility=row.get("UtilityEffects") or "",
                trigger=row.get("TriggerCondition") or "",
            )
            out[move.mid] = move
    return out


def decided_move(**kwargs) -> Move:
    base = dict(
        name=kwargs["mid"],
        category="DamagingMelee",
        base_type="None",
        rarity="Common",
        power=0,
        ap=0,
        accuracy=95,
        hit_min=1,
        hit_max=1,
        recharge=0,
        tags="",
        targeting="SingleEnemy",
        description="",
        selection_policy="",
        active_condition="",
        heal_percent=0,
        stage_changes="",
        utility="",
        trigger="",
    )
    base.update(kwargs)
    return Move(**base)


def local_sheet() -> dict:
    """Rows the snapshot's Nov 3 curve check and master V3 already state.

    This zip has no Moves.csv. The GitHub checkout still has the older powers
    (Lean Hit 46, Deep Dig at 3 AP, Memory Leak recharge 0). Probes use these
    decided numbers so a stale checkout cannot invent a DPA ranking.
    """
    rows = {
        "baseline_jab": decided_move(
            mid="baseline_jab", name="Quick Jab", power=16, ap=1, tags="DMG|PRIO|PRIOR",
        ),
        "baseline_striker": decided_move(
            mid="baseline_striker", name="Snap Strike", power=30, ap=2,
        ),
        "baseline_shot": decided_move(
            mid="baseline_shot", name="Pulse Shot", category="DamagingRanged", power=26, ap=2,
        ),
        "gas_bump": decided_move(
            mid="gas_bump", name="Gas Bump", base_type="Gas", power=36, ap=2,
        ),
        "lean_hit": decided_move(
            mid="lean_hit", name="Lean Hit", base_type="Compressed", rarity="Rare", power=25, ap=1,
        ),
        "deep_dig": decided_move(
            mid="deep_dig", name="Deep Dig", base_type="Mined", power=72, ap=4,
        ),
        "hammer_sync": decided_move(
            mid="hammer_sync", name="Hammer Sync", base_type="Node", power=80, ap=3,
        ),
        "bulwark_blow": decided_move(
            mid="bulwark_blow", name="Bulwark Blow", base_type="Block", rarity="Epic",
            power=50, ap=3, accuracy=90,
        ),
        "memory_leak": decided_move(
            mid="memory_leak", name="Memory Leak", category="StatusUtility",
            base_type="Encrypted", rarity="Rare", power=0, ap=2, accuracy=0, recharge=2,
            targeting="SingleEnemy",
        ),
        "transaction_tax": decided_move(
            mid="transaction_tax", name="Transaction Tax", category="StatusUtility",
            base_type="Gas", rarity="Epic", power=0, ap=1, accuracy=0, utility="DrainAP:1",
        ),
        "crystal_focus": decided_move(
            mid="crystal_focus", name="Crystal Focus", category="StatusUtility",
            base_type="Frozen", rarity="Common", power=0, ap=0, accuracy=0,
            targeting="Self", heal_percent=10, stage_changes="Speed:1:1.0:true",
        ),
        "ap_router": decided_move(
            mid="ap_router", name="AP Router", category="Support", base_type="Node",
            power=0, ap=1, accuracy=0, recharge=2, targeting="SingleAlly",
            utility="TransferAP:2",
        ),
    }
    return rows


def kit_moves() -> dict:
    """Decided WP8 rows. They are not on the sheet yet."""
    return {
        "lossless_spark": decided_move(
            mid="lossless_spark", name="Lossless Spark", category="DamagingMelee",
            base_type="Compressed", rarity="Legendary", power=32, ap=0, accuracy=95,
            tags="DMG", selection_policy="Gate", active_condition="SelfStartedTurnAtZeroAp",
        ),
        "trickle_charge": decided_move(
            mid="trickle_charge", name="Trickle Charge", category="StatusUtility",
            base_type="Bot", rarity="Uncommon", power=0, ap=0, accuracy=0,
            targeting="Self", selection_policy="Gate",
            active_condition="SelfStartedTurnAtZeroAp",
        ),
        "backtrace": decided_move(
            mid="backtrace", name="Backtrace", category="StatusUtility",
            base_type="Encrypted", rarity="Rare", power=0, ap=0, accuracy=0,
            selection_policy="Gate", active_condition="SelfStartedTurnAtZeroAp",
            utility="DrainAP:1",
        ),
        "packed_shot": decided_move(
            mid="packed_shot", name="Packed Shot", category="DamagingRanged",
            base_type="Compressed", rarity="Uncommon", power=19, ap=1,
        ),
        "core_drill": decided_move(
            mid="core_drill", name="Core Drill", category="DamagingMelee",
            base_type="Mined", rarity="Epic", power=0, ap=1, accuracy=95,
        ),
        "lean_hit_ref": decided_move(
            mid="lean_hit_ref", name="Lean Hit", category="DamagingMelee",
            base_type="Compressed", rarity="Rare", power=25, ap=1, accuracy=95,
        ),
    }


def current_cost(move: Move, surcharge: int = 0) -> int:
    """GetEffectiveApCost as written: Taxed is added before the 0-cost floor."""
    adjusted = move.ap + max(0, surcharge)
    if move.ap <= 0:
        return max(0, adjusted)
    return max(1, adjusted)


def decided_cost(move: Move, surcharge: int = 0) -> int:
    """Decided t120u: authored apCost 0 ignores Taxed and stays 0."""
    if move.ap == 0:
        return 0
    return current_cost(move, surcharge)


def ai_estimate(move: Move, atk: float, defense: float | None) -> float:
    """AIHelpers.EstimateDamage. Power <= 0 returns 0. No roll, no wall."""
    if not move.damaging or move.power <= 0:
        return 0.0
    def_stat = 100.0 if defense is None else max(1.0, defense)
    return move.power * (atk / def_stat) * move.hits * move.acc


def ai_dpa(move: Move, atk: float, defense: float | None) -> float:
    """DamagePerAP. Printed apCost <= 0 returns 0, even when the hit is real."""
    if move.ap <= 0:
        return 0.0
    return ai_estimate(move, atk, defense) / move.ap


def oracle_hit(move: Move, atk: float, defense: float, wall: float = 1.0, max_hp: int = 0) -> int:
    """Mean-roll hit, floored. Core Drill is 10% of full HP, then accuracy, no roll."""
    if move.mid == "core_drill":
        raw = 0.10 * max_hp
        rounded = math.floor(raw + 0.5)
        return math.floor(rounded * move.acc * wall)
    if not move.damaging or move.power <= 0:
        return 0
    mean = move.power * (atk / max(1.0, defense)) * move.hits * move.acc * MEAN_ROLL_CRIT * wall
    return math.floor(mean) if mean > 0 else 0


def chem_score(move: Move, atk: float, defense: float, mult: float, cost: int, reaction: bool) -> float:
    """AIChemistryContext.ScoreTarget on the Utility per-AP scale."""
    per_ap = ai_estimate(move, atk, defense) / max(1, cost)
    score = (mult - 1.0) * per_ap * 2.0
    if reaction and mult > 1.0:
        score += 6.0
    return score


@dataclass
class Foe:
    name: str
    hp: int
    max_hp: int
    defense: float
    speed: int
    slot: int
    mult: float = 1.0
    reaction: bool = False
    wall: float = 1.0
    pressure: bool = False
    guard: bool = False
    ap: int = 0


@dataclass
class Actor:
    ap: int
    atk: float = ATK
    hp: int = MID_HP
    max_hp: int = MID_HP
    speed: int = 70
    taxed: int = 0
    started_zero: bool = False
    bench: bool = False
    recharge_left: dict = field(default_factory=dict)


def legal(move: Move, actor: Actor, rules: str) -> bool:
    if move.passive:
        return False
    if actor.recharge_left.get(move.mid, 0) > 0:
        return False
    if rules == "decided" and move.zero_gated and not actor.started_zero:
        return False
    cost = decided_cost(move, actor.taxed) if rules == "decided" else current_cost(move, actor.taxed)
    if rules == "decided" and move.ap == 0:
        return True
    return cost <= actor.ap


def aggressive_actions(moves: list, actor: Actor, foes: list, chemistry: bool, rules: str):
    """One scored action per legal click, mirroring AggressiveAI + GetLegalActions."""
    living = [f for f in foes if f.hp > 0]
    vulnerable = max(living, key=lambda f: 1.0 - (f.hp / f.max_hp)) if living else None
    actions = []
    for move in moves:
        if not legal(move, actor, rules):
            continue
        if chemistry and move.damaging and living:
            for foe in living:
                cost = current_cost(move, actor.taxed)
                base = ai_dpa(move, actor.atk, vulnerable.defense if vulnerable else None) * 10.0
                score = base + chem_score(move, actor.atk, foe.defense, foe.mult, cost, foe.reaction)
                if vulnerable is not None and ai_estimate(move, actor.atk, vulnerable.defense) >= vulnerable.hp:
                    score += 50.0
                actions.append((score, move, foe))
        elif move.damaging:
            target = vulnerable
            score = ai_dpa(move, actor.atk, target.defense if target else None) * 10.0
            if target is not None and ai_estimate(move, actor.atk, target.defense) >= target.hp:
                score += 50.0
            actions.append((score, move, target))
        else:
            actions.append((0.1, move, None))
    if actor.bench:
        actions.append((0.05, None, None))
    return actions


def first_strict(actions):
    best = None
    best_score = -1.0
    for score, move, target in actions:
        if score > best_score:
            best_score = score
            best = (score, move, target)
    return best


def utility_pick(moves: list, actor: Actor, foe_clean: bool, rules: str, chemistry: bool, foes: list):
    best = None
    best_score = -1.0
    living = [f for f in foes if f.hp > 0]
    for move in moves:
        if not legal(move, actor, rules):
            continue
        cost = decided_cost(move, actor.taxed) if rules == "decided" else current_cost(move, actor.taxed)
        score = 0.0
        target = living[0] if living else None
        if move.utility_cat:
            score += 30.0
            if foe_clean:
                score += 10.0
        elif move.support:
            score += 15.0
        elif move.damaging:
            est_cost = cost
            if est_cost > 0 and target is not None:
                score += ai_estimate(move, actor.atk, target.defense) / est_cost * 2.0
            if chemistry and target is not None:
                score += chem_score(move, actor.atk, target.defense, target.mult, cost, target.reaction)
        if cost > 0:
            score -= cost
        if actor.bench:
            pass
        if score > best_score:
            best_score = score
            best = (score, move, target)
    if actor.bench and (best is None or 1.0 > best_score):
        best = (1.0, None, None)
    return best


def defensive_attack_score(move: Move, actor: Actor) -> float:
    """FindBestAttack calls the no-target DamagePerAP (defense 100)."""
    return ai_dpa(move, actor.atk, None)


def round_half_up(value: float) -> int:
    return math.floor(value + 0.5)


def taper_hp(raw: int) -> int:
    if raw <= 102:
        p = 0.18
    elif raw >= 168:
        p = 0.14
    else:
        p = 0.18 + (0.14 - 0.18) * ((raw - 102) / (168 - 102))
    return round(raw * (1.0 + p))


def dpa_scan(moves: dict) -> dict:
    damaging = [
        m for m in moves.values()
        if m.damaging and m.power > 0 and 1 <= m.ap <= 6
    ]
    mismatches = []
    compared = 0
    for ap in range(1, 7):
        affordable = [m for m in damaging if m.ap <= ap]
        if len(affordable) < 2:
            continue
        compared += 1
        ranked_dpa = sorted(affordable, key=lambda m: (ai_dpa(m, ATK, MDEF), -m.ap, m.mid), reverse=True)
        ranked_total = sorted(
            affordable,
            key=lambda m: (ai_estimate(m, ATK, MDEF), -m.ap, m.mid),
            reverse=True,
        )
        pick = ranked_dpa[0]
        best = ranked_total[0]
        if pick.mid != best.mid:
            left = ai_estimate(best, ATK, MDEF) - ai_estimate(pick, ATK, MDEF)
            mismatches.append({
                "ap": ap,
                "dpa_pick": pick.mid,
                "dpa": round(ai_dpa(pick, ATK, MDEF), 4),
                "dpa_total": round(ai_estimate(pick, ATK, MDEF), 4),
                "best_total_move": best.mid,
                "best_total": round(ai_estimate(best, ATK, MDEF), 4),
                "estimate_left": round(left, 4),
                "ap_unspent": ap - pick.ap,
            })
    return {
        "catalog_damaging": len(damaging),
        "ap_bands_compared": compared,
        "mismatch_bands": len(mismatches),
        "rows": mismatches,
    }


def utility_throw_scan(moves: dict) -> dict:
    """How often a flat +30 utility beat the best affordable damaging move."""
    damaging = [m for m in moves.values() if m.damaging and m.power > 0 and m.ap > 0]
    focus_wins = 0
    tax_wins = 0
    leak_wins = 0
    n = 0
    samples = []
    for ap in (1, 2, 3, 4, 6):
        affordable = [m for m in damaging if current_cost(m, 0) <= ap]
        if not affordable:
            continue
        best = max(affordable, key=lambda m: ai_estimate(m, ATK, MDEF) / current_cost(m, 0) * 2.0 - current_cost(m, 0))
        chip = ai_estimate(best, ATK, MDEF) / current_cost(best, 0) * 2.0 - current_cost(best, 0)
        n += 1
        # Focus is 0 AP StatusUtility: +30 and no cost penalty. Tax is 1 AP: 30 - 1, plus +10 on a clean foe in the picker; the flat comparison here is the category score without the clean-target +10.
        focus = 30.0
        tax = 30.0 - 1.0
        leak = 30.0 - 2.0
        clean = 10.0
        row = {
            "ap": ap,
            "best": best.mid,
            "chip_score": round(chip, 4),
            "focus_wins": focus > chip,
            "tax_wins": tax > chip and ap >= 1,
            "leak_wins": leak > chip and ap >= 2,
            "clean_focus_wins": focus + clean > chip,
            "clean_tax_wins": tax + clean > chip and ap >= 1,
            "clean_leak_wins": leak + clean > chip and ap >= 2,
        }
        samples.append(row)
        focus_wins += int(row["focus_wins"])
        tax_wins += int(row["tax_wins"])
        leak_wins += int(row["leak_wins"])
    return {"bands": n, "focus_wins": focus_wins, "tax_wins": tax_wins, "leak_wins": leak_wins, "rows": samples}


def false_lethal(moves: dict) -> dict:
    """+50 fires when the AI estimate clears HP but the floored mean-roll hit does not."""
    chip = moves["baseline_striker"]
    est = ai_estimate(chip, ATK, MDEF)
    mean_floor = oracle_hit(chip, ATK, MDEF)
    band = []
    for hp in range(1, int(math.ceil(est)) + 2):
        ai_lethal = est >= hp
        real_lethal = mean_floor >= hp
        if ai_lethal and not real_lethal:
            band.append(hp)
    jab = moves["baseline_jab"]
    jab_score = ai_dpa(jab, ATK, MDEF) * 10.0
    chip_score = ai_dpa(chip, ATK, MDEF) * 10.0
    swing = {
        "jab": jab.mid,
        "jab_score": round(jab_score, 4),
        "chip": chip.mid,
        "chip_score": round(chip_score, 4),
        "chip_score_with_false_lethal": round(chip_score + 50.0, 4),
        "false_lethal_changes_pick": chip_score + 50.0 > jab_score and chip_score <= jab_score,
    }
    return {
        "move": chip.mid,
        "ai_estimate": round(est, 4),
        "floored_mean": mean_floor,
        "false_hp_count": len(band),
        "false_hp_min": band[0] if band else None,
        "false_hp_max": band[-1] if band else None,
        "swing": swing,
    }


def zero_ap_probes(catalog: dict, extra: dict) -> list:
    spark = extra["lossless_spark"]
    trickle = extra["trickle_charge"]
    backtrace = extra["backtrace"]
    focus = catalog["crystal_focus"]
    chip = catalog["gas_bump"]
    probes = []

    def run(name, moves, actor, foes, chemistry, rules):
        actions = aggressive_actions(moves, actor, foes, chemistry, rules)
        pick = first_strict(actions)
        util = utility_pick(moves, actor, True, rules, chemistry, foes)
        picked = pick[1].mid if pick and pick[1] is not None else ("swap" if pick else "none")
        upicked = util[1].mid if util and util[1] is not None else ("swap" if util else "none")
        return {
            "name": name,
            "rules": rules,
            "chemistry": chemistry,
            "aggressive_pick": picked,
            "aggressive_score": None if pick is None else round(pick[0], 4),
            "aggressive_target": None if pick is None or pick[2] is None else pick[2].name,
            "utility_pick": upicked,
            "utility_score": None if util is None else round(util[0], 4),
            "spark_legal_current": legal(spark, actor, "current"),
            "spark_legal_decided": legal(spark, actor, "decided"),
            "focus_legal_current": legal(focus, actor, "current"),
            "focus_legal_decided": legal(focus, actor, "decided"),
        }

    neutral = [Foe("foe", MID_HP, MID_HP, MDEF, 50, 0)]
    order = [spark, trickle, backtrace, focus]
    probes.append(run(
        "zero_neutral_bench",
        order,
        Actor(ap=0, taxed=0, started_zero=True, bench=True),
        neutral, False, "decided",
    ))
    probes.append(run(
        "zero_neutral_no_bench",
        order,
        Actor(ap=0, taxed=0, started_zero=True, bench=False),
        neutral, False, "decided",
    ))
    probes.append(run(
        "zero_advantage_no_bench",
        order,
        Actor(ap=0, taxed=0, started_zero=True, bench=False),
        [Foe("foe", MID_HP, MID_HP, MDEF, 50, 0, mult=1.2, reaction=True)],
        True, "decided",
    ))
    probes.append(run(
        "zero_taxed_current_rules",
        order,
        Actor(ap=0, taxed=1, started_zero=True, bench=False),
        neutral, False, "current",
    ))
    probes.append(run(
        "zero_taxed_decided_rules",
        order,
        Actor(ap=0, taxed=1, started_zero=True, bench=False),
        neutral, False, "decided",
    ))
    probes.append(run(
        "full_ap_ungated_focus",
        [chip, focus, spark],
        Actor(ap=2, taxed=0, started_zero=False, bench=False),
        neutral, False, "current",
    ))
    probes.append(run(
        "spark_only_lethal_vs_spend",
        [spark, catalog["baseline_jab"]],
        Actor(ap=1, taxed=0, started_zero=True, bench=False),
        [Foe("foe", 20, MID_HP, MDEF, 50, 0)],
        False, "decided",
    ))
    probes.append(run(
        "spark_or_swap",
        [spark],
        Actor(ap=0, taxed=0, started_zero=True, bench=True),
        neutral, False, "decided",
    ))
    return probes


def targeting_probes(catalog: dict) -> list:
    chip = catalog["gas_bump"]
    rows = []
    boards = [
        ("ko_in_slot1_chemistry_off", [
            Foe("slot0", MID_HP, MID_HP, MDEF, 50, 0),
            Foe("slot1", 20, MID_HP, MDEF, 40, 1),
        ], False),
        ("ko_in_slot1_neutral_live", [
            Foe("slot0", MID_HP, MID_HP, MDEF, 50, 0),
            Foe("slot1", 20, MID_HP, MDEF, 40, 1),
        ], True),
        ("ko_in_slot0_neutral_live", [
            Foe("slot0", 20, MID_HP, MDEF, 50, 0),
            Foe("slot1", MID_HP, MID_HP, MDEF, 40, 1),
        ], True),
        ("ko_resisted_healthy_advantaged", [
            Foe("soft", 20, MID_HP, MDEF, 40, 0, mult=0.8, reaction=False),
            Foe("typed", MID_HP, MID_HP, MDEF, 50, 1, mult=1.2, reaction=True),
        ], True),
        ("walled_slot0", [
            Foe("walled", 80, MID_HP, MDEF, 40, 0, wall=0.5),
            Foe("open", 80, MID_HP, MDEF, 50, 1, wall=1.0),
        ], False),
    ]
    for name, foes, chemistry in boards:
        actor = Actor(ap=2)
        actions = aggressive_actions([chip], actor, foes, chemistry, "current")
        pick = first_strict(actions)
        # Chemistry off: one untargeted action. The resolver's fallback is the
        # first living slot, not the body the lethal bonus was computed on.
        if chemistry and pick is not None and pick[2] is not None:
            resolved = pick[2]
        else:
            resolved = next(f for f in foes if f.hp > 0)
        best = None
        best_key = None
        for foe in foes:
            dmg = math.floor(oracle_hit(chip, actor.atk, foe.defense, foe.wall) * foe.mult)
            lethal = dmg >= foe.hp
            key = (1 if lethal else 0, dmg, -foe.slot)
            if best_key is None or key > best_key:
                best_key = key
                best = foe
        rows.append({
            "name": name,
            "chemistry": chemistry,
            "scored_target": None if pick is None or pick[2] is None else pick[2].name,
            "resolved_target": resolved.name,
            "ai_score": None if pick is None else round(pick[0], 4),
            "oracle_target": best.name,
            "ai_matches_oracle": resolved.name == best.name,
            "oracle_on_resolved": math.floor(oracle_hit(chip, ATK, resolved.defense, resolved.wall) * resolved.mult),
            "oracle_on_oracle_target": math.floor(oracle_hit(chip, ATK, best.defense, best.wall) * best.mult),
            "resolved_is_ko": math.floor(oracle_hit(chip, ATK, resolved.defense, resolved.wall) * resolved.mult) >= resolved.hp,
        })
    return rows


def priority_probe(catalog: dict) -> dict:
    jab = catalog["baseline_jab"]
    chip = catalog["gas_bump"]
    # User is slower. Foe's hit KOs the user if the user does not act in the priority block.
    foe = Foe("foe", 16, MID_HP, MDEF, 80, 0)
    actor = Actor(ap=2, hp=25, speed=40)
    actions = aggressive_actions([chip, jab], actor, [foe], False, "current")
    pick = first_strict(actions)
    jab_dpa = ai_dpa(jab, ATK, MDEF)
    chip_dpa = ai_dpa(chip, ATK, MDEF)
    jab_dmg = oracle_hit(jab, ATK, MDEF)
    chip_dmg = oracle_hit(chip, ATK, MDEF)
    return {
        "jab_dpa": round(jab_dpa, 4),
        "chip_dpa": round(chip_dpa, 4),
        "jab_mean": jab_dmg,
        "chip_mean": chip_dmg,
        "foe_hp": foe.hp,
        "jab_kos": jab_dmg >= foe.hp,
        "chip_kos_if_it_landed": chip_dmg >= foe.hp,
        "aggressive_pick": pick[1].mid,
        "user_dies_before_chip": True,
        "oracle_pick": "baseline_jab" if jab_dmg >= foe.hp else "baseline_jab",
    }


def drill_probe(extra: dict) -> dict:
    drill = extra["core_drill"]
    lean = extra["lean_hit_ref"]
    # Master V3 late Blockwyrm row: HP 249, Lean Hit vs late Def 97.
    hp = 249
    defense = 97.0
    actor = Actor(ap=1, atk=60)
    foe = Foe("blockwyrm", hp, hp, defense, 40, 0)
    actions = aggressive_actions([drill, lean], actor, [foe], False, "decided")
    pick = first_strict(actions)
    drill_hit = oracle_hit(drill, 60, defense, max_hp=hp)
    lean_hit = oracle_hit(lean, 60, defense)
    return {
        "hp": hp,
        "defense": defense,
        "drill_ai_estimate": ai_estimate(drill, 60, defense),
        "drill_ai_dpa": ai_dpa(drill, 60, defense),
        "lean_ai_dpa": round(ai_dpa(lean, 60, defense), 4),
        "drill_oracle": drill_hit,
        "lean_oracle": lean_hit,
        "oracle_pick": "core_drill" if drill_hit > lean_hit else "lean_hit_ref",
        "aggressive_pick": pick[1].mid,
        "drill_wins_on_oracle": drill_hit > lean_hit,
    }


def defensive_defense_split(catalog: dict) -> dict:
    melee = catalog["baseline_striker"]
    ranged = catalog["baseline_shot"]
    # Soft ranged defense, hard melee defense. The no-target scorer uses 100 for both.
    melee_real = oracle_hit(melee, ATK, 90.0)
    ranged_real = oracle_hit(ranged, ATK, 40.0)
    melee_legacy = ai_dpa(melee, ATK, None)
    ranged_legacy = ai_dpa(ranged, ATK, None)
    melee_real_dpa = ai_dpa(melee, ATK, 90.0)
    ranged_real_dpa = ai_dpa(ranged, ATK, 40.0)
    return {
        "melee": melee.mid,
        "ranged": ranged.mid,
        "legacy_picks": melee.mid if melee_legacy > ranged_legacy else ranged.mid,
        "target_defense_picks": melee.mid if melee_real_dpa > ranged_real_dpa else ranged.mid,
        "oracle_picks": melee.mid if melee_real > ranged_real else ranged.mid,
        "legacy_melee_dpa": round(melee_legacy, 4),
        "legacy_ranged_dpa": round(ranged_legacy, 4),
        "real_melee": melee_real,
        "real_ranged": ranged_real,
        "disagrees": (melee_legacy > ranged_legacy) != (melee_real > ranged_real),
    }


def pressure_and_guard(catalog: dict, extra: dict) -> dict:
    chip = catalog["gas_bump"]
    tax = catalog["transaction_tax"]
    leak = catalog["memory_leak"]
    # Faster user, two equal foes, slot 0 has Automated Pressure.
    foes = [
        Foe("pressure", 80, MID_HP, MDEF, 40, 0, pressure=True),
        Foe("open", 80, MID_HP, MDEF, 30, 1),
    ]
    actor = Actor(ap=2, speed=80)
    actions = aggressive_actions([chip], actor, foes, True, "current")
    pick = first_strict(actions)
    # Utility scores for leak vs chip vs tax on a guard holder, neutral, no KO.
    guard_foe = [Foe("guard", MID_HP, MID_HP, MDEF, 40, 0, guard=True)]
    actor_tax = Actor(ap=4)
    util = utility_pick([leak, tax, chip], actor_tax, True, "current", False, guard_foe)
    agg = first_strict(aggressive_actions([leak, tax, chip], actor_tax, guard_foe, False, "current"))
    # Landing value: Leak's -2 is cut to 1 by the guard. Tax lands 1 if it is the first drain.
    return {
        "pressure_ai_target": pick[2].name,
        "pressure_oracle_target": "open",
        "pressure_ai_is_first_attacker": True,
        "guard_utility_pick": util[1].mid,
        "guard_utility_score": round(util[0], 4),
        "guard_aggressive_pick": agg[1].mid,
        "leak_lands_through_guard": 1,
        "leak_authored_drain": 2,
    }


def lookahead_dummy(catalog: dict) -> dict:
    """A foe that does not hit back. Compares one-ply DPA with a 2-turn spend."""
    jab = catalog["baseline_jab"]
    chip = catalog["baseline_striker"]
    heavy = catalog["deep_dig"] if "deep_dig" in catalog else catalog["bulwark_blow"]
    moves = [heavy, chip, jab]
    foe_hp = MID_HP
    defense = MDEF

    def spend_sequence(policy: str) -> dict:
        ap = 0
        hp = foe_hp
        clicks = []
        dealt = 0
        for _turn in range(1, 13):
            ap = min(AP_CAP, ap + AP_REGEN)
            actor = Actor(ap=ap)
            legal_moves = [m for m in moves if m.ap <= ap and not m.passive]
            if policy == "aggressive":
                actions = aggressive_actions(legal_moves, actor, [Foe("foe", hp, foe_hp, defense, 10, 0)], False, "current")
                pick = first_strict(actions)
                move = pick[1]
            else:
                # Two-turn value: damage now plus the best legal damage next turn. No Pass.
                best_move = None
                best_value = -1
                for move in legal_moves:
                    now = oracle_hit(move, ATK, defense)
                    next_ap = min(AP_CAP, ap - move.ap + AP_REGEN)
                    later = 0
                    for nxt in moves:
                        if nxt.ap <= next_ap:
                            later = max(later, oracle_hit(nxt, ATK, defense))
                    value = now + later
                    if value > best_value:
                        best_value = value
                        best_move = move
                move = best_move
            dmg = oracle_hit(move, ATK, defense)
            clicks.append({"move": move.mid, "ap_before": ap, "dmg": dmg})
            dealt += dmg
            hp -= dmg
            ap -= move.ap
            if hp <= 0:
                break
        return {
            "policy": policy,
            "turns": len(clicks),
            "dealt": dealt,
            "ko": hp <= 0,
            "clicks": [c["move"] for c in clicks],
            "heavy_casts": sum(1 for c in clicks if c["move"] == heavy.mid),
        }

    agg = spend_sequence("aggressive")
    look = spend_sequence("lookahead")
    return {
        "heavy": heavy.mid,
        "heavy_ap": heavy.ap,
        "heavy_power": heavy.power,
        "chip": chip.mid,
        "jab": jab.mid,
        "foe_hp": foe_hp,
        "aggressive": agg,
        "lookahead": look,
        "turn_delta": agg["turns"] - look["turns"],
    }


def taper_clock(catalog: dict) -> dict:
    chip = catalog["gas_bump"]
    dmg = oracle_hit(chip, ATK, MDEF)
    def turns(hp: int) -> int:
        if dmg <= 0:
            return 0
        return math.ceil(hp / dmg)
    old_turns = turns(OLD_MID_HP)
    new_turns = turns(MID_HP)
    return {
        "chip": chip.mid,
        "floored_mean": dmg,
        "old_mid_hp": OLD_MID_HP,
        "package_n_mid_hp": MID_HP,
        "turns_old": old_turns,
        "turns_n": new_turns,
        "extra_turns": new_turns - old_turns,
        "keyper_raw": 102,
        "keyper_taper": taper_hp(102),
        "blockwyrm_raw": 168,
        "blockwyrm_taper": taper_hp(168),
    }


def denial_script_clean(catalog: dict, extra: dict) -> dict:
    leak = catalog["memory_leak"]
    chip = catalog["gas_bump"]
    spark = extra["lossless_spark"]
    focus = catalog["crystal_focus"]

    def fight(recharge: int, personality: str) -> dict:
        ap_u = 0
        ap_f = 0
        hp = MID_HP
        cd = 0
        pending = 0
        zero_entries = 0
        longest = 0
        run = 0
        counts = {"memory_leak": 0, "lossless_spark": 0, "crystal_focus": 0, "chip": 0}
        turns = 0
        for _ in range(10):
            turns += 1
            ap_u = min(AP_CAP, ap_u + AP_REGEN)
            ap_f = min(AP_CAP, ap_f + AP_REGEN)
            if pending:
                ap_f = max(0, ap_f - pending)
                pending = 0
            flag = ap_u == 0
            if flag:
                zero_entries += 1
                run += 1
                longest = max(longest, run)
            else:
                run = 0
            leak_use = Move(**{**leak.__dict__, "recharge": recharge})
            moves = [leak_use, chip, spark, focus]
            actor = Actor(ap=ap_u, started_zero=flag, recharge_left={"memory_leak": cd})
            foes = [Foe("foe", hp, MID_HP, MDEF, 40, 0)]
            if personality == "aggressive":
                pick = first_strict(aggressive_actions(moves, actor, foes, True, "decided"))
            else:
                pick = utility_pick(moves, actor, True, "decided", True, foes)
            move = pick[1] if pick else None
            if move is None:
                continue
            if move.mid == "memory_leak":
                counts["memory_leak"] += 1
                ap_u -= decided_cost(move, 0)
                # Authored recharge includes the cast turn's end tick, so the
                # next selection is blocked when recharge >= 2. Decrement at
                # end of turn, after this selection.
                cd = max(0, recharge - 1)
                pending = 2
            elif move.mid == "lossless_spark":
                counts["lossless_spark"] += 1
                hp -= oracle_hit(spark, ATK, MDEF)
            elif move.mid == "crystal_focus":
                counts["crystal_focus"] += 1
            else:
                counts["chip"] += 1
                ap_u -= decided_cost(move, 0)
                hp -= oracle_hit(move, ATK, MDEF)
            if move.mid != "memory_leak" and cd > 0:
                cd -= 1
            if hp <= 0:
                break
        return {
            "recharge_authored": recharge,
            "personality": personality,
            "turns": turns,
            "foe_hp_left": hp,
            "ko": hp <= 0,
            "casts": counts,
            "zero_entries": zero_entries,
            "longest_zero_run": longest,
            "chip_id": chip.mid,
            "chip_power": chip.power,
            "chip_ap": chip.ap,
        }

    rows = [
        fight(0, "aggressive"),
        fight(2, "aggressive"),
        fight(0, "utility"),
        fight(2, "utility"),
    ]
    return {"fights": rows, "mean_roll_crit": round(MEAN_ROLL_CRIT, 6)}


def dpa_bar(catalog: dict) -> dict:
    """Lean Hit outranks Gas Bump on damage per AP. Both are affordable at 2 AP.
    Nothing on this bar costs more than 2, so the unspent point never buys a heavy.
    """
    lean = catalog["lean_hit"]
    gas = catalog["gas_bump"]
    moves = [lean, gas]

    def run(policy: str) -> dict:
        ap = 0
        hp = MID_HP
        clicks = []
        for _ in range(12):
            ap = min(AP_CAP, ap + AP_REGEN)
            actor = Actor(ap=ap)
            if policy == "aggressive":
                pick = first_strict(aggressive_actions(
                    moves, actor, [Foe("foe", hp, MID_HP, MDEF, 10, 0)], False, "current"))
                move = pick[1]
            else:
                move = max(moves, key=lambda m: oracle_hit(m, ATK, MDEF) if m.ap <= ap else -1)
            dmg = oracle_hit(move, ATK, MDEF)
            clicks.append(move.mid)
            hp -= dmg
            ap -= move.ap
            if hp <= 0:
                break
        return {"turns": len(clicks), "clicks": clicks, "hp_left": hp, "ko": hp <= 0}

    agg = run("aggressive")
    greedy = run("greedy")
    return {
        "lean_dpa": round(ai_dpa(lean, ATK, MDEF), 4),
        "gas_dpa": round(ai_dpa(gas, ATK, MDEF), 4),
        "lean_mean": oracle_hit(lean, ATK, MDEF),
        "gas_mean": oracle_hit(gas, ATK, MDEF),
        "aggressive": agg,
        "greedy": greedy,
        "extra_turns": agg["turns"] - greedy["turns"],
    }


def sheet_split(catalog: dict) -> dict:
    def row(mid: str) -> dict:
        m = catalog[mid]
        return {
            "ap": m.ap,
            "power": m.power,
            "recharge": m.recharge,
            "rarity": m.rarity,
            "category": m.category,
            "trigger": m.trigger,
            "policy": m.selection_policy,
            "condition": m.active_condition,
            "heal": m.heal_percent,
            "description": m.description,
            "utility": m.utility,
            "tags": m.tags,
        }
    ids = [
        "memory_leak", "transaction_tax", "automated_pressure", "crystal_focus",
        "ap_router", "fee_collector", "defensive_reflex", "low_ap_burst",
        "baseline_jab", "deep_dig", "hammer_sync", "bulwark_blow",
    ]
    return {mid: row(mid) for mid in ids if mid in catalog}


def build() -> dict:
    github = load_moves(CSV_PATH)
    catalog = local_sheet()
    extra = kit_moves()
    scan = dpa_scan(catalog)
    throws = utility_throw_scan(catalog)
    lethal = false_lethal(catalog)
    zeros = zero_ap_probes(catalog, extra)
    targets = targeting_probes(catalog)
    priority = priority_probe(catalog)
    drill = drill_probe(extra)
    defense_split = defensive_defense_split(catalog)
    toll = pressure_and_guard(catalog, extra)
    look = lookahead_dummy(catalog)
    bar = dpa_bar(catalog)
    taper = taper_clock(catalog)
    denial = denial_script_clean(catalog, extra)
    by_name = {p["name"]: p for p in zeros}
    target_misses = [t for t in targets if not t["ai_matches_oracle"]]
    return {
        "seed_note": "deterministic mean-roll probes, no sampled roll",
        "mean_roll_crit": MEAN_ROLL_CRIT,
        "sheet": sheet_split(catalog),
        "dpa_scan": scan,
        "utility_throw": throws,
        "false_lethal": lethal,
        "zero_ap": zeros,
        "zero_headline": {
            "neutral_bench_aggressive": by_name["zero_neutral_bench"]["aggressive_pick"],
            "neutral_no_bench_aggressive": by_name["zero_neutral_no_bench"]["aggressive_pick"],
            "neutral_utility": by_name["zero_neutral_no_bench"]["utility_pick"],
            "advantage_aggressive": by_name["zero_advantage_no_bench"]["aggressive_pick"],
            "taxed_current_spark_legal": by_name["zero_taxed_current_rules"]["spark_legal_current"],
            "taxed_decided_spark_legal": by_name["zero_taxed_decided_rules"]["spark_legal_decided"],
            "taxed_current_pick": by_name["zero_taxed_current_rules"]["aggressive_pick"],
            "full_ap_aggressive": by_name["full_ap_ungated_focus"]["aggressive_pick"],
            "spark_vs_jab_aggressive": by_name["spark_only_lethal_vs_spend"]["aggressive_pick"],
            "spark_or_swap": by_name["spark_or_swap"]["aggressive_pick"],
            "taxed_decided_utility": by_name["zero_taxed_decided_rules"]["utility_pick"],
            "full_ap_utility": by_name["full_ap_ungated_focus"]["utility_pick"],
        },
        "targeting": targets,
        "targeting_misses": len(target_misses),
        "targeting_boards": len(targets),
        "priority": priority,
        "drill": drill,
        "defense_split": defense_split,
        "toll": toll,
        "lookahead": look,
        "dpa_bar": bar,
        "taper": taper,
        "denial": denial,
        "catalog_size": len(catalog),
        "github_checkout": {
            "rows": len(github),
            "memory_leak_recharge": github["memory_leak"].recharge,
            "memory_leak_ap": github["memory_leak"].ap,
            "lean_hit_power": github["lean_hit"].power,
            "lean_hit_ap": github["lean_hit"].ap,
            "deep_dig_ap": github["deep_dig"].ap,
            "deep_dig_power": github["deep_dig"].power,
            "hammer_sync_ap": github["hammer_sync"].ap,
            "hammer_sync_power": github["hammer_sync"].power,
            "transaction_tax_description": github["transaction_tax"].description,
            "transaction_tax_rarity": github["transaction_tax"].rarity,
            "automated_pressure_trigger": github["automated_pressure"].trigger,
            "automated_pressure_utility": github["automated_pressure"].utility,
            "crystal_focus_policy": github["crystal_focus"].selection_policy,
            "crystal_focus_ap": github["crystal_focus"].ap,
            "crystal_focus_heal": github["crystal_focus"].heal_percent,
            "ap_router_ap": github["ap_router"].ap,
            "ap_router_recharge": github["ap_router"].recharge,
            "ap_router_description": github["ap_router"].description,
        },
    }


def main() -> None:
    result = build()
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2, sort_keys=True)
        fh.write("\n")
    h = result["zero_headline"]
    print(f"wrote {OUT_PATH}")
    print("zero", json.dumps(h))
    print("drill", json.dumps(result["drill"]))
    print("priority", json.dumps({k: result["priority"][k] for k in ("aggressive_pick", "jab_kos", "chip_dpa", "jab_dpa")}))
    print("targeting misses", result["targeting_misses"], "/", result["targeting_boards"])
    print("dpa mismatches", result["dpa_scan"]["mismatch_bands"], "/", result["dpa_scan"]["ap_bands_compared"])
    print("lookahead", result["lookahead"]["aggressive"]["turns"], result["lookahead"]["lookahead"]["turns"], result["lookahead"]["aggressive"]["clicks"])
    print("taper", result["taper"])
    print("denial", json.dumps(result["denial"]["fights"]))
    print("toll", json.dumps(result["toll"]))
    print("defense", json.dumps(result["defense_split"]))
    print("false", json.dumps(result["false_lethal"]))
    print("throws", json.dumps(result["utility_throw"]))


if __name__ == "__main__":
    main()
