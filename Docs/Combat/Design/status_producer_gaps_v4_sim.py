#!/usr/bin/env python3
"""Seeded status-producer clock for the r60 snapshot.

Reproduces the published package-N fight length first (D-02), then counts
status applies on that clock and on each proposal arm. Does not edit the
snapshot.

    CB_SNAP=/tmp/cb_snap_r60 python3 status_producer_gaps_v4_sim.py
"""
from __future__ import annotations

import math
import os
import sys
from collections import Counter

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap_r60")
os.environ["CB_SNAP"] = SNAP
sys.path.insert(0, os.path.join(SNAP, "Docs/Combat/Design"))

import drain_guard_zero_ap_sim as d  # noqa: E402
import hp_no_caps_sim as hp  # noqa: E402
import passives_statuses_v4_sim as m  # noqa: E402

PUBLISHED = {
    ("1v1", "early"): 104,
    ("1v1", "mid"): 90,
    ("1v1", "late"): 52,
    ("2v2", "early"): 240,
    ("2v2", "mid"): 232,
    ("2v2", "late"): 202,
}
BAND_BUILD = {"early": "C0", "mid": "C2", "late": "late"}
GATED = {("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late")}
MEAN_SLACK = 0.02

APPLY = Counter()
REFRESH = Counter()
CONSUME = Counter()
CASTS = Counter()
PRIOR_CASTS = 0
RIDER_CASTS = 0
ZERO_AP = 0
ENTRIES = 0
FIRST0 = 0
FIRST_N = 0

_RAW = m.raw_hit
_APPLY = m.Unit.apply_status
_EXPIRE = m.Unit.expire
_CAST = m.cast_move
_REGEN = m.regen


def raw_hit_riders(att, dfn, move, cells, mode, soften):
    dealt, extra = _RAW(att, dfn, move, cells, mode, soften)
    if att.has("Surging"):
        dealt = math.floor(dealt * 1.25)
        att.expire("Surging")
    elif att.has("Staggered"):
        dealt = math.floor(dealt * 0.90)
        att.expire("Staggered")
    return dealt, extra


def apply_status(self, sid, turns, hold, owned_stat=None, owned_delta=0):
    cur = self.statuses.get(sid)
    if cur and cur["turns"] > 0:
        REFRESH[sid] += 1
    else:
        APPLY[sid] += 1
    return _APPLY(self, sid, turns, hold, owned_stat, owned_delta)


def expire(self, sid):
    if sid in self.statuses:
        CONSUME[sid] += 1
    return _EXPIRE(self, sid)


def cast_move(att, foes, ally, move, cells, mode, soften, riders, chem_on=True):
    global PRIOR_CASTS, RIDER_CASTS
    CASTS[move.get("id")] += 1
    if move.get("prior"):
        PRIOR_CASTS += 1
    if move.get("statuses") or move.get("stages"):
        RIDER_CASTS += 1
    return _CAST(att, foes, ally, move, cells, mode, soften, riders, chem_on=chem_on)


def regen(u, mode):
    global ZERO_AP, ENTRIES
    _REGEN(u, mode)
    if u.alive:
        ENTRIES += 1
        if u.ap <= 0:
            ZERO_AP += 1


m.raw_hit = raw_hit_riders
m.Unit.apply_status = apply_status
m.Unit.expire = expire
m.cast_move = cast_move
m.regen = regen


def reset_counts():
    global PRIOR_CASTS, RIDER_CASTS, ZERO_AP, ENTRIES, FIRST0, FIRST_N
    APPLY.clear()
    REFRESH.clear()
    CONSUME.clear()
    CASTS.clear()
    PRIOR_CASTS = 0
    RIDER_CASTS = 0
    ZERO_AP = 0
    ENTRIES = 0
    FIRST0 = 0
    FIRST_N = 0


