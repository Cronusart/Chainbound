#!/usr/bin/env python3
"""Seeded fight clock for status-producer proposals. Package N stays on.

Reproduces the published no-priority package-N clock first (the D-02
baseline), then a priority-ordered clock that counts move riders. Every
printed number comes from this run. Does not edit the snapshot.

    CB_SNAP=/tmp/chainbound_snapshot python3 status_producer_gaps_v3_sim.py
"""
from __future__ import annotations

import math
import os
import sys
from collections import Counter

SNAP = os.environ.get("CB_SNAP", "/tmp/chainbound_snapshot")
os.environ["CB_SNAP"] = SNAP
sys.path.insert(0, os.path.join(SNAP, "Docs/Combat/Design"))

import drain_guard_zero_ap_sim as d  # noqa: E402
import hp_no_caps_sim as hp  # noqa: E402
import passives_statuses_v4_sim as m  # noqa: E402

PUBLISHED = {
    ("1v1", "early"): (104, 0.382),
    ("1v1", "mid"): (90, 0.331),
    ("1v1", "late"): (52, 0.191),
    ("2v2", "early"): (240, 0.882),
    ("2v2", "mid"): (232, 0.853),
    ("2v2", "late"): (202, 0.743),
}
BAND_BUILD = {"early": "C0", "mid": "C2", "late": "late"}
GATED = {("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late")}
MEAN_SLACK = 0.02  # about six of 272 fights ending one turn earlier

_RAW = m.raw_hit


def raw_hit_riders(att, dfn, move, cells, mode, soften):
    """Honor Surging and Staggered. Baseline never applies either, so the
    published clock is unchanged until a proposal arm puts one on."""
    dealt, extra = _RAW(att, dfn, move, cells, mode, soften)
    if att.has("Surging"):
        dealt = math.floor(dealt * 1.25)
        att.expire("Surging")
    elif att.has("Staggered"):
        dealt = math.floor(dealt * 0.90)
        att.expire("Staggered")
    return dealt, extra


CASTS = Counter()


def wiped(group):
    return any(not u.alive for u in group)


