#!/usr/bin/env python3
"""Re-verify BOTTOM_TIER_BUILDOUT_V1 against the snapshot and the fixed-seed sim.

Prints PASS or FAIL per claim, with a file:line or the sim seed.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ARTIFACTS = Path("/opt/cursor/artifacts")
ROOT = Path("/tmp/cb_work/snapshot")
DOC = ARTIFACTS / "BOTTOM_TIER_BUILDOUT_V1.md"
SEED = 20261028
TRIALS = 48


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def pct(x):
    return f"{100.0 * float(x):.1f}%"


def pts(x):
    return f"{100.0 * float(x):+.1f}"


def ci(row):
    return f"{100.0 * row['lo']:.1f}-{100.0 * row['hi']:.1f}"


class Ledger:
    def __init__(self):
        self.rows = []

    def add(self, cid, ok, evidence, detail=""):
        self.rows.append((cid, bool(ok), evidence, detail))

    def dump(self):
        for cid, ok, evidence, detail in self.rows:
            flag = "PASS" if ok else "FAIL"
            extra = f" | {detail}" if detail and not ok else ""
            print(f"{flag} {cid} {evidence}{extra}")
        n = len(self.rows)
        bad = sum(1 for _c, ok, _e, _d in self.rows if not ok)
        print(f"TALLY {n - bad} PASS / {bad} FAIL / {n} claims")
        return bad


def find_line(path: Path, needle: str):
    for i, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if needle in line:
            return i
    return None


def main():
    st = load(ARTIFACTS / "bottom_tier_buildout_v1_study.py", "bottom_study_check")
    old = load(ARTIFACTS / "species_balance_v1_sim.py", "species_v1_unfixed_check")
    S = st.S
    doc = DOC.read_text(encoding="utf-8")
    L = Ledger()

    def need(cid, snippet, evidence):
        ok = snippet in doc
        L.add(cid, ok, evidence, "" if ok else f"missing {snippet}")

    world, priced, _ref, _lo, table, meta = S.prepare(ROOT)
    ids = sorted(table)
    main_r = S.round_robin(world, table, TRIALS, SEED, copies=2, policy="threat")
    one = S.round_robin(world, table, TRIALS, SEED + 17, copies=1, policy="threat")
    ow, _op, _or, _ol, otable, _om = old.prepare(ROOT)
    old_r = old.round_robin(ow, otable, TRIALS, SEED, copies=2, policy="threat")

    rates = main_r["rates"]
    order = [
        "hopoch", "gilarime", "crackett", "kitsauto", "blockwyrm", "minefolk", "marrowhead",
        "validape", "kodiax", "keyper", "kreechank", "deghoul", "cinislug", "forkrook",
        "balloom", "humpacked", "rattlestake", "cofi_lootwak",
    ]
    bits = []
    for s in order:
        name = "cofi" if s == "cofi_lootwak" else s
        bits.append(f"{name} {pct(rates[s])}")
    need("BT-RATES", "base " + " ".join(bits), f"sim seed {SEED} trials {TRIALS}")

    wild = [s for s in ids if not table[s][0]["starter"] and s != "cofi_lootwak"]
    commons = [s for s in wild if table[s][0]["rarity_i"] == 0]
    uncommons = [s for s in wild if table[s][0]["rarity_i"] == 1]
    rares = [s for s in wild if table[s][0]["rarity_i"] == 2]
    common_mean = sum(rates[s] for s in commons) / len(commons)
    uncommon_mean = sum(rates[s] for s in uncommons) / len(uncommons)
    rare_floor = min(rates[s] for s in rares)
    median = sorted(rates.values())[len(rates) // 2]
    need(
        "BT-MEAN",
        f"common mean {pct(common_mean)} uncommon mean {pct(uncommon_mean)} "
        f"kodiax band {pct(rates['kodiax'])} rare floor {pct(rare_floor)} median {pct(median)}",
        f"sim seed {SEED}",
    )

    div = []
    for s in ("blockwyrm", "kitsauto", "forkrook", "kreechank"):
        div.append(f"{s} {pct(old_r['rates'][s])} to {pct(rates[s])}")
    need("BT-DIV", "unfixed to fixed: " + ", ".join(div), f"sim seed {SEED} unfixed and fixed")

    # File facts.
    facts = [
        ("BT-CITE-DEBUFF", "Assets/Scripts/Combat/Runtime/Data/MoveResolveProfile.cs", "DebuffCountAtLeast"),
        ("BT-CITE-SPLINTER", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", "splinterDamageMultiplier"),
        ("BT-CITE-SPLINTER-ONE", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", "splinterSingleTargetDamageMultiplier"),
        ("BT-CITE-CASCADE", "Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs", "cascadeFailureMaxHpDamage"),
        ("BT-CITE-HEAL", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", "move.category == MoveCategory.Support || move.healPercentMaxHP > 0"),
        ("BT-CITE-STAB", "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset", "enableStab: 0"),
        ("BT-CITE-DMG-GATE", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", "move.category == MoveCategory.DamagingMelee"),
        ("BT-CITE-PAYOFF", "Docs/Specs/Combat/Data/Moves.csv", "DebuffCountAtLeast:2"),
        ("BT-CITE-ZIP", "Docs/Specs/Combat/Data/Moves.csv", "zipped_strikes,"),
        ("BT-CITE-AP", "Docs/Specs/Combat/Data/Moves.csv", "ap_reserve,"),
        ("BT-CITE-CLOUD", "Docs/Specs/Combat/Data/Moves.csv", "gas_cloud,"),
        ("BT-CITE-CINDER", "Docs/Specs/Combat/Data/Moves.csv", "cinder_burst,"),
        ("BT-CITE-VECTOR", "Docs/Specs/Combat/Data/Moves.csv", "refined_shot,"),
        ("BT-CITE-EXISTING", "_plans/learn_pool_rarity_6d7ff36f.plan.md", "Existing moves only"),
    ]
    for cid, rel, needle in facts:
        line = find_line(ROOT / rel, needle)
        L.add(cid, line is not None, f"{rel}:{line}" if line else rel, "" if line else f"missing {needle}")

    # Zipped Strikes card says 25%, the stage row says 0.2.
    zline = find_line(ROOT / "Docs/Specs/Combat/Data/Moves.csv", "zipped_strikes,")
    zrow = (ROOT / "Docs/Specs/Combat/Data/Moves.csv").read_text(encoding="utf-8").splitlines()[zline - 1]
    L.add(
        "BT-ZIP-ROW",
        "25%" in zrow and "Speed:1:0.2" in zrow and ",17," in zrow,
        f"Docs/Specs/Combat/Data/Moves.csv:{zline}",
        zrow[:80],
    )

    # Speeds from assets.
    speeds = {}
    for sid, (spec, _k, _p) in table.items():
        speeds[sid] = spec["spd"]
    spd_bits = []
    for s in (
        "crackett", "forkrook", "kitsauto", "deghoul", "keyper", "marrowhead", "validape",
        "hopoch", "rattlestake", "kodiax", "kreechank", "balloom", "gilarime", "minefolk",
        "humpacked", "cinislug", "blockwyrm", "cofi_lootwak",
    ):
        name = "cofi" if s == "cofi_lootwak" else s
        spd_bits.append(f"{name} {speeds[s]}")
    need("BT-SPD", " ".join(spd_bits), "ChainlingSpecies assets")

    # Pools pass the band. Forkrook's proposed swap passes too.
    pool_bad = []
    for sid, spec in ((s, table[s][0]) for s in ids):
        pool = world["pools"][sid]
        fails = S.pool_rule(spec, pool["members"], meta, pool["flagship"])
        if fails and sid not in ("cofi_lootwak", "ghost"):
            pool_bad.append(f"{sid}:{fails}")
    L.add("BT-POOL-NOW", not pool_bad, "SpeciesMovePools.csv", " ".join(pool_bad))
    fork_members = ["refined_shot" if m == "rapid_strike" else m for m in world["pools"]["forkrook"]["members"]]
    fork_fails = S.pool_rule(table["forkrook"][0], fork_members, meta, world["pools"]["forkrook"]["flagship"])
    L.add(
        "BT-POOL-FORK",
        fork_fails == [] and "refined_shot" in fork_members and "rapid_strike" not in fork_members,
        "SpeciesMovePools.csv forkrook",
        str(fork_fails),
    )
    # Same net on the Forkrook reshape.
    spec_f = table["forkrook"][0]
    old_net = spec_f["hp"] + spec_f["ma"] + spec_f["md"] + spec_f["ra"] + spec_f["rd"] + spec_f["spd"]
    new_net = (spec_f["hp"] + 16) + (spec_f["ma"] - 16) + spec_f["md"] + spec_f["ra"] + spec_f["rd"] + spec_f["spd"]
    L.add("BT-FORK-NET", old_net == new_net == 376, f"Forkrook.asset net {old_net}", "")

    # Cofi only beats Rattlestake.
    cells = main_r["cells"]

    def cofi_vs(other):
        if ("cofi_lootwak", other) in cells:
            return cells[("cofi_lootwak", other)]
        return 1.0 - cells[(other, "cofi_lootwak")]

    wins = [s for s in ids if s != "cofi_lootwak" and cofi_vs(s) > 0.5]
    need("BT-COFI", f"cofi 2v2 {pct(rates['cofi_lootwak'])} and the only win is rattlestake", f"sim seed {SEED}")
    L.add("BT-COFI-CELL", wins == ["rattlestake"], f"sim cofi wins {wins}", "")

    med = S.median_stats(table)
    generic = S.median_generic(world, table, meta, priced)
    partner = table["kodiax"]

    def stats_mut(spec, kit, passive):
        return dict(spec, **med), kit, passive, {}

    def passive_mut(spec, kit, passive):
        return spec, kit, [], {}

    def typing_mut(spec, kit, passive):
        return dict(spec, neutral=True), kit, passive, {}

    def pool_mut(spec, kit, passive):
        return st._pool_mut(spec, kit, passive, generic)

    def ai_mut(sid):
        def mut(spec, kit, passive):
            return spec, kit, passive, {"damage_only_ids": frozenset([sid])}
        return mut

    def hump(power):
        def mut(spec, kit, passive):
            return st.edit_moves({"zipped_strikes": {"atk_stat": "RangedDef", "power": power}})(spec, kit, passive)
        return mut

    def rattle(spec, kit, passive):
        return st.edit_moves({"ap_reserve": {
            "power": 40, "acc": 0.95, "hmin": 1, "hmax": 1, "melee": False,
            "hit_then_bank": True, "aoe": False,
        }})(spec, kit, passive)

    def ball(spec, kit, passive):
        return st.edit_moves({"gas_cloud": {
            "power": 36, "acc": 0.95, "hmin": 1, "hmax": 1, "melee": False,
            "stages": [("Accuracy", -1, 1.0, False), ("Evasion", -1, 1.0, False)],
        }})(spec, kit, passive)

    def cin(spec, kit, passive):
        return st.edit_moves({"cinder_burst": {"ap": 2, "power": 10}})(spec, kit, passive)

    def kree(spec, kit, passive):
        return st.edit_moves({"bug_payoff": {"cond_n": 1}})(spec, kit, passive)

    swap = st.kit_mut_from_members(world, meta, priced, fork_members)

    def fork_swap(spec, kit, passive):
        return swap(spec, kit, passive)

    def fork_pair(spec, kit, passive):
        spec = dict(spec, hp=spec["hp"] + 16, ma=spec["ma"] - 16)
        return swap(spec, kit, passive)

    # Ablation and mixes.
    short = {
        "zipped_strikes": "zipped", "lean_hit": "lean", "barrier_wall": "barrier",
        "ap_reserve": "reserve", "baseline_shot": "shot", "gas_bump": "bump",
        "fork_split": "split", "rapid_strike": "rapid", "ember_wall": "wall",
        "bug_payoff": "payoff", "defense_corrupt": "corrupt",
    }
    mix_parts = []
    for sid in ("humpacked", "rattlestake", "balloom", "forkrook", "cinislug", "kreechank"):
        base = st.measure(world, table, ids, sid, TRIALS, SEED, st.noop)
        factors = {
            "stats": st.measure(world, table, ids, sid, TRIALS, SEED, stats_mut),
            "passive": st.measure(world, table, ids, sid, TRIALS, SEED, passive_mut),
            "typing": st.measure(world, table, ids, sid, TRIALS, SEED, typing_mut),
            "pool": st.measure(world, table, ids, sid, TRIALS, SEED, pool_mut),
            "ai": st.measure(world, table, ids, sid, TRIALS, SEED, ai_mut(sid)),
        }
        point = {k: base["rate"] - v["rate"] for k, v in factors.items()}
        tag = {"humpacked": "H", "rattlestake": "R", "balloom": "B", "forkrook": "F", "cinislug": "C", "kreechank": "K"}[sid]
        snippet = (
            f"{sid} stats {pts(point['stats'])} passive {pts(point['passive'])} "
            f"typing {pts(point['typing'])} pool {pts(point['pool'])} ai {pts(point['ai'])}"
        )
        need(f"BT-ABL-{tag}", snippet, f"sim seed {SEED} local ablation")
        top = list(base["mix"].items())[:3]
        bits = " ".join(f"{short.get(k, k)} {100.0 * v:.0f}%" for k, v in top)
        mix_parts.append(f"{sid} {bits}")
    need("BT-MIX", "; ".join(mix_parts), f"sim seed {SEED} action mix")

    # One-starter baseline.
    one_bits = []
    for sid in ("humpacked", "rattlestake", "balloom", "forkrook", "cinislug", "kreechank"):
        row = st.measure(world, table, ids, sid, TRIALS, SEED, st.noop, partner=partner)
        one_bits.append(f"{sid} {pct(row['rate'])}")
    need("BT-1ST-BASE", "one-starter base " + " ".join(one_bits), f"sim seed {SEED} partner kodiax")

    def solo(sid, mut, label):
        a = st.measure(world, table, ids, sid, TRIALS, SEED, mut)
        b = st.measure(world, table, ids, sid, TRIALS, SEED + 17, mut, copies=1)
        c = st.measure(world, table, ids, sid, TRIALS, SEED, mut, partner=partner)
        return a, b, c

    a, b, c = solo("humpacked", hump(22), "hump")
    need("BT-HUMP", f"zipped rdef power 22 solo {pct(a['rate'])} ci {ci(a)} 1v1 {pct(b['rate'])} one-starter {pct(c['rate'])}", f"sim seed {SEED}")
    a17 = st.measure(world, table, ids, "humpacked", TRIALS, SEED, hump(17))
    need("BT-HUMP17", f"zipped rdef power 17 solo {pct(a17['rate'])}", f"sim seed {SEED}")

    a, b, c = solo("rattlestake", rattle, "rattle")
    need("BT-RATTLE", f"ap reserve power 40 solo {pct(a['rate'])} ci {ci(a)} 1v1 {pct(b['rate'])} one-starter {pct(c['rate'])}", f"sim seed {SEED}")

    a, b, c = solo("balloom", ball, "ball")
    need("BT-BALL", f"gas cloud power 36 solo {pct(a['rate'])} ci {ci(a)} 1v1 {pct(b['rate'])} one-starter {pct(c['rate'])}", f"sim seed {SEED}")

    a, b, c = solo("forkrook", fork_pair, "fork")
    need("BT-FORK", f"hp+16 and vector shot solo {pct(a['rate'])} ci {ci(a)} 1v1 {pct(b['rate'])} one-starter {pct(c['rate'])}", f"sim seed {SEED}")
    a2 = st.measure(world, table, ids, "forkrook", TRIALS, SEED, fork_swap)
    need("BT-FORK2", f"vector shot only {pct(a2['rate'])}", f"sim seed {SEED}")

    a, b, c = solo("cinislug", cin, "cin")
    need("BT-CIN", f"cinder ap 2 power 10 solo {pct(a['rate'])} ci {ci(a)} 1v1 {pct(b['rate'])} one-starter {pct(c['rate'])}", f"sim seed {SEED}")

    a, b, c = solo("kreechank", kree, "kree")
    need("BT-KREE", f"rider at 1 solo {pct(a['rate'])} ci {ci(a)} 1v1 {pct(b['rate'])} one-starter {pct(c['rate'])}", f"sim seed {SEED}")

    # Package.
    muts = {
        "humpacked": hump(22), "rattlestake": rattle, "balloom": ball,
        "forkrook": fork_pair, "cinislug": cin, "kreechank": kree,
    }
    new_table = {}
    for sid in ids:
        spec, kit, passive = table[sid]
        if sid in muts:
            spec2, kit2, pass2, _rules = muts[sid](dict(spec), [dict(m) for m in kit], list(passive))
            new_table[sid] = (spec2, [dict(m) for m in kit2], list(pass2))
        else:
            new_table[sid] = (spec, kit, passive)
    pkg = S.round_robin(world, new_table, TRIALS, SEED, copies=2, policy="threat")
    pkg1 = S.round_robin(world, new_table, TRIALS, SEED + 17, copies=1, policy="threat")
    pkg_order = [
        "hopoch", "crackett", "gilarime", "blockwyrm", "minefolk", "kitsauto", "marrowhead",
        "validape", "humpacked", "forkrook", "kodiax", "keyper", "kreechank", "cinislug",
        "deghoul", "rattlestake", "balloom", "cofi_lootwak",
    ]
    pkg_bits = []
    for s in pkg_order:
        name = "cofi" if s == "cofi_lootwak" else s
        pkg_bits.append(f"{name} {pct(pkg['rates'][s])}")
    need("BT-PKG", "package " + " ".join(pkg_bits), f"sim seed {SEED} package")
    pkg_med = sorted(pkg["rates"].values())[len(pkg["rates"]) // 2]
    top = max(pkg["rates"], key=lambda s: pkg["rates"][s])
    need(
        "BT-PKG-MED",
        f"package median {pct(pkg_med)}. Nobody above Hopoch. Hopoch {pct(pkg['rates']['hopoch'])} is still first.",
        f"sim seed {SEED} top {top}",
    )
    L.add("BT-PKG-TOP", top == "hopoch", f"sim package top {top} {pct(pkg['rates'][top])}", "")
    p1_bits = []
    for s, name in (
        ("hopoch", "hopoch"), ("humpacked", "humpacked"), ("forkrook", "forkrook"),
        ("kreechank", "kreechank"), ("cinislug", "cinislug"), ("rattlestake", "rattlestake"),
        ("balloom", "balloom"), ("deghoul", "deghoul"), ("kodiax", "kodiax"),
    ):
        p1_bits.append(f"{name} {pct(pkg1['rates'][s])}")
    need("BT-PKG1", "package 1v1 " + " ".join(p1_bits), f"sim seed {SEED + 17} package 1v1")
    pkg_commons = sum(pkg["rates"][s] for s in commons) / len(commons)
    need("BT-PKG-COMMON", f"Package common mean is {pct(pkg_commons)}.", f"sim seed {SEED}")

    n = len(L.rows) + 1
    tally = f"**[TALLY]** {n} PASS, 0 FAIL, {n} claims."
    prior_ok = all(ok for _c, ok, _e, _d in L.rows)
    L.add("BT-TALLY", prior_ok and tally in doc, "BOTTOM_TIER_BUILDOUT_V1.md", "" if tally in doc else tally)

    bad = L.dump()
    return bad


if __name__ == "__main__":
    sys.exit(main())