def summarize(turns):
    n = len(turns)
    k2 = sum(1 for t in turns if t <= 2)
    ordered = sorted(turns)
    past7 = sum(1 for t in turns if t > 7)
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


def wiped(group):
    return any(not u.alive for u in group)


def fight_prio(kit_a, kit_b, cells, copies, force=None, end_extra=None, pre=None):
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
                if move.get("id") == "debuff_timed":
                    u.ap -= m.move_cost(u, move, "current")
                    u.dealt = True
                    CASTS[move["id"]] += 1
                    for foe in foes:
                        if not foe.alive:
                            continue
                        foe.add_stage("matk", -1)
                        foe.add_stage("mdef", -1)
                        foe.apply_status("BotSwarm", 1, True)
                        foe.statuses["BotSwarm"]["owned"]["matk"] = -1
                        foe.statuses["BotSwarm"]["owned"]["mdef"] = -1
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


def n_clock(playable, cells, count_first=False):
    global FIRST0, FIRST_N
    out = {}
    lo, hi = hp.CTX["lo"], hp.CTX["hi"]
    for band, build in BAND_BUILD.items():
        hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            turns = []
            for ka, kb in hp.pairs(playable):
                turn, _k, first, _t = m.fight(
                    ka, kb, "mid", "live", "signature", "current", cells, lo, hi, copies)
                turns.append(turn)
                if count_first:
                    FIRST_N += 1
                    if first == 0:
                        FIRST0 += 1
            out[(fmt, band)] = summarize(turns)
    return out


def fails_vs(arm, base):
    bad = []
    for key in GATED:
        a, b = arm[key], base[key]
        reasons = []
        if a["by2_n"] > b["by2_n"]:
            reasons.append(f"by2 {a['by2_n']}>{b['by2_n']}")
        if a["mean"] < b["mean"] - MEAN_SLACK:
            reasons.append(f"mean {a['mean']:.3f}<{b['mean']:.3f}")
        if reasons:
            bad.append((key, reasons))
    return bad


def fmt_cell(tag, key, row, base=None):
    extra = ""
    if base is not None:
        extra = f" dBy2={row['by2_n'] - base['by2_n']:+d} dMean={row['mean'] - base['mean']:+.3f}"
    return (
        f"{tag} {key[0]} {key[1]} k2={row['by2_n']}/{row['n']} "
        f"by2={row['by2']:.4f} mean={row['mean']:.3f} med={row['median']:.1f} "
        f"past7={row['past7']:.4f} ge3={row['ge3']:.4f} ge4={row['ge4']:.4f}{extra}"
    )


def status_line(tag):
    parts = []
    names = sorted(set(APPLY) | set(CONSUME) | set(REFRESH))
    for sid in names:
        if APPLY[sid] or CONSUME[sid] or REFRESH[sid]:
            parts.append(f"{sid}:a{APPLY[sid]}/r{REFRESH[sid]}/c{CONSUME[sid]}")
    return tag + " " + (" ".join(parts) if parts else "none")


def equip_move(playable, move):
    out = d.clone_playable(playable)
    for kit in out:
        kit["attacks"] = [dict(mv) for mv in kit["attacks"]] + [dict(move)]
    return out


def add_passive(playable, name):
    out = d.clone_playable(playable)
    for kit in out:
        kit["passives"] = list(kit["passives"]) + [name]
    return out


def hype_move(surging):
    return d.move_dict(
        id="hype_train", type=m.TYPE_ID["Meme"], melee=False, power=52, ap=2, acc=95,
        statuses=[("Surging", 1, True)] if surging else [],
    )


def crystal_move():
    return d.move_dict(
        id="crystal_focus", type=m.TYPE_ID["Frozen"], melee=False, power=0, ap=0, acc=0,
    )


def utility(mid, ap):
    mv = d.move_dict(id=mid, power=0, ap=ap, acc=0, prior=False, melee=True)
    return mv