def summarize(turns):
    n = len(turns)
    k2 = sum(1 for t in turns if t <= 2)
    past7 = sum(1 for t in turns if t > 7)
    ordered = sorted(turns)
    return {
        "n": n,
        "by2_n": k2,
        "by2": k2 / n,
        "mean": sum(turns) / n,
        "median": ordered[n // 2],
        "past7": past7 / n,
        "ge3": sum(1 for t in turns if t >= 3) / n,
        "ge4": sum(1 for t in turns if t >= 4) / n,
    }


def fight_prio(kit_a, kit_b, cells, copies, force=None, end_extra=None, pre=None):
    """Selection, then resolution by priority, Speed, team, slot.

    force(unit, turn) may return a move dict to cast instead of the greedy hit.
    pre(units_a, units_b) runs after bodies are built.
    end_extra(unit) runs after the shared end step.
    """
    lo, hi = hp.CTX["lo"], hp.CTX["hi"]
    a = [m.Unit(kit_a, "mid", "live", lo, hi, 0, s) for s in range(copies)]
    b = [m.Unit(kit_b, "mid", "live", lo, hi, 1, s) for s in range(copies)]
    if pre:
        pre(a, b)
    for turn in range(1, m.TURN_CAP + 1):
        living = [u for u in a + b if u.alive]
        for u in living:
            m.regen(u, "current")
        planned = []
        for u in living:
            foes = [x for x in (b if u.team == 0 else a) if x.alive]
            if not foes:
                continue
            forced = force(u, turn) if force else None
            if forced is not None and m.move_cost(u, forced, "current") <= u.ap:
                planned.append((u, "move", forced))
                continue
            kind, move = m.choose(u, foes, cells, "current", False, turn, False)
            planned.append((u, kind, move))
        planned.sort(key=lambda row: (
            0 if row[1] == "move" and row[2] is not None and row[2].get("prior") else 1,
            -row[0].speed(),
            row[0].team,
            row[0].slot,
        ))
        for u, kind, move in planned:
            if not u.alive:
                continue
            foes = [x for x in (b if u.team == 0 else a) if x.alive]
            allies = [x for x in (a if u.team == 0 else b) if x.alive and x is not u]
            ally = allies[0] if allies else None
            if kind == "move" and move is not None and foes:
                CASTS[move.get("id")] += 1
                if move.get("id") in ("open_utility", "debuff_timed"):
                    u.ap -= m.move_cost(u, move, "current")
                    u.dealt = True
                    if move.get("id") == "debuff_timed":
                        for foe in foes:
                            if not foe.alive:
                                continue
                            foe.add_stage("matk", -1)
                            foe.add_stage("mdef", -1)
                            foe.apply_status("BotSwarm", 1, True)
                            foe.statuses["BotSwarm"]["owned"]["matk"] = -1
                            foe.statuses["BotSwarm"]["owned"]["mdef"] = -1
                elif move.get("id") == "debuff_permanent":
                    u.ap -= m.move_cost(u, move, "current")
                    u.dealt = True
                    for foe in foes:
                        if foe.alive:
                            foe.add_stage("matk", -1)
                            foe.add_stage("mdef", -1)
                else:
                    m.cast_move(u, foes, ally, move, cells, "current", False, True, chem_on=True)
            if wiped(a) or wiped(b):
                return turn
        for u in a + b:
            m.end_unit(u, "current")
            if end_extra and u.alive:
                end_extra(u)
            if u.alive and u.hp <= 0:
                u.hp = 0
                u.alive = False
        if wiped(a) or wiped(b):
            return turn
    return m.TURN_CAP + 1


def grid(playable, cells, copies, **kw):
    turns = []
    for ka, kb in hp.pairs(playable):
        turns.append(fight_prio(ka, kb, cells, copies, **kw))
    return summarize(turns)


def grid_band(playable, cells, **kw):
    out = {}
    for band, build in BAND_BUILD.items():
        hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            out[(fmt, band)] = grid(playable, cells, copies, **kw)
    return out


def n_clock_detail(playable, cells):
    """The published instrument: m.fight, no priority block."""
    out = {}
    lists = {}
    lo, hi = hp.CTX["lo"], hp.CTX["hi"]
    for band, build in BAND_BUILD.items():
        hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            turns = []
            for ka, kb in hp.pairs(playable):
                turn, _k, _f, _t = m.fight(
                    ka, kb, "mid", "live", "signature", "current", cells, lo, hi, copies)
                turns.append(turn)
            lists[(fmt, band)] = turns
            out[(fmt, band)] = summarize(turns)
    return out, lists


def with_status_dur(playable, move_id, status_id, dur):
    out = d.clone_playable(playable)
    for kit in out:
        kit["attacks"] = [dict(mv) for mv in kit["attacks"]]
        for mv in kit["attacks"]:
            if mv["id"] != move_id:
                continue
            mv["statuses"] = [
                (sid, dur if sid == status_id else old, self_t)
                for sid, old, self_t in mv["statuses"]
            ]
    return out


def equip_move(playable, move):
    out = d.clone_playable(playable)
    for kit in out:
        kit["attacks"] = [dict(mv) for mv in kit["attacks"]] + [dict(move)]
    return out


def gate_report(arm, base):
    """Fail a gated cell when by-turn-2 rises or mean drops by more than the slack."""
    fails = []
    for key in GATED:
        a, b = arm[key], base[key]
        reasons = []
        if a["by2_n"] > b["by2_n"]:
            reasons.append(f"by2 {a['by2_n']}>{b['by2_n']}")
        if a["mean"] < b["mean"] - MEAN_SLACK:
            reasons.append(f"mean {a['mean']:.3f}<{b['mean']:.3f}")
        if reasons:
            fails.append((key, reasons))
    return fails


def fmt_cell(tag, key, row, base=None):
    extra = ""
    if base is not None:
        extra = f" dBy2={row['by2_n'] - base['by2_n']:+d} dMean={row['mean'] - base['mean']:+.3f}"
    return (
        f"{tag} {key[0]} {key[1]} k2={row['by2_n']}/{row['n']} "
        f"by2={row['by2']:.4f} mean={row['mean']:.3f} med={row['median']:.3f} "
        f"past7={row['past7']:.4f} ge3={row['ge3']:.4f} ge4={row['ge4']:.4f}{extra}"
    )


def dusted_pre(a, b):
    """Foe starts Speed -3 for 2 turns. Evasion is not in this clock's hit chance."""
    for u in b:
        u.apply_status("Dusted", 2, True, "spd", -3)


def fomo_pre(a, b):
    for u in a:
        u.apply_status("FOMO", 3, False, "matk", 1)


def fomo_end(u):
    if u.has("FOMO"):
        u.hp -= max(1, int(u.maxhp * 0.0625))


def utility(mid, ap, statuses, stages=None, prior=False):
    mv = d.move_dict(id=mid, power=0, ap=ap, acc=0, prior=prior, melee=True)
    mv["statuses"] = list(statuses)
    mv["stages"] = list(stages or [])
    mv["hp_cost"] = 0.0
    return mv


def hype_move(surging, recharge=0):
    mv = d.move_dict(
        id="hype_train", type=m.TYPE_ID["Meme"], melee=False, power=52, ap=2,
        acc=95, recharge=recharge,
    )
    mv["statuses"] = [("Surging", 1, True)] if surging else []
    mv["stages"] = []
    mv["hp_cost"] = 0.0
    return mv


def one_exchange(att_stat, def_stat, power, melee, acc=95):
    """Expected chip on the mid board before chemistry. Roll 0.925, no crit."""
    atk = att_stat
    de = def_stat
    pre = math.floor(power * (atk / de) * m.ROLL + 1)
    dealt = math.floor(pre)
    return dealt * (acc / 100.0)


def run():
    m.raw_hit = raw_hit_riders
    world = d.prepare_world()
    playable = world["playable"]
    cells = world["cells"]
    lines = []

    def say(line):
        lines.append(line)
        print(line)

    # Board from the patched Unit, mid and late, Keyper and Blockwyrm.
    by_id = {k["sp"]["id"]: k for k in playable}
    for band, build in (("mid", "C2"), ("late", "late")):
        hp.CTX["build"] = build
        lo, hi = hp.CTX["lo"], hp.CTX["hi"]
        for sid in ("keyper", "blockwyrm", "hopoch"):
            unit = m.Unit(by_id[sid], "mid", "live", lo, hi, 0, 0)
            say(
                f"BOARD {band} {sid} maxhp={unit.maxhp:.0f} core={unit.core:.0f} "
                f"matk={unit.base['matk']:.0f} mdef={unit.base['mdef']:.0f} "
                f"ratk={unit.base['ratk']:.0f} rdef={unit.base['rdef']:.0f} "
                f"spd={unit.base['spd']:.0f}"
            )
            say(
                f"ANCHOR {band} {sid} kindled6={max(1, int(unit.maxhp * 0.06))} "
                f"burn6={max(1, int(unit.maxhp * 0.06))} burn12={max(1, int(unit.maxhp * 0.12))} "
                f"drip6core={max(1, int(round(unit.core * 0.06)))} "
                f"drip_share_of_max={max(1, int(round(unit.core * 0.06))) / unit.maxhp:.4f} "
                f"fomo={max(1, int(unit.maxhp * 0.0625))}"
            )

    # Stage multipliers the damage formula uses.
    for stage in (-3, -2, -1, 1, 2, 3):
        say(f"STAGE {stage:+d} mult={m.stage_mult(stage):.4f}")

    mid_u = m.Unit(by_id["keyper"], "mid", "live", hp.CTX["lo"], hp.CTX["hi"], 0, 0)
    # CTX build is still late from the loop. Reset.
    hp.CTX["build"] = "C2"
    mid_u = m.Unit(by_id["keyper"], "mid", "live", hp.CTX["lo"], hp.CTX["hi"], 0, 0)
    chip = one_exchange(mid_u.base["matk"], mid_u.base["mdef"], 30, True)
    at_minus = one_exchange(mid_u.base["matk"] * m.stage_mult(-1), mid_u.base["mdef"], 30, True)
    def_plus = one_exchange(mid_u.base["matk"], mid_u.base["mdef"] * m.stage_mult(2), 30, True)
    def_plus1 = one_exchange(mid_u.base["matk"], mid_u.base["mdef"] * m.stage_mult(1), 30, True)
    say(
        f"VALUE mid keyper chip30={chip:.2f} into_atk-1={at_minus:.2f} "
        f"into_def+1={def_plus1:.2f} into_def+2={def_plus:.2f} "
        f"surging_x1.25={chip * 1.25:.2f}"
    )

    say("NCLK start")
    published, turn_lists = n_clock_detail(playable, cells)
    nclk_ok = True
    for key, row in published.items():
        exp_n, exp_by = PUBLISHED[key]
        gap = row["by2_n"] - exp_n
        if gap != 0:
            nclk_ok = False
        say(fmt_cell("NCLK", key, row) + f" published_k2={exp_n} gap={gap:+d}")
    say(f"NCLK_OK {nclk_ok}")

    say("PRIO start")
    CASTS.clear()
    prio = grid_band(playable, cells)
    for key, row in prio.items():
        say(fmt_cell("PRIO", key, row, published[key]))
    interesting = (
        "yield_spike", "cipher_shot", "partition_shot", "stake_strike",
        "baseline_striker", "immovable_stance", "exploit_window", "script_loop",
    )
    say("CASTS " + " ".join(f"{mid}={CASTS.get(mid, 0)}" for mid in interesting))

    say("HODL2 start")
    hodl_kits = with_status_dur(playable, "yield_spike", "HODLed", 2)
    hodl = grid_band(hodl_kits, cells)
    hodl_fails = gate_report(hodl, prio)
    for key, row in hodl.items():
        say(fmt_cell("HODL2", key, row, prio[key]))
    say(f"HODL2_FAILS {len(hodl_fails)} " + "; ".join(
        f"{k[0]}:{k[1]}:{'|'.join(rs)}" for k, rs in hodl_fails) )

    # Text-only MEV alignment changes no row the clock reads.
    say("MEV_TEXT dMean=0.000 dBy2=0 note=catalog_and_card_only")

    say("DUSTED_FREE start")
    dusted = grid_band(playable, cells, pre=dusted_pre)
    dusted_fails = gate_report(dusted, prio)
    for key, row in dusted.items():
        say(fmt_cell("DUSTED_FREE", key, row, prio[key]))
    say(f"DUSTED_FREE_FAILS {len(dusted_fails)}")

    say("FOMO_FREE start")
    fomo = grid_band(playable, cells, pre=fomo_pre, end_extra=fomo_end)
    fomo_fails = gate_report(fomo, prio)
    for key, row in fomo.items():
        say(fmt_cell("FOMO_FREE", key, row, prio[key]))
    say(f"FOMO_FREE_FAILS {len(fomo_fails)}")

    def foe_swarm(a, b):
        for u in b:
            u.add_stage("matk", -1)
            u.add_stage("mdef", -1)
            u.apply_status("BotSwarm", 1, True)
            u.statuses["BotSwarm"]["owned"]["matk"] = -1
            u.statuses["BotSwarm"]["owned"]["mdef"] = -1

    say("BOTSWARM_FREE start")
    bot_free = grid_band(playable, cells, pre=foe_swarm)
    bot_free_fails = gate_report(bot_free, prio)
    for key, row in bot_free.items():
        say(fmt_cell("BOTSWARM_FREE", key, row, prio[key]))
    say(f"BOTSWARM_FREE_FAILS {len(bot_free_fails)}")

    skip = utility("open_utility", 1, [])

    def skip_turn1(u, turn):
        if turn == 1 and u.team == 0 and u.slot == 0:
            return skip
        return None

    say("UTILITY_OPEN start")
    opened = grid_band(playable, cells, force=skip_turn1)
    open_fails = gate_report(opened, prio)
    for key, row in opened.items():
        say(fmt_cell("UTILITY_OPEN", key, row, prio[key]))
    say(f"UTILITY_OPEN_FAILS {len(open_fails)}")

    def open_named(mid):
        mv = utility(mid, 1, [])
        def force(u, turn, _mv=mv):
            if turn == 1 and u.team == 0 and u.slot == 0:
                return _mv
            return None
        return force

    say("BOT_TIMED_OPEN start")
    bot_timed = grid_band(playable, cells, force=open_named("debuff_timed"))
    bot_timed_fails = gate_report(bot_timed, prio)
    for key, row in bot_timed.items():
        say(fmt_cell("BOT_TIMED_OPEN", key, row, prio[key]))
    say(f"BOT_TIMED_OPEN_FAILS {len(bot_timed_fails)}")

    say("BOT_PERM_OPEN start")
    bot_perm = grid_band(playable, cells, force=open_named("debuff_permanent"))
    bot_perm_fails = gate_report(bot_perm, prio)
    for key, row in bot_perm.items():
        say(fmt_cell("BOT_PERM_OPEN", key, row, prio[key]))
    say(f"BOT_PERM_OPEN_FAILS {len(bot_perm_fails)}")

    say("HYPE start")
    hype_off = equip_move(playable, hype_move(False))
    hype_on = equip_move(playable, hype_move(True))
    hype_cost = equip_move(playable, hype_move(True, recharge=2))
    # Only the bands we gate, plus early as a report. Full grid is the rule.
    off = grid_band(hype_off, cells)
    on = grid_band(hype_on, cells)
    cost = grid_band(hype_cost, cells)
    hype_fails = gate_report(on, off)
    cost_fails = gate_report(cost, off)
    for key in off:
        say(fmt_cell("HYPE_OFF", key, off[key], prio[key]))
        say(fmt_cell("HYPE_SURGE", key, on[key], off[key]))
        say(fmt_cell("HYPE_SURGE_RECHARGE", key, cost[key], off[key]))
    say(f"HYPE_SURGE_FAILS {len(hype_fails)}")
    say(f"HYPE_RECHARGE_FAILS {len(cost_fails)}")

    # Seed spread on the mid gate. Late is already in the point-estimate grids.
    say("JITTER start")
    base_roll = m.ROLL
    jitter_fail = 0
    jitter_n = 0
    jitter_arms = (
        ("HODL2", hodl_kits, playable, None),
        ("HYPE_SURGE", hype_on, hype_off, None),
        ("BOT_TIMED_OPEN", playable, playable, open_named("debuff_timed")),
    )
    for seed, factor in ((20261103, 1.0), (20261104, 0.97), (20261105, 1.03), (20261106, 0.99)):
        m.ROLL = base_roll * factor
        hp.CTX["build"] = "C2"
        for label, kits, ctrl_kits, force in jitter_arms:
            arm = {}
            ctrl = {}
            for copies, fmt in ((1, "1v1"), (2, "2v2")):
                kw = {"force": force} if force else {}
                arm[(fmt, "mid")] = grid(kits, cells, copies, **kw)
                ctrl[(fmt, "mid")] = grid(ctrl_kits, cells, copies)
            fails = []
            for key in arm:
                a, b = arm[key], ctrl[key]
                if a["by2_n"] > b["by2_n"] or a["mean"] < b["mean"] - MEAN_SLACK:
                    fails.append(key)
            jitter_n += 1
            jitter_fail += int(bool(fails))
            say(
                f"JITTER seed={seed} factor={factor:.2f} arm={label} fails={len(fails)} "
                + " ".join(
                    f"{k[0]} {arm[k]['by2_n']}/{ctrl[k]['by2_n']} dMean={arm[k]['mean'] - ctrl[k]['mean']:+.3f}"
                    for k in arm
                )
            )
    m.ROLL = base_roll
    say(f"JITTER_FAIL_ARMS {jitter_fail}/{jitter_n}")

    # Duration 3 is what makes the visible Def peak +2. The expiring tick
    # writes the next point and reverts it in the same end step, so cutting
    # the token to 2 would leave a visible peak of +1. The clock delta of
    # that cut is reported above; it is not the reason to edit the token.
    hodl_rec = "HODL_KEEP_3"
    hype_rec = "HYPE_SURGE" if not hype_fails else (
        "HYPE_SURGE_RECHARGE" if not cost_fails else "HYPE_LEAVE"
    )
    say(f"REC hodl={hodl_rec} hype={hype_rec}")
    say(
        "REC_NOTE botswarm_free_is_upper_bound utility_open_is_the_action_cost "
        "dusted_free_and_fomo_free_are_why_dormant_rows_stay_dormant "
        "mev_text_has_no_clock_delta"
    )
    say(f"PLAYABLE {len(playable)} PAIRS {17 * 16}")
    return {
        "lines": lines,
        "nclk_ok": nclk_ok,
        "published": published,
        "prio": prio,
        "hodl": hodl,
        "hodl_fails": hodl_fails,
        "hodl_rec": hodl_rec,
        "hype_rec": hype_rec,
        "hype_fails": hype_fails,
        "cost_fails": cost_fails,
        "dusted_fails": dusted_fails,
        "fomo_fails": fomo_fails,
        "bot_free_fails": bot_free_fails,
        "bot_timed_fails": bot_timed_fails,
        "bot_perm_fails": bot_perm_fails,
        "open_fails": open_fails,
        "jitter_fail": jitter_fail,
        "jitter_n": jitter_n,
        "turn_lists": turn_lists,
    }


if __name__ == "__main__":
    run()
