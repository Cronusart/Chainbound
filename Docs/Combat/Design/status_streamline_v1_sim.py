#!/usr/bin/env python3
"""Bounded 2v2 for STATUS_REACTIONS_STREAMLINE_V1.

Imports the round-22 projected-meta sim and corrects two snapshot divergences
before measuring stage-folds:

1. Kindling applies Kindled for 1 turn (CombatResolver.ApplyStatus duration 1).
   The imported sim hardcoded 2.
2. Utility statuses and stages follow move targeting. AllAllies / Self land on
   allies. AllEnemies lands on every foe. The imported sim put every utility
   status on the lowest-HP foe, so Shard Partition slowed the enemy.

Chemistry reactions are still not applied. This file measures move riders
(stages, statuses, AP, turn order). It does not retune the 57-cell matrix.
Next-hit multipliers (Staggered, Surging, Exploit Mark) and spread
(Broadcast, Splinter) are not in the parent sim, so those moves are omitted.

Usage:
  python3 status_streamline_v1_sim.py <snapshot> [trials] [out_json]
"""
from __future__ import annotations

import importlib.util
import json
import random
import sys
from pathlib import Path

PM_PATH = Path("/tmp/cb/r22/projected_meta_2v2_sim.py")
SPEC = importlib.util.spec_from_file_location("projected_meta_2v2_sim", PM_PATH)
pm = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pm)

# Permanent StageChanges stand-in for a data-fold that deletes the status.
# These are NOT duration-equivalent. The check uses them to show the fight
# delta of the naive fold. A timed fold that keeps the status is the baseline.
FOLD_STAGES = {
    "fuel_surge": "MeleeAtk:2:1.0:true|MeleeDef:-2:1.0:true",
    "immovable_stance": "MeleeDef:2:1.0:true",
    "sear_field": "MeleeAtk:-1:1.0:false",
    "majority_pressure": "Speed:-1:1.0:false",
    "bot_swarm": "MeleeAtk:-1:1.0:false|MeleeDef:-1:1.0:false",
    "verification_lock": "MeleeAtk:-1:1.0:false|MeleeDef:-1:1.0:false|Speed:-1:1.0:false",
    # false + AllAllies targeting: the stage lands on each ally, matching the status.
    "shard_partition": "Speed:1:1.0:false",
    "yield_spike": "MeleeDef:2:1.0:true",
    "deflation_mark": "MeleeAtk:-1:1.0:false",
}

HORIZON = 12


def compile_move(row):
    mv = pm.compile_move(row)
    mv["targeting"] = row.get("Targeting") or "SingleEnemy"
    mv["_util"] = row.get("UtilityEffects") or ""
    return mv


def fold_row(row, stages):
    out = dict(row)
    out["StatusEffects"] = ""
    prev = (out.get("StageChanges") or "").strip()
    out["StageChanges"] = "|".join(p for p in (prev, stages) if p)
    return out


def add_stage(u, stat, d):
    pm.add_stage(u, stat, d)


def apply_status(world, u, sid, dur):
    pm.apply_status(world, u, sid, dur)


def living(group):
    return [u for u in group if u.alive]


def dests_for(actor, mv, allies, foes, self_flag):
    if self_flag or mv["targeting"] == "Self":
        return [actor]
    if mv["targeting"] in ("AllAllies", "SingleAlly"):
        allies_live = living(allies)
        if mv["targeting"] == "SingleAlly":
            others = [a for a in allies_live if a is not actor]
            return others[:1] or [actor]
        return allies_live or [actor]
    foes_live = living(foes)
    if not foes_live:
        return []
    if mv["targeting"] == "AllEnemies":
        return foes_live
    return [min(foes_live, key=lambda f: f.hp)]


