#!/usr/bin/env python3
"""PROPOSAL fight clock for AP-drain counterplay (r52).

Does not modify the snapshot. Imports the snapshot's package-N body
(hp_no_caps_sim) and the drain-aware clock (drain_guard_zero_ap_sim).

HP package N stays on for every arm. Damage is expected damage
(roll 0.925, no crit, STAB off) unless a seed jitter is on.
One action per living active. Priority block, then Speed, then team, then slot.
A fight ends on the first KO. Cap 12.

New PROPOSAL arms, on top of the unimplemented decided kit:
  spark_post   holder passive. A selected move of base cost 0 or 1
               still resolves. Action-phase hostile drains wait until
               that move has paid, then take what AP is left.
               Turn-start drains (Memory Leak, Fee Collector) are not delayed.
               No amount cap and no global cap.
  pending_tx   same delay for any selected move, including a 4 AP heavy.
               The costed form of this idea is spark_post.
  dry          Dry Fire (Bot passive: a 0-AP start acts in the priority
               block) and Last Packet (Bot, 0 AP, power 12, gated, wait
               1 turn after casting).
  sparks_gate  the decided Candy sparks, legal only while AP is 1 or less.
  pool_gate    the band-legal pool swaps, with that same gate.
  bot_ping     Ping Strike, Bot, power 14, 1 AP, gated, Candy, Kitsauto only.
  stack        Double-Spend Guard + Spark Post + gated sparks + the decided
               zero-AP moves + Keepalive. Two passive slots, so Dry Fire
               is not also equipped.
  stack_cost   stack with the costed spark powers (16 / 8%).
"""
from __future__ import annotations

import os
import random
import sys
import zlib
from collections import Counter

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap")
os.environ["CB_SNAP"] = SNAP
sys.path.insert(0, os.path.join(SNAP, "Docs/Combat/Design"))

import hp_no_caps_sim as hp  # noqa: E402
import drain_guard_zero_ap_sim as dg  # noqa: E402

m = dg.m

TURN_START_SOURCES = {"memory_leak", "fee_collector"}
GATED_IDS = {
    "packed_shot", "ember_flick", "splinter_shot", "stake_tap",
    "quick_shot", "twin_tap", "core_drill", "ore_tap", "toll_flick",
    "glitch_tap", "ping_strike",
}
PROPOSAL_PASSIVES = {
    "double_spend_guard", "ledger_floor", "cold_wallet", "script_cap",
    "spark_post", "pending_tx", "dry_fire", "chip_post",
}
PUBLISHED_BY2 = dg.PUBLISHED_BY2
BAND_BUILD = dg.BAND_BUILD
GATED_CELLS = (("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late"))
SEEDS = (20261104, 20261105, 20261106, 20261107)

LAST_PACKET = dg.move_dict(
    id="last_packet", type=m.TYPE_ID["Bot"], melee=False,
    power=12, ap=0, acc=90, recharge=2, gate=True,
)
PING = dg.spark("ping_strike", "Bot", 14, False, "C")
PING["gate_ap"] = True

ORIG_DRAIN = dg.hostile_drain
ORIG_FIGHT = dg.fight
RNG_SEED = None


def raw_hit_j(att, dfn, move, cells, mode, soften):
    dmg, rel = dg.raw_hit(att, dfn, move, cells, mode, soften)
    scale = getattr(att, "hurt_scale", 1.0)
    if scale != 1.0:
        dmg *= scale
    if RNG_SEED is None or not dmg:
        return dmg, rel
    key = "|".join((
        str(RNG_SEED), att.sid, str(att.team), str(att.slot),
        str(move.get("id")), str(int(att.hp)), str(int(dfn.hp)),
    ))
    roll = random.Random(zlib.crc32(key.encode()) & 0xFFFFFFFF)
    return dmg * (1.0 + roll.uniform(-0.03, 0.03)), rel


m.raw_hit = raw_hit_j


def should_defer(unit, source):
    if source in TURN_START_SOURCES:
        return False
    if not getattr(unit, "commit_open", False):
        return False
    return True