def dusted_pre(a, b):
    for u in b:
        u.apply_status("Dusted", 2, True, "spd", -3)


def fomo_pre(a, b):
    for u in a:
        u.apply_status("FOMO", 3, False, "matk", 1)


def fomo_end(u):
    if u.has("FOMO"):
        u.hp -= max(1, int(u.maxhp * 0.0625))


def foe_swarm(a, b):
    for u in b:
        u.add_stage("matk", -1)
        u.add_stage("mdef", -1)
        u.apply_status("BotSwarm", 1, True)
        u.statuses["BotSwarm"]["owned"]["matk"] = -1
        u.statuses["BotSwarm"]["owned"]["mdef"] = -1


def open_timed(u, turn):
    if turn == 1 and u.team == 0 and u.slot == 0:
        return utility("debuff_timed", 1)
    return None


def run():
    world = d.prepare_world()
    playable = world["playable"]
    cells = world["cells"]
    lines = []

    def say(line):
        lines.append(line)
        print(line, flush=True)

    say(f"PLAYABLE {len(playable)} PAIRS {len(playable) * (len(playable) - 1)}")

    reset_counts()
    say("NCLK start")
    published = n_clock(playable, cells, count_first=True)
    n_ok = True
    for key, row in published.items():
        gap = row["by2_n"] - PUBLISHED[key]
        if gap != 0:
            n_ok = False
        say(fmt_cell("NCLK", key, row) + f" published_k2={PUBLISHED[key]} gap={gap:+d}")
    say(f"NCLK_OK {n_ok}")
    say(status_line("STATUS_NCLK"))
    say(f"FIRST_ACTOR team0={FIRST0}/{FIRST_N} share={FIRST0 / FIRST_N:.4f}")
    say(f"ZERO_AP entries={ZERO_AP}/{ENTRIES} share={(ZERO_AP / ENTRIES if ENTRIES else 0):.4f}")
    prior_ids = [mid for mid, n in CASTS.items() if n and any(
        mv.get("id") == mid and mv.get("prior") for kit in playable for mv in kit["attacks"]
    )]
    say("PRIORITY_CASTS " + " ".join(f"{mid}={CASTS[mid]}" for mid in sorted(prior_ids)) + f" total_prior_flags={PRIOR_CASTS}")
    say(f"RIDER_CASTS {RIDER_CASTS}")
    interesting = (
        "yield_spike", "cipher_shot", "partition_shot", "exploit_window",
        "immovable_stance", "bug_fix", "script_loop", "baseline_jab", "kindling",
    )
    say("CASTS_N " + " ".join(f"{mid}={CASTS.get(mid, 0)}" for mid in interesting))

    reset_counts()
    say("PRIO start")
    prio = grid_band(playable, cells)
    for key, row in prio.items():
        say(fmt_cell("PRIO", key, row, published[key]))
    say(status_line("STATUS_PRIO"))
    say(f"PRIORITY_CASTS_PRIO total_prior_flags={PRIOR_CASTS} RIDER_CASTS {RIDER_CASTS}")
    prio_fails = fails_vs(prio, published)
    say(f"PRIO_VS_N_FAILS {len(prio_fails)}")

    def report(tag, arm, base, status=False):
        bad = fails_vs(arm, base)
        for key, row in arm.items():
            say(fmt_cell(tag, key, row, base[key]))
        say(f"{tag}_FAILS {len(bad)}")
        if status:
            say(status_line("STATUS_" + tag))
        return bad

    say("HYPE start")
    hype_off_kits = equip_move(playable, hype_move(False))
    hype_on_kits = equip_move(playable, hype_move(True))
    reset_counts()
    off = grid_band(hype_off_kits, cells)
    report("HYPE_OFF_VS_N", off, published)
    reset_counts()
    on = grid_band(hype_on_kits, cells)
    # Paired gate is versus the same move with the rider off, not versus N.
    paired = fails_vs(on, off)
    for key, row in on.items():
        say(fmt_cell("HYPE_SURGE", key, row, off[key]))
    say(f"HYPE_SURGE_FAILS {len(paired)}")
    say(status_line("STATUS_HYPE_SURGE"))

    say("BOTSWARM_FREE start")
    reset_counts()
    bot_free = grid_band(playable, cells, pre=foe_swarm)
    report("BOTSWARM_FREE", bot_free, prio, status=True)

    say("FOMO_FREE start")
    reset_counts()
    fomo = grid_band(playable, cells, pre=fomo_pre, end_extra=fomo_end)
    report("FOMO_FREE", fomo, prio, status=True)

    say("DUSTED_FREE start")
    reset_counts()
    dusted = grid_band(playable, cells, pre=dusted_pre)
    report("DUSTED_FREE", dusted, prio)

    say("BOT_TIMED_OPEN start")
    reset_counts()
    bot_timed = grid_band(playable, cells, force=open_timed)
    report("BOT_TIMED_OPEN", bot_timed, prio, status=True)

    say("CRYSTAL start")
    reset_counts()
    crystal = grid_band(equip_move(playable, crystal_move()), cells)
    report("CRYSTAL", crystal, prio)
    say(f"CASTS_CRYSTAL crystal_focus={CASTS.get('crystal_focus', 0)}")
    say("CRYSTAL_NOTE control=priority clock; 0 AP entries on N are 0 so a real gate would not cast")

    say("GUARD start")
    reset_counts()
    guard = grid_band(add_passive(playable, "double_spend_guard"), cells)
    report("GUARD", guard, prio)
    same = all(
        guard[k]["by2_n"] == prio[k]["by2_n"] and abs(guard[k]["mean"] - prio[k]["mean"]) < 1e-9
        for k in guard
    )
    say(f"GUARD_MATCHES_PRIO {same}")

    say("JITTER start")
    base_roll = m.ROLL
    jitter_fail = 0
    jitter_n = 0
    arms = (
        ("HYPE_SURGE", hype_on_kits, hype_off_kits, None, None),
        ("BOT_TIMED_OPEN", playable, playable, open_timed, None),
        ("FOMO_FREE", playable, playable, None, "fomo"),
    )
    for seed, factor in ((20261127, 1.00), (20261128, 0.97), (20261129, 1.03), (20261130, 0.99)):
        m.ROLL = base_roll * factor
        hp.CTX["build"] = "C2"
        for label, kits, ctrl_kits, force, pre_name in arms:
            kw = {}
            ckw = {}
            if force:
                kw["force"] = force
            if pre_name == "fomo":
                kw["pre"] = fomo_pre
                kw["end_extra"] = fomo_end
            arm = {}
            ctrl = {}
            for copies, fmt in ((1, "1v1"), (2, "2v2")):
                arm[(fmt, "mid")] = grid(kits, cells, copies, **kw)
                ctrl[(fmt, "mid")] = grid(ctrl_kits, cells, copies, **ckw)
            bad = []
            for key in arm:
                a, b = arm[key], ctrl[key]
                if a["by2_n"] > b["by2_n"] or a["mean"] < b["mean"] - MEAN_SLACK:
                    bad.append(key)
            jitter_n += 1
            jitter_fail += int(bool(bad))
            say(
                f"JITTER seed={seed} factor={factor:.2f} arm={label} fails={len(bad)} "
                + " ".join(
                    f"{k[0]} {arm[k]['by2_n']}/{ctrl[k]['by2_n']} dMean={arm[k]['mean'] - ctrl[k]['mean']:+.3f}"
                    for k in arm
                )
            )
    m.ROLL = base_roll
    say(f"JITTER_FAIL_ARMS {jitter_fail}/{jitter_n}")
    say(f"NCLK_STILL {n_ok}")
    return n_ok


if __name__ == "__main__":
    ok = run()
    sys.exit(0 if ok else 1)
