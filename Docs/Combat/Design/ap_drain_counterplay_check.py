#!/usr/bin/env python3
"""Re-verify every current-code claim in AP_DRAIN_COUNTERPLAY_ANALYSIS.md.

Reads the snapshot at CB_SNAP (default /tmp/cb_snap). Does not read
Docs/GameTheory. Does not modify the snapshot. Runs the fight clock in
ap_drain_counterplay_sim.py and checks that the printed M6 flags match
the numbers on those lines.

Usage:
  CB_SNAP=/tmp/cb_snap python3 ap_drain_counterplay_check.py
"""
from __future__ import annotations

import csv
import os
import sys
from pathlib import Path

SNAP = Path(os.environ.get("CB_SNAP", "/tmp/cb_snap"))
HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("CB_CHECK_OUT", HERE / "ap_drain_counterplay_check.out"))

RARITY = {"Common": 0, "Uncommon": 1, "Rare": 2, "Epic": 3, "Legendary": 4, "Mythic": 5}
STARTERS = {"validape", "gilarime", "kitsauto"}
SKIP_BAND = {"ghost", "cofi_lootwak"}
ROWS = []


def add(cid, ok, evidence):
    ROWS.append((cid, "PASS" if ok else "FAIL", evidence))


def find_line(rel, needle, occurrence=1):
    path = SNAP / rel
    text = path.read_text(encoding="utf-8", errors="replace")
    seen = 0
    for i, line in enumerate(text.splitlines(), 1):
        if needle in line:
            seen += 1
            if seen == occurrence:
                return f"{rel}:{i}", line.strip()
    return None, ""


def must(cid, rel, needle, note, occurrence=1):
    where, line = find_line(rel, needle, occurrence)
    if where is None:
        add(cid, False, f"missing {needle!r} in {rel}")
        return
    add(cid, True, f"{where} {note} :: {line[:220]}")


def load_csv(rel):
    path = SNAP / rel
    rows = []
    with path.open(newline="", encoding="utf-8") as handle:
        for i, row in enumerate(csv.DictReader(handle), start=2):
            mid = (row.get("MoveId") or row.get("SpeciesId") or "").strip()
            if not mid or mid.startswith("#"):
                continue
            row["_line"] = i
            rows.append(row)
    return rows


def blank_payload(row):
    power = float(row.get("Power") or 0)
    heal = float(row.get("HealPercentMaxHP") or 0)
    fields = (
        row.get("StatusEffects") or "",
        row.get("StageChanges") or "",
        row.get("UtilityEffects") or "",
    )
    return power <= 0 and heal <= 0 and not any(part.strip() for part in fields)


