#!/usr/bin/env python3
"""Bounded DoT / reaction / AI remeasure for the committed Effects v2 streamline.

PROPOSAL numbers only. Reuses the HP survivability damage formula (same snapshot
DamageCalculator shape: factor 1, STAB off, +1 inside the multipliers, 10% floor).
Does not edit the repo.

Usage:
  python3 streamline_impl_audit_v1_sim.py [SNAPSHOT] [OUT_JSON]
"""
from __future__ import annotations

import importlib.util
import json
import statistics
import sys
from pathlib import Path

SNAP = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/chainbound_audit")
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "/opt/cursor/artifacts/streamline_impl_audit_v1_sim.json")

spec = importlib.util.spec_from_file_location(
    "hpsim", SNAP / "Docs/Combat/Design/hp_survivability_v1_sim.py")
hp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hp)


def stage_mult(stage: int) -> float:
    if stage >= 0:
        return (2 + stage) / 2
    return 2 / (2 + abs(stage))


def melee_hit(power, atk, defn, chem=1.0, extra=1.0, def_stage=0, roll=hp.ROLL):
    defn = defn * stage_mult(def_stage)
    return hp.hit_damage(power, atk, defn, roll=roll, chem=chem, pre_mult=extra)


def chip_max(hp_now, pct):
    return max(1, int(hp_now * pct))


def chip_current_no_ko(hp_now, pct):
    requested = max(1, int(hp_now * pct))
    return min(max(0, hp_now - 1), requested)


def median_rare_2ap(moves):
    powers = []
    for m in moves:
        if m["rarity"] == "Rare" and m["ap"] == 2 and m["power"] > 0 and m["cat"] in ("DamagingMelee", "DamagingRanged"):
            if m["id"] in ("grind_tax",):
                continue
            powers.append(m["power"])
    return int(statistics.median(powers)), len(powers)


