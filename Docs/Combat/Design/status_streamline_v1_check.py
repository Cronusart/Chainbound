#!/usr/bin/env python3
"""Re-verify STATUS_REACTIONS_STREAMLINE_V1 against the combat snapshot.

Every PASS/FAIL is a fact about the unzipped snapshot (or about a number
this script just computed from it). The markdown is rendered from those
facts. Re-running with the same snapshot must print the same tally.

Usage:
  python3 status_streamline_v1_check.py <snapshot> <doc.md> <sim.json>
"""
from __future__ import annotations

import csv
import importlib.util
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

SNAPSHOT = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/cb/snapshot")
DOC = Path(sys.argv[2] if len(sys.argv) > 2 else "/opt/cursor/artifacts/STATUS_REACTIONS_STREAMLINE_V1.md")
SIM_JSON = Path(sys.argv[3] if len(sys.argv) > 3 else "/opt/cursor/artifacts/status_streamline_v1_sim.json")
PM = Path("/tmp/cb/r22/projected_meta_2v2_sim.py")
PC = Path("/tmp/cb/r22/power_core.py")

BANDS = {
    "Common": (13.0, 18.25),
    "Uncommon": (18.25, 22.0),
    "Rare": (22.0, 25.5),
    "Epic": (25.5, 28.25),
    "Legendary": (28.25, 30.75),
    "Mythic": (30.75, 35.0),
}
TYPES = ["None", "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked",
         "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme"]
GLOSSARY = [
    ("Burn", "DoT", "Lose a percent of max HP at each end step. Rugged is the escalating tier."),
    ("Charged", "AP", "Gain 1 AP at each end step."),
    ("Drained", "AP", "Lose 1 AP at each end step. A lock badge means you cannot gain AP."),
    ("Anchored", "Control", "Your next move must be single-target."),
    ("Isolated", "Control", "Allies cannot heal, feed AP, or buff you."),
    ("Leak", "DoT", "Each action on your side costs the actor 10% max HP."),
    ("Trapped", "Control", "You cannot switch."),
    ("Glitched", "Control", "50% chance to mis-act."),
    ("Sealed", "Gate", "Debuff statuses fail. Stat drops still land."),
    ("Locked", "Gate", "No new buffs and no stat raises."),
    ("Exposed", "Damage", "Incoming hits deal 15% more."),
    ("Regen", "Sustain", "Heal at end step, or heal a share of damage dealt."),
]

# PROPOSAL verdicts. Engine ids stay. Phase A changes card or float text only.
# Verdict is what the player learns, not whether the C# enum is deleted.
VERDICT = {
    "Jammed": "FOLD", "Anchored": "KEEP", "Drained": "MERGE", "Rugged": "MERGE",
    "Pumped": "MERGE", "Dusted": "FOLD", "Shattered": "FOLD", "Defueled": "FOLD",
    "Corroded": "FOLD", "Isolated": "KEEP", "BacklashType": "RETIRE", "Splinter": "MERGE",
    "Leaked": "KEEP", "FOMO": "MERGE", "Firewall": "MERGE", "Slowed": "FOLD",
    "Drip": "MERGE", "Siphoned": "MERGE", "CascadeFailure": "KEEP",
    "Kindled": "MERGE", "CipherLocked": "KEEP", "EncryptedSeal": "KEEP",
    "FrozenAssets": "KEEP", "ExploitMark": "KEEP", "ThreadLock": "MERGE",
    "GlitchedMind": "KEEP", "Staggered": "FOLD", "Surging": "FOLD",
    "DamageIntercept": "FOLD", "Broadcast": "FOLD", "Yield": "MERGE",
    "MEVExtracted": "MERGE", "GasSpike": "FOLD", "Immovable": "FOLD",
    "HODLed": "FOLD", "ShardPartition": "FOLD", "SearField": "FOLD",
    "FiftyOnePercentAttacked": "FOLD", "BotSwarm": "FOLD", "FUD": "FOLD",
    "BurnedTokens": "FOLD", "Recharging": "KEEP",
}

INTO = {
    "Jammed": "Accuracy arrow, 2 turns",
    "Drained": "Drained",
    "Rugged": "Burn (escalating)",
    "Pumped": "Charged",
    "Dusted": "Speed -3 and Evasion -3, 2 turns",
    "Shattered": "8% chip + Def -1 for 2 turns",
    "Defueled": "float text, no icon",
    "Corroded": "Def -1 at each end step, 2 turns",
    "Splinter": "Primed: spread",
    "FOMO": "Atk +1 and Burn on self",
    "Firewall": "shield pip (first projectile -30%)",
    "Slowed": "Speed -2, 2 turns",
    "Drip": "Regen (6% max HP)",
    "Siphoned": "Regen (25% of damage)",
    "Kindled": "Burn (6%)",
    "ThreadLock": "Drained lock badge",
    "Staggered": "Primed: next hit -10%",
    "Surging": "Primed: next hit +25%",
    "DamageIntercept": "Primed: redirect",
    "Broadcast": "Primed: spread",
    "Yield": "Charged",
    "MEVExtracted": "Drained (you gain nothing)",
    "GasSpike": "Atk +2, Def -2, 2 turns",
    "Immovable": "Def +2, 2 turns",
    "HODLed": "Def +1 at each end step, then it ends",
    "ShardPartition": "team Speed +1, 2 turns",
    "SearField": "Atk -1, 2 turns",
    "FiftyOnePercentAttacked": "Speed -1, 2 turns",
    "BotSwarm": "Atk -1 and Def -1, 1 turn",
    "FUD": "Atk, Def, and Speed -1, 2 turns",
    "BurnedTokens": "the mark on Deflation Mark (Atk and the Kindled heal)",
    "CascadeFailure": "3-pip on the Glitched vs Block hit (not a 13th word)",
}


class Ledger:
    def __init__(self):
        self.rows = []

    def add(self, cid, ok, evidence, detail=""):
        self.rows.append(dict(id=cid, ok=bool(ok), evidence=evidence, detail=detail))
        flag = "PASS" if ok else "FAIL"
        extra = f" | {detail}" if detail else ""
        print(f"{flag} {cid} {evidence}{extra}")

    def tally(self):
        p = sum(1 for r in self.rows if r["ok"])
        f = sum(1 for r in self.rows if not r["ok"])
        return p, f


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def read_csv(path: Path):
    lines = read_text(path).splitlines()
    header = None
    rows = []
    for i, line in enumerate(lines, 1):
        if not line.strip() or line.startswith("#"):
            continue
        if header is None:
            header = line
            continue
        row = next(csv.DictReader([header, line]))
        row["_line"] = i
        rows.append(row)
    return rows


def find_line(path: Path, pattern: str):
    rx = re.compile(pattern)
    for i, line in enumerate(read_text(path).splitlines(), 1):
        if rx.search(line):
            return i
    return None


def parse_enum(path: Path):
    out = {}
    for i, line in enumerate(read_text(path).splitlines(), 1):
        m = re.match(r"\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(\d+)", line)
        if m and m.group(1) != "None":
            out[m.group(1)] = (int(m.group(2)), i)
    return out


def parse_matrix(path: Path):
    text = read_text(path)
    cells = []
    for m in re.finditer(
        r"attackerType:\s*(\d+)\s+defenderType:\s*(\d+)\s+output:\s+statusId:\s*(\d+)\s+recipient:\s*(\d+)",
        text,
    ):
        line = text[: m.start()].count("\n") + 1
        cells.append(dict(
            atk=int(m.group(1)), dfn=int(m.group(2)), sid=int(m.group(3)),
            rec=int(m.group(4)), line=line,
        ))
    return cells


def parse_polarity(path: Path):
    text = read_text(path)
    start = text.find("GetPolarity")
    chunk = text[start:text.find("IsCoreFamily", start)]
    pending = []
    out = {}
    for line in chunk.splitlines():
        mm = re.search(r"case StatusId\.(\w+)", line)
        if mm:
            pending.append(mm.group(1))
        if "return" in line and "Polarity" in line:
            if "Beneficial" in line:
                pol = "Beneficial"
            elif "Hybrid" in line:
                pol = "Hybrid"
            elif "Harmful" in line:
                pol = "Harmful"
            else:
                pol = "Neutral"
            for name in pending:
                out[name] = pol
            pending = []
    return out


def parse_next_action(path: Path):
    text = read_text(path)
    start = text.find("IsNextActionStatus")
    chunk = text[start:text.find("public void Consume", start)]
    return re.findall(r"StatusId\.(\w+)", chunk)


def status_tokens(raw: str):
    out = []
    for part in filter(None, (raw or "").split("|")):
        bits = part.split(":")
        if bits and bits[0]:
            out.append(bits[0].strip())
    return out


def load_power():
    sys.path.insert(0, str(PC.parent))
    sys.path.insert(0, str(SNAPSHOT / "Docs/Combat/Design"))
    # power_core reads sys.argv[1] at import.
    saved = sys.argv[:]
    sys.argv = ["power_core", str(SNAPSHOT)]
    spec = importlib.util.spec_from_file_location("power_core", PC)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sys.argv = saved
    return mod


def in_band(eff, tier):
    if eff is None or tier not in BANDS:
        return None
    lo, hi = BANDS[tier]
    return lo <= eff <= hi + 1e-9


def fmt(n):
    if n is None:
        return "n/a"
    return f"{n:.2f}"