def hostile_drain(unit, amount, stats, source):
    """DSG still caps the amount. Spark Post / Pending Transaction only reorder."""
    if unit is None or not unit.alive or amount <= 0:
        return 0
    if not should_defer(unit, source):
        return ORIG_DRAIN(unit, amount, stats, source)
    amount = int(amount)
    allowed = amount
    if unit.allowance is not None:
        allowed = min(amount, max(0, unit.allowance - unit.drain_taken))
        blocked = amount - allowed
        if blocked > 0:
            stats["guard_blocked_ap"] += blocked
            stats["guard_block_events"] += 1
    if allowed <= 0:
        return 0
    # Reserve the allowance now. Flush takes the AP, or gives the reserve back.
    unit.drain_taken += allowed
    unit.pending.append((allowed, source))
    stats["deferred_ap"] += allowed
    return 0


dg.hostile_drain = hostile_drain


def flush(unit, stats):
    unit.commit_open = False
    pending = list(getattr(unit, "pending", ()))
    unit.pending = []
    for allowed, source in pending:
        if not unit.alive:
            stats["defer_lost"] += allowed
            unit.drain_taken = max(0, unit.drain_taken - allowed)
            continue
        taken = min(int(unit.ap), int(allowed))
        lost = int(allowed) - taken
        unit.ap -= taken
        if lost:
            unit.drain_taken = max(0, unit.drain_taken - lost)
            stats["defer_lost"] += lost
        if taken:
            stats["drained_ap"] += taken
            stats[f"drain_{source}"] += taken
            stats["defer_landed"] += taken


def add_keep(kit, pid):
    if pid in kit["passives"]:
        return True
    if len(kit["passives"]) >= 2:
        drop = None
        for cur in kit["passives"]:
            if cur not in PROPOSAL_PASSIVES and cur != kit["flagship"]:
                drop = cur
                break
        if drop is None:
            for cur in kit["passives"]:
                if cur != kit["flagship"]:
                    drop = cur
                    break
        if drop is None:
            return False
        kit["passives"].remove(drop)
    kit["passives"].append(pid)
    return True


def mark_gate(kits):
    for kit in kits:
        for mv in kit["attacks"]:
            if mv["id"] in GATED_IDS:
                mv["gate_ap"] = True
    return kits


def apply_package(playable, name):
    if name == "spark_post":
        kits = dg.clone_playable(playable)
        for kit in kits:
            add_keep(kit, "spark_post")
        return kits
    if name in ("pending_tx", "pending_half", "pending_skip"):
        kits = dg.clone_playable(playable)
        for kit in kits:
            add_keep(kit, "pending_tx")
            kit["cost"] = {"pending_half": "half", "pending_skip": "skip"}.get(name)
        return kits
    if name == "chip_post":
        kits = dg.clone_playable(playable)
        for kit in kits:
            add_keep(kit, "chip_post")
        return kits
    if name == "sparks_gate":
        return mark_gate(dg.apply_package(playable, "sparks"))
    if name == "pool_gate":
        return mark_gate(dg.apply_package(playable, "pool"))
    if name == "dry":
        kits = dg.clone_playable(playable)
        for kit in kits:
            if dg.type_ok(kit["sp"], "Bot"):
                add_keep(kit, "dry_fire")
                dg.add_zero(kit, LAST_PACKET)
        return kits
    if name == "bot_ping":
        kits = dg.clone_playable(playable)
        for kit in kits:
            if dg.type_ok(kit["sp"], "Bot"):
                dg.add_attack(kit, PING)
        return mark_gate(kits)
    if name == "stack":
        kits = dg.apply_package(playable, "decided")
        for kit in kits:
            add_keep(kit, "spark_post")
        return mark_gate(kits)
    if name == "stack_cost":
        kits = dg.apply_package(playable, "decided_cost")
        for kit in kits:
            add_keep(kit, "spark_post")
        return mark_gate(kits)
    if name == "denial_stack":
        kits = dg.apply_package(playable, "denial_counter")
        for kit in kits:
            add_keep(kit, "spark_post")
        return mark_gate(kits)
    return dg.apply_package(playable, name)


def opens(u, act):
    mode = getattr(u, "post_mode", None)
    if not mode:
        return False
    kind = act["kind"]
    if mode == "any":
        return kind in ("move", "zero", "wall", "leak", "tax", "escrow", "keepalive")
    if kind == "zero":
        return True
    if kind == "move":
        cap = 2 if mode == "chip" else 1
        return act["move"].get("ap", 99) <= cap
    return False


