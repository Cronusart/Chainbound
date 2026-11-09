#!/usr/bin/env python3
"""PROPOSAL fight clock for D-10 1 AP sparks.

Reads the snapshot. Reuses the package-N body and the drain-aware clock in
Docs/Combat/Design/drain_guard_zero_ap_sim.py (HP taper, Core HP, DUR retier
available and unused on the C0 / C2 / late builds, the same M6 grid).

Does not modify the snapshot. Every package is a PROPOSAL arm.
"""
from __future__ import annotations

import os
import sys
from collections import Counter

SNAP = os.environ.get("CB_SNAP", "/tmp/chainbound_snap")
os.environ["CB_SNAP"] = SNAP
sys.path.insert(0, os.path.join(SNAP, "Docs/Combat/Design"))

import drain_guard_zero_ap_sim as dg  # noqa: E402
import passives_statuses_v4_sim as m  # noqa: E402

# Decided D-10 shape. Numbers are PROPOSAL, priced in spark_1ap_check.py.
SHIP_IDS = (
    "packed_shot", "ember_flick", "splinter_shot", "stake_tap",
    "quick_shot", "twin_tap", "core_drill",
)
# Types the decided roster left off. Sensitivity only.
EXTRA_IDS = (
    "toll_flick", "glitch_tap", "ore_tap", "frost_tap",
    "block_tap", "bot_tap", "node_tap", "cipher_tap",
)

MODE = {"spam": False, "bot_first": False}
CHOICE = Counter()
_ORIG_PICK = dg.pick


def spark_move(mid, type_name, power, melee, hits=1, pct=0.0, prior=False, acc=95):
    return dg.spark(mid, type_name, power, melee, "x", hits=hits, pct=pct, prior=prior, acc=acc)


def extra_roster():
    """PROPOSAL sensitivity sparks. Not the ship list."""
    common = 17
    return {
        "toll_flick": spark_move("toll_flick", "Gas", common, False),
        "glitch_tap": spark_move("glitch_tap", "Glitched", common, True),
        "ore_tap": spark_move("ore_tap", "Mined", common, True),
        "frost_tap": spark_move("frost_tap", "Frozen", common, False),
        "block_tap": spark_move("block_tap", "Block", common, True),
        "bot_tap": spark_move("bot_tap", "Bot", common, True),
        "node_tap": spark_move("node_tap", "Node", common, False),
        "cipher_tap": spark_move("cipher_tap", "Encrypted", common, False),
    }


def _give_typed(kits, roster, ids):
    for kit in kits:
        et = kit["sp"]["type"]
        for mid in ids:
            mv = roster[mid]
            if mv["type"] == 0:
                dg.add_attack(kit, mv)
            elif mv["type"] == et or et == m.TYPE_ID["Meme"]:
                dg.add_attack(kit, mv)


def prepare_kits(playable, name):
    """PROPOSAL kits. baseline / sparks / sparks_cost come from the r47 clock."""
    if name in ("baseline", "sparks", "sparks_cost", "dsg", "decided",
                "denial", "denial_counter", "pool", "pool_drill"):
        return dg.apply_package(playable, name)
    if name == "priority":
        kits = dg.apply_package(playable, "sparks")
        for kit in kits:
            for atk in kit["attacks"]:
                if atk["id"] in SHIP_IDS:
                    atk["prior"] = True
        return kits
    if name == "spam":
        return dg.apply_package(playable, "sparks")
    if name == "full_types":
        kits = dg.apply_package(playable, "sparks")
        _give_typed(kits, extra_roster(), EXTRA_IDS)
        return kits
    if name == "bot_with_skim":
        kits = dg.apply_package(playable, "denial")
        by_id = {k["sp"]["id"]: k for k in kits}
        dg.add_attack(by_id["kitsauto"], extra_roster()["bot_tap"])
        return kits
    if name == "bot_noskim":
        kits = dg.apply_package(playable, "denial")
        by_id = {k["sp"]["id"]: k for k in kits}
        kit = by_id["kitsauto"]
        kit["utils"].pop("packet_skim", None)
        dg.add_attack(kit, extra_roster()["bot_tap"])
        return kits
    if name == "sparks_on_denial":
        kits = dg.apply_package(playable, "denial")
        roster = dg.spark_roster(True)
        _give_typed(kits, roster, SHIP_IDS)
        return kits
    raise SystemExit(f"unknown package {name}")