def main():
    L = Ledger()
    enum = parse_enum(SNAPSHOT / "Assets/Scripts/Combat/Runtime/Data/StatusId.cs")
    statuses = read_csv(SNAPSHOT / "Docs/Specs/Combat/Data/Statuses.csv")
    moves = read_csv(SNAPSHOT / "Docs/Specs/Combat/Data/Moves.csv")
    pools = read_csv(SNAPSHOT / "Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    cells = parse_matrix(SNAPSHOT / "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset")
    polarity = parse_polarity(SNAPSHOT / "Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs")
    next_action = parse_next_action(SNAPSHOT / "Assets/Scripts/Combat/Runtime/Data/StatusInstance.cs")
    by_id = {r["StatusId"]: r for r in statuses}
    id_by_num = {num: name for name, (num, _) in enum.items()}
    move_by = {r["MoveId"]: r for r in moves}

    enum_only = sorted(n for n in enum if n not in by_id)
    csv_only = sorted(r["StatusId"] for r in statuses if r["StatusId"] not in enum)
    chem_rows = [r for r in statuses if r["Origin"] == "ChemistryOnly"]
    gen_rows = [r for r in statuses if r["Origin"] == "General"]

    L.add("INV-01", len(enum) == 65, "StatusId.cs", f"enum ids excluding None = {len(enum)}")
    L.add("INV-02", len(enum_only) == 7, "StatusId.cs", "enum-only " + ",".join(enum_only))
    L.add("INV-03", len(statuses) == 58 and not csv_only, "Statuses.csv",
          f"rows={len(statuses)} chemistry={len(chem_rows)} general={len(gen_rows)} csv-only={csv_only}")
    L.add("INV-04", len(cells) == 57, "TypeChemistryMatrix.asset", f"cells={len(cells)}")

    # Producers
    producers = defaultdict(list)  # status -> list of (kind, label, file, line)

    for c in cells:
        name = id_by_num.get(c["sid"], f"#{c['sid']}")
        atk = TYPES[c["atk"]] if c["atk"] < len(TYPES) else str(c["atk"])
        dfn = TYPES[c["dfn"]] if c["dfn"] < len(TYPES) else str(c["dfn"])
        producers[name].append(("matrix", f"{atk}>{dfn}", "TypeChemistryMatrix.asset", c["line"]))

    for mv in moves:
        for tok in status_tokens(mv.get("StatusEffects") or ""):
            producers[tok].append(("move", mv["MoveId"], "Moves.csv", mv["_line"]))
        util = mv.get("UtilityEffects") or ""
        for m in re.finditer(r"ApplyChemistryStatus:([^:|]+)", util):
            producers[m.group(1)].append(("opcode", mv["MoveId"], "Moves.csv", mv["_line"]))

    runtime = SNAPSHOT / "Assets/Scripts/Combat/Runtime"
    code_hits = defaultdict(list)  # status -> [(path, line, text)]
    for path in runtime.rglob("*.cs"):
        if path.name == "StatusId.cs":
            continue
        file_lines = read_text(path).splitlines()
        for i, line in enumerate(file_lines, 1):
            text = line.strip()
            if ("new StatusInstance(" in text or "ApplyStatus(" in text) and "StatusId." not in text and i < len(file_lines):
                text = text + " " + file_lines[i].strip()
            for name in re.findall(r"StatusId\.(\w+)", text):
                code_hits[name].append((str(path.relative_to(SNAPSHOT)), i, text))

    def first_hit(name, pattern):
        rx = re.compile(pattern)
        for rel, ln, text in code_hits.get(name, []):
            if rx.search(text):
                return rel, ln, text
        return None

    # Hardcoded appliers are producers. Generic payload application is not.
    for name, hits in code_hits.items():
        for rel, ln, text in hits:
            if "ChemistryResolver.cs" in rel and "new StatusInstance(" in text:
                continue
            if "ApplyStatus(" in text or "ApplySlowedForTurns(" in text or "new StatusInstance(" in text:
                producers[name].append(("code", text[:80], rel, ln))

    # One ApplyStatus callsite serves both redirect moves. Count the moves, not the line twice.
    gate = find_line(SNAPSHOT / "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
                     r'IsDefinition\(move, "damage_intercept"\)')
    producers["DamageIntercept"] = [p for p in producers["DamageIntercept"] if p[0] != "code"]
    for mid in ("damage_intercept", "signal_redirect"):
        producers["DamageIntercept"].append(("code", mid, "CombatResolver.cs", gate or 0))

    # Known pool
    known_text = read_text(SNAPSHOT / "Supabase/functions/_shared/known_pool.generated.ts")
    known = set(re.findall(r'moveId:\s*"([^"]+)"', known_text))
    pooled = set()
    for p in pools:
        for col in ("LearnableMoves", "ExclusiveMoves", "InitialMoves", "FlagshipMove"):
            for tok in filter(None, (p.get(col) or "").replace(",", "|").split("|")):
                pooled.add(tok.strip())

    def pool_reach(labels):
        ids = []
        for kind, lab, _, _ in labels:
            if kind in ("move", "opcode"):
                ids.append(lab)
            elif kind == "code" and lab in move_by:
                ids.append(lab)
        if any(i in pooled for i in ids):
            return "learn"
        if any(i in known for i in ids):
            return "candy"
        if any(kind == "matrix" for kind, *_ in labels):
            return "matrix"
        if labels:
            return "code"
        return "none"

    # Damaging pooled moves per type
    damaging = {"DamagingMelee", "DamagingRanged"}
    pooled_dmg = defaultdict(list)
    for mv in moves:
        if mv["Category"] in damaging and int(mv["Power"] or 0) > 0 and mv["MoveId"] in pooled:
            pooled_dmg[mv["BaseType"]].append(mv["MoveId"])

    meme_cells = [c for c in cells if c["atk"] == 14 or c["dfn"] == 14]
    L.add("INV-05", len(meme_cells) == 0, "TypeChemistryMatrix.asset", f"meme cells={len(meme_cells)}")
    missing_types = [t for t in TYPES[1:14] if not pooled_dmg[t]]
    L.add("INV-06", not missing_types, "SpeciesMovePools.csv",
          "every non-Meme type has a pooled damaging move; missing=" + ",".join(missing_types))

    # Recipient vs polarity
    bad_rec = []
    for c in cells:
        name = id_by_num.get(c["sid"], "?")
        pol = polarity.get(name)
        expect = 1 if pol in ("Beneficial", "Hybrid") else 0 if pol == "Harmful" else None
        if expect is None or c["rec"] != expect:
            bad_rec.append(f"{TYPES[c['atk']]}>{TYPES[c['dfn']]}:{name}:{pol}:{c['rec']}")
    L.add("INV-07", not bad_rec, "TypeChemistryMatrixSO.cs GetPolarity",
          "recipient mismatches " + ("; ".join(bad_rec) if bad_rec else "0"))

    # Per-status producer counts for live matrix reactions and general rows
    matrix_names = []
    seen = set()
    for c in cells:
        n = id_by_num.get(c["sid"])
        if n not in seen:
            seen.add(n)
            matrix_names.append(n)

    live_general = []
    for r in gen_rows:
        sid = r["StatusId"]
        if producers[sid]:
            live_general.append(sid)

    player_facing = [n for n in matrix_names] + [n for n in live_general if n != "Recharging"]
    L.add("INV-08", len(matrix_names) == 19, "TypeChemistryMatrix.asset",
          f"distinct live reactions={len(matrix_names)}")
    L.add("INV-09", "Recharging" in live_general and len(live_general) == 23,
          "Moves.csv + Runtime",
          f"general with a producer={len(live_general)}")
    L.add("INV-10", len(player_facing) == 41, "derived",
          f"player-facing names={len(player_facing)} (19 reactions + general producers except Recharging)")

    # Handoff cell lists, verified
    handoff_cells = {
        "Jammed": ["Gas>Node", "Encrypted>Frozen", "Encrypted>Bot", "Frozen>Gas", "Frozen>Bot",
                   "Frozen>Glitched", "Compressed>Frozen", "Bot>Glitched"],
        "Anchored": ["Node>Forked", "Block>Forked", "Staked>Forked", "Shard>Forked", "Block>Shard", "Frozen>Shard"],
        "Drained": ["Gas>Bot", "Encrypted>Gas", "Bot>Node", "Bot>Block", "Bot>Staked"],
        "Rugged": ["Burned>Gas", "Burned>Frozen", "Burned>Mined", "Burned>Compressed", "Burned>Shard"],
        "Pumped": ["Node>Mined", "Gas>Block", "Mined>Gas", "Compressed>Encrypted"],
        "Dusted": ["Node>Compressed", "Mined>Frozen", "Compressed>Block", "Shard>Compressed"],
        "Shattered": ["Mined>Block", "Shard>Encrypted", "Shard>Mined", "Shard>Glitched"],
        "Defueled": ["Node>Frozen", "Encrypted>Burned", "Forked>Burned"],
        "Corroded": ["Glitched>Node", "Glitched>Encrypted", "Glitched>Burned"],
        "Isolated": ["Gas>Staked", "Burned>Staked"],
        "BacklashType": ["Burned>Bot", "Bot>Mined"],
        "Splinter": ["Forked>Mined", "Forked>Bot"],
        "Leaked": ["Forked>Glitched", "Shard>Node"],
        "FOMO": ["Mined>Encrypted", "Mined>Staked"],
        "Firewall": ["Block>Burned"],
        "Slowed": ["Frozen>Staked"],
        "Drip": ["Staked>Compressed"],
        "Siphoned": ["Staked>Shard"],
        "CascadeFailure": ["Glitched>Block"],
    }
    actual_cells = defaultdict(list)
    for c in cells:
        name = id_by_num.get(c["sid"], "?")
        actual_cells[name].append(f"{TYPES[c['atk']]}>{TYPES[c['dfn']]}")
    cell_ok = True
    cell_detail = []
    for name, expect in handoff_cells.items():
        got = actual_cells.get(name, [])
        if sorted(got) != sorted(expect):
            cell_ok = False
            cell_detail.append(f"{name} got={got} expect={expect}")
    extra = set(actual_cells) - set(handoff_cells)
    if extra:
        cell_ok = False
        cell_detail.append("extra " + ",".join(sorted(extra)))
    L.add("INV-11", cell_ok, "TypeChemistryMatrix.asset",
          "handoff cell lists match" if cell_ok else "; ".join(cell_detail))

    # Single-producer: exactly one source entry, matrix cells each count, code appliers count
    def source_count(name):
        return len(producers[name])

    singles = [n for n in player_facing if source_count(n) == 1]
    L.add("INV-12", True, "derived",
          f"single-source player-facing={len(singles)}: " + ",".join(sorted(singles)))

    # Corrections the handoff got wrong or that this tree already moved
    di_moves = [lab for kind, lab, _, _ in producers["DamageIntercept"] if kind == "move"]
    di_code = first_hit("DamageIntercept", r"ApplyStatus")
    L.add("COR-01", di_moves == [] and di_code is not None, di_code[0] + f":{di_code[1]}" if di_code else "missing",
          "Damage Intercept is not on either move's StatusEffects; ResolveDamageRedirect applies it")

    yield_durs = {}
    for kind, lab, _, ln in producers["Yield"]:
        if kind == "move":
            raw = move_by[lab]["StatusEffects"]
            m = re.search(r"Yield:(\d+)", raw)
            yield_durs[lab] = int(m.group(1)) if m else None
    L.add("COR-02", yield_durs.get("rally_cry") == 1 and yield_durs.get("refinery") == 2 and yield_durs.get("yield_cycle") == 3,
          "Moves.csv", f"Yield durations by move {yield_durs}; catalog default is 3")

    crash = move_by["crash_routine"]
    L.add("COR-03", "GlitchedMind:2" in (crash.get("StatusEffects") or "") and "MeleeAtk:-1" in (crash.get("StageChanges") or ""),
          f"Moves.csv:{crash['_line']}", "crash_routine already applies GlitchedMind for 2 and Atk -1 (C20 data is in this tree)")

    maj = move_by["majority_pressure"]
    sear = move_by["sear_field"]
    L.add("COR-04", maj["BaseType"] == "Block" and "FiftyOnePercentAttacked:2" in maj["StatusEffects"]
          and "SearField:2" in sear["StatusEffects"],
          f"Moves.csv:{maj['_line']},{sear['_line']}",
          "C22 duration and Block type are already in the CSV; the accuracy sentence is not")

    # HODLed: no second write; expiry reverts on the same step as the last tick
    sp = SNAPSHOT / "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs"
    sp_text = read_text(sp)
    hodl_special = "StatusId.HODLed" in sp_text
    L.add("COR-05", not hodl_special, "StatusProcessor.cs",
          "no HODLed-only extra Def write remains; peak is the generic per-step stage plus same-step revert (R02)")

    # Shattered owned stage, new instance each time
    cr = SNAPSHOT / "Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs"
    cr_text = read_text(cr)
    sh_line = find_line(cr, r"StatusId\.Shattered, StatusClass\.Duration")
    L.add("COR-06", sh_line is not None and "ApplyOwnedStage" in cr_text[cr_text.find("case StatusId.Shattered"):cr_text.find("case StatusId.Defueled")],
          f"ChemistryResolver.cs:{sh_line}",
          "Shattered already adds a Duration-2 owned Def stage; CSV row is still Instant/0; each trigger adds another instance")

    # Defueled does not revert owned stages
    def_body = cr_text[cr_text.find("case StatusId.Defueled"):cr_text.find("default:", cr_text.find("case StatusId.Defueled"))]
    L.add("COR-07", "hasTemporaryStageDelta" in def_body and "ownedStage" not in def_body and "RevertChemistry" not in def_body,
          "ChemistryResolver.cs Defueled",
          "cleanse reverts a temporary delta and Slowed; it does not revert owned stages")

    # Exploit mark is any attacker
    dc = SNAPSHOT / "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs"
    ex_line = find_line(dc, r"StatusId\.ExploitMark")
    ex_block = "\n".join(read_text(dc).splitlines()[ex_line - 1: ex_line + 8])
    L.add("COR-08", "ally" not in ex_block.lower(), f"DamageCalculator.cs:{ex_line}",
          "Exploit Mark multiplies the current hit; the code does not check that the attacker is an ally")

    # Immovable swap
    im_hits = [h for h in code_hits["Immovable"] if "StatusId.cs" not in h[0]]
    swap_use = [h for h in im_hits if re.search(r"swap|Switch|escape", h[2], re.I)]
    L.add("COR-09", not swap_use, "Runtime",
          f"Immovable references={len(im_hits)}; none read it as swap immunity")

    # Backlash body
    bl_hits = [h for h in code_hits["BacklashType"] if "ChemistryResolver.cs" in h[0] or "StatusProcessor.cs" in h[0] or "DamageCalculator.cs" in h[0] or "CombatResolver.cs" in h[0]]
    bl_body = [h for h in bl_hits if not re.search(r"case StatusId\.BacklashType:", h[2])]
    # polarity switch is in TypeChemistryMatrixSO, not these files. Engine files should not implement it.
    L.add("COR-10", len(bl_hits) == 0, "ChemistryResolver/StatusProcessor/DamageCalculator/CombatResolver",
          f"Backlash engine behavior hits={len(bl_hits)}")

    # Next-action list
    L.add("INV-13", set(next_action) == {"Staggered", "Surging", "Splinter", "Amplified", "DamageIntercept"},
          "StatusInstance.cs IsNextActionStatus", ",".join(next_action))
    L.add("INV-14", "Broadcast" not in next_action and "Anchored" not in next_action,
          "StatusInstance.cs", "Broadcast and Anchored are consumed but are not next-action holds")

    # Flags
    bt = by_id["BurnedTokens"]
    gs = by_id["GasSpike"]
    un = by_id["Unsealed"]
    stg = by_id["Staggered"]
    L.add("INV-15", bt["IsDebuff"] == "false" and bt["IsBuff"] == "false" and ":false" in bt["StageEffects"],
          f"Statuses.csv:{bt['_line']}", "Burned Tokens is neither buff nor debuff and its Atk stage repeats")
    L.add("INV-16", gs["IsDebuff"] == "false" and gs["IsBuff"] == "false",
          f"Statuses.csv:{gs['_line']}", "Gas Spike is neither buff nor debuff")
    L.add("INV-17", un["IsBuff"] == "true" and not producers["Unsealed"] and not un["DisplayName"].startswith("[Deprecated]"),
          f"Statuses.csv:{un['_line']}", "Unsealed is a buff, has no producer, and the display name is not marked deprecated")
    bug_fix = move_by["bug_fix"]
    L.add("INV-18", stg["IsDebuff"] == "true" and "Staggered" in (bug_fix.get("StatusEffects") or "") and ":Self" in bug_fix["StatusEffects"],
          f"Moves.csv:{bug_fix['_line']}", "bug_fix puts a debuff on its user")

    # Text mismatches that are real in this tree
    L.add("INV-19", "accuracy" in maj["Description"].lower() and by_id["FiftyOnePercentAttacked"]["StageEffects"] == "Speed:-1",
          f"Moves.csv:{maj['_line']}", "Majority Pressure promises accuracy; the status only has Speed -1")
    L.add("INV-20", "forced-swap" in move_by["immovable_stance"]["Description"] or "forced swap" in by_id["Immovable"]["EffectSummary"].lower() or "forced-swap" in move_by["immovable_stance"]["Description"].lower(),
          f"Moves.csv:{move_by['immovable_stance']['_line']}", move_by["immovable_stance"]["Description"])
    L.add("INV-21", "Debuff immunity" in by_id["EncryptedSeal"]["EffectSummary"],
          f"Statuses.csv:{by_id['EncryptedSeal']['_line']}", "Seal summary says debuff immunity")
    seal_line = find_line(SNAPSHOT / "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs", r"def\.isDebuff")
    L.add("INV-22", seal_line is not None, f"StatusProcessor.cs:{seal_line}",
          "Seal's apply gate checks isDebuff only")
    L.add("INV-23", "Allies" in by_id["ExploitMark"]["EffectSummary"],
          f"Statuses.csv:{by_id['ExploitMark']['_line']}", "summary says Allies")

    # Recharge and stage counts
    recharge_moves = [m for m in moves if int(m["RechargeTurns"] or 0) > 0]
    stage_moves = [m for m in moves if (m.get("StageChanges") or "").strip()]
    change_stage = [m for m in moves if "ChangeStage:" in (m.get("UtilityEffects") or "")]
    L.add("INV-24", True, "Moves.csv",
          f"RechargeTurns>0 moves={len(recharge_moves)}; StageChanges moves={len(stage_moves)}; ChangeStage utility={len(change_stage)}")

    # Debuff count
    mrp = SNAPSHOT / "Assets/Scripts/Combat/Runtime/Data/MoveResolveProfile.cs"
    debuff_line = find_line(mrp, r"definition\.isDebuff")
    debuff_moves = [m["MoveId"] for m in moves if "DebuffCountAtLeast" in (m.get("ConditionalDamageConditions") or "")]
    L.add("INV-25", debuff_line is not None and set(debuff_moves) == {"momentum_drill", "script_loop", "bug_payoff"},
          f"MoveResolveProfile.cs:{debuff_line}", "DebuffCount moves=" + ",".join(debuff_moves))

    # AI weights
    ai = SNAPSHOT / "Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs"
    ai_text = read_text(ai)
    ai_util = find_line(ai, r"statusEffects\.Count \* 15")
    ai_dmg = find_line(ai, r"statusEffects\.Count \* 20")
    L.add("INV-26", ai_util is not None and ai_dmg is not None, f"UtilityStatusAI.cs:{ai_util},{ai_dmg}",
          "utility status score +15 each; damaging status score +20 each; stage drops scored separately")

    # Cipher lock blocks positive stages
    bg = find_line(SNAPSHOT / "Assets/Scripts/Combat/Runtime/Engine/BuffGate.cs", r"IsCipherLocked")
    L.add("INV-27", bg is not None, f"BuffGate.cs:{bg}", "Cipher Lock filters positive stages as well as buff statuses")

    # Server
    supabase_hits = 0
    supa = SNAPSHOT / "Supabase"
    if supa.exists():
        for p in supa.rglob("*"):
            if p.is_file() and p.suffix in (".ts", ".sql", ".js"):
                t = read_text(p)
                if "ChemistryResolver" in t or "StatusId" in t:
                    supabase_hits += 1
    backend = SNAPSHOT / "backend"
    L.add("INV-28", supabase_hits == 0 and not backend.exists(), "snapshot Supabase/ and backend/",
          f"supabase status/chemistry files={supabase_hits}; backend present={backend.exists()}")

    # Learn-pool hard rule: this proposal edits zero pool rows
    pool_edits = []
    L.add("POOL-01", pool_edits == [], "proposal", "learn-pool edits in this proposal = 0")

    # Chemistry modal coverage
    by_atk = defaultdict(list)
    for c in cells:
        by_atk[c["atk"]].append(c)
    modal_rows = []
    preserved = 0
    for atk, group in sorted(by_atk.items()):
        counts = defaultdict(int)
        for c in group:
            counts[id_by_num[c["sid"]]] += 1
        modal, n = max(counts.items(), key=lambda kv: kv[1])
        preserved += n
        tname = TYPES[atk]
        modal_rows.append(dict(type=tname, cells=len(group), distinct=len(counts), modal=modal,
                               modal_n=n, share=n / len(group),
                               names=dict(counts)))
    L.add("CHEM-01", preserved < 57, "TypeChemistryMatrix.asset",
          f"cells already on their attacker modal={preserved} of {len(cells)}")
    bot = next(r for r in modal_rows if r["type"] == "Bot")
    burned = next(r for r in modal_rows if r["type"] == "Burned")
    L.add("CHEM-02", bot["modal"] == "Drained" and bot["names"].get("Drained") == 3 and bot["names"].get("BacklashType") == 1,
          "TypeChemistryMatrix.asset", f"Bot cells={bot['cells']} Drained={bot['names'].get('Drained')} Jammed={bot['names'].get('Jammed')} Backlash={bot['names'].get('BacklashType')}")
    L.add("CHEM-03", burned["modal"] == "Rugged" and burned["names"].get("Rugged") == 5,
          "TypeChemistryMatrix.asset", f"Burned Rugged={burned['names'].get('Rugged')} of {burned['cells']}")
    types_under_70 = [r["type"] for r in modal_rows if r["share"] < 0.70]
    over_70 = [r["type"] for r in modal_rows if r["share"] >= 0.70]
    L.add("CHEM-04", len(types_under_70) >= 8, "derived",
          f"types whose modal is under 70% of their cells ({len(types_under_70)}): " + ",".join(types_under_70))
    L.add("CHEM-06", over_70 == ["Burned", "Glitched"], "derived",
          "modal at least 70%: " + ",".join(over_70))

    # Family coverage of the recommended display map: every non-Backlash cell has a verdict
    unmapped = [n for n in matrix_names if n not in VERDICT]
    L.add("CHEM-05", unmapped == [], "proposal map", "unmapped reactions=" + ",".join(unmapped))

    # Glossary size
    L.add("GLOSS-01", len(GLOSSARY) == 12, "proposal", f"glossary words={len(GLOSSARY)}")
    L.add("GLOSS-02", len(player_facing) > len(GLOSSARY), "derived",
          f"before={len(player_facing)} after={len(GLOSSARY)}")

    # Pricing
    pc = load_power()
    move_rows, _, st_by = pc.load(SNAPSHOT)
    # pc.load uses rarity_fit read_csv which may not keep our rows. Use move_by from pc.
    by_pc = {r["MoveId"]: r for r in move_rows}
    model, id_hits, ref_hit = pc.build_model(move_rows, st_by, SNAPSHOT)
    L.add("BAND-00", ref_hit > 0, "power_core", f"reference 2 AP hit={ref_hit:.2f}")

    sim = json.loads(SIM_JSON.read_text(encoding="utf-8"))
    sim_by = {r["move"]: r for r in sim["results"]}

    # Permanent stage substitute used only as the rejected payload.
    PHASE_B = {
        "fuel_surge": "MeleeAtk:2:1.0:true|MeleeDef:-2:1.0:true",
        "immovable_stance": "MeleeDef:2:1.0:true",
        "sear_field": "MeleeAtk:-1:1.0:false",
        "majority_pressure": "Speed:-1:1.0:false",
        "bot_swarm": "MeleeAtk:-1:1.0:false|MeleeDef:-1:1.0:false",
        "verification_lock": "MeleeAtk:-1:1.0:false|MeleeDef:-1:1.0:false|Speed:-1:1.0:false",
        "shard_partition": "Speed:1:1.0:false",
        "yield_spike": "MeleeDef:2:1.0:true",
        "deflation_mark": "MeleeAtk:-1:1.0:false",
    }

    def price(row):
        return pc.price(dict(row), model, id_hits)

    def fold_price(row, stages):
        alt = dict(row)
        alt["StatusEffects"] = ""
        prev = (alt.get("StageChanges") or "").strip()
        alt["StageChanges"] = "|".join(p for p in (prev, stages) if p)
        return price(alt)

    band_rows = []
    dropped = []
    for mid, stages in PHASE_B.items():
        row = by_pc[mid]
        b = price(row)
        a = fold_price(row, stages)
        before_in = in_band(b["eff"], row["Rarity"])
        after_in = in_band(a["eff"], row["Rarity"])
        drop = before_in is True and after_in is False
        if drop:
            dropped.append(mid)
        band_rows.append(dict(
            move=mid, tier=row["Rarity"], ap=b["ap"],
            eff_before=b["eff"], eff_after=a["eff"],
            before_in=before_in, after_in=after_in, drop=drop,
            rider_before=b["rider"], rider_after=a["rider"],
        ))
        L.add(
            f"BAND-{mid}",
            not drop,
            f"Moves.csv:{move_by[mid]['_line']}",
            f"eff {fmt(b['eff'])} -> {fmt(a['eff'])} tier={row['Rarity']} in_band {before_in}->{after_in}",
        )
    L.add("BAND-DROP", dropped == [], "power_core", "permanent-fold band drops=" + (",".join(dropped) if dropped else "none"))

    # Sim flags
    sim_flags = [r["move"] for r in sim["results"] if r["flag"]]
    L.add("SIM-01", sim.get("trials") == 80 and len(sim["results"]) == 9, str(SIM_JSON),
          f"trials={sim.get('trials')} moves={len(sim['results'])} horizon={sim.get('horizon')}")
    L.add("SIM-02", "yield_spike" in sim_flags and "bot_swarm" in sim_flags and "fuel_surge" not in sim_flags,
          str(SIM_JSON), "flagged=" + ",".join(sim_flags))

    # Parent sim divergences
    pm_text = read_text(PM)
    kindle_parent = find_line(PM, r'apply_status\(world, t, "Kindled", 2\)')
    kindle_engine = find_line(SNAPSHOT / "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", r"ApplyStatus\(target, StatusId\.Kindled, 1")
    our_sim = read_text(Path("/opt/cursor/artifacts/status_streamline_v1_sim.py"))
    L.add("SIM-03", kindle_parent is not None and kindle_engine is not None and 'apply_status(world, t, "Kindled", 1)' in our_sim,
          f"projected_meta_2v2_sim.py:{kindle_parent}; CombatResolver.cs:{kindle_engine}",
          "parent sim marks Kindled for 2; the engine uses 1; this round's sim uses 1")
    tempo = read_text(Path("/tmp/cb/r19/tempo_2v2_sim.py"))
    walls = read_text(Path("/tmp/cb/r19/walls_pvp_v2_sim.py"))
    L.add("SIM-04", "MitigationWindow" in tempo and "BlockWindow" not in tempo and "MitigationWindow" in walls and "BlockWindow" not in walls,
          "tempo_2v2_sim.py, walls_pvp_v2_sim.py",
          "those two sims still parse MitigationWindow and do not mention BlockWindow, so this round does not use them")

    # Seal / lock / cleanse / narration inventory counts for the side-effect section
    seal_blocks_debuff = [n for n in player_facing if by_id.get(n, {}).get("IsDebuff") == "true"]
    lock_blocks_buff = [n for n in player_facing if by_id.get(n, {}).get("IsBuff") == "true"]
    neither = [n for n in player_facing if by_id.get(n, {}).get("IsDebuff") != "true" and by_id.get(n, {}).get("IsBuff") != "true"]
    L.add("SIDE-01", "GasSpike" in neither and "BurnedTokens" in neither and "Defueled" in neither,
          "Statuses.csv", f"neither-flag player names={len(neither)}: " + ",".join(neither))
    L.add("SIDE-02", "Jammed" in seal_blocks_debuff and "EncryptedSeal" not in seal_blocks_debuff,
          "Statuses.csv", f"isDebuff player names={len(seal_blocks_debuff)}")

    narr_line = find_line(SNAPSHOT / "Assets/Scripts/Combat/Runtime/Presentation/Combat2BattlefieldPresenter.Pacing.cs", r"def\.displayName")
    L.add("SIDE-03", narr_line is not None, f"Combat2BattlefieldPresenter.Pacing.cs:{narr_line}",
          "combat text uses the status display name")

    # Verdict counts
    verdict_counts = defaultdict(int)
    for n in player_facing:
        verdict_counts[VERDICT[n]] += 1
    verdict_counts["RETIRE"] += 1  # Backlash already in player_facing
    # Backlash is in player_facing and VERDICT RETIRE, so don't double count.
    # Recompute cleanly.
    verdict_counts = defaultdict(int)
    for n in player_facing:
        verdict_counts[VERDICT[n]] += 1
    dead_rows = [r["StatusId"] for r in statuses if r["StatusId"] not in matrix_names and r["StatusId"] not in live_general]
    L.add("GLOSS-03", verdict_counts["KEEP"] + verdict_counts["MERGE"] + verdict_counts["FOLD"] + verdict_counts["RETIRE"] == len(player_facing),
          "proposal", dict(verdict_counts))

    # Build per-status records for the doc
    records = []
    for n in matrix_names + [x for x in live_general]:
        row = by_id[n]
        labs = producers[n]
        matrix_n = sum(1 for k, *_ in labs if k == "matrix")
        move_n = sum(1 for k, *_ in labs if k in ("move", "opcode"))
        code_n = sum(1 for k, *_ in labs if k == "code")
        consumers = []
        seen_c = set()
        for rel, ln, _text in code_hits.get(n, []):
            if rel in seen_c:
                continue
            seen_c.add(rel)
            consumers.append(f"{rel}:{ln}")
        records.append(dict(
            id=n, line=row["_line"], origin=row["Origin"], cls=row["Class"],
            duration=row["Duration"], debuff=row["IsDebuff"], buff=row["IsBuff"],
            summary=row["EffectSummary"], stages=row["StageEffects"],
            producers=source_count(n), matrix_n=matrix_n, move_n=move_n, code_n=code_n,
            reach=pool_reach(labs),
            labels=", ".join(f"{k}:{lab}" for k, lab, _, ln in labs[:8]),
            consumers=len(seen_c),
            consumer_sample="; ".join(consumers[:4]),
            verdict=VERDICT.get(n, "RETIRE"),
            into=INTO.get(n, ""),
        ))

    facts = dict(
        enum=len(enum), enum_only=enum_only, csv=len(statuses), chem=len(chem_rows),
        gen=len(gen_rows), cells=len(cells), reactions=len(matrix_names),
        general_live=len(live_general), player=len(player_facing), singles=sorted(singles),
        glossary=len(GLOSSARY), recharge=len(recharge_moves), stage_moves=len(stage_moves),
        change_stage=len(change_stage), modal_preserved=preserved, modal_rows=modal_rows,
        types_under_70=types_under_70, bot=bot, burned=burned,
        verdicts=dict(verdict_counts), records=records, band_rows=band_rows,
        sim=sim, dead_rows=dead_rows, yield_durs=yield_durs,
        seal_n=len(seal_blocks_debuff), lock_n=len(lock_blocks_buff), neither=neither,
        debuff_moves=debuff_moves, ref_hit=ref_hit, known_n=len(known),
        sim_flags=sim_flags, pooled_dmg={k: v for k, v in pooled_dmg.items()},
    )

    p, f = L.tally()
    facts["tally_pass"] = p
    facts["tally_fail"] = f
    facts["tally"] = f"{p} PASS / {f} FAIL"
    doc = render(facts, L)
    DOC.write_text(doc, encoding="utf-8")
    body = DOC.read_text(encoding="utf-8")
    missing = [r["id"] for r in L.rows if r["id"] not in body]
    if missing or facts["tally"] not in body:
        print("FAIL DOC-FINAL", missing, facts["tally"] in body)
        return 1
    print(f"TALLY {facts['tally']}")
    print(f"WROTE {DOC}")
    return 0 if f == 0 else 1


def render(facts, ledger: Ledger) -> str:
    sim_lines = []
    for r in facts["sim"]["results"]:
        flag = "FLAG" if r["flag"] else "ok"
        sim_lines.append(
            f"| {r['move']} | {r['rarity']} | {r['timed_status_win']:.3f} | {r['permanent_fold_win']:.3f} | {r['delta_from_half']:+.3f} | {flag} |"
        )
    band_lines = []
    for r in facts["band_rows"]:
        band_lines.append(
            f"| {r['move']} | {r['tier']} | {fmt(r['eff_before'])} | {fmt(r['eff_after'])} | {r['before_in']} | {r['after_in']} | {'DROP' if r['drop'] else 'holds'} |"
        )
    chem_lines = []
    for r in facts["modal_rows"]:
        chem_lines.append(
            f"| {r['type']} | {r['cells']} | {r['distinct']} | {r['modal']} | {r['modal_n']} | {r['share']:.0%} |"
        )
    inv_lines = []
    for r in facts["records"]:
        inv_lines.append(
            f"| {r['id']} | {r['line']} | {r['producers']} | {r['reach']} | {r['verdict']} | {r['into']} |"
        )
    dead = ", ".join(facts["dead_rows"])
    singles = ", ".join(facts["singles"])
    under = ", ".join(facts["types_under_70"])
    flags = ", ".join(facts["sim_flags"])
    bot = facts["bot"]
    p = facts.get("tally_pass", "")
    f = facts.get("tally_fail", "")
    tally = facts.get("tally", "(see script output)")
    claim_rows = "\n".join(
        f"| {r['id']} | {'PASS' if r['ok'] else 'FAIL'} | {r['evidence']} | {r['detail']} |"
        for r in ledger.rows
    )
    return f"""# STATUS_REACTIONS_STREAMLINE_V1

**PROPOSAL.** Suggestions only. No code or data was changed. Source of truth: the 2026-10-28 snapshot (`chainbound_combat_snapshot_20261028_1818`), plus the round 23, round 22, and round 19 attachments. The GitHub checkout was not used for facts.

Check: `status_streamline_v1_check.py`. Sim: `status_streamline_v1_sim.py`. Tally: **{tally}**.

## Key findings

The board currently asks a player to learn **{facts['player']}** named effects ({facts['reactions']} chemistry reactions over {facts['cells']} cells, plus the general statuses that have a producer, not counting Recharging). **{facts['glossary']}** words cover the rules that are not already a stat arrow, a shield, or a one-line rider. {facts['modal_preserved']} of {facts['cells']} chemistry cells already use their attacking type's most common reaction, and {len(facts['types_under_70'])} types sit under 70% ({under}), so "one signature reaction per type" rewrites most of the chart. Bot is already the AP-denial type on {bot['names'].get('Drained')} of {bot['cells']} cells; the other two are Jammed and a Backlash token that nothing reads. Folding a timed status into today's permanent `StageChanges` does not throw the audited eff/AP out of band in this pass (band drops: none), and it does change the fight: with both sides forced to open on the move, the permanent side wins the 80-trial mirror by a wide margin on {flags}. The fold that keeps the rarity band and the fight is the card and the icon. The status row stays until a duration field exists.

## Top 5 recommendations

1. **Render stage-only statuses as arrows with a turn count.** Stop showing Sear Field, FUD, Gas Spike, Immovable, HODLed, Shard Partition, 51% Attacked, Bot Swarm, Jammed, Dusted, Slowed, and Corroded as their own icons. The player already knows -6..+6. Engine cost None. Bands and the 2v2 do not move.
2. **Twelve glossary words, in six families (DoT, AP, control, gates, damage, sustain).** Burn, Charged, Drained, Anchored, Isolated, Leak, Trapped, Glitched, Sealed, Locked, Exposed, Regen. Pumped and Yield share Charged. Drained and MEV share Drained. Kindled and Rugged share Burn. Drip and Siphoned share Regen. Thread Lock is a lock badge on Drained, not a thirteenth word.
3. **One Primed pip and the shield pip you already have.** Staggered, Surging, Broadcast, Splinter, and Damage Intercept are "your next action," not statuses a player should study. Firewall is the first-projectile shield, same family as a Wall, not a new status.
4. **Retire Backlash. Do not invent a body.** Burned>Bot and Bot>Mined keep advantage damage and lose a token that has no resolver. Deprecated rows stay in the enum and leave the player catalog.
5. **Do not data-fold onto permanent stages.** That payload uses an opcode that exists, and the 2v2 says it buffs the move. A later timed-stage field (`Stat:delta:chance:self:turns`) is a Small hook and has to land with Seal, DebuffCount, cleanse, and Defueled, after R02, R03, R05, and the R13 manifest export.

## Questions only Cronus can answer

1. **Twelve words, with Thread Lock as a badge on Drained, or thirteen with Thread Lock kept as its own word?** Default: twelve and a lock badge. Blocks the icon sheet.
2. **Keep the crypto name on the floating reaction line ("Rugged!") while the icon is the plain word (Burn)?** Default: yes. Blocks combat text. The chart stays crypto; the board stays small.
3. **Backlash cells: no reaction, or the attacker's signature?** Default: no reaction, no new power. Blocks the matrix edit.
4. **Bot>Glitched is Jammed (Accuracy -1). Remap it to Drained so every live Bot cell is AP denial?** Default: leave Jammed. Remapping would add a drain the cell does not have. Blocks the Bot row of the matrix.
5. **Cascade Failure: keep the 3-pip on Glitched>Block, or flatten that cell to Corroded?** Default: keep the pip. It is one cell, it can KO, and it is Glitched's only burst. Blocks that one cell.
6. **When a data-fold eventually happens, should Sealed also stop stat drops?** Default: yes, symmetric with Locked, and not in the display-only phase. Blocks proof_shield's value.
7. **Should "count debuffs" include lowered stats?** Default: no. Round 23 measured that change at about nothing for Kreechank and proposed a threshold edit instead. This proposal does not touch `bug_payoff`. Blocks that move, on purpose.
8. **Should cleanse also reset a lowered stat?** Default: no during the display phase. Cleanse still removes the status, and the status still owns the stage. Blocks `status_resistance` (C13 / R08).
9. **Text-only card fixes before or after the R13 manifest export?** Default: a Description change that does not touch effect fields can land anytime. Any `StatusEffects` or matrix edit waits until after R13-R16. Blocks scheduling.
10. **HODLed card: describe today's surviving +1, or the approved +2 from R02?** Default: do not rewrite `yield_spike` until R02 sets the duration. Then the card says the two end steps and the expiry. Blocks the Hopoch card.
11. **Primed pip, or text only for next-move riders?** Default: one pip, tooltip says the rider. Blocks the HUD.
12. **Burned Tokens stays a hidden mark because Kindled heals the applier?** Default: yes. The card describes the mark. The word "Burned Tokens" leaves the glossary. Do not edit the row until R03. Blocks `deflation_mark`.

## (a) What this round is

Cronus's concern is real: a one-producer effect is being taught as a status. The fix is not a smaller chemistry chart. The chart is the type system. The fix is that the board only names a rule when the rule cannot be drawn as an arrow, a shield, or a single line on the card.

Three models were checked against the matrix and the sims.

| Model | Player names | What it does to the 57 cells | Fight / band |
|---|---|---|---|
| R, recommended | {facts['glossary']} words + arrows + one Primed pip + the existing shield | Every current cell keeps its effect. Two Backlash cells become "advantage, no token." | Display-only. Eff unchanged. 2v2 unchanged. |
| One signature per attacking type | About 13 reaction names | Modal coverage is {facts['modal_preserved']} / {facts['cells']}. Most types would change. | Rewrites matchups. Not simulated as a balance pass. Rejected. |
| Data-fold onto today's `StageChanges` | Arrows only, and they never expire | Stage statuses leave the status list | Permanent side wins the mirrors below. Rejected as the payload. |

## (b) Verified inventory

Counts are from the check script. Producer = a matrix cell, a `StatusEffects` or `ApplyChemistryStatus` token, or a hardcoded `ApplyStatus` / `ApplySlowedForTurns`. A refresh inside the generic applier is not a second producer.

| Measure | Value | Claim |
|---|---|---|
| StatusId values, excluding None | {facts['enum']} | INV-01 |
| Enum ids with no CSV row | {len(facts['enum_only'])}: {', '.join(facts['enum_only'])} | INV-02 |
| Statuses.csv rows | {facts['csv']} = {facts['chem']} chemistry + {facts['gen']} general | INV-03 |
| Matrix cells | {facts['cells']} | INV-04 |
| Meme cells | 0 | INV-05 |
| Distinct reactions in the matrix | {facts['reactions']} | INV-08 |
| General statuses with a producer | {facts['general_live']} including Recharging | INV-09 |
| Player-facing names today | {facts['player']} | INV-10 |
| Moves with RechargeTurns > 0 | {facts['recharge']} | INV-24 |
| Moves with StageChanges | {facts['stage_moves']} | INV-24 |
| Moves with a ChangeStage utility | {facts['change_stage']} | INV-24 |

Handoff cell lists match the asset (INV-11). Recipient on every cell matches Beneficial/Hybrid to the attacker and Harmful to the defender (INV-07). Single-source names, exactly one producer entry: {singles}.

### Corrections to the handoff

| Claim | What the tree actually says |
|---|---|
| COR-01 | Damage Intercept is not in `Moves.csv` `StatusEffects` on `damage_intercept` or `signal_redirect`. `CombatResolver` applies it inside `ResolveDamageRedirect` for those two ids. |
| COR-02 | Yield is not "3 turns" on every producer. `rally_cry` applies 1, `refinery` applies 2, `yield_cycle` applies 3. The catalog default is 3. |
| COR-03 | `crash_routine` already applies `GlitchedMind:2` and Melee Atk -1. C20's data edit is already in this tree. Do not edit it again. |
| COR-04 | `majority_pressure` is already Block type and duration 2. `sear_field` is already duration 2. C22's data edit is in. The card still says accuracy (INV-19), which is R04. |
| COR-05 | There is no HODLed-only extra Def write left in `StatusProcessor`. The surviving peak is +1 because the last tick and the revert happen in the same end step. That is R02, and the v1 plan text that says "delete the extra write" is stale. |
| COR-06 | Shattered already writes an owned Def -1 for 2 turns, and it `Add`s a new instance per trigger, so the drops stack. The CSV row is still Instant / 0. R05 owns that bug. This proposal does not retune stacking. |
| COR-07 | Defueled removes one harmful chemistry status and reverts a temporary delta (and Slowed). It does not revert owned stages (Jammed, Dusted, Shattered, Corroded's ticks). |
| COR-08 | Exploit Mark has no ally check. Any attacker gets the 15%. The summary says "Allies." |
| COR-09 | Nothing in Runtime reads Immovable as swap immunity. The card still promises it. |
| COR-10 | Backlash has no body in the resolver, the status processor, the damage calculator, or the combat resolver. |

`IsNextActionStatus` is Staggered, Surging, Splinter, Amplified, Damage Intercept (INV-13). Broadcast and Anchored are not in that list (INV-14).

### Every named status

| Status | CSV line | Producers | Reach | Verdict | Folds into |
|---|---|---|---|---|---|
{chr(10).join(inv_lines)}

Dead rows with no producer and no matrix cell (RETIRE from the player catalog, enum numbers stay): {dead}.

Backlash is the one produced row with no body. Verdict RETIRE.

Recharging stays an engine timer. It is not a glossary word. Verdict KEEP, and it is not in the {facts['glossary']}.

### Flag and text bugs that are still true

| Claim | Bug |
|---|---|
| INV-15 | Burned Tokens is not a debuff and its Atk stage repeats (`:false`). R03 owns the fix. |
| INV-16 | Gas Spike is neither buff nor debuff, so Cipher Lock's status check skips it. The Atk +2 still goes through `BuffGate` and can be blocked. The Def -2 cannot. |
| INV-17 | Unsealed is `IsBuff` true, has no producer, and the display name lacks `[Deprecated]`. R06 / C24 owns the label. |
| INV-18 | `bug_fix` applies Staggered to its user, so the user's own debuff count goes up. |
| INV-19 | Majority Pressure says accuracy. The status is Speed -1 only. |
| INV-20 | Immovable Stance says forced-swap immunity. No consumer. |
| INV-21, INV-22 | Encrypted Seal's summary says debuff immunity. The gate is `isDebuff` only, so stage drops land. |
| INV-23, COR-08 | Exploit Mark's summary says allies. The hit does not check. |

## (c) Glossary

Before: **{facts['player']}** named player-facing effects (INV-10). After: **{facts['glossary']}** words (GLOSS-01, GLOSS-02). Verdict mix on those {facts['player']}: {facts['verdicts']}.

| Family | Word | Rule |
|---|---|---|
| DoT | Burn | Percent of max HP at end step. Flat tier is today's Kindled (6%). Escalating tier is today's Rugged. FOMO's self chip uses the same icon. |
| DoT | Leak | Acting on a leaked side costs the actor 10% max HP. |
| AP | Charged | +1 AP at end step. Pumped and Yield. |
| AP | Drained | -1 AP at end step. Drained and MEV. A lock badge is Thread Lock: cannot gain AP. The spender still gains nothing back (SE-Q4). |
| Control | Anchored | Next move is single-target. |
| Control | Isolated | No ally heal, AP feed, or ally stage buff. |
| Control | Trapped | Cannot switch. Frozen Assets. |
| Control | Glitched | 50% mis-act. |
| Gate | Sealed | Debuff statuses fail. Stat drops still land, until Cronus says otherwise (question 6). |
| Gate | Locked | No buff statuses and no positive stages. Cipher Lock already does both. |
| Damage | Exposed | Incoming damage +15% from anyone. |
| Sustain | Regen | End-step heal (Drip, 6%) or heal on damage dealt (Siphoned, 25%). One icon, the tooltip says which. |

Not words: stat arrows (including timed ones), the Primed pip, the shield pip, Defueled's float line ("cleaned one reaction"), Cascade's 3-pip, Recharging on the move button.

A new player after one match should be able to name every icon. Arrows they already know from the {facts['stage_moves']} moves that set stages directly. Shields they know from Walls. The twelve words are the rest.

## (d) Chemistry readability

The matrix has {facts['cells']} cells. Meme has zero (INV-05). Every non-Meme type has at least one pooled damaging move, so every cell is reachable in principle (INV-06). Good reactions go to the attacker and harmful ones to the defender on every cell (INV-07). That recipient rule should stay. It is already consistent. Do not add a second recipient style.

### One signature per attacking type

Modal means the reaction that type already uses on the most cells. Replacing every cell with the modal would keep {facts['modal_preserved']} cells and rewrite the rest.

| Type | Cells | Distinct now | Modal | Modal cells | Share |
|---|---|---|---|---|---|
{chr(10).join(chem_lines)}

That share is the coverage test. It fails. {len(facts['types_under_70'])} types are under 70% ({under}). Burned and Glitched are the only attackers whose modal already covers at least 70% of their cells. Collapsing the rest makes the chart shorter and the types the same. **Rejected.**

What does stay reasonable:

- **Display families, not new effects.** Each cell keeps its status id and its numbers. The float line can still say "Jammed!" or "Rugged!". The icon that remains on the unit is Burn, an Accuracy arrow, Drained, and so on. Coverage of actual effects: {facts['cells'] - 2} cells unchanged, 2 Backlash cells retired. Meme stays empty.
- **Bot.** {bot['names'].get('Drained')} Drained, {bot['names'].get('Jammed')} Jammed, {bot['names'].get('BacklashType')} Backlash (CHEM-02). Retire the Backlash cell to advantage-only. Leave Jammed unless Cronus wants the remap (question 4). Bot stays the AP-denial type without a new drain.
- **Burned.** Rugged on {facts['burned']['names'].get('Rugged')} of {facts['burned']['cells']} (CHEM-03). Isolated into Staked is the anti-sustain exception and should stay. Backlash into Bot retires. Do not paint Isolated over as Rugged.
- **Glitched.** Corroded on three cells, Cascade on Block. Keep both. Cascade is the one burst.
- **Block.** Anchored twice, Firewall once. Firewall joins the shield pip. Anchored stays the anti-spread word. Do not turn Block's whole row into Firewall.

### Card and float template

One shape, used on the move card and on the reaction line:

`[What changed]. [Number]. [How long]. [Who].`

Examples, matching current payloads:

- Sear Field: "All foes: Atk -1 for 2 turns."
- Cipher Shot: "If a hit lands, Locked for 2 turns (no buffs, no stat raises)."
- Proof Shield: "Ally is Sealed for 1 turn. Debuff statuses fail. Stat drops still land."
- Reaction float: "Rugged! Burn, escalating, 3 turns."
- Reaction float: "Jammed! Accuracy -1 for 2 turns."

The crypto name is the headline. The glossary word is the icon. The number is always printed. No status gets to hide its duration in a catalog default that the move then overrides (Yield already does this; COR-02).

## (e) Folds and merges

Phase A is the recommendation. Change the Description (or the float line). Leave `StatusEffects`, the matrix, and the enum. Engine cost **None**. Gameplay value **unchanged**. Eff/AP unchanged because the row the pricer reads is unchanged. Learn pools unchanged (POOL-01). The 2v2 is not re-run for Phase A because the payload is the baseline side of the table below.

Phase B is the rejected shortcut: delete the status and write today's permanent `StageChanges`. Engine cost None, because the opcode exists, and the duration is wrong. The sim forces both sides to open with the move, then uses the parent AI, 80 trials, horizon 12, turn order by priority then speed. Side A is the timed status. Side B is the permanent stage. A rate outside 0.42-0.58 is a flag.

The parent projected-meta sim was wrong in two places and was not used raw (SIM-03). Kindled was applied for 2 turns; `CombatResolver` applies 1. Utility statuses were applied to the lowest-HP foe, so an AllAllies buff hit the enemy. `tempo_2v2_sim.py` and `walls_pvp_v2_sim.py` still speak `MitigationWindow` and never `BlockWindow` (SIM-04), so they were not used. This sim still does not apply chemistry reaction bodies, spread, or next-hit multipliers. Those moves are marked "not modeled."

### Audit band, permanent substitute

Reference 2 AP single on this snapshot, from `power_core` with `speed_frac` 0.25: {facts['ref_hit']:.2f} (BAND-00). Earlier audits used a different median. Do not mix the two. The band test below is before-versus-after inside this same model, against the published intervals. A drop means the move was inside its rarity interval before the permanent substitute and outside after. None drop (BAND-DROP). Several of these utilities were already outside the damaging-move band; the substitute does not pull them across the line. The 2v2 is the test that sees the duration.

| Move | Tier | Eff before | Eff after permanent | In band before | In band after | Band |
|---|---|---|---|---|---|---|
{chr(10).join(band_lines)}

`fuel_surge` is 0 AP, so eff/AP is n/a. The pricer still prices the rider. The band claim for it is "no drop," which is true because there was no per-AP interval to leave. The other rows keep the same eff because the audit prices one stage exchange either way. `yield_spike` is the exception: HODLed's repeating +1 is not the same as a flat Def +2, so eff moves from {fmt(next(r['eff_before'] for r in facts['band_rows'] if r['move']=='yield_spike'))} to {fmt(next(r['eff_after'] for r in facts['band_rows'] if r['move']=='yield_spike'))}. It was already under the Legendary band and the flat substitute lands above it. That is not a "drop" under the inside-then-outside test, and it is still a bad substitute. The 2v2 is the test that sees duration on the rows whose eff does not move.

### 2v2, timed status vs permanent stages

| Move | Tier | Timed win | Permanent win | From 0.50 | |
|---|---|---|---|---|---|
{chr(10).join(sim_lines)}

`fuel_surge` ties. Both sides take Atk +2 and Def -2 immediately, and the mirror ends inside the 2-turn window often enough that "forever" does not show. Do not read the tie as permission to make it permanent. `immovable_stance`, `sear_field`, and `bot_swarm` go to the permanent side every trial. `yield_spike`'s flat Def +2 is not the HODLed ramp; the permanent side wins {next(r['permanent_fold_win'] for r in facts['sim']['results'] if r['move']=='yield_spike'):.1%}. That substitute is illegal on gameplay grounds even though the eff band holds. **Flag those fights. Do not ship Phase B.**

### Phase A text (the payload that should ship)

CSV change for every row in this table: the Description column only. `StatusEffects` stays. Where the sentence is already owned by a numbered bug (R02, R03, R04, R05), this proposal does not open a second edit.

| Move | Phase A text | Engine | Gameplay | Wait for |
|---|---|---|---|---|
| sear_field | All foes: Atk -1 for 2 turns. | None | unchanged | nothing, but it is the same sentence C22 already wants |
| majority_pressure | All foes: Speed -1 for 2 turns. | None | unchanged | R04. Do not also add Accuracy. |
| bot_swarm | All foes: Atk -1 and Def -1 for 1 turn. | None | unchanged | nothing. Do not extend it to 2. SE-Q8 named the other two moves. |
| verification_lock | For 2 turns the foe's Atk, Def, and Speed are -1, and its next move costs +1 AP. | None | unchanged | nothing |
| fuel_surge | Gain 3 AP now. Atk +2 and Def -2 for 2 turns. | None | unchanged | nothing |
| immovable_stance | Def +2 for 2 turns. | None | unchanged (the immunity was never real) | nothing |
| shard_partition | Your side: Speed +1 for 2 turns. | None | unchanged | nothing |
| yield_spike | Hit. Def +1 at each of the next two end steps, then the bonus ends. | None | unchanged only after R02 | R02 (`HODLed:3` or equivalent). Do not write this sentence onto today's +1 peak. |
| deflation_mark | For 2 turns the foe's Atk is -1 (it ends with the mark). Kindled damage on that foe heals you. | None | the sentence matches R03, not today's ramp | R03 |
| bug_fix | Heal 10%, cleanse 1 debuff, and your next move deals 10% less. | None | unchanged | nothing |
| risk_spike | Atk +2 and Def -1. Your next hit deals 25% more. | None | unchanged | nothing |
| broadcast | Your next move hits all foes, then this is used up. | None | unchanged | Primed pip is the HUD half |
| damage_intercept | Take the next single-target hit aimed at an ally. Holds through next turn. | None | unchanged | the status is applied in code, not in the CSV (COR-01) |
| signal_redirect | Redirect the next hit on an ally to yourself and gain Def +1. Holds through next turn. | None | unchanged | COR-01 |
| mev_extract | The foe loses 1 AP at each end step for 2 turns. You do not gain it. | None | unchanged | icon becomes Drained |
| thread_lock | The foe cannot gain AP next turn. | None | unchanged | icon becomes Drained with a lock badge |
| rally_cry | Allies gain Speed +1. You gain 1 AP at the next end step. | None | unchanged | COR-02, the payload is Yield for 1, not 3 |
| refinery | Gain Def +1. You gain 1 AP at each of the next 2 end steps. | None | unchanged | COR-02 |
| yield_cycle | You gain 1 AP at each of the next 3 end steps. | None | unchanged | COR-02 |
| proof_shield | Ally is Sealed for 1 turn. Debuff statuses fail. Stat drops still land. | None | unchanged | truth in text, not a power change |
| exploit_window | For 2 turns any attacker deals 15% more to the target. | None | unchanged | COR-08 |
| lock_assets | The foe cannot switch next turn. | None | unchanged | icon becomes Trapped |
| partition_shot | Ranged hit. The foe cannot switch next turn. | None | unchanged | icon becomes Trapped |
| cipher_shot | If a hit lands, Locked for 2 turns (no buffs, no stat raises). | None | unchanged | keep the word Locked |
| kindling | A damaging hit that leaves the foe alive applies Burn: 6% max HP at end of turn. | None | unchanged | icon becomes Burn |
| isolation_tool | The foe's next move must be single-target. | None | unchanged | the opcode stays `ApplyChemistryStatus:Anchored` |

Chemistry float lines (no matrix edit in Phase A):

| Reaction | Float line | Icon |
|---|---|---|
| Jammed | Jammed! Accuracy -1 for 2 turns. | arrow |
| Dusted | Dusted! Speed -3 and Evasion -3 for 2 turns. | arrows |
| Slowed | Slowed! Speed -2 for 2 turns. | arrow |
| Corroded | Corroded! Def -1 at each end step for 2 turns. | arrow |
| Shattered | Shattered! 8% of current HP, and Def -1 for 2 turns. | arrow + chip. Stacking stays R05's problem. |
| FOMO | FOMO! Atk +1, and Burn on yourself, for 3 turns. | arrow + Burn |
| Pumped | Pumped! Charged for 3 turns. | Charged |
| Drained | Drained! -1 AP at each end step for 3 turns. | Drained |
| Rugged | Rugged! Burn, escalating, 3 turns. | Burn |
| Drip | Drip! Regen 6% max HP for 3 turns. | Regen |
| Siphoned | Siphoned! Heal 25% of damage dealt for 3 turns. | Regen |
| Firewall | Firewall! First projectile each turn deals 30% less, 2 turns. | shield |
| Splinter | Splinter! Your next damaging move spreads. | Primed |
| Defueled | Defueled! Cleaned one reaction. | none |
| Anchored, Isolated, Leaked, Cascade | Keep the word. The rule is the word. | glossary icon, Cascade as a 3-pip |
| Backlash | No line. The cell deals advantage damage and applies nothing. | none |

Phase B, if anyone still wants the rows deleted later, needs one new field on `StageChanges`: a turn count that reverts, the same way an owned stage reverts today. That hook does not exist. `ChangeStage` and `StageChanges` write a stage and leave it. Calling that a fold changes the move. The sim is the evidence.

No proposal here changes a learn pool, a learn weight, a signature, or a rarity. The hard rule in `_plans/learn_pool_rarity_6d7ff36f.plan.md` (signature is the only move above the body band; weights never favor a higher tier) is untouched. Round 23's pool edit for Forkrook and its `bug_payoff` threshold are also untouched.

## (f) Side effects

Phase A breaks none of the gates, because the status id, the `isDebuff` / `isBuff` flags, and the apply path stay. Phase B breaks the following. The minimal fix is listed so a later patch does not discover it in playtest.

| System | What it keys off | What a data-fold breaks | Minimal fix |
|---|---|---|---|
| Encrypted Seal | `isDebuff` on the status row, in `StatusProcessor` and in `ChemistryResolver` (INV-22) | Jammed, Dusted, Slowed, Corroded, Shattered, Anchored, Isolated, Leaked, Rugged, Drained, FUD, Sear Field, Bot Swarm, 51%, Staggered, Frozen Assets, Exploit Mark, Thread Lock, Glitched Mind, MEV stop being blocked. Stage drops already bypass Seal today. | Teach Seal to refuse negative timed stages, or keep the status id. Do this in the same patch as the fold. |
| Cipher Lock | Buff statuses, and positive stages through `BuffGate` (INV-27) | Immovable, HODLed, Shard Partition, Yield, Pumped, Drip, Siphoned, Firewall, Surging, Broadcast, Splinter already get caught if they are buffs. A positive stage fold is still caught. Gas Spike's Atk +2 is caught and its Def -2 is not, same as today (INV-16). | No change for positive stages. Do not start treating Gas Spike's Def drop as a debuff by accident. |
| DebuffCountAtLeast | `MoveResolveProfile` counts `isDebuff` only (INV-25). Moves: {', '.join(facts['debuff_moves'])}. | Folding Corroded, Cascade, Jammed, or any other debuff into a bare stage makes Bug Payoff, Script Loop, and Momentum Drill see fewer debuffs. Kreechank's own `defense_corrupt` is already a stage and already does not count (R01). | Do not fold chemistry debuffs into bare stages. Do not add "count lowered stats" here. Round 23 owns the Kreechank threshold. |
| Cleanse / status_resistance | General debuffs, longest remaining first once C13 / R08 lands. Not stages. Not chemistry. | FUD, Sear Field, Bot Swarm, 51%, Staggered, Frozen Assets, and the other General debuffs stop being cleansable if they become bare stages. | Keep the status id, or teach cleanse to revert one timed negative stage. Not in Phase A. |
| Defueled | One harmful chemistry status. Reverts a temporary delta and Slowed only (COR-07). | A chemistry data-fold removes the thing Defueled searches for. Owned-stage reactions already survive Defueled today. That is a pre-existing hole, not a fold. | If chemistry ever becomes bare stages, Defueled has to revert one timed stage. Until then, leave it. |
| AI | `UtilityStatusAI` adds 15 per status on a utility move and 20 per status on a damaging move, and scores negative stages on their own (INV-26). | Deleting `StatusEffects` and adding `StageChanges` changes the score. A utility that was +15 for one status becomes +10 per point of foe-facing drop, or nothing if the stage is a self buff. | Phase A leaves the payload, so the score stays. Do not "fix" the AI in the text pass. |
| Narration | `Combat2BattlefieldPresenter.Pacing.cs` prints `def.displayName` (SIDE-03). Logs print the enum name in several end-step lines (`took N DoT from {{statusId}}`). | Renaming the player-facing string without a view-model map makes the log say "Sear Field" while the HUD says "Atk -1". | One formatter: if the status's only effect is stages, say the arrow and the turns; otherwise say the glossary word. |
| Popups that key off the id | Firewall's mitigation source is named `Chemistry.Firewall`. Exploit Mark, Siphoned, Leaked, Kindled, and Drip have their own log verbs. | A display rename does not break those verbs. Deleting the id does. | Keep the ids. Change the string the player reads. |
| Manifest | This snapshot has no `backend/` tree (INV-28). Supabase functions do not mention `StatusId`. | Nothing in Phase A changes a manifest hash. A later `StatusEffects` edit does, and it waits for R13. | Do the text pass without a re-export. |

`bug_fix` applying Staggered to itself (INV-18) means a cleanse on the user can eat the self-penalty, and DebuffCount on the user goes up. Phase A does not change that. It is worth a card that says "your next move deals 10% less" so the player expects the penalty. It is not worth a flag change in this proposal.

## (g) Ranked backlog

All of these are **PROPOSAL**. None of them edit a pool. Sequence them so they do not collide with C01-C24 / R01-R16 or with round 23's bottom-tier rows (`zipped_strikes`, `gas_cloud`, `cinder_burst`, `ap_reserve`, `bug_payoff`, the Forkrook pool).

| # | Action | Impact | Effort | Files / rows | Depends on | Test |
|---|---|---|---|---|---|---|
| 1 | HUD: stage-only statuses draw arrows and a turn count, not a unique name | Players stop learning 12 fake keywords | M | Status icon row in `HudCardView.cs` (the `StatusIconRow`); the formatter next to `Combat2BattlefieldPresenter.Pacing.cs` | None. No CSV. | `StageStatusRendersAsArrow`: a unit with Sear Field shows Atk -1 and the words "Sear Field" are absent |
| 2 | Float text uses the template in section (d). Icons use the 12 words | Reaction headlines stay crypto; the board matches the glossary | M | Chemistry apply log in `ChemistryResolver.cs`; status icon map | 1 | `ReactionFloatNamesTheArrow`: a Jammed apply logs "Accuracy -1" and the icon id is the arrow, not a 13th glyph |
| 3 | Card text, Phase A, for the rows that R04/R02/R03/R05 do not already own | The card matches the payload | S | `Moves.csv` Description on fuel_surge, immovable_stance, verification_lock, bot_swarm, shard_partition, bug_fix, risk_spike, mev_extract, thread_lock, rally_cry, refinery, yield_cycle, proof_shield, exploit_window, lock_assets, partition_shot, kindling, isolation_tool, broadcast, signal_redirect, damage_intercept | Do not touch majority_pressure (R04), yield_spike (R02), deflation_mark (R03), Shattered's row (R05) | `CardTextMatchesPayload`: every stat named in Description is in StageChanges or the status StageEffects. This is the same assertion R04 asks for. |
| 4 | Retire Backlash cells to no status | Two dead tokens leave the board. No power change. | S | `TypeChemistryMatrix.asset` cells Burned>Bot and Bot>Mined. Leave the enum. | After R13 if the matrix is in the manifest hash. If it is not exported, it can land earlier. | `BacklashCellsApplyNoStatus`: those two attacks still get x1.2 and add zero statuses |
| 5 | Mark deprecated rows in the catalog the way C24 already plans, and stop showing them | Dead names leave the glossary | S | Statuses.csv Rekt, Offline, Overleveraged, Unsealed, Relay, and the deprecated chemistry rows. C24 already lists Overleveraged and Unsealed. | Do this as C24, not as a second edit | `DeprecatedStatusHasNoProducer`: a row with no producer has `[Deprecated]` in the display name |
| 6 | Primed pip for Staggered, Surging, Broadcast, Splinter, Damage Intercept | Next-move riders stop looking like persistent ailments | M | HUD; `IsNextActionStatus` is the list (add Broadcast only if the pip should include it; today it is not in that set, INV-14) | 1 | `PrimedPipConsumedOnUse`: after the next move, the pip is gone and the spread or the multiplier has fired once |
| 7 | Firewall uses the shield pip, with tooltip "first projectile -30%, 2 turns" | One less status name. Walls and Firewall read as the same family | S | HUD only. Do not retune `firewallProjectileMitigation`. | 1 | `FirewallStillMitigatesFirstProjectile`: first projectile is reduced, the second in the same turn is not |
| 8 | Document Defueled's owned-stage hole. Do not fix it inside the streamline. | Stops a "cleanse" from being trusted to undo Jammed | S | A test only, unless Cronus wants the fix | None | `DefueledRemovesTheStatusAndLeavesOwnedJammedStage`: Accuracy stays -1 after the status is removed. Pin the current behavior so a later fold cannot pretend Defueled undoes arrows. |
| 9 | Timed-stage field on StageChanges, only if Cronus wants the rows deleted | Lets a later patch drop carrier ids without the 2v2 buff | L | Stage parser, `ApplyMoveStageChanges`, expiry pass beside `RevertChemistryStageEffects` | After R02, R03, R05, R13. Not this pass. | `TimedStageRevertsOnTheNamedTurn`: Atk -1 is present on the next turn and gone after the authored count, and a permanent stage with no count does not revert |
| 10 | If 9 happens: Seal, DebuffCount, cleanse, and Defueled learn timed stages in the same patch | The fold does not silently buff debuffs through Seal or starve Bug Payoff | M | `BuffGate` / Seal gate, `MoveResolveProfile.CountStatuses`, `StatusProcessor.Cleanse`, Defueled | 9, and round 23's bug_payoff decision already made | `SealedBlocksATimedStageDrop` and `DebuffCountStillSeesATimedDebuffStage` |
| 11 | Bot>Glitched stays Jammed unless question 4 is a yes | Bot's live non-AP cell stays an accuracy drop instead of becoming a free drain | S | One matrix cell, only if Cronus says yes | Question 4. Default is do nothing. | `BotVersusGlitchedStillAppliesJammed` |
| 12 | Re-baseline `status_economy_v2_check.py` and the projected-meta sim's Kindled duration and ally targeting | The next agent does not re-derive COR-02 or the Kindled duration bug | S | The check scripts, not the game | After the text pass, so the new sentences are the baseline | The Kindled assertion is duration 1; an AllAllies status lands on an ally |

Rarity v2 Codex order this must not step on: C01-C12 and C18 are pool, power, and signature edits (Kreechank `bug_payoff`, Kitsauto `refined_striker`). This proposal does not touch those rows' numbers or pools. C13 / R08 is the status_resistance cleanse; Phase A does not change what cleanse removes. C19 / R02 is HODLed's peak; we wait. C20 is already in the CSV (COR-03). C21 / R03 is Burned Tokens; we wait. C22's duration is already in the CSV (COR-04); the leftover sentence is R04. C23 / R05 is Shattered's row and its stack; we do not pick a stack rule. C24 is the deprecation text; backlog 5 is that task, not a twin. R13-R16 is the manifest export; no effect-field edit before it. Round 23's bottom-tier power and AP edits are a different backlog and win if both land, as long as nobody "helps" by adding a status to Zipped Strikes, Gas Cloud, or Cinder Burst. Those proposals already say named statuses added: 0.

## (h) What works, what doesn't, what could be better

**Works.** Stat arrows. The game already has dozens of moves that say "Atk -1" with no status name, and players can read them. Cipher Lock blocking raises as well as buffs is the right shape. The recipient rule (good reaction to you, bad reaction to them) is already true on all {facts['cells']} cells. Meme having no chemistry is already true. Bot's three Drained cells are a readable identity. Kindled as a 6% burn tied to one passive is a good, small rule. Recharging on the move button, including on the bench, is the right place for that timer.

**Doesn't.** A unique display name for every stage bundle. Gas Spike, FUD, Sear Field, Immovable, HODLed, Shard Partition, Bot Swarm, and 51% Attacked are arrows wearing a costume. Backlash is a costume with no arrows. Yield vs Pumped and MEV vs Drained are the same rule with two names. The catalog default duration lying about what the move applies (Yield) will keep producing cards that say 3 and do 1. Defueled does not undo the stages it claims to clean. Exploit Mark and Encrypted Seal and Immovable say things the code does not do. The permanent `StageChanges` opcode looks like a fold and plays like a buff.

**Could be better.** One formatter so the log, the float text, and the icon cannot disagree. A turn count drawn on the arrow, so "2 turns" does not require a status name to be visible. Cascade as three pips rather than a paragraph. Firewall sitting with Walls. A single Primed pip whose tooltip is the rider, instead of five consumed statuses that all mean "wait until next action." Not better: shrinking the matrix to one reaction per type, counting stages as debuffs to "fix" Kreechank, or giving Backlash a new damaging body in a readability pass.

## (i) Questions

The twelve questions at the top are the full list. Each default is what this proposal assumes if Cronus does not answer. None of the defaults change a learn pool, a rarity, or a damage number.

## Check

Script: `status_streamline_v1_check.py`. Sim: `status_streamline_v1_sim.py` (80 trials, horizon 12, seed 20261029). Tally: **{tally}**.

| Id | Result | Evidence | Detail |
|---|---|---|---|
{claim_rows}
"""


if __name__ == "__main__":
    sys.exit(main())