def prepare(kit, team, copies):
    units = dg.prepare_units(kit, team, copies)
    mode = None
    if "pending_tx" in kit["passives"]:
        mode = "any"
    elif "chip_post" in kit["passives"]:
        mode = "chip"
    elif "spark_post" in kit["passives"]:
        mode = "cheap"
    for u in units:
        u.attacks = [dict(a) for a in kit["attacks"]]
        u.zeros = [dict(z) for z in kit["zeros"]]
        u.pending = []
        u.commit_open = False
        u.post_mode = mode
        u.dry_fire = "dry_fire" in kit["passives"]
        u.cost = kit.get("cost")
        u.hurt_scale = 1.0
        u.skip_next = False
    return units


def call_pick(u, foes, allies, cells, turn):
    saved_atk = u.attacks
    saved_zero = u.zeros
    if u.ap > 1:
        u.attacks = [mv for mv in saved_atk if not mv.get("gate_ap")]
    u.zeros = [z for z in saved_zero if u.cd.get(z["id"], 0) <= 0]
    try:
        return dg.pick(u, foes, allies, cells, turn)
    finally:
        u.attacks = saved_atk
        u.zeros = saved_zero


def fight(kit_a, kit_b, cells, copies, stats=None, pick_fn=None):
    if stats is None:
        stats = Counter()
    a = prepare(kit_a, 0, copies)
    b = prepare(kit_b, 1, copies)
    log = stats.get("_log")
    for turn in range(1, dg.TURN_CAP + 1):
        dg.turn_start(a, b, stats, turn)
        planned = []
        for u in dg.living(a) + dg.living(b):
            foes = b if u.team == 0 else a
            allies = [x for x in (a if u.team == 0 else b) if x is not u]
            if pick_fn is not None:
                act = pick_fn(u, [f for f in foes if f.alive], allies, cells, turn)
            elif getattr(u, "skip_next", False):
                u.skip_next = False
                act = {"kind": "pass"}
                stats["skip_served"] += 1
            else:
                act = call_pick(u, [f for f in foes if f.alive], allies, cells, turn)
            if u.dry_fire and u.started_zero and act.get("kind") != "pass":
                act["prior"] = True
                stats["dry_fire_pri"] += 1
            u.commit_open = opens(u, act)
            if act.get("kind") == "move":
                bucket = "choice_ap1" if u.ap <= 1 else "choice_rich"
                stats[bucket] += 1
                if act["move"].get("gate_ap"):
                    stats["choice_gated"] += 1
            planned.append((u, act))
        planned.sort(key=lambda row: (
            0 if row[1].get("prior") else 1,
            -row[0].speed(),
            row[0].team,
            row[0].slot,
        ))
        for u, act in planned:
            if log is not None:
                before = {
                    (s.team, s.slot): (s.sid, s.hp, tuple(sorted(s.statuses)))
                    for s in dg.living(a) + dg.living(b)
                }
            if not u.alive:
                flush(u, stats)
                continue
            foes = b if u.team == 0 else a
            allies = [x for x in (a if u.team == 0 else b) if x is not u]
            if not dg.living(foes) and act["kind"] not in ("pass", "keepalive", "escrow", "zero"):
                flush(u, stats)
                continue
            saved_pending = list(u.pending)
            if saved_pending and u.cost == "half":
                u.hurt_scale = 0.5
                stats["half_hits"] += 1
            dg.execute(u, act, foes, allies, cells, stats, turn)
            u.hurt_scale = 1.0
            if saved_pending and u.cost == "skip" and act.get("kind") != "pass":
                u.skip_next = True
                stats["skip_armed"] += 1
            flush(u, stats)
            if log is not None:
                gained = []
                seen = set()
                for s in a + b:
                    key = (s.team, s.slot)
                    if key not in before:
                        continue
                    seen.add(key)
                    sid0, old_hp, old_st = before[key]
                    new_st = tuple(sorted(s.statuses))
                    extra = [st for st in new_st if st not in old_st]
                    if extra or abs(s.hp - old_hp) > 0.5 or not s.alive:
                        gained.append(
                            f"{sid0}#{s.slot}:hp{old_hp:.0f}->{s.hp:.0f}:{','.join(extra) or '-'}"
                        )
                who = act.get("id") or (act.get("move") or {}).get("id", act["kind"])
                log.append(
                    f"T{turn} {u.sid}#{u.slot} spd={u.speed():.0f} ap_left={u.ap} "
                    f"{act['kind']}:{who} prior={int(bool(act.get('prior')))} | {'; '.join(gained)}"
                )
            if dg.wiped(a) or dg.wiped(b):
                killer = 0 if dg.wiped(b) and not dg.wiped(a) else 1 if dg.wiped(a) and not dg.wiped(b) else u.team
                return turn, killer, stats
        dg.end_turn(a, b, stats, turn)
        if dg.wiped(a) or dg.wiped(b):
            killer = 0 if dg.wiped(b) and not dg.wiped(a) else 1 if dg.wiped(a) and not dg.wiped(b) else None
            return turn, killer, stats
    return dg.TURN_CAP + 1, None, stats