def counting_pick(u, foes, allies, cells, turn):
    if MODE["bot_first"] and u.utils.get("packet_skim"):
        # PROPOSAL sensitivity: Bot spends the turn on the spark instead of the skim.
        saved = u.utils.pop("packet_skim")
        try:
            act = _ORIG_PICK(u, foes, allies, cells, turn)
        finally:
            u.utils["packet_skim"] = saved
    else:
        act = _ORIG_PICK(u, foes, allies, cells, turn)
    if MODE["spam"] and act.get("kind") == "move":
        best = None
        best_s = -1.0
        for mv in u.attacks:
            if mv.get("ap") != 1:
                continue
            if not (mv.get("power") or mv.get("pct")):
                continue
            if u.cd.get(mv["id"], 0) > 0:
                continue
            if m.move_cost(u, mv, "current") > u.ap:
                continue
            if mv.get("pct"):
                score = dg.pct_score(u, foes, mv)
            else:
                score, _ = m.preview(u, foes, mv, cells, "current", False)
            if score > best_s:
                best_s = score
                best = mv
        if best is not None:
            act = {"kind": "move", "move": best, "prior": best.get("prior", False)}
    kind = act.get("kind")
    mv = act.get("move") or {}
    ap_now = u.ap
    if kind == "move" and (mv.get("power") or mv.get("pct")) and mv.get("ap") == 1:
        if ap_now >= 2:
            CHOICE["one_ap_rich"] += 1
        elif ap_now == 1:
            CHOICE["one_ap_poor"] += 1
        else:
            CHOICE["one_ap_empty"] += 1
        if mv.get("id") in SHIP_IDS or mv.get("id") in EXTRA_IDS:
            CHOICE["proposal_" + ("rich" if ap_now >= 2 else "poor")] += 1
    elif kind == "pass":
        CHOICE["passes"] += 1
    elif kind in ("tax",):
        CHOICE["tax_" + str(act.get("id"))] += 1
    CHOICE["actions"] += 1
    return act


def run_one(playable, cells, name):
    CHOICE.clear()
    MODE["spam"] = name == "spam"
    MODE["bot_first"] = name == "bot_noskim"
    dg.pick = counting_pick
    kits = prepare_kits(playable, name)
    by_id = {k["sp"]["id"]: k for k in kits}
    arches = {sid: dg.archetype(kit) for sid, kit in by_id.items()}
    grid = {}
    casts = Counter()
    for band, build in dg.BAND_BUILD.items():
        dg.hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            turns = []
            stats = Counter()
            for ka0, kb0 in dg.hp.pairs(playable):
                ka = by_id[ka0["sp"]["id"]]
                kb = by_id[kb0["sp"]["id"]]
                turn, killer, stats = dg.fight(ka, kb, cells, copies, stats)
                turns.append((ka["sp"]["id"], kb["sp"]["id"], turn, killer))
            n = len(turns)
            k2 = sum(1 for row in turns if row[2] <= 2)
            entries = stats["entries"] or 1
            grid[(fmt, band)] = {
                "n": n,
                "mean": sum(r[2] for r in turns) / n,
                "by2": k2 / n,
                "zero_rate": stats["zero_starts"] / entries,
                "starve_rate": stats["starved"] / entries,
                "passes": stats["passes"],
                "fizzle": stats["fizzle"],
                "drained_ap": stats["drained_ap"],
                "blocked_ap": stats["guard_blocked_ap"],
                "pairs": turns,
            }
            for key, val in stats.items():
                if str(key).startswith("cast_"):
                    casts[(fmt, band, key)] += val
    dg.pick = _ORIG_PICK
    MODE["spam"] = False
    MODE["bot_first"] = False
    return {
        "name": name,
        "grid": grid,
        "casts": casts,
        "choice": dict(CHOICE),
        "arches": arches,
    }


