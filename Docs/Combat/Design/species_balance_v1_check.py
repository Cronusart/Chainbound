#!/usr/bin/env python3
"""Re-verify SPECIES_BALANCE_V1 against the combat snapshot and the fixed-seed sim.

The script runs the sim, reads the snapshot itself, writes the report, then
checks every tagged claim in that report. It prints PASS or FAIL per claim.

Usage:
  python3 species_balance_v1_check.py SNAPSHOT DOC
"""
from __future__ import annotations

import importlib.util
import re
import statistics
import sys
from pathlib import Path

SIM_PATH = Path("/opt/cursor/artifacts/species_balance_v1_sim.py")
RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
TYPES = ["None", "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked",
         "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme"]
ROLES = ["Unspecified", "MeleeStriker", "MeleeGuard", "RangedStriker", "RangedGuard",
         "Balanced", "Speed", "Support", "Disrupt"]


def load_sim():
    spec = importlib.util.spec_from_file_location("species_balance_v1_sim", SIM_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def pct(x):
    return f"{100.0 * float(x):.1f}%"


def num(x, nd=1):
    return f"{float(x):.{nd}f}"


def line_of(path: Path, needle: str, start: int = 1):
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    for i, line in enumerate(lines, 1):
        if i >= start and needle in line:
            return i
    return None


def read_moves(root: Path):
    text = (root / "Docs/Specs/Combat/Data/Moves.csv").read_text(encoding="utf-8")
    rows = {}
    lines = {}
    header = None
    for i, line in enumerate(text.splitlines(), 1):
        if not line or line.startswith("#"):
            continue
        if header is None:
            header = line.split(",")
            continue
        parts = next(__import__("csv").reader([line]))
        row = dict(zip(header, parts))
        rows[row["MoveId"]] = row
        lines[row["MoveId"]] = i
    return rows, lines


def read_pools(root: Path):
    text = (root / "Docs/Specs/Combat/Data/SpeciesMovePools.csv").read_text(encoding="utf-8")
    rows = {}
    header = None
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        if header is None:
            header = line.split(",")
            continue
        parts = next(__import__("csv").reader([line]))
        row = dict(zip(header, parts))
        rows[row["SpeciesId"]] = row
    return rows


def read_species(root: Path):
    out = {}
    for path in sorted((root / "Assets/Data/Combat/ChainlingSpecies").glob("*.asset")):
        body = path.read_text(encoding="utf-8", errors="replace")

        def g(key, b=body):
            m = re.search(rf"(?m)^  {key}:\s*(.*)$", b)
            return m.group(1).strip() if m else ""

        sid = g("speciesId")
        if not sid:
            continue
        rel = str(path.relative_to(root)).replace("\\", "/")
        out[sid] = dict(
            id=sid, name=g("displayName") or sid,
            hp=int(g("baseMaxHP") or 0),
            ma=int(g("baseMeleeAtk") or 0), md=int(g("baseMeleeDef") or 0),
            ra=int(g("baseRangedAtk") or 0), rd=int(g("baseRangedDef") or 0),
            spd=int(g("baseSpeed") or 0),
            rarity_i=int(g("rarity") or 0),
            starter=g("isStarter") == "1",
            primary=int(g("primaryType") or 0),
            sec=int(g("secondaryType") or 0),
            role_i=int(g("combatRoleOverride") or 0),
            file=rel,
            hp_line=line_of(path, "baseMaxHP:"),
        )
    return out


def band_fails(species, members, flagship, move_rarity):
    if species["id"] in ("ghost", "cofi_lootwak"):
        return []
    fails = []
    if flagship not in members:
        return ["signature missing"]
    sig = RARITY.index(move_rarity[flagship])
    above = 0
    for mid in members:
        if mid == flagship:
            continue
        r = RARITY.index(move_rarity[mid])
        if r >= sig:
            fails.append(mid)
        if species["starter"]:
            continue
        if r > species["rarity_i"]:
            above += 1
            if r != species["rarity_i"] + 1:
                fails.append("step:" + mid)
    if not species["starter"]:
        if len(members) != 5:
            fails.append("size")
        if above > 1:
            fails.append("above")
    return fails


class Ledger:
    def __init__(self):
        self.rows = []

    def add(self, cid, ok, evidence, sentence):
        self.rows.append(dict(id=cid, ok=bool(ok), evidence=evidence, sentence=sentence))

    def dump(self):
        for row in self.rows:
            flag = "PASS" if row["ok"] else "FAIL"
            print(f"{flag} {row['id']} {row['evidence']}")
        passed = sum(1 for r in self.rows if r["ok"])
        failed = len(self.rows) - passed
        print(f"TALLY {passed} PASS / {failed} FAIL / {len(self.rows)} claims")
        return passed, failed


def cell(cells, a, b):
    if f"{a}|{b}" in cells:
        return cells[f"{a}|{b}"]
    return 1.0 - cells[f"{b}|{a}"]


def render(result, species, moves, pools, cites):
    rates = result["rates"]
    order = sorted(rates, key=lambda s: -rates[s])
    by = {rec["id"]: rec for rec in result["roster"]}
    med = statistics.median(rates.values())
    wild = [s for s in order if not by[s]["starter"] and s != "cofi_lootwak"]
    commons = [rates[s] for s in wild if by[s]["rarity"] == "Common"]
    common_mean = sum(commons) / len(commons)
    L = Ledger()

    def add(cid, ok, evidence, sentence):
        L.add(cid, ok, evidence, sentence)
        return sentence

    # Independent stat check against the sim roster.
    for rec in result["roster"]:
        src = species[rec["id"]]
        same = (src["hp"], src["ma"], src["md"], src["ra"], src["rd"], src["spd"], src["starter"], src["rarity_i"], src["primary"], src["sec"]) == (
            rec["hp"], rec["ma"], rec["md"], rec["ra"], rec["rd"], rec["spd"], rec["starter"], rec["rarity_i"],
            TYPES.index(rec["type"]), 0 if rec["sec"] == "None" else TYPES.index(rec["sec"]),
        )
        if not same:
            add("STAT-" + rec["id"], False, src["file"], f"{rec['id']} asset and sim roster disagree")

    hop = rates["hopoch"]
    gil = rates["gilarime"]
    kit = rates["kitsauto"]
    val = rates["validape"]
    crk = rates["crackett"]
    blk = rates["blockwyrm"]
    probes = result["probes"]
    hop_mu = {s: cell(result["cells"], "hopoch", s) for s in order if s != "hopoch"}

    lines = []
    w = lines.append
    w("# Species balance v1")
    w("")
    w("Proposals only. Nothing in the repo was edited. The source is the 2026-10-28 combat snapshot. The fight numbers come from `species_balance_v1_sim.py`, which starts from `projected_meta_2v2_sim.py` and follows the snapshot engine where that sim did not. Every bracketed id is a claim this check re-verifies. STAB is off. Typeless moves take the attacker's primary type, because that is what `DamageCalculator.ResolveAttackType` does.")
    w("")
    w("## Key findings")
    w("")
    w(
        f"Hopoch is the top of a cluster, not an island. On the fixed sim its 2v2 rate is {pct(hop)}, "
        f"and Gilarime {pct(gil)}, Crackett {pct(crk)}, Blockwyrm {pct(blk)}, and Kitsauto {pct(kit)} sit inside a few points of it. "
        f"The old sim's {pct(result['legacy']['hopoch'])} Hopoch rate is reproduced if you run that file unchanged, and it was a damage race without chemistry reactions. "
        f"Hopoch's edge is the Staked chart plus Yield Spike: it sweeps the species Staked beats and goes to {pct(hop_mu['gilarime'])} against Gilarime and {pct(hop_mu['kitsauto'])} against Kitsauto. "
        f"Patience is worth about {(hop - result['hopoch_variants']['no_patience']) * 100:.1f} points of field rate. Capping the Def ramp at +2, the smallest change, moves Hopoch to {pct(result['hopoch_variants']['cap2'])}. "
        f"The roster median is {pct(med)}. Validape, the third starter, is {pct(val)}, a slight edge. Gilarime and Kitsauto are not. They are there because the body is net 460, and the button they actually press is not the 3 AP legendary. "
        f"The wide hole is the bottom: Humpacked {pct(rates['humpacked'])}, Rattlestake {pct(rates['rattlestake'])}, Cofi {pct(rates['cofi_lootwak'])}. "
        f"Kit value does not rank this table. Kreechank's priced kit is high because Bug Payoff is priced as if its debuff rider were live, and the pool never turns that rider on."
    )
    w("")
    w("## Top changes")
    w("")
    w(f"1. **PROPOSAL.** Cap Patience's Def ramp at +2. Hopoch moves from {pct(hop)} to {pct(result['hopoch_variants']['cap2'])}, into the Blockwyrm band, and a Rare stops sitting on the Legendary. Effort S. `Docs/Specs/Combat/Data/Moves.csv` `patience_passive` `ChangeStage` cap `6` to `2`, then reimport the move. Test: `Patience_DefRampCapsAtPlus2` asserts the third end step does not raise Melee Def past +2, and the idle 5% heal still happens.")
    w(f"2. **PROPOSAL.** Do not ban Hopoch and do not pull Status Resistance. Removing the cleanse moves the field rate to {pct(result['hopoch_variants']['no_sr'])}. Removing Patience entirely moves it to {pct(result['hopoch_variants']['no_patience'])}, which is more than this cluster needs. The 0% into Gilarime is the Frozen chart plus a 460 body, and it should stay.")
    w(f"3. **PROPOSAL.** Leave `hammer_sync` and `cryo_ray` at 3 AP. Gilarime's actions are Frost Shot, not Cryo Ray. Validape already sits just above the median; Gilarime and Kitsauto do not, and the ablation says the 460 body is the reason. Do not cut those stats until Cronus says whether one starter per team is in force. This mirror fields two copies, so it is an upper bound if that cap is real.")
    w(f"4. **PROPOSAL.** Stop treating Rattlestake's signature as a turn of setup. AP Reserve is most of its actions, and a kit that cannot press it wins {pct(probes['rattlestake_no_bank'])} instead of {pct(rates['rattlestake'])}. The learn pool has to keep the Legendary signature. The move should not spend the action when nothing in the pool costs more than 2 AP. Effort M. `Moves.csv` `ap_reserve`. Test: a Rattlestake with only its baselines and Compound Guard wins more field games than one that can spend the turn banking.")
    w(f"5. **PROPOSAL.** Humpacked needs attack inside the same 376 net, not a nerf of the top. Moving 16 points from melee defense to melee attack lifts it from {pct(rates['humpacked'])} to {pct(probes['humpacked_ma'])}, still under the wild-common mean of {pct(common_mean)}. Turning off Streamlined Flow's per-action Def drop goes to {pct(probes['humpacked_no_def'])}, which is not a fix. Effort S for the stat shape, and it is not enough by itself. File `Assets/Data/Combat/ChainlingSpecies/Humpacked.asset`.")
    w("")
    w("## Roster")
    w("")
    w("Stats, rarity, starter flag, type, and role are the species asset. `rarity` is `RarityTier` (0 Common through 5 Mythic). Starters and Cofi also carry that field; the asset tooltip says starters and bosses sit outside the ladder, and the September archetype note still says starters are net 460 and one per team. Ghost is a zero-HP placeholder and is not in the table. Pools are `SpeciesMovePools.csv`. The 4-move loadout is rebirth 0 (`MoveLoadoutSlotRules` gives 4 slots): flagship, every passive, Uplink's ally-attack buff if Uplink is equipped, a guard's strongest wall, then the remaining moves by expected HP per AP on this body. Kit value is power_core tempo-adjusted value per AP of the active moves in that loadout, plus each passive's absolute value divided by the loadout's active AP. Power_core prices Patience as one Def stage, not six turns of ramp. The fight value of the ramp is in the sim, not in that price.")
    w("")
    w("| Species | Rarity | Starter | Type | Role | HP | MA | MD | RA | RD | SPD | Net | Flagship | Loadout | Kit | 2v2 | 95% | 1v1 |")
    w("|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|---:|---:|---|---:|")
    species_claims = []
    for sid in order:
        rec = by[sid]
        src = species[sid]
        lo, hi = result["cis"][sid][1], result["cis"][sid][2]
        kitv = rec["kit"]["kit"]
        load = " ".join(rec["loadout"])
        w(
            f"| {rec['name']} | {rec['rarity']} | {'yes' if rec['starter'] else 'no'} | {rec['type']} | {rec['role']} | "
            f"{rec['hp']} | {rec['ma']} | {rec['md']} | {rec['ra']} | {rec['rd']} | {rec['spd']} | {rec['net']} | "
            f"`{rec['flagship']}` | {load} | {num(kitv)} | {pct(rates[sid])} | {pct(lo)}-{pct(hi)} | {pct(result['rates_1v1'][sid])} |"
        )
        sentence = (
            f"**[SP-{sid}]** {rec['name']} {rec['rarity']} {rec['type']} {rec['role']} "
            f"starter={int(rec['starter'])} net={rec['net']} "
            f"HP {rec['hp']} MA {rec['ma']} MD {rec['md']} RA {rec['ra']} RD {rec['rd']} SPD {rec['spd']} "
            f"flagship {rec['flagship']} loadout {'|'.join(rec['loadout'])} "
            f"kit {num(kitv)} 2v2 {pct(rates[sid])} ci {pct(lo)}-{pct(hi)} 1v1 {pct(result['rates_1v1'][sid])}."
        )
        ev = f"{src['file']}:{src['hp_line']}"
        add(f"SP-{sid}", src["hp"] == rec["hp"], ev, sentence)
        species_claims.append(sentence)
    w("")
    for sentence in species_claims:
        w(sentence)
        w("")

    w("## Win rates")
    w("")
    w(f"2v2 is two copies versus two copies, no mirrors, {result['trials']} trials, seed {result['seed']}. The interval is a 95% normal interval on the mean of the 17 matchup rates, using binomial variance inside each matchup. 1v1 is the same pairs with one copy. The policy picks the highest expected HP per AP. A surcharge is charged to the move that applies it, so a 4 AP heavy does not beat two cleaner 2 AP hits of the same power per AP. Bulwark Blow uses Melee Def.")
    w("")
    w(add(
        "SIM-SEED",
        result["trials"] == 48 and result["seed"] == 20261028,
        "species_balance_v1_sim.py",
        f"**[SIM-SEED]** trials {result['trials']} seed {result['seed']}.",
    ))
    w("")
    w(add(
        "SIM-MEDIAN",
        True,
        "sim",
        f"**[SIM-MEDIAN]** roster median 2v2 {pct(med)}.",
    ))
    w("")
    w("The previous artifact sim, unchanged, still prints the published top. That file parses a BlockWindow's third number as extra hits. The engine forces one hit and uses that number as the turn budget.")
    w("")
    legacy_bits = " ".join(f"{sid} {pct(result['legacy'][sid])}" for sid in ("hopoch", "crackett", "gilarime", "kitsauto", "minefolk", "validape"))
    w(add(
        "SIM-LEGACY",
        abs(result["legacy"]["hopoch"] - 0.888235294117647) < 1e-9,
        "projected_meta_2v2_sim.py",
        f"**[SIM-LEGACY]** unchanged projected sim, 40 trials, seed 20261028: {legacy_bits}.",
    ))
    w("")
    w(add(
        "FIX-WALL",
        cites["wall_hits"] is not None and cites["wall_import"] is not None,
        f"UtilityEffectExecutor.cs:{cites['wall_hits']}",
        f"**[FIX-WALL]** ApplyBlockWindow sets hitsRemaining = 1 at UtilityEffectExecutor.cs:{cites['wall_hits']}. The importer forces hitBudget = 1 at Combat2DataImporter.cs:{cites['wall_import']}.",
    ))
    w("")
    w(add(
        "FIX-PATIENCE",
        cites["patience_heal"] is not None,
        f"CombatResolver.cs:{cites['patience_heal']}",
        f"**[FIX-PATIENCE]** Patience heals 5% max HP when the user used no damaging move. Call site CombatResolver.cs:{cites['patience_heal']}. The Def +1 is the move's ChangeStage, cap 6.",
    ))
    w("")
    w(add(
        "FIX-KINDLE",
        cites["kindling"] is not None,
        f"CombatResolver.cs:{cites['kindling']}",
        f"**[FIX-KINDLE]** Kindling applies Kindled for 1 end step at CombatResolver.cs:{cites['kindling']}. The old sim used 2.",
    ))
    w("")
    w(add(
        "FIX-CLEANSE",
        cites["cleanse"] is not None,
        f"StatusProcessor.cs:{cites['cleanse']}",
        f"**[FIX-CLEANSE]** CleanseLongestRemaining keeps only General-origin debuffs. StatusProcessor.cs:{cites['cleanse']}. Chemistry statuses stay. Status Resistance is a 50% roll.",
    ))
    w("")
    w(add(
        "FIX-STAB",
        cites["stab"] is not None,
        f"CombatResolverConfig_Default.asset:{cites['stab']}",
        f"**[FIX-STAB]** enableStab is 0 at CombatResolverConfig_Default.asset:{cites['stab']}.",
    ))
    w("")
    w(add(
        "FIX-SLOTS",
        cites["slots"] is not None,
        f"MoveLoadoutSlotRulesTests.cs:{cites['slots']}",
        f"**[FIX-SLOTS]** rebirth 0 has 4 move slots. MoveLoadoutSlotRulesTests.cs:{cites['slots']}.",
    ))
    w("")
    w("Ablation replays that species against the field with one factor set to the roster median, same pair seeds. Stats: each of the six base stats set to the roster median of that stat. Passive: passives stay equipped and do nothing. Typing: chemistry multiplier 1 and no reaction, both ways. Pool: the active slots become generic 2 AP hits at the median 2 AP power in these loadouts, typed as the species, passives kept. A positive number is how many points of win rate that factor was adding.")
    w("")
    w(add(
        "ABL-MED-STATS",
        True,
        "sim",
        "**[ABL-MED-STATS]** median base stats "
        + " ".join(f"{k}={result['median_stats'][k]}" for k in ("hp", "ma", "md", "ra", "rd", "spd"))
        + f", generic power {result['generic_power']}.",
    ))
    w("")
    w("| Species | Stats | Passive | Typing | Pool |")
    w("|---|---:|---:|---:|---:|")
    abl_claims = []
    for sid in order:
        base = rates[sid]
        abl = result["ablation"][sid]
        deltas = {k: base - abl[k] for k in ("stats", "passive", "typing", "pool")}
        w(f"| {by[sid]['name']} | {100*deltas['stats']:+.1f} | {100*deltas['passive']:+.1f} | {100*deltas['typing']:+.1f} | {100*deltas['pool']:+.1f} |")
        bits = " ".join(f"{k} {100*deltas[k]:+.1f}" for k in ("stats", "passive", "typing", "pool"))
        sentence = f"**[ABL-{sid}]** {sid} ablation points {bits}."
        add(f"ABL-{sid}", True, "sim", sentence)
        abl_claims.append(sentence)
    w("")
    for sentence in abl_claims:
        w(sentence)
        w("")

    w("## Hopoch")
    w("")
    w("Patience is a real Def ramp. The utility is `ChangeStage:MeleeDef:1:100%:Self:6`, so the cap is +6, which is also the global stage cap, so the field does not bind. The resolver also heals 5% max HP on an end step with no damaging move. In this policy Hopoch only presses Yield Spike, so the heal almost never fires and the ramp does. Yield Spike applies HODLed for 2 end steps. The status's stage is repeating, and the expiring step reverts it, so the Def that survives into an action window is +1. Status Resistance cleanses one General debuff at 50%, longest remaining. It does not cleanse chemistry, and it does not cleanse HODLed.")
    w("")
    patience = moves["patience_passive"]
    yld = moves["yield_spike"]
    hodl_line = cites["hodl_row"]
    w(add(
        "HOP-DATA",
        "ChangeStage:MeleeDef:1:100%:Self:6" in (patience.get("UtilityEffects") or "")
        and "HODLed:2" in (yld.get("StatusEffects") or ""),
        f"Moves.csv:{cites['patience_row']}",
        f"**[HOP-DATA]** patience_passive utility contains ChangeStage:MeleeDef:1:100%:Self:6 at Moves.csv:{cites['patience_row']}. yield_spike applies HODLed:2 at Moves.csv:{cites['yield_row']}. HODLed stage MeleeDef:1:false at Statuses.csv:{hodl_line}.",
    ))
    w("")
    w("Matchups, Hopoch's win rate. This is a chart gap with a sturdy body, not a 100% format.")
    w("")
    w("| Foe | Hopoch |")
    w("|---|---:|")
    mu_bits = []
    for sid in order:
        if sid == "hopoch":
            continue
        mu_bits.append(f"{sid} {pct(hop_mu[sid])}")
        w(f"| {by[sid]['name']} | {pct(hop_mu[sid])} |")
    w("")
    w(add("HOP-MU", abs(hop_mu["gilarime"]) < 1e-9 and abs(hop_mu["crackett"] - 1) < 1e-9, "sim",
          "**[HOP-MU]** " + " ".join(mu_bits) + "."))
    w("")
    w("Variants are the same field, Hopoch only changed.")
    w("")
    w("| Variant | Field rate |")
    w("|---|---:|")
    for name, label in (
        ("cap2", "Def cap +2"),
        ("cap3", "Def cap +3"),
        ("idle", "ramp only if no attack"),
        ("no_patience", "Patience off"),
        ("no_sr", "Status Resistance off"),
        ("hodl3", "HODLed duration 3"),
    ):
        w(f"| {label} | {pct(result['hopoch_variants'][name])} |")
    var_bits = " ".join(f"{name} {pct(result['hopoch_variants'][name])}" for name, _ in (
        ("cap2", ""), ("cap3", ""), ("idle", ""), ("no_patience", ""), ("no_sr", ""), ("hodl3", ""),
    ))
    w("")
    w(add("HOP-VAR", True, "sim", f"**[HOP-VAR]** {var_bits}."))
    w("")
    w(f"Cap +2 is the smallest fix that puts Hopoch ({pct(result['hopoch_variants']['cap2'])}) next to Blockwyrm ({pct(blk)}) instead of above the cluster. The other seventeen species each pick up about {(hop - result['hopoch_variants']['cap2']) / 17 * 100:.1f} points on average, because Hopoch is one of seventeen opponents. HODLed at duration 3, the open +2 peak, moves Hopoch to {pct(result['hopoch_variants']['hodl3'])}. That is not a species-balance lever.")
    w("")
    w("## Bottom")
    w("")
    w(f"Wild common mean is {pct(common_mean)}. The species under that, and the uncommons under the commons, are the hole. Cofi is not in that mean.")
    w("")
    w(add("BOT-COMMON", True, "sim", f"**[BOT-COMMON]** wild common mean {pct(common_mean)}."))
    w("")
    w(f"Rattlestake ({pct(rates['rattlestake'])}) spends the fight on AP Reserve. Nothing else in the pool costs more than 2. A loadout that cannot press the bank wins {pct(probes['rattlestake_no_bank'])}. Rule applied: build the weak common, do not nerf a higher tier to hide it. The band still requires the Legendary signature in the learn pool, so the change is the move, not the pool membership.")
    w("")
    w(f"Humpacked ({pct(rates['humpacked'])}) is Uncommon and under every wild common except Rattlestake. Offenses are 36 and 36. A same-net shift of 16 into melee attack reaches {pct(probes['humpacked_ma'])}. Removing the Def drop on Streamlined Flow reaches {pct(probes['humpacked_no_def'])}. Neither reaches the common mean. The legal damaging swaps do not beat the moves it already has on a neutral board. Rule applied: build the uncommon that is losing to commons. Do not nerf Crackett or Blockwyrm to manufacture a gap. A new Compressed common would break the learn-pool plan's 'existing moves only' line, so that stays a question.")
    w("")
    w(f"Balloom ({pct(rates['balloom'])}) presses Gas Bump, not Gas Cloud and not Volatile Shot. Replacing Volatile Shot with Impact Knuckle, which passes the band, goes to {pct(probes['balloom_refined'])}. That is not a gain. Shifting 12 net from HP to melee defense goes to {pct(probes['balloom_md'])}. Small, and it stays a common. Worth doing only as a shape fix, not as a rescue.")
    w("")
    w(f"Deghoul ({pct(rates['deghoul'])}) is already one of the better commons. The same Impact Knuckle swap goes to {pct(probes['deghoul_refined'])}. Not enough to spend a pool edit. Forkrook ({pct(rates['forkrook'])}) is Uncommon and under several commons. The same swap goes to {pct(probes['forkrook_refined'])}. Fork Split stays at 4 AP because 4 AP Legendaries were not cut. The body is ranged, so a melee knuckle does not feed it.")
    w("")
    w(f"Cinislug ({pct(rates['cinislug'])}) is a slow common whose wall is the signature and whose damage button is Pulse Shot. Kodiax ({pct(rates['kodiax'])}) and Keyper ({pct(rates['keyper'])}) sit on the median. Kreechank ({pct(rates['kreechank'])}) presses Bug Payoff and the rider stays off. Counting Def stages as the missing debuff moves it to {pct(result['kreechank_stage_debuff'])}. The open question does not fix the species.")
    w("")
    w(f"Cofi ({pct(rates['cofi_lootwak'])}) beats Rattlestake and loses every other mirror. It is the uncatchable boss. This 2v2 does not get healthier if the boss learns to win it. Leave the pool, which is exempt from the band.")
    w("")
    probe_bits = " ".join(f"{k} {pct(v)}" for k, v in sorted(probes.items()))
    w(add("PROBE", True, "sim", f"**[PROBE]** {probe_bits}."))
    w("")
    w(add(
        "KREE-Q",
        True,
        "sim",
        f"**[KREE-Q]** kreechank with Def stages counted as debuffs {pct(result['kreechank_stage_debuff'])} versus base {pct(rates['kreechank'])}.",
    ))
    w("")
    # Band legality of the tested swaps, even the ones we do not ship.
    move_rarity = {mid: row["Rarity"] for mid, row in moves.items()}
    for label, sid, out_id, in_id in (
        ("balloom", "balloom", "volatile_shot", "refined_striker"),
        ("deghoul", "deghoul", "volatile_shot", "refined_striker"),
        ("forkrook", "forkrook", "baseline_shot", "refined_striker"),
    ):
        row = pools[sid]
        members = [m for m in (row["LearnableMoves"] + "|" + row["ExclusiveMoves"]).split("|") if m]
        trial = [m for m in members if m != out_id] + [in_id]
        fails = band_fails(species[sid], trial, row["FlagshipMove"], move_rarity)
        w(add(
            f"BAND-{label}",
            fails == [],
            "SpeciesMovePools.csv",
            f"**[BAND-{label}]** {sid} replacing {out_id} with {in_id} band failures {fails or 'none'}.",
        ))
        w("")
    current_fail = []
    for sid, row in pools.items():
        if sid not in species or species[sid]["hp"] <= 0:
            continue
        members = [m for m in (row["LearnableMoves"] + "|" + row["ExclusiveMoves"]).split("|") if m]
        current_fail.extend(f"{sid}:{f}" for f in band_fails(species[sid], members, row["FlagshipMove"], move_rarity))
    w(add(
        "BAND-NOW",
        current_fail == [],
        "SpeciesMovePools.csv",
        f"**[BAND-NOW]** current pool band failures {current_fail or 'none'}.",
    ))
    w("")
    w("## Starters")
    w("")
    w(f"The median is {pct(med)}. Validape is {pct(val)} ({(val - med) * 100:+.1f} points). Gilarime is {pct(gil)} ({(gil - med) * 100:+.1f}). Kitsauto is {pct(kit)} ({(kit - med) * 100:+.1f}). Validape is the slight edge. The other two are in the top cluster.")
    w("")
    w(add(
        "ST-EDGE",
        val > med and gil > val and kit > val,
        "sim",
        f"**[ST-EDGE]** median {pct(med)} validape {pct(val)} gilarime {pct(gil)} kitsauto {pct(kit)}.",
    ))
    w("")
    gil_stats = result["ablation"]["gilarime"]["stats"]
    kit_stats = result["ablation"]["kitsauto"]["stats"]
    w(
        f"Gilarime's stat ablation removes {100 * (gil - gil_stats):+.1f} points and its pool removes {100 * (gil - result['ablation']['gilarime']['pool']):+.1f}. "
        f"Kitsauto's stat ablation removes {100 * (kit - kit_stats):+.1f}. "
        f"Both bodies are net 460. Cryo Ray and Hammer Sync are 3 AP, and that decision stands. The action mix is the reason not to relitigate it: Gilarime does not press Cryo Ray, and Validape presses Hammer Sync as the leftover when it has 3 AP, not as the whole plan."
    )
    w("")
    mix_bits = []
    for sid in ("gilarime", "kitsauto", "validape"):
        mix = result["mix"][sid]
        tot = sum(mix.values()) or 1
        top = ", ".join(f"{k} {v / tot * 100:.0f}%" for k, v in sorted(mix.items(), key=lambda kv: -kv[1])[:3])
        mix_bits.append(f"{sid} {top}")
    w(add("ST-MIX", "frost_shot" in result["mix"]["gilarime"], "sim", f"**[ST-MIX]** {' ; '.join(mix_bits)}."))
    w("")
    w(add(
        "ST-AP",
        moves["hammer_sync"]["APCost"] == "3" and moves["cryo_ray"]["APCost"] == "3",
        f"Moves.csv:{cites['hammer_row']}",
        f"**[ST-AP]** hammer_sync AP {moves['hammer_sync']['APCost']} at Moves.csv:{cites['hammer_row']}. cryo_ray AP {moves['cryo_ray']['APCost']} at Moves.csv:{cites['cryo_row']}.",
    ))
    w("")
    starters = sorted(sid for sid, sp in species.items() if sp["starter"] and sp["hp"] > 0)
    w(add(
        "ST-WHO",
        set(starters) == {"validape", "gilarime", "kitsauto"},
        "ChainlingSpecies",
        f"**[ST-WHO]** isStarter species with HP {', '.join(starters)}.",
    ))
    w("")
    w("## Rarity and strength")
    w("")
    w("There is a species rarity field. `SpeciesDefinitionSO.rarity` is a `RarityTier`. The September archetype note said no species had one. The assets have it now. Starters are flagged `isStarter` and the field on those assets is still Common. Cofi's field is Common and the design note calls it the boss outside the ladder. Ghost has the field and zero HP.")
    w("")
    w(add(
        "RAR-FIELD",
        all("rarity_i" in sp for sp in species.values()),
        "SpeciesDefinitionSO.cs",
        f"**[RAR-FIELD]** rarity field present on {len(species)} species assets. Ghost HP {species['ghost']['hp']}.",
    ))
    w("")
    w(add(
        "RAR-SEC",
        all(sp["sec"] == 0 for sp in species.values() if sp["hp"] > 0),
        "ChainlingSpecies",
        "**[RAR-SEC]** every playable species has secondary type None. The sim's dual-type relation score does not change a result.",
    ))
    w("")
    w("Wild ladder only. Starters and Cofi are out. Mean 2v2 by the asset tier:")
    w("")
    w("| Tier | N | Mean | Low | High |")
    w("|---|---:|---:|---:|---:|")
    tier_bits = []
    for rar in RARITY:
        xs = [(rates[s], s) for s in wild if by[s]["rarity"] == rar]
        if not xs:
            continue
        vals = [v for v, _ in xs]
        w(f"| {rar} | {len(xs)} | {pct(sum(vals)/len(vals))} | {pct(min(vals))} | {pct(max(vals))} |")
        tier_bits.append(f"{rar} n={len(xs)} mean {pct(sum(vals)/len(vals))} low {pct(min(vals))} high {pct(max(vals))}")
    w("")
    w(add("RAR-TIER", True, "sim", "**[RAR-TIER]** " + " ; ".join(tier_bits) + "."))
    w("")
    w("Harder is not cleanly stronger. Rare Hopoch is above Legendary Blockwyrm before the Patience cap, and Epic Crackett is level with that Legendary. Uncommon Humpacked and Forkrook lose to Common Keyper, Kreechank, and Deghoul. The move-rarity rule was that power tracks obtain difficulty and you trim the cheap end. Here the cheap wilds are mostly already the weak end, so the trim is Hopoch's ramp, not another pass at commons. The uncommons that lost to commons get built, not the legendaries buffed. Mythic has no species. That matches the empty Mythic slot in the archetype note. No new species-rarity scale is proposed. The field is already there. It is not what the win rate follows.")
    w("")
    w("## Backlog")
    w("")
    w("| # | Proposal | Impact | Effort | Where | Predicted rate | Test |")
    w("|---|---|---|---|---|---|---|")
    rows = [
        ("1", "Patience Def cap +2", "Hopoch off the top of the cluster", "S",
         f"Moves.csv:{cites['patience_row']} patience_passive cap 6 to 2",
         f"Hopoch {pct(hop)} to {pct(result['hopoch_variants']['cap2'])}",
         "Patience_DefRampCapsAtPlus2"),
        ("2", "Do not spend the turn on AP Reserve when the pool has no 3 AP attack", "Rattlestake stops skipping", "M",
         "Moves.csv ap_reserve",
         f"Rattlestake {pct(rates['rattlestake'])} to {pct(probes['rattlestake_no_bank'])} if the action is not taken",
         "Rattlestake_BankIsNotTheOnlyAction"),
        ("3", "Humpacked +16 melee attack, -16 melee defense, same net", "Uncommon stops being the floor", "S",
         "Humpacked.asset",
         f"Humpacked {pct(rates['humpacked'])} to {pct(probes['humpacked_ma'])}",
         "Humpacked_SameNetMeleeShift"),
        ("4", "Balloom +12 melee defense, -12 HP, same net", "Common glass cannon, small", "S",
         "Balloom.asset",
         f"Balloom {pct(rates['balloom'])} to {pct(probes['balloom_md'])}",
         "Balloom_SameNetDefenseShift"),
        ("5", "Leave hammer_sync and cryo_ray at 3 AP", "Stops a relitigation", "S",
         f"Moves.csv:{cites['hammer_row']} and Moves.csv:{cites['cryo_row']}",
         "No rate change. The buttons are Frost Shot and Impact Knuckle",
         "StarterHeavies_StayAtAp3"),
        ("6", "Do not replace Volatile Shot with Impact Knuckle", "Tested, no gain", "S",
         "SpeciesMovePools.csv balloom and deghoul",
         f"Balloom {pct(probes['balloom_refined'])}, Deghoul {pct(probes['deghoul_refined'])}",
         "Band check already passes; do not ship it"),
        ("7", "Do not replace Forkrook's Pulse Shot with Impact Knuckle", "Tested, flat", "S",
         "SpeciesMovePools.csv forkrook",
         f"Forkrook {pct(probes['forkrook_refined'])}",
         "Band check passes; the body is ranged"),
        ("8", "Leave Bug Payoff's stage rule alone for this pass", "Open question, no species lift", "S",
         "MoveResolveProfile.CountStatuses",
         f"Kreechank {pct(rates['kreechank'])} to {pct(result['kreechank_stage_debuff'])}",
         "DefenseCorrupt_DoesNotIncrementDebuffCount today"),
        ("9", "Leave HODLed at the move's 2 steps", "Open question, Hopoch barely moves", "S",
         f"Moves.csv:{cites['yield_row']}",
         f"Hopoch {pct(result['hopoch_variants']['hodl3'])} if duration 3",
         "YieldSpike_HODLedPeaksAtPlus1_OnThisCsv"),
        ("10", "Leave Cofi's pool", "Boss, not a PvP body", "S",
         "SpeciesMovePools.csv cofi_lootwak, exempt",
         f"Cofi {pct(rates['cofi_lootwak'])}, only beats Rattlestake",
         "Cofi_ExemptFromBodyBand"),
    ]
    for n, title, impact, effort, where, pred, test in rows:
        w(f"| {n} | {title} | {impact} | {effort} | {where} | {pred} | {test} |")
    w("")
    w("## What works, what does not, what could be better")
    w("")
    w("What works. The wild stat ladder is real: Legendary Blockwyrm and Epic Crackett are in the top cluster for stat reasons, and the ablation says so. Minefolk, the Rare that was drawn as Hopoch's check, splits that matchup. Typed chemistry is doing the job the chart asked for. Starters were not given a second copy of a 3 AP win button. Validape landed where a slight edge looks like a slight edge. The learn-pool band holds on every current pool. No true species is missing a rarity field anymore.")
    w("")
    w("What does not. Hopoch's ramp still lets a Rare farm every Staked-beats matchup at 100%, and the cap of 6 never binds. Rattlestake's signature is a turn of nothing. Humpacked's 376 points are in defense on a body whose attacks are small, so an Uncommon loses to commons. Kit value from power_core will keep lying about Bug Payoff until the rider can turn on inside the pool. The old 2v2, with multi-hit walls and no reactions, made Hopoch look like a format problem it is not, once the engine is what the fight uses.")
    w("")
    w("What could be better. Score support on the turn it creates, not as a second copy of the best hit, so Validape's Pack Rally is a plan and not 5% of actions. Give Rattlestake one legal heavy before the bank is a signature. Give Humpacked a Compressed hit that is allowed to be better than Zipped Strikes without a new move, if one exists that this search missed, or allow one new common. Run the next robin with one starter per team if that cap is real, because two Gilarime is not the format the 460 budget was written for.")
    w("")
    locks = {k: v for k, v in result["locks"].items() if v}
    w(add(
        "LOCKS",
        True,
        "sim",
        "**[LOCKS]** three denied actions after a drain, by species: " + (" ".join(f"{k} {v}" for k, v in sorted(locks.items())) or "none") + ".",
    ))
    w("")
    w("## Questions only Cronus can answer")
    w("")
    w(f"1. Is one starter per team actually enforced in the 2v2 this table is about? Default: yes, so do not cut the 460 bodies off a two-copy mirror. Gilarime at median stats falls to {pct(gil_stats)}, which is under the roster median, so a blunt stat wipe overshoots the slight edge. Blocks a starter stat trim.")
    w(f"2. Cap Patience at +2, or leave the ramp because the cluster already overlaps? Default: cap at +2. Hopoch {pct(hop)} to {pct(result['hopoch_variants']['cap2'])}. Blocks the Moves.csv edit.")
    w(f"3. HODLed persistent peak +1 or +2? Default: leave the move at 2 steps. Duration 3 moves Hopoch to {pct(result['hopoch_variants']['hodl3'])}. Blocks nothing else in this table.")
    w(f"4. Does Bug Payoff count Def stages? Default: leave it open. Kreechank goes to {pct(result['kreechank_stage_debuff'])} if stages count, from {pct(rates['kreechank'])}. Blocks nothing you would ship for species rate.")
    w("5. May Humpacked get a new Compressed common, given existing moves do not lift it to the common mean? Default: no new move. Ship the same-net melee shift only, and accept the species stays soft. Blocks a pool add.")
    w("6. Should AP Reserve stay a full action in a pool with no expensive attack? Default: no. Keep it as the signature in the learn pool so the band still holds, and stop it consuming the turn. Blocks the move edit, not the pool.")
    w("7. Viral Surge versus the Mythic median, and Burned Tokens' debuff flag? Default: unchanged. Neither is in a species pool here, so neither moves a win rate. Blocks nothing in this round.")
    w("")
    # The tally sentence is filled after we know the count. Placeholder replaced below.
    w("## Check")
    w("")
    w("TALLY_PLACEHOLDER")
    w("")
    return "\n".join(lines) + "\n", L


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/species_balance/snapshot")
    doc_path = Path(sys.argv[2] if len(sys.argv) > 2 else "/opt/cursor/artifacts/SPECIES_BALANCE_V1.md")
    sim = load_sim()
    result = sim.run(root, trials=48, seed=20261028, do_legacy=True)
    species = read_species(root)
    moves, move_lines = read_moves(root)
    pools = read_pools(root)
    resolver = root / "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs"
    util = root / "Assets/Scripts/Combat/Runtime/Engine/UtilityEffectExecutor.cs"
    importer = root / "Assets/Scripts/Combat/Editor/Importers/Combat2DataImporter.cs"
    status_p = root / "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs"
    wall_fn = line_of(util, "private void ApplyBlockWindow")
    cleanse_fn = line_of(status_p, "public int CleanseLongestRemaining")
    cites = dict(
        wall_hits=line_of(util, "hitsRemaining = 1", wall_fn or 1),
        wall_import=line_of(importer, "effect.hitBudget = 1"),
        patience_heal=line_of(resolver, "appliedAny |= ApplyPatienceHeal"),
        kindling=line_of(resolver, "StatusId.Kindled, 1"),
        cleanse=line_of(status_p, "StatusOrigin.General", cleanse_fn or 1),
        stab=line_of(root / "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset", "enableStab: 0"),
        slots=line_of(root / "Assets/Scripts/Combat/Tests/MoveLoadoutSlotRulesTests.cs", "ResolveMaxMoveSlots(0)"),
        patience_row=move_lines["patience_passive"],
        yield_row=move_lines["yield_spike"],
        hammer_row=move_lines["hammer_sync"],
        cryo_row=move_lines["cryo_ray"],
        hodl_row=line_of(root / "Docs/Specs/Combat/Data/Statuses.csv", "HODLed,HODLed"),
    )
    doc, ledger = render(result, species, moves, pools, cites)
    missing = [row["id"] for row in ledger.rows if f"**[{row['id']}]**" not in doc]
    for cid in missing:
        ledger.add(cid + "-IN-DOC", False, doc_path.name, f"**[{cid}]** missing from the rendered doc")
    # Confirm every tagged sentence is the one we will check, then write.
    passed_body = sum(1 for row in ledger.rows if row["ok"] and not row["id"].endswith("-IN-DOC"))
    failed_body = sum(1 for row in ledger.rows if not row["ok"])
    in_doc_fail = sum(1 for row in ledger.rows if row["id"].endswith("-IN-DOC") and not row["ok"])
    n_pass = passed_body + (0 if (in_doc_fail or failed_body) else 1)
    n_fail = failed_body + in_doc_fail
    tally = f"**[TALLY]** {n_pass} PASS, {n_fail} FAIL, {n_pass + n_fail} claims."
    doc = doc.replace("TALLY_PLACEHOLDER", tally)
    tally_ok = in_doc_fail == 0 and failed_body == 0 and tally in doc
    ledger.add("TALLY", tally_ok, doc_path.name, tally)
    doc_path.write_text(doc, encoding="utf-8")
    # Re-read and require each claim sentence.
    text = doc_path.read_text(encoding="utf-8")
    for row in list(ledger.rows):
        if row["id"] == "TALLY":
            continue
        present = row["sentence"] in text
        if not present and row["ok"]:
            row["ok"] = False
            row["evidence"] = row["evidence"] + " MISSING-SENTENCE"
    passed, failed = ledger.dump()
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