def run_grid(playable, cells, name, bands=None):
    kits = apply_package(playable, name)
    by_id = {k["sp"]["id"]: k for k in kits}
    dg.ANTI_IDS.update({
        "spark_post", "chip_post", "pending_tx", "dry_fire", "last_packet", "ping_strike",
    })
    arches = {sid: dg.archetype(kit) for sid, kit in by_id.items()}
    grid = {}
    casts = Counter()
    use_bands = bands or tuple(BAND_BUILD)
    for band in use_bands:
        hp.CTX["build"] = BAND_BUILD[band]
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            turns = []
            pair_rows = []
            stats = Counter()
            for ka0, kb0 in hp.pairs(playable):
                ka = by_id[ka0["sp"]["id"]]
                kb = by_id[kb0["sp"]["id"]]
                turn, killer, stats = fight(ka, kb, cells, copies, stats)
                turns.append(turn)
                pair_rows.append((ka["sp"]["id"], kb["sp"]["id"], turn, killer))
            k2 = sum(1 for t in turns if t <= 2)
            grid[(fmt, band)] = {
                "n": len(turns),
                "by2": k2 / len(turns),
                "by2_n": k2,
                "mean": sum(turns) / len(turns),
                "median": sorted(turns)[len(turns) // 2],
                "zero_starts": stats["zero_starts"],
                "entries": stats["entries"],
                "starved": stats["starved"],
                "fizzle": stats["fizzle"],
                "guard_blocked_ap": stats["guard_blocked_ap"],
                "drained_ap": stats["drained_ap"],
                "defer_lost": stats["defer_lost"],
                "defer_landed": stats["defer_landed"],
                "deferred_ap": stats["deferred_ap"],
                "passes": stats["passes"],
                "max_zero_run": stats["max_zero_run"],
                "dry_fire_pri": stats["dry_fire_pri"],
                "choice_ap1": stats["choice_ap1"],
                "choice_rich": stats["choice_rich"],
                "choice_gated": stats["choice_gated"],
                "half_hits": stats["half_hits"],
                "skip_served": stats["skip_served"],
                "pairs": pair_rows,
            }
            for key, val in stats.items():
                if key.startswith("cast_") or key.startswith("drain_"):
                    casts[(fmt, band, key)] += val
    return {"name": name, "grid": grid, "arches": arches, "casts": casts, "kits": by_id}


def paired_delta(pkg, base, fmt, band):
    pa = pkg["grid"][(fmt, band)]["pairs"]
    pb = base["grid"][(fmt, band)]["pairs"]
    deltas = [x[2] - y[2] for x, y in zip(pa, pb)]
    return sum(deltas) / len(deltas)


def matchup(pkg, fmt, band):
    arches = pkg["arches"]
    bucket = {}
    for sa, sb, turn, killer in pkg["grid"][(fmt, band)]["pairs"]:
        rec = bucket.setdefault((arches[sa], arches[sb]), {"n": 0, "w": 0, "turns": 0})
        rec["n"] += 1
        rec["turns"] += turn
        if killer == 0:
            rec["w"] += 1
    return bucket


def bot_row(pkg, fmt, band, sid="kitsauto"):
    rows = [r for r in pkg["grid"][(fmt, band)]["pairs"] if r[0] == sid]
    if not rows:
        return 0, 0, 0.0
    wins = sum(1 for r in rows if r[3] == 0)
    mean = sum(r[2] for r in rows) / len(rows)
    return wins, len(rows), mean


def parity(playable, cells):
    """Baseline 1v1 mid must match the unmodified drain clock."""
    hp.CTX["build"] = "C2"
    kits = {k["sp"]["id"]: k for k in playable}
    mismatch = 0
    n = 0
    for ka0, kb0 in hp.pairs(playable):
        ka, kb = kits[ka0["sp"]["id"]], kits[kb0["sp"]["id"]]
        t_old, k_old, _ = ORIG_FIGHT(ka, kb, cells, 1, Counter())
        t_new, k_new, _ = fight(ka, kb, cells, 1, Counter())
        n += 1
        if t_old != t_new or k_old != k_new:
            mismatch += 1
    return n, mismatch


def tempo_slice(world):
    """2v2: a slow 4 AP banker versus two copies of a faster 2 AP species."""
    species = world["species"]
    moves = world["moves"]
    pools = world["pools"]
    playable = {k["sp"]["id"]: k for k in world["playable"]}

    def spd(sid):
        return species[sid]["spd"]

    fours = []
    for sid, kit in playable.items():
        for mv in kit["attacks"]:
            if mv["ap"] >= 4 and mv["power"] > 0:
                fours.append((spd(sid), sid, mv["id"], mv["power"], mv["ap"]))
    fours.sort()
    heavy_sid = fours[0][1]
    heavy_move = fours[0][2]
    candidates = []
    for sid, kit in playable.items():
        if sid == heavy_sid:
            continue
        twos = [mv for mv in kit["attacks"] if mv["ap"] == 2 and mv["power"] > 0]
        if twos and spd(sid) > spd(heavy_sid):
            candidates.append((spd(sid), sid))
    candidates.sort(reverse=True)
    fast_sid = candidates[0][1]
    hp.CTX["build"] = "C2"

    def pick_fn(u, foes, allies, cells, turn):
        if u.sid == heavy_sid:
            if turn == 1:
                return {"kind": "pass"}
            fours_now = [
                mv for mv in u.attacks
                if mv["ap"] >= 4 and mv["power"] > 0 and u.cd.get(mv["id"], 0) <= 0
                and m.move_cost(u, mv, "current") <= u.ap
            ]
            if fours_now:
                best = max(fours_now, key=lambda mv: m.preview(u, foes, mv, cells, "current", False)[0])
                return {"kind": "move", "move": best, "prior": best.get("prior", False)}
            return call_pick(u, foes, allies, cells, turn)
        twos = [
            mv for mv in u.attacks
            if mv["ap"] == 2 and mv["power"] > 0 and u.cd.get(mv["id"], 0) <= 0
            and m.move_cost(u, mv, "current") <= u.ap
        ]
        if twos:
            best = max(twos, key=lambda mv: m.preview(u, foes, mv, cells, "current", False)[0])
            return {"kind": "move", "move": best, "prior": best.get("prior", False)}
        return call_pick(u, foes, allies, cells, turn)

    log = []
    stats = Counter()
    stats["_log"] = log
    # Two fast foes, one heavy and one copy of the heavy's partner slot: the heavy species twice
    # would bank both. Use one heavy kit vs two fast kits by copies=2 on each side, and only
    # the heavy side banks. copies=2 means two of the same species. That is the brief's shape:
    # two faster actives each land a 2 AP hit before the slow side's 4 AP move.
    turn, killer, _ = fight(
        playable[heavy_sid], playable[fast_sid], world["cells"], 2, stats, pick_fn=pick_fn)
    speeds = sorted(
        ((species[s]["spd"], s) for s in playable),
    )
    return {
        "heavy": heavy_sid,
        "heavy_move": heavy_move,
        "heavy_spd": spd(heavy_sid),
        "fast": fast_sid,
        "fast_spd": spd(fast_sid),
        "turn": turn,
        "killer": killer,
        "log": log,
        "speeds": speeds,
        "fours": fours,
        "move_row": moves.get(heavy_move, {}),
        "fast_pool": pools[fast_sid],
    }


def trace_leak(world):
    """Keyper versus Humpacked, turn-start AP, baseline vs Double-Spend Guard vs Spark Post."""
    playable = world["playable"]
    by = {k["sp"]["id"]: k for k in playable}
    if "keyper" not in by or "humpacked" not in by:
        return []
    hp.CTX["build"] = "C2"
    lines = []
    for name in ("baseline", "dsg", "spark_post"):
        kits = {k["sp"]["id"]: k for k in apply_package(playable, name)}
        dg.TRACE = []
        stats = Counter()
        turn, killer, stats = fight(kits["keyper"], kits["humpacked"], world["cells"], 1, stats)
        starts = [ln for ln in dg.TRACE if ln.startswith("T2 start") or ln.startswith("T1 start")]
        dg.TRACE = None
        lines.append((name, turn, killer, starts, stats["drained_ap"], stats["guard_blocked_ap"], stats["fizzle"], stats["defer_lost"]))
    return lines


def cell_line(name, fmt, band, cell, base_cell, delta, ceil_n):
    m6 = "na"
    if (fmt, band) in GATED_CELLS:
        m6 = "pass" if cell["by2_n"] <= ceil_n and delta >= -0.02 - 1e-9 else "FAIL"
    zero = cell["zero_starts"] / cell["entries"] if cell["entries"] else 0.0
    starve = cell["starved"] / cell["entries"] if cell["entries"] else 0.0
    return (
        f"CELL {name} {fmt} {band} n={cell['n']} mean={cell['mean']:.4f} dMean={delta:.4f} "
        f"by2={cell['by2']:.4f} by2_n={cell['by2_n']} ceil_n={ceil_n} m6={m6} "
        f"zero={zero:.4f} starve={starve:.4f} passes={cell['passes']} fizzle={cell['fizzle']} "
        f"drained={cell['drained_ap']} blocked={cell['guard_blocked_ap']} "
        f"defer_lost={cell['defer_lost']} defer_landed={cell['defer_landed']} "
        f"median={cell['median']} dry={cell['dry_fire_pri']} "
        f"choice1={cell['choice_ap1']} choiceRich={cell['choice_rich']} choiceGated={cell['choice_gated']} "
        f"half={cell['half_hits']} skips={cell['skip_served']}"
    )


def emit(world, results, nclock, tempo, traces, parity_n, parity_bad):
    lines = []
    lines.append(f"PARITY n={parity_n} mismatch={parity_bad}")
    lines.append(
        f"BOARD playable={len(world['playable'])} lo={world['lo']} hi={world['hi']}"
    )
    for fmt, band in (("1v1", "early"), ("1v1", "mid"), ("1v1", "late"),
                      ("2v2", "early"), ("2v2", "mid"), ("2v2", "late")):
        cell = nclock[(fmt, band)]
        pub = PUBLISHED_BY2[(fmt, band)]
        lines.append(
            f"NCLK {fmt} {band} n={cell['n']} by2={cell['by2']:.4f} pub={pub:.3f} "
            f"gap={cell['by2'] - pub:.4f} by2_n={cell['by2_n']} mean={cell['mean']:.4f}"
        )
    base = results["baseline"]
    for name, pkg in results.items():
        for fmt, band in pkg["grid"]:
            cell = pkg["grid"][(fmt, band)]
            delta = 0.0 if name == "baseline" else paired_delta(pkg, base, fmt, band)
            ceil_n = nclock[(fmt, band)]["by2_n"]
            lines.append(cell_line(name, fmt, band, cell, base["grid"][(fmt, band)], delta, ceil_n))
        bucket = matchup(pkg, "1v1", "mid")
        for key in sorted(bucket):
            rec = bucket[key]
            lines.append(
                f"MATCH {name} 1v1 mid {key[0]}>{key[1]} n={rec['n']} "
                f"win={rec['w'] / rec['n']:.4f} mean={rec['turns'] / rec['n']:.4f}"
            )
        wins, n, mean = bot_row(pkg, "1v1", "mid")
        lines.append(f"BOT {name} 1v1 mid kitsauto wins={wins} n={n} mean={mean:.4f}")
        for (fmt, band, key), val in sorted(pkg["casts"].items()):
            if fmt == "1v1" and band == "mid" and val:
                lines.append(f"CAST {name} {fmt} {band} {key}={val}")
        for sid, kit in sorted(pkg["kits"].items()):
            old = set()
            for bkit in world["playable"]:
                if bkit["sp"]["id"] == sid:
                    old = set(bkit["passives"])
            new = set(kit["passives"])
            if new != old:
                lines.append(f"SLOTS {name} {sid} {','.join(sorted(old)) or '-'} -> {','.join(sorted(new))}")
    lines.append(
        f"TEMPO heavy={tempo['heavy']} spd={tempo['heavy_spd']} move={tempo['heavy_move']} "
        f"fast={tempo['fast']} spd={tempo['fast_spd']} turn={tempo['turn']} killer={tempo['killer']}"
    )
    for spd, sid, mid, power, ap in tempo["fours"]:
        lines.append(f"TEMPO4 spd={spd} {sid} {mid} power={power} ap={ap}")
    for spd, sid in tempo["speeds"]:
        lines.append(f"TEMPOSPD {sid} {spd}")
    for ln in tempo["log"]:
        lines.append("TEMPOLOG " + ln)
    for name, turn, killer, starts, drained, blocked, fizzle, lost in traces:
        lines.append(
            f"TRACE {name} turn={turn} killer={killer} drained={drained} blocked={blocked} "
            f"fizzle={fizzle} defer_lost={lost}"
        )
        for st in starts:
            lines.append(f"TRACELOG {name} {st}")
    return lines


def seed_span(playable, cells, nclock, names):
    """Same pairs, ±3% hit jitter, four seeds. Delta is versus the jittered baseline."""
    lines = []
    global RNG_SEED
    spans = {name: {cell: [] for cell in GATED_CELLS} for name in names if name != "baseline"}
    for seed in SEEDS:
        print(f"seed {seed}", file=sys.stderr)
        RNG_SEED = seed
        seeded = {}
        for name in names:
            seeded[name] = run_grid(playable, cells, name, bands=("mid", "late"))
        RNG_SEED = None
        base = seeded["baseline"]
        for name, pkg in seeded.items():
            if name == "baseline":
                continue
            for fmt, band in GATED_CELLS:
                cell = pkg["grid"][(fmt, band)]
                delta = paired_delta(pkg, base, fmt, band)
                ceil_n = nclock[(fmt, band)]["by2_n"]
                over = int(cell["by2_n"] > ceil_n)
                short = int(delta < -0.02 - 1e-9)
                lines.append(
                    f"SEED {name} {seed} {fmt} {band} dMean={delta:.4f} "
                    f"by2_n={cell['by2_n']} ceil_n={ceil_n} over={over} short={short} mean={cell['mean']:.4f}"
                )
                spans[name][(fmt, band)].append((delta, cell["by2_n"], over, short))
    for name, cells_ in spans.items():
        for (fmt, band), rows in cells_.items():
            dmin = min(r[0] for r in rows)
            dmax = max(r[0] for r in rows)
            bmin = min(r[1] for r in rows)
            bmax = max(r[1] for r in rows)
            overs = sum(r[2] for r in rows)
            shorts = sum(r[3] for r in rows)
            lines.append(
                f"SEEDSPAN {name} {fmt} {band} dMin={dmin:.4f} dMax={dmax:.4f} "
                f"by2min={bmin} by2max={bmax} overs={overs} shorts={shorts} seeds={len(rows)}"
            )
    return lines


def main():
    world = dg.prepare_world()
    hp.CTX["opt"] = "N"
    n_par, bad = parity(world["playable"], world["cells"])
    nclock = dg.n_clock(world["playable"], world["cells"])
    names = (
        "baseline", "dsg", "spark_post", "chip_post", "pending_tx", "pending_half", "pending_skip",
        "sparks", "sparks_gate",
        "pool", "pool_gate", "zero", "zero_plus", "dry", "decided", "stack",
        "stack_cost", "denial", "denial_stack", "bot_ping",
    )
    results = {}
    for name in names:
        print(f"run {name}", file=sys.stderr)
        results[name] = run_grid(world["playable"], world["cells"], name)
    tempo = tempo_slice(world)
    traces = trace_leak(world)
    lines = emit(world, results, nclock, tempo, traces, n_par, bad)
    seed_names = (
        "baseline", "dsg", "spark_post", "chip_post", "pending_tx", "pending_half",
        "pending_skip", "sparks_gate",
        "pool", "pool_gate", "dry", "stack", "stack_cost", "denial_stack",
    )
    print("run seeds", file=sys.stderr)
    lines.extend(seed_span(world["playable"], world["cells"], nclock, seed_names))
    text = "\n".join(lines)
    out_path = os.environ.get("CB_SIM_OUT")
    if out_path:
        with open(out_path, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
    if os.environ.get("CB_QUIET") != "1":
        print(text)
    return {
        "parity_bad": bad,
        "nclock": nclock,
        "results": results,
        "tempo": tempo,
        "traces": traces,
        "text": text,
    }


if __name__ == "__main__":
    main()