def paired_delta(pkg, base, fmt, band):
    a = pkg["grid"][(fmt, band)]["pairs"]
    b = base["grid"][(fmt, band)]["pairs"]
    deltas = [x[2] - y[2] for x, y in zip(a, b)]
    return sum(deltas) / len(deltas)


def line_for(pkg, base, ceilings, fmt, band):
    cell = pkg["grid"][(fmt, band)]
    dmean = 0.0 if base is None else paired_delta(pkg, base, fmt, band)
    cap = ceilings.get((fmt, band))
    m6 = "na" if cap is None else ("pass" if cell["by2"] <= cap + 1e-9 else "FAIL")
    return (
        f"CELL {pkg['name']} {fmt} {band} n={cell['n']} mean={cell['mean']:.3f} "
        f"dMean={dmean:+.3f} by2={cell['by2']:.4f} "
        f"ceiling={cap if cap is not None else 'na'} m6={m6} "
        f"zero={cell['zero_rate']:.4f} starve={cell['starve_rate']:.4f} "
        f"passes={cell['passes']} fizzle={cell['fizzle']} "
        f"drained={cell['drained_ap']} blocked={cell['blocked_ap']}"
    )


def main():
    world = dg.prepare_world()
    playable = world["playable"]
    cells = world["cells"]
    ceilings_raw = dg.n_clock(playable, cells)
    ceilings = {k: v["by2"] for k, v in ceilings_raw.items()}
    print(
        "NCLK "
        + " ".join(
            f"{fmt}_{band}={ceilings_raw[(fmt, band)]['by2']:.4f}/{ceilings_raw[(fmt, band)]['mean']:.3f}"
            for fmt in ("1v1", "2v2")
            for band in ("early", "mid", "late")
        )
    )
    published = dg.PUBLISHED_BY2
    for key, got in ceilings.items():
        gap = abs(got - published[key])
        print(f"NCLK_GAP {key[0]} {key[1]} got={got:.4f} published={published[key]:.3f} abs={gap:.4f}")

    names = (
        "baseline", "sparks", "sparks_cost", "priority", "spam", "full_types",
        "dsg", "decided", "denial", "denial_counter", "sparks_on_denial",
        "bot_with_skim", "bot_noskim", "pool",
    )
    done = {}
    base = None
    for name in names:
        pkg = run_one(playable, cells, name)
        done[name] = pkg
        if name == "baseline":
            base = pkg
        for fmt in ("1v1", "2v2"):
            for band in ("early", "mid", "late"):
                print(line_for(pkg, base if name != "baseline" else None, ceilings, fmt, band))
        ch = pkg["choice"]
        print(
            f"CHOICE {name} actions={ch.get('actions', 0)} "
            f"one_ap_rich={ch.get('one_ap_rich', 0)} one_ap_poor={ch.get('one_ap_poor', 0)} "
            f"proposal_rich={ch.get('proposal_rich', 0)} proposal_poor={ch.get('proposal_poor', 0)} "
            f"passes={ch.get('passes', 0)} "
            f"tax_packet_skim={ch.get('tax_packet_skim', 0)} "
            f"tax_transaction_tax={ch.get('tax_transaction_tax', 0)}"
        )
        mid = []
        for (fmt, band, key), val in sorted(pkg["casts"].items()):
            if fmt == "1v1" and band == "mid" and val:
                mid.append(f"{key[5:]}={val}")
        if mid:
            print(f"CASTS {name} 1v1 mid " + " ".join(mid))

    # Neutral band used only as a report next to the decided M6 ceiling.
    print("NEUTRAL_BAND report_only dMean>=-0.10 vs drain-aware baseline; M6 is the decided gate")
    return done


if __name__ == "__main__":
    main()