def fight(hp_max, atk, defn, power, ap_cost, mode, taper_hp=None, horizon=8):
    """One attacker, one defender, attacker wins the speed tie and acts first.

    Modes:
      bare        chemistry 1.0, no rider
      chem12      x1.2 and no status
      burn        signature Burn, re-hit each attacker turn (6% then 12%)
      exposed     x1.2 and Exposed x1.15 on the applying hit and the next turn
      shatter_m   Shard chip then Melee Def -1 on that same hit, x1.2
      shatter_r   chip only (Def drop is melee and this hit is treated as ranged)
      kindled     bare hit, Kindled 6% at each end step the attacker connected
      leak        bare hit, defender pays 10% max HP at the start of each of their actions
      legacy_rug  x1.2 plus legacy Rugged ticks of k/16, starting at 1, duration 3, no re-escalation past the cap of the ticks that fit
    """
    pool = hp_max if taper_hp is None else taper_hp
    defender = pool
    direct = 0
    dot = 0
    scheduled = 0
    ko_turn = None
    burn_tier = 0
    burn_left = 0
    exposed_until = 0
    rugged_tier = 0
    rugged_left = 0
    corroded = False
    log = []

    def damage_defender(amount, kind, turn):
        nonlocal defender, direct, dot, scheduled, ko_turn
        amount = max(0, int(amount))
        if kind != "direct":
            scheduled += amount
        if amount <= 0 or defender <= 0:
            return 0
        taken = min(defender, amount)
        defender -= taken
        if kind == "direct":
            direct += taken
        else:
            dot += taken
        if defender <= 0 and ko_turn is None:
            ko_turn = turn
        return taken

    for turn in range(1, horizon + 1):
        if defender <= 0:
            break
        # Attacker acts.
        extra = 1.0
        chem = 1.0
        def_stage = 0
        pre_chip = 0
        if mode in ("chem12", "burn", "exposed", "corroded", "shatter_m", "shatter_r", "legacy_rug"):
            chem = 1.2
        if mode == "exposed" and (turn == 1 or turn <= exposed_until):
            extra = 1.15
        if mode == "corroded" and corroded:
            def_stage = -1
        if mode == "shatter_m":
            def_stage = -1
            pre_chip = chip_current_no_ko(defender, 0.08)
        if mode == "shatter_r":
            pre_chip = chip_current_no_ko(defender, 0.08)
        if mode == "leak":
            # Defender has not acted yet. Leak taxes the actor when their side acts.
            pass
        if pre_chip:
            damage_defender(pre_chip, "dot", turn)
        if defender > 0:
            hit = melee_hit(power, atk, defn, chem=chem, extra=extra, def_stage=def_stage)
            # shatter_r uses ranged defense. Caller passes ranged atk/def for that mode.
            damage_defender(hit, "direct", turn)
        if mode == "exposed" and turn == 1:
            exposed_until = 2  # hold through grant, expires at end of next turn; active on turn 2
        if mode == "burn" and defender > 0:
            burn_tier = min(2, burn_tier + 1)
            burn_left = 2
        if mode == "legacy_rug" and defender > 0 and rugged_left <= 0:
            rugged_tier = 1
            rugged_left = 3
        # End step, attacker side then the burn on the defender.
        if mode == "kindled" and defender > 0:
            damage_defender(chip_max(pool, 0.06), "dot", turn)
        if mode == "burn" and burn_left > 0 and defender > 0:
            pct = 0.12 if burn_tier >= 2 else 0.06
            damage_defender(chip_max(pool, pct), "dot", turn)
            burn_left -= 1
        if mode == "legacy_rug" and rugged_left > 0 and defender > 0:
            pct = min(15, max(1, rugged_tier)) / 16
            damage_defender(chip_max(pool, pct), "dot", turn)
            rugged_tier = min(15, rugged_tier + 1)
            rugged_left -= 1
        if mode == "corroded" and defender > 0:
            corroded = True
        # Defender acts if alive: a bare return hit is not modelled (this is a soak
        # of one button into a still target). Leak taxes that action.
        if mode == "leak" and defender > 0:
            damage_defender(chip_max(pool, 0.10), "dot", turn)
        log.append({"turn": turn, "hp": defender, "direct": direct, "dot": dot})
        if defender <= 0:
            break

    total = direct + dot
    return {
        "mode": mode,
        "hp": pool,
        "ko_turn": ko_turn if ko_turn is not None else None,
        "alive": defender > 0,
        "hp_left": defender,
        "direct": direct,
        "dot": dot,
        "scheduled_dot": scheduled,
        "dot_share": (dot / total) if total else 0.0,
        "turns_used": log[-1]["turn"] if log else 0,
    }