def deal(world, rng, actor, mv, foes, allies):
    targets = living(foes) if mv["aoe"] else (
        [min(living(foes), key=lambda f: f.hp)] if living(foes) else []
    )
    landed_any = False
    for t in targets:
        if not t.alive:
            continue
        n = mv["hmin"] if mv["hmin"] == mv["hmax"] else rng.randint(mv["hmin"], mv["hmax"])
        tname = pm.resolved_type(mv, actor.spec["type"])
        cm = pm.chem_mult(world, tname, t.spec["type"])
        cond = 1.0
        if mv["cond"] > 1 and t.debuffs() >= max(1, mv["cond_n"]):
            cond = mv["cond"]
        if mv["faster"] and actor.espd() > t.espd():
            cond = max(cond, mv["faster"])
        if mv["partner"]:
            buffed = sum(1 for a in allies if a is not actor and a.alive and any(v > 0 for v in a.st.values()))
            cond *= min(mv["cap"], 1 + mv["per"] * buffed)
        if mv["rand"]:
            cond *= rng.choice(mv["rand"])
        once_done = False
        for _ in range(n):
            if not t.alive:
                break
            if rng.random() > mv["acc"] * pm.smult(actor.st["acc"]) / pm.smult(t.st["eva"]):
                continue
            atk = (actor.spec["ma"] if mv["melee"] else actor.spec["ra"]) * pm.smult(
                actor.st["ma"] if mv["melee"] else actor.st["ra"]
            )
            dfn = (t.spec["md"] if mv["melee"] else t.spec["rd"]) * pm.smult(
                t.st["md"] if mv["melee"] else t.st["rd"]
            )
            roll = world["rmin"] + (world["rmax"] - world["rmin"]) * rng.random()
            dmg = (mv["power"] * (atk / max(1, dfn)) * roll + 1) * cm * cond
            if rng.random() < world["crit_p"]:
                dmg *= world["crit_m"]
            dmg = max(1, int(dmg))
            t.hp -= dmg
            landed_any = True
            if t.hp <= 0:
                t.hp, t.alive = 0, False
                break
            if not mv["once"]:
                for stat, d, p, me in mv["stages"]:
                    if rng.random() < p:
                        add_stage(actor if me else t, stat, d)
                once_done = True
            # Snapshot: kindling marks for 1 turn, and only if the foe is still alive.
            if "kindling" in actor.passives and t.alive and not t.has("Kindled"):
                apply_status(world, t, "Kindled", 1)
        if landed_any and mv["once"] and not once_done:
            for stat, d, p, me in mv["stages"]:
                if rng.random() < p:
                    add_stage(actor if me else t, stat, d)
        if landed_any and t.alive:
            for sid, dur, p, me in mv["statuses"]:
                if rng.random() < p:
                    apply_status(world, actor if me else t, sid, dur)
    if landed_any and mv["surcharge"]:
        actor.sur = 1
    if landed_any and mv["drain"] and not mv["drain_allies"]:
        for t in targets:
            if t.alive:
                t.ap = max(0, t.ap - mv["drain"])
                t.drained_this_turn = True
    return landed_any


def act(world, rng, actor, mv, allies, foes):
    cost = mv["ap"] + actor.sur
    if actor.ap < cost:
        return
    actor.ap -= cost
    actor.sur = 0
    if mv["recharge"]:
        actor.recharge[mv["id"]] = mv["recharge"]
    if mv["feint"]:
        actor.dodge = True
        actor.feint_used = True
        return
    if mv["wall"]:
        actor.wall = dict(mv["wall"])
        return
    if mv["gain"]:
        actor.ap = min(world["ap_cap"], actor.ap + mv["gain"])
    if mv["drain_allies"]:
        for a in allies:
            if a is not actor and a.alive:
                a.ap = 0
                a.drained_this_turn = True
        actor.ap = 0
    if mv["power"] > 0:
        deal(world, rng, actor, mv, foes, allies)
        return
    for stat, d, p, me in mv["stages"]:
        if rng.random() >= p:
            continue
        for dest in dests_for(actor, mv, allies, foes, me):
            add_stage(dest, stat, d)
    for sid, dur, p, me in mv["statuses"]:
        if rng.random() >= p:
            continue
        for dest in dests_for(actor, mv, allies, foes, me):
            apply_status(world, dest, sid, dur)
    if mv["util_stage"]:
        for f in living(foes):
            if "Accuracy:-1" in mv.get("_util", ""):
                add_stage(f, "Accuracy", -1)
            if "Evasion:-1" in mv.get("_util", ""):
                add_stage(f, "Evasion", -1)


def end_turn(world, rng, team):
    pm.end_turn(world, rng, team)