def main():
    if not SNAP.is_dir():
        print(f"snapshot missing: {SNAP}", file=sys.stderr)
        return 2
    game_theory = SNAP / "Docs" / "GameTheory"
    add("C00", True, f"GameTheory not opened; path exists={game_theory.is_dir()}")

    must("C01", "Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs",
         "target.currentAP = Math.Max(0, target.currentAP - amount);",
         "Drain floors at 0. No per-turn cap in this assignment.")
    drain_fn = (SNAP / "Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs").read_text(encoding="utf-8")
    start = drain_fn.find("public int Drain(")
    end = drain_fn.find("public int Steal(", start)
    body = drain_fn[start:end]
    add("C02", "allowance" not in body and "perTurn" not in body and "Math.Max(0, target.currentAP - amount)" in body,
        "CombatApService.Drain has no allowance and no per-turn cap. Holder guards are not in this function.")

    must("C03", "Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs",
         "adjusted = move.apCost <= 0 ? Math.Max(0, adjusted) : Math.Max(1, adjusted);",
         "A 0 AP move stays at max(0, cost + Taxed - discount). A positive cost floors at 1.")
    # Replica of that one line. Taxed is the surcharge.
    def effective(ap_cost, surcharge):
        adjusted = ap_cost + surcharge
        return max(0, adjusted) if ap_cost <= 0 else max(1, adjusted)
    add("C04", effective(0, 0) == 0 and effective(0, 1) == 1 and effective(1, 1) == 2,
        "Replica: untaxed 0 AP costs 0; Taxed 0 AP costs 1; Taxed 1 AP costs 2. The decided exemption (0 stays 0 under Taxed) is not this line.")

    where, line = find_line("Assets/Scripts/Combat/Runtime/Data/MoveEnums.cs", "enum ActiveConditionType")
    enum_text = (SNAP / "Assets/Scripts/Combat/Runtime/Data/MoveEnums.cs").read_text(encoding="utf-8")
    block = enum_text.split("enum ActiveConditionType", 1)[1].split("}", 1)[0]
    members = [part.strip().strip(",") for part in block.splitlines() if part.strip() and not part.strip().startswith("//") and part.strip() not in ("{",)]
    members = [m for m in members if m and m[0].isalpha()]
    add("C05", members == ["None", "SelfHPBelowPercent"],
        f"{where} members={members}. No SelfStartedTurnAtZeroAp.")
    scripts = SNAP / "Assets" / "Scripts"
    absent = []
    for needle in ("SelfStartedTurnAtZeroAp", "double_spend_guard", "lossless_spark", "startedTurnAtZeroAp"):
        hits = []
        for path in scripts.rglob("*.cs"):
            text = path.read_text(encoding="utf-8", errors="replace")
            if needle in text:
                hits.append(str(path.relative_to(SNAP)))
        absent.append((needle, hits))
    add("C06", all(not hits for _, hits in absent),
        "Absent from Assets/Scripts: " + ", ".join(f"{n}={len(h)}" for n, h in absent))

    moves = load_csv("Docs/Specs/Combat/Data/Moves.csv")
    by_id = {row["MoveId"]: row for row in moves}
    pools = load_csv("Docs/Specs/Combat/Data/SpeciesMovePools.csv")

    def pool_ids(row):
        ids = []
        for col in ("LearnableMoves", "ExclusiveMoves", "FlagshipMove"):
            for part in (row.get(col) or "").split("|"):
                part = part.strip()
                if part and part not in ids:
                    ids.append(part)
        return ids

    learned = {}
    for row in pools:
        learned[row["SpeciesId"]] = pool_ids(row)

    def not_in_csv(cid, mid):
        add(cid, mid not in by_id, f"{mid} in Moves.csv={mid in by_id}")

    not_in_csv("C07", "double_spend_guard")
    not_in_csv("C08", "lossless_spark")
    not_in_csv("C09", "trickle_charge")
    not_in_csv("C10", "backtrace")
    not_in_csv("C11", "packed_shot")
    not_in_csv("C12", "core_drill")
    not_in_csv("C13", "keepalive")
    not_in_csv("C14", "spark_post")
    not_in_csv("C15", "last_packet")
    not_in_csv("C16", "dry_fire")
    not_in_csv("C17", "ping_strike")

    must("C18", "Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs",
         "return statusId == StatusId.Drained || statusId == StatusId.MEVExtracted;",
         "Drained and MEV Extracted are turn-start regen cuts, not end-step drains.")
    must("C19", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         "public const int AP_PER_TURN = 2;", "Regen is +2.")
    must("C20", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         "public const int AP_CAP = 10;", "AP cap is 10.")
    must("C21", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         "public const int SIGNATURE_DRAINED_REGEN_CUT = 1;", "Drained cuts regen by 1.")
    must("C22", "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs",
         "public void TickRechargeWhileBenched", "Recharge keeps ticking on the bench.")
    must("C23", "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset",
         "enableStab: 0", "STAB is off.")
    must("C24", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
         "ApplyFeeCollectorDrains(state);", "Fee Collector is a resolver call, not a CSV utility.")
    must("C25", "Assets/Scripts/Combat/Runtime/Data/StatusId.cs",
         "MEVExtracted        = 206,  // Drain 1 AP per turn",
         "The status id comment still says an end-step drain. StatusClock cuts regen instead.")

    def row_has(cid, mid, **need):
        row = by_id.get(mid)
        if row is None:
            add(cid, False, f"{mid} missing")
            return
        bad = []
        for key, expected in need.items():
            got = row.get(key, "")
            if str(expected) not in str(got):
                bad.append(f"{key}={got!r}")
        add(cid, not bad,
            f"Docs/Specs/Combat/Data/Moves.csv:{row['_line']} {mid} " + (", ".join(f"{k}={row.get(k)}" for k in need) if not bad else "mismatch " + "; ".join(bad)))

    row_has("C26", "memory_leak", APCost="2", RechargeTurns="2", Rarity="Legendary", BaseType="Encrypted",
            UtilityEffects="ArmUtilityWindow")
    row_has("C27", "transaction_tax", APCost="1", Rarity="Epic", BaseType="Gas", UtilityEffects="DrainAP:1")
    row_has("C28", "packet_skim", APCost="1", Rarity="Common", BaseType="Bot", UtilityEffects="DrainAP:1")
    row_has("C29", "automated_pressure", Category="Passive", BaseType="Bot", Rarity="Rare", TriggerCondition="OnTargeted")
    row_has("C30", "fee_collector", Category="Passive", BaseType="Gas", Rarity="Rare")
    fee = by_id["fee_collector"]
    add("C30b", not (fee.get("UtilityEffects") or "").strip(),
        f"Moves.csv:{fee['_line']} fee_collector UtilityEffects is empty. The drain is ApplyFeeCollectorDrains.")
    row_has("C31", "ember_wall", APCost="2", RechargeTurns="2", Rarity="Legendary", BaseType="Burned", Tags="PRIOR")
    row_has("C32", "ap_drain", APCost="2", Rarity="Uncommon", UtilityEffects="DrainAP:1", Power="16")
    row_has("C33", "mev_extract", BaseType="Bot", Rarity="Rare", APCost="2", StatusEffects="MEVExtracted")
    row_has("C34", "crystal_focus", APCost="0", BaseType="Frozen", HealPercentMaxHP="10", Description="At 0 AP")
    row_has("C35", "defensive_reflex", UtilityEffects="NextMoveAPSurcharge:1", Description="Taxed")
    row_has("C36", "baseline_jab", APCost="1", Power="16", Rarity="Common", BaseType="None", Tags="PRIOR")
    row_has("C37", "lean_hit", APCost="1", Power="25", Rarity="Rare", BaseType="Compressed")
    row_has("C38", "rapid_strike", APCost="1", Power="24", Rarity="Rare", BaseType="Forked", Tags="PRIOR")

    focus = by_id["crystal_focus"]
    add("C39", not (focus.get("SelectionPolicy") or "").strip() and not (focus.get("ActiveConditionType") or "").strip(),
        f"Moves.csv:{focus['_line']} crystal_focus SelectionPolicy and ActiveConditionType are blank. The 0 AP line is not a gate.")

    skim_homes = [sid for sid, ids in learned.items() if "packet_skim" in ids]
    pressure_homes = [sid for sid, ids in learned.items() if "automated_pressure" in ids]
    fee_homes = [sid for sid, ids in learned.items() if "fee_collector" in ids]
    leak_homes = [sid for sid, ids in learned.items() if "memory_leak" in ids]
    tax_homes = [sid for sid, ids in learned.items() if "transaction_tax" in ids]
    wall_homes = [sid for sid, ids in learned.items() if "ember_wall" in ids]
    rapid_homes = [sid for sid, ids in learned.items() if "rapid_strike" in ids]
    jab_homes = sorted(sid for sid, ids in learned.items() if "baseline_jab" in ids)
    lean_homes = sorted(sid for sid, ids in learned.items() if "lean_hit" in ids)
    add("C40", skim_homes == [] and pressure_homes == [] and fee_homes == [],
        f"Candy drains in no pool. skim={skim_homes} pressure={pressure_homes} fee={fee_homes}")
    add("C41", leak_homes == ["keyper"] and tax_homes == ["deghoul"] and wall_homes == ["cinislug"],
        f"Pool drains: leak={leak_homes} tax={tax_homes} wall={wall_homes}")
    add("C42", rapid_homes == [] and jab_homes == ["crackett", "rattlestake"] and lean_homes == ["humpacked"],
        f"1 AP homes: jab={jab_homes} lean={lean_homes} rapid={rapid_homes}")

    dmg_1 = []
    for row in moves:
        if row["Category"] in ("DamagingMelee", "DamagingRanged") and int(float(row["APCost"] or 0)) == 1 and float(row["Power"] or 0) > 0:
            dmg_1.append(row["MoveId"])
    add("C43", sorted(dmg_1) == ["baseline_jab", "lean_hit", "rapid_strike"],
        f"Damaging 1 AP moves: {sorted(dmg_1)}")

    zero_dmg = [
        row["MoveId"] for row in moves
        if int(float(row["APCost"] or 0)) == 0 and row["Category"] in ("DamagingMelee", "DamagingRanged") and float(row["Power"] or 0) > 0
    ]
    add("C44", zero_dmg == [], f"Damaging 0 AP moves in the CSV: {zero_dmg or 'none'}")

    blanks = [row for row in moves if blank_payload(row)]
    blank_ids = [row["MoveId"] for row in blanks]
    damaging_blanks = [row["MoveId"] for row in blanks if row["Category"] in ("DamagingMelee", "DamagingRanged")]
    add("C45", len(blanks) > 0 and damaging_blanks == [],
        f"Blank payload rows={len(blanks)} damaging blanks={damaging_blanks}. Ids={blank_ids}")

    # Which blanks sit in a learn pool?
    blank_in_pool = [(sid, mid) for sid, ids in learned.items() for mid in ids if mid in set(blank_ids)]
    add("C46", not any(mid in set(damaging_blanks) for _, mid in blank_in_pool),
        f"Blank ids already in a pool, none of them damaging stubs: {blank_in_pool}")

    # Rarity bands.
    species_rarity = {}
    species_type = {}
    raw_hp = {}
    for path in (SNAP / "Assets/Data/Combat/ChainlingSpecies").glob("*.asset"):
        text = path.read_text(encoding="utf-8", errors="replace")
        def grab(key):
            for line in text.splitlines():
                if line.strip().startswith(key + ":"):
                    return line.split(":", 1)[1].strip()
            return None
        sid = grab("speciesId")
        if not sid:
            continue
        species_rarity[sid] = int(grab("rarity"))
        species_type[sid] = int(grab("primaryType"))
        species_hp_raw = grab("rawBaseMaxHP") or grab("baseMaxHP")
        raw_hp[sid] = int(species_hp_raw)

    band_fail = []
    band_notes = []
    for row in pools:
        sid = row["SpeciesId"]
        ids = learned[sid]
        if sid in SKIP_BAND:
            band_notes.append(f"{sid} skipped")
            continue
        flag = (row.get("FlagshipMove") or "").strip()
        ranks = []
        missing = []
        for mid in ids:
            if mid not in by_id:
                missing.append(mid)
                continue
            ranks.append((RARITY[by_id[mid]["Rarity"]], mid))
        if missing or not ranks or flag not in by_id:
            band_fail.append(f"{sid} missing {missing or flag}")
            continue
        sig = RARITY[by_id[flag]["Rarity"]]
        nonsig = [(r, mid) for r, mid in ranks if mid != flag]
        if sid in STARTERS:
            top = [mid for r, mid in ranks if r == max(r for r, _ in ranks)]
            ok = top == [flag]
            band_notes.append(f"{sid} starter top={top} ok={ok}")
            if not ok:
                band_fail.append(sid)
            continue
        body = species_rarity[sid]
        sig_ok = sig > max(r for r, _ in nonsig)
        low = [mid for r, mid in nonsig if r <= body]
        step = [mid for r, mid in nonsig if r == body + 1]
        high = [mid for r, mid in nonsig if r > body + 1]
        ok = sig_ok and not high and len(low) >= 3 and len(step) <= 1 and len(nonsig) == 4 and len(ids) == 5
        band_notes.append(
            f"{sid} body={body} sig={by_id[flag]['Rarity']} low={len(low)} step={step} high={high} ok={ok}"
        )
        if not ok:
            band_fail.append(sid)
    add("C47", not band_fail, "Wild 3+1+strict and starter unique-top all pass. " + " | ".join(band_notes))

    playable_hp = [hp for sid, hp in raw_hp.items() if sid not in SKIP_BAND and hp > 0]
    add("C48", min(playable_hp) == 102 and max(playable_hp) == 168 and len(playable_hp) == 17,
        f"Playable raw HP n={len(playable_hp)} lo={min(playable_hp)} hi={max(playable_hp)}")
    add("C49", species_type.get("keyper") == 4 and species_rarity.get("keyper") == 0 and raw_hp.get("keyper") == 102,
        f"Keyper type={species_type.get('keyper')} (Encrypted=4) rarity={species_rarity.get('keyper')} (Common) rawHP={raw_hp.get('keyper')}")
    add("C50", species_type.get("kitsauto") == 11 and "packet_skim" not in learned.get("kitsauto", []),
        f"Kitsauto type={species_type.get('kitsauto')} (Bot=11). Pool={learned.get('kitsauto')}")

    must("C51", "Docs/Combat/COMBAT_ISSUES_MASTER_V3.md",
         "No per-turn drain limit rule.",
         "D-07 decided: no global cap. Holder guards instead.")
    must("C52", "Docs/Combat/COMBAT_ISSUES_MASTER_V3.md",
         "All are Candy-only",
         "WP8 placement decided Candy-only. A pool edit is a PROPOSAL that reopens that.")
    must("C53", "Docs/Combat/COMBAT_ISSUES_MASTER_V3.md",
         "power_save` and `backpressure` are rejected",
         "The two zero-AP passives Cronus dropped stay dropped.")
    must("C54", "Docs/Combat/COMBAT_ISSUES_MASTER_V3.md",
         "The HP package's fight-length gains must be kept in full.",
         "D-02 option A. A shorten needs a neutral sim or a matching cost.")
    must("C55", "_plans/learn_pool_rarity_6d7ff36f.plan.md",
         "three at that tier or lower, one at that tier or one step higher",
         "Wild pool band is a hard constraint. Existing moves only, in that same paragraph.")
    must("C56", "Assets/Scripts/Combat/Runtime/Data/ChainlingType.cs",
         "Meme = 14", "Meme is a type. Signature chemistry has no Meme arm; checked next.")
    chem_path = "Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs"
    must("C57", chem_path,
         "Returns false for Meme and unknown types, which have no chemistry.",
         "Meme has no signature reaction. The switch has no Meme case; default returns false.")
    chem = (SNAP / chem_path).read_text(encoding="utf-8")
    switch = chem.split("switch (attacker)", 1)[1].split("default:", 1)[0]
    add("C57b", "ChainlingType.Meme" not in switch and "ChainlingType.Bot" in switch,
        "Signature switch maps Bot to a reaction and has no Meme case.")

    ap_drain_pools = [sid for sid, ids in learned.items() if "ap_drain" in ids]
    add("C58", ap_drain_pools == [], f"ap_drain pools={ap_drain_pools}. It is a Candy steal, not a learn-pool drain.")

    # Decided 0-cost exemption is absent: the formula adds surcharge before the zero floor.
    add("C59", "ignores AP denial" not in (SNAP / "Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs").read_text(encoding="utf-8"),
        "GetEffectiveApCost does not special-case the decided '0-cost ignores Taxed' sentence. C04 is the live math.")

    must("C60", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
         "OnTargeted", "The OnTargeted hook Automated Pressure uses is in the resolver.")

    # Sim. Importing runs nothing until main().
    sys.path.insert(0, str(HERE))
    os.environ["CB_SNAP"] = str(SNAP)
    os.environ["CB_QUIET"] = "1"
    import ap_drain_counterplay_sim as sim  # noqa: E402
    print("running fight clock", file=sys.stderr)
    result = sim.main()
    text = result["text"]
    add("C61", result["parity_bad"] == 0, f"Baseline fight parity vs the unmodified drain clock: mismatch={result['parity_bad']}")

    nclk_bad = []
    cell_bad = []
    for line in text.splitlines():
        if line.startswith("NCLK "):
            parts = dict(tok.split("=", 1) for tok in line.split() if "=" in tok)
            gap = abs(float(parts["gap"]))
            if gap > 0.0005:
                nclk_bad.append(line)
        if line.startswith("CELL "):
            # CELL name fmt band ...
            bits = line.split()
            name, fmt, band = bits[1], bits[2], bits[3]
            parts = dict(tok.split("=", 1) for tok in bits if "=" in tok)
            if parts.get("m6") == "na":
                continue
            by2_n = int(parts["by2_n"])
            ceil_n = int(parts["ceil_n"])
            delta = float(parts["dMean"])
            expect = "pass" if by2_n <= ceil_n and delta >= -0.02 - 1e-9 else "FAIL"
            if parts["m6"] != expect:
                cell_bad.append(line)
    add("C62", not nclk_bad, "Reproduced package-N by-turn-2 within 0.0005 of the published shares. " + (nclk_bad[0] if nclk_bad else "all six cells"))
    add("C63", not cell_bad, f"Every gated CELL m6 flag matches by2_n<=ceil and dMean>=-0.02. Mismatches={len(cell_bad)}")

    fails = [row for row in ROWS if row[1] == "FAIL"]
    lines = [f"{status} {cid} {evidence}" for cid, status, evidence in ROWS]
    lines.append(f"TALLY pass={len(ROWS) - len(fails)} fail={len(fails)} total={len(ROWS)}")
    lines.append("--- sim ---")
    lines.append(text)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"TALLY pass={len(ROWS) - len(fails)} fail={len(fails)} total={len(ROWS)} wrote {OUT}", file=sys.stderr)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