def tempo_2v2(board, power2, power4, tax=False, drain=False, horizon=8):
    """Faster pair throws 2 AP. Slower pair throws one 4 AP on the foe who can pay.

    Speeds: fast  board spd+8, slow board spd. Fast team acts first.
    Each side has two bodies with the median HP. Damage is bare melee, no chemistry,
    so this isolates AP timing. Tax: the slow actor's next move costs +1 once.
    Drain: the slow side regens +1 instead of +2 on the turn after it is applied
    (applied at end of turn 1, cuts turn 2 regen).
    """
    fast_spd = board["spd"] + 8
    slow_spd = board["spd"]
    # Two bodies each.
    fast = [{"hp": board["hp"], "ap": 0, "spd": fast_spd, "name": "F0"},
            {"hp": board["hp"], "ap": 0, "spd": fast_spd, "name": "F1"}]
    slow = [{"hp": board["hp"], "ap": 0, "spd": slow_spd, "name": "S0"},
            {"hp": board["hp"], "ap": 0, "spd": slow_spd, "name": "S1"}]
    tax_left = {"S0": 0, "S1": 0}
    drain_turn = {0: False, 1: False}  # per slow body, cuts the upcoming regen
    first_ko = None
    heavy_casts = []
    light_casts = 0

    def living(side):
        return [u for u in side if u["hp"] > 0]

    for turn in range(1, horizon + 1):
        for u in fast + slow:
            if u["hp"] <= 0:
                continue
            regen = 2
            if u["name"].startswith("S") and drain_turn[0 if u["name"] == "S0" else 1]:
                regen = 1
                drain_turn[0 if u["name"] == "S0" else 1] = False
            u["ap"] = min(10, u["ap"] + regen)
        # Fast team: each living member spends 2 if they can, hits a living slow body.
        for actor in living(fast):
            targets = living(slow)
            if not targets or actor["ap"] < 2:
                continue
            actor["ap"] -= 2
            target = min(targets, key=lambda t: t["hp"])
            dmg = melee_hit(power2, board["ma"], board["md"])
            target["hp"] -= dmg
            light_casts += 1
            if target["hp"] <= 0 and first_ko is None:
                first_ko = turn
            if tax and target["hp"] > 0:
                tax_left[target["name"]] = 1
        # Slow team: each tries the 4 AP heavy. Tax adds 1 to that cost once.
        for i, actor in enumerate(living(slow)):
            targets = living(fast)
            if not targets:
                continue
            cost = 4 + (1 if tax_left[actor["name"]] else 0)
            if actor["ap"] < cost:
                continue
            actor["ap"] -= cost
            if tax_left[actor["name"]]:
                tax_left[actor["name"]] = 0
            target = min(targets, key=lambda t: t["hp"])
            dmg = melee_hit(power4, board["ma"], board["md"])
            target["hp"] -= dmg
            heavy_casts.append(turn)
            if target["hp"] <= 0 and first_ko is None:
                first_ko = turn
        if drain:
            # Bot landed on both slow bodies at end of turn 1 only.
            if turn == 1:
                drain_turn[0] = True
                drain_turn[1] = True
        if not living(fast) or not living(slow):
            break
    return {
        "first_ko": first_ko,
        "heavy_cast_turns": heavy_casts,
        "light_casts": light_casts,
        "fast_hp": [u["hp"] for u in fast],
        "slow_hp": [u["hp"] for u in slow],
        "fast_alive": sum(1 for u in fast if u["hp"] > 0),
        "slow_alive": sum(1 for u in slow if u["hp"] > 0),
    }