def battle(world, spec, kit_a, kit_b, seed, opener):
    rng = random.Random(seed)
    A = [pm.U("A", spec, kit_a, []), pm.U("A", spec, kit_a, [])]
    B = [pm.U("B", spec, kit_b, []), pm.U("B", spec, kit_b, [])]
    for u in A + B:
        u.opened = False
    for turn in range(1, HORIZON + 1):
        live = [u for u in A + B if u.alive]
        for u in live:
            u.ap = min(world["ap_cap"], u.ap + world["ap_turn"])
            u.drained_this_turn = False

        def bracket(u):
            foes = living(B if u in A else A)
            if not foes:
                return 0
            mv = pm.choose(world, u, foes, A if u in A else B)
            return 1 if mv and mv["prio"] else 0

        order = sorted(live, key=lambda u: (-bracket(u), -u.espd(), rng.random()))
        for u in order:
            if not u.alive:
                continue
            foes = living(B if u in A else A)
            allies = A if u in A else B
            if not foes:
                break
            if u.has("GlitchedMind") and rng.random() < 0.5:
                continue
            mv = None
            if not u.opened:
                for cand in u.kit:
                    if cand["id"] == opener and u.ap >= cand["ap"] + u.sur and u.recharge.get(cand["id"], 0) <= 0:
                        mv = cand
                        u.opened = True
                        break
            if mv is None:
                mv = pm.choose(world, u, foes, allies)
            if mv is None:
                continue
            act(world, rng, u, mv, allies, foes)
        end_turn(world, rng, A)
        end_turn(world, rng, B)
        if not any(u.alive for u in A) or not any(u.alive for u in B):
            break
    ha = sum(u.hp for u in A if u.alive)
    hb = sum(u.hp for u in B if u.alive)
    if ha > hb:
        winner = 0
    elif hb > ha:
        winner = 1
    else:
        winner = None
    return winner, ha, hb


def median_spec(world, type_name):
    rows = list(world["species"].values())
    def med(key):
        vals = sorted(r[key] for r in rows)
        return vals[len(vals) // 2]
    type_idx = pm.TYPES.index(type_name) if type_name in pm.TYPES else 1
    return dict(
        id="carrier", type=type_idx, rarity=2,
        hp=med("hp"), ma=med("ma"), md=med("md"), ra=med("ra"), rd=med("rd"), spd=med("spd"),
    )


def kit_of(world, move_ids):
    out = []
    for mid in move_ids:
        row = world["moves"].get(mid)
        if row:
            out.append(compile_move(row))
    return out


def run(snapshot, trials, seed=20261029):
    world = pm.load_world(Path(snapshot))
    # Parent choose() calls expected_score, which does not need our compile.
    # Our kits carry targeting. choose/expected_score ignore unknown keys.
    results = []
    support = ["baseline_striker", "baseline_shot"]
    for i, (mid, stages) in enumerate(FOLD_STAGES.items()):
        row = world["moves"][mid]
        base_row = dict(row)
        folded = fold_row(row, stages)
        spec = median_spec(world, row["BaseType"] if row["BaseType"] not in ("", "None") else "Node")
        kit_base = kit_of(world, [mid] + support)
        # Rebuild folded kit from the mutated row without touching the world dict.
        saved = world["moves"][mid]
        world["moves"][mid] = folded
        kit_fold = kit_of(world, [mid] + support)
        world["moves"][mid] = saved
        # Head-to-head: side A keeps the timed status, side B uses permanent stages.
        # A rate near 0.5 means the naive data-fold did not move the fight.
        aw = 0.0
        for t in range(trials):
            w, _, _ = battle(world, spec, kit_base, kit_fold, seed + i * 10007 + t, mid)
            aw += (w == 0) + 0.5 * (w is None)
        rate = aw / trials
        results.append(dict(
            move=mid,
            rarity=row["Rarity"],
            type=row["BaseType"],
            trials=trials,
            timed_status_win=round(rate, 4),
            permanent_fold_win=round(1.0 - rate, 4),
            delta_from_half=round(rate - 0.5, 4),
            fold_stages=stages,
            flag=abs(rate - 0.5) >= 0.08,
            note="Both sides open with this move, then the parent AI. A keeps the timed status. B uses permanent StageChanges. Flag if A's win rate is outside 0.42-0.58.",
        ))
        print(f"SIM {mid} timed={rate:.3f} permanent={1-rate:.3f} from_half={rate-0.5:+.3f}", flush=True)
    return dict(
        trials=trials,
        horizon=HORIZON,
        seed=seed,
        divergences_fixed=[
            "kindling duration 1 (parent projected_meta_2v2_sim.py deal() hardcoded 2)",
            "utility AllAllies/Self no longer applied to the lowest foe",
        ],
        not_modeled=[
            "chemistry reaction bodies (matrix still only scales damage)",
            "Broadcast/Splinter spread",
            "Staggered/Surging/ExploitMark/Amplified next-hit multipliers",
            "DamageIntercept redirect",
            "Firewall projectile charge",
            "bench recharge",
            "Encrypted Seal",
        ],
        results=results,
    )


def main():
    snapshot = sys.argv[1]
    trials = int(sys.argv[2]) if len(sys.argv) > 2 else 24
    out = Path(sys.argv[3] if len(sys.argv) > 3 else "/opt/cursor/artifacts/status_streamline_v1_sim.json")
    payload = run(snapshot, trials)
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"WROTE {out}")


if __name__ == "__main__":
    main()