def ai_scores(board, power_spread, power_single):
    """Replays AIChemistryContext weights. Not a full battle.

    Defender reaction +6, attacker-side +4, ally +6, forked/wall +2.
    Advantage share is (1.2-1) * (estimate/cost) * 2. Resist is (0.8-1) * that.
    A plain spread sums both foes. Focus (signature Splinter) scores one foe only.
    risk_marker utility is +30 - ap, and does not look at Already Taxed.
    """
    def per_ap(power, cost, chem):
        est = melee_hit(power, board["ma"], board["md"], chem=1.0)
        return est / max(1, cost)

    def reaction(chem, recipient, exception, cost, power):
        score = (chem - 1.0) * per_ap(power, cost, chem) * 2
        if chem < 1.0 or abs(chem - 1.0) < 1e-9 and recipient is None:
            return score
        if recipient == "ally":
            score += 6
        elif recipient == "self":
            score += 4
        elif recipient == "foe":
            score += 6
        if exception in ("forked", "wall"):
            score += 2
        return score

    spread_cost = 2
    single_cost = 2
    # Two foes: one advantage, one resist.
    adv = reaction(1.2, "foe", None, spread_cost, power_spread)
    res = reaction(0.8, None, None, spread_cost, power_spread)
    both = reaction(1.2, "foe", None, spread_cost, power_spread)
    plain_spread = adv + res
    plain_both = both + both
    focus_on_adv = adv  # Focus scores only the picked foe
    focus_on_res = res
    single_adv = reaction(1.2, "foe", None, single_cost, power_single)
    # Lethal bonus +10 only when the unfocused estimate already KOs.
    est_spread = melee_hit(power_spread, board["ma"], board["md"])
    focus_bonus_would_ko = est_spread < board["hp"] <= int(est_spread * 1.15)
    risk = 30 - 1
    # A taxed foe: chemistry score drops the +6 but keeps the advantage share.
    taxed_bonus = (1.2 - 1.0) * per_ap(power_single, single_cost, 1.2) * 2
    # UtilityStatusAI damaging score: estimate/cost*2 + preview bonus - cost.
    # EstimateDamage does not include the chemistry multiplier.
    est_single = melee_hit(power_single, board["ma"], board["md"])
    est_rare = melee_hit(46, board["ma"], board["md"])
    def util_damage(est, cost, bonus):
        return est / max(1, cost) * 2 + bonus - cost
    return {
        "estimate_spread": est_spread,
        "plain_spread_score": round(plain_spread, 2),
        "plain_both_advantage_score": round(plain_both, 2),
        "focus_pick_advantage_score": round(focus_on_adv, 2),
        "focus_pick_resist_score": round(focus_on_res, 2),
        "focus_both_scores_one_foe": round(both, 2),
        "single_advantage_score": round(single_adv, 2),
        "focus_spread_scores_below_plain": focus_on_adv < plain_spread,
        "focus_undervalues_two_advantage_foes": both < plain_both,
        "focus_15_would_ko_without_lethal_bonus": focus_bonus_would_ko,
        "risk_marker_score": risk,
        "already_taxed_bonus_only": round(taxed_bonus, 2),
        "utility_rare_already_taxed": round(util_damage(est_rare, 2, taxed_bonus), 2),
        "utility_spread_already_taxed": round(util_damage(est_spread, 2, taxed_bonus), 2),
        "risk_marker_beats_rare_hit": risk > util_damage(est_rare, 2, taxed_bonus),
        "risk_marker_beats_spread_chip": risk > util_damage(est_spread, 2, taxed_bonus),
        "single_estimate": est_single,
    }


def main():
    species = hp.parse_species(SNAP)
    play = hp.playable(species)
    board = hp.board_stats(play, 0, 0, 0, 0)
    hps = [s["hp"] for s in play]
    lo, hi = min(hps), max(hps)
    # Median body's own taper percent, same value formula as the HP round.
    med_base = board["label_hp"]
    med_pct = hp.bonus_value(med_base, lo, hi, 36.0, 28.0)
    tapered = hp.csharp_round(med_base * (1 + med_pct / 100))
    # Cycle 0 effective HP is the base when IV and picks are 0. board["hp"] is that.
    moves = hp.parse_moves(SNAP)
    rare_power, rare_n = median_rare_2ap(moves)
    # A 4 AP legendary-band heavy used only for the tempo sketch: median power of 4 AP damaging moves.
    heavy_powers = [m["power"] for m in moves if m["ap"] == 4 and m["power"] > 0 and m["cat"].startswith("Damaging")]
    heavy_power = int(statistics.median(heavy_powers)) if heavy_powers else 56
    spread_powers = [m["power"] for m in moves if m["id"] == "fork_spray"]
    single_powers = [m["power"] for m in moves if m["id"] == "chain_fork"]
    spread_power = spread_powers[0] if spread_powers else 17
    single_power = single_powers[0] if single_powers else 22

    modes = ["bare", "chem12", "burn", "exposed", "corroded", "shatter_m", "shatter_r", "kindled", "leak", "legacy_rug"]
    rows = []
    for mode in modes:
        atk, defn = board["ma"], board["md"]
        if mode == "shatter_r":
            atk, defn = board["ra"], board["rd"]
        base = fight(board["hp"], atk, defn, rare_power, 2, mode)
        tap = fight(board["hp"], atk, defn, rare_power, 2, mode, taper_hp=tapered)
        # fight() uses pool as both the HP bar and the percent base. Passing taper_hp
        # replaces the pool. Percent chips then use the tapered max, which is what we want.
        rows.append({"mode": mode, "now": base, "taper": tap})

    # Fix: fight() with taper_hp still starts defender at tapered, and chip_max uses pool.
    # That is correct. But the call above passes board["hp"] as hp_max and taper_hp separately.
    # chip_max(pool) uses taper_hp when set. Good.

    tempo = {
        "none": tempo_2v2(board, rare_power, heavy_power, tax=False, drain=False),
        "tax": tempo_2v2(board, rare_power, heavy_power, tax=True, drain=False),
        "drain": tempo_2v2(board, rare_power, heavy_power, tax=False, drain=True),
        "tax_and_drain": tempo_2v2(board, rare_power, heavy_power, tax=True, drain=True),
    }
    ai = ai_scores(board, spread_power, single_power)

    # Which riders newly KO by turn 2 relative to bare, on the median body.
    bare_ko = next(r["now"]["ko_turn"] for r in rows if r["mode"] == "bare")
    new_turn2 = []
    for r in rows:
        ko = r["now"]["ko_turn"]
        if ko is not None and ko <= 2 and (bare_ko is None or bare_ko > 2):
            new_turn2.append(r["mode"])
        tap_ko = r["taper"]["ko_turn"]
        r["taper_removes_turn2"] = (ko is not None and ko <= 2 and (tap_ko is None or tap_ko > 2))

    hits = {
        "bare": melee_hit(rare_power, board["ma"], board["md"]),
        "chem12": melee_hit(rare_power, board["ma"], board["md"], chem=1.2),
        "exposed": melee_hit(rare_power, board["ma"], board["md"], chem=1.2, extra=1.15),
        "def_minus_1": melee_hit(rare_power, board["ma"], board["md"], chem=1.2, def_stage=-1),
        "chip6": chip_max(board["hp"], 0.06),
        "chip12": chip_max(board["hp"], 0.12),
        "chip10": chip_max(board["hp"], 0.10),
        "chip8_current": chip_current_no_ko(board["hp"], 0.08),
    }
    out = {
        "hits": hits,
        "board": board,
        "median_base_hp": med_base,
        "taper_pct": med_pct,
        "tapered_hp": tapered,
        "rare_2ap_power": rare_power,
        "rare_2ap_n": rare_n,
        "heavy_4ap_power": heavy_power,
        "heavy_4ap_n": len(heavy_powers),
        "spread_power": spread_power,
        "single_power": single_power,
        "rows": rows,
        "new_turn2_vs_bare": new_turn2,
        "tempo": tempo,
        "ai": ai,
        "notes": [
            "Soak is one button into a still target. The defender does not hit back, except Leak which taxes their action.",
            "Burn re-hits every attacker turn, so tick 1 is 6% and later ticks are 12%.",
            "Exposed multiplies the applying hit and the next turn, matching Resolve-before-damage plus the hold clock.",
            "shatter_m applies Def -1 before the same hit. shatter_r does not, because the drop is Melee Def.",
            "Kindled is one 6% tick per attacker turn. Leak is 10% of max when the leaked side acts.",
            "Tempo 2v2 is bare damage. It isolates Tax and the regen cut. It is not a species sim.",
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("hits", hits)
    print(f"board hp {board['hp']} ma/md {board['ma']}/{board['md']} ra/rd {board['ra']}/{board['rd']} spd {board['spd']}")
    print(f"taper {med_pct:.4f}% -> {tapered}  rare2 {rare_power} (n={rare_n}) heavy4 {heavy_power}")
    for r in rows:
        n, t = r["now"], r["taper"]
        print(f"{r['mode']:12} ko {n['ko_turn']} dot {n['dot_share']:.3f} direct {n['direct']} dot {n['dot']} | taper ko {t['ko_turn']} dot {t['dot_share']:.3f}")
    print("new turn2", new_turn2)
    for k, v in tempo.items():
        print(f"tempo {k}: first_ko {v['first_ko']} heavy {v['heavy_cast_turns']} lights {v['light_casts']} fast_alive {v['fast_alive']} slow_alive {v['slow_alive']}")
    print("ai", json.dumps(ai))


if __name__ == "__main__":
    main()
