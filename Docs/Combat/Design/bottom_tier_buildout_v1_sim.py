#!/usr/bin/env python3
"""Species-balance 2v2/1v1 sim.

Starts from projected_meta_2v2_sim.py and corrects the places that sim
diverges from the snapshot engine. Does not edit the snapshot.

Engine fixes (each is cited by the check script):
  - BlockWindow is 1 hit. The CSV's third number is the turn budget.
    ApplyBlockWindow hardcodes hitsRemaining = 1.
  - A wall's turn budget ticks down at end of turn, including the cast turn.
  - Patience is Def +1 every end step (utility ChangeStage, cap 6) AND a 5%
    max-HP heal on an end step where that Chainling used no damaging move.
  - Kindling applies Kindled for 1 end step, and only if the foe stayed alive.
  - Status Resistance cleanses one General-origin debuff, longest remaining,
    at 50%. Chemistry statuses are not General, so they stay.
  - Chemistry uses the defender's resolved types. Advantage x1.2, resist x0.8,
    one reaction on the first landed hit of the action, applied before that
    hit's damage. Typeless moves take the attacker's primary type, which is
    what DamageCalculator.ResolveAttackType does. STAB stays off.
  - Streamlined Flow: while HP is above 70%, a positive-AP move costs 1 less
    (minimum 1) and the action drops Melee Def by 1.
  - Support heals, ally buffs, AP steal, AP bank, and Memory Leak's next-turn
    drain are resolved. The previous policy scored a wall at a flat 18, under
    every real attack, so walls, feints, and heals were never clicked.

Loadout rule (rebirth 0, 4 slots), pool order kept:
  1. Flagship.
  2. Every Passive.
  3. If Uplink is equipped, the best ally buff or ally heal, so the passive has a trigger.
  4. If the combat role is a guard, the strongest BlockWindow in the pool.
  5. Fill by power_core tempo-adjusted value per AP.
  Over 4: drop the lowest-eff non-flagship non-passive first.

Policy: expected HP per AP. A surcharge is charged to the move that applies it.
Bulwark Blow uses Melee Def, matching DamageOverrideAttackStat.
Two equal per-AP moves: the cheaper one is clicked.

Usage:
  python3 species_balance_v1_sim.py SNAPSHOT [trials]
"""
from __future__ import annotations

import importlib.util
import json
import math
import random
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

TYPES = ["None", "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked",
         "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme"]
RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
ROLES = ["Unspecified", "MeleeStriker", "MeleeGuard", "RangedStriker", "RangedGuard",
         "Balanced", "Speed", "Support", "Disrupt"]
STAT_KEYS = {"MeleeAtk": "ma", "MeleeDef": "md", "RangedAtk": "ra", "RangedDef": "rd",
             "Speed": "spd", "Accuracy": "acc", "Evasion": "eva"}
HARMFUL_CHEM = {
    "Drained", "Rugged", "Leaked", "Jammed", "Anchored", "Dusted", "Corroded",
    "Isolated", "Slowed", "Shattered", "Defueled",
}
HERE = Path(__file__).resolve().parent
PRIOR = Path("/tmp/species_balance/round22/projected_meta_2v2_sim.py")
POWER = Path("/tmp/species_balance/round22/power_core.py")


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


P = _load(PRIOR, "projected_meta_2v2_sim")


def smult(stage):
    return (2 + stage) / 2 if stage >= 0 else 2 / (2 + abs(stage))


def find_line(path: Path, pattern: str):
    rx = re.compile(pattern)
    for i, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if rx.search(line):
            return i
    return None


def load_pricer(root: Path):
    argv = sys.argv[:]
    sys.argv = ["power_core.py", str(root)]
    pc = _load(POWER, "power_core_species")
    sys.argv = argv
    moves, _ml, statuses = pc.load(root)
    model, id_hits, ref = pc.build_model(moves, statuses, root)
    priced = {}
    for row in moves:
        if pc.R.is_boss(row):
            continue
        priced[row["MoveId"]] = pc.price(row, model, id_hits)
    return priced, ref


def load_extended(root: Path):
    world = P.load_world(root)
    root = Path(root)
    # Origin and the raw stage string are already partly loaded. Add origin.
    for row in P.read_csv(root / "Docs/Specs/Combat/Data/Statuses.csv"):
        st = world["statuses"].get(row["StatusId"])
        if st is not None:
            st["origin"] = row.get("Origin") or "General"
    # Full chemistry cell, not just the pair.
    text = (root / "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset").read_text(encoding="utf-8", errors="replace")
    enum = (root / "Assets/Scripts/Combat/Runtime/Data/StatusId.cs").read_text(encoding="utf-8", errors="replace")
    names = {int(v): k for k, v in re.findall(r"(\w+)\s*=\s*(\d+)", enum)}
    cells = {}
    for m in re.finditer(
        r"attackerType: (\d+)\s+defenderType: (\d+)\s+output:\s+statusId: (\d+)\s+recipient: (\d+)",
        text,
    ):
        cells[(int(m.group(1)), int(m.group(2)))] = (names.get(int(m.group(3)), "?"), int(m.group(4)))
    world["cells"] = cells
    species = {}
    for path in sorted((root / "Assets/Data/Combat/ChainlingSpecies").glob("*.asset")):
        body = path.read_text(encoding="utf-8", errors="replace")
        g = lambda k, b=body: (re.search(rf"(?m)^  {k}:\s*(.*)$", b) or [None, ""])[1].strip()
        sid = g("speciesId")
        hp = int(g("baseMaxHP") or 0)
        if not sid or hp <= 0 or sid not in world["species"]:
            continue
        sec = int(g("secondaryType") or 0)
        spec = dict(world["species"][sid])
        spec.update(
            id=sid,
            name=g("displayName") or sid,
            sec=sec,
            types=[spec["type"]] + ([sec] if sec else []),
            starter=g("isStarter") == "1",
            role=ROLES[int(g("combatRoleOverride") or 0)] if (g("combatRoleOverride") or "0").isdigit() else g("combatRoleOverride"),
            rarity_i=int(g("rarity") or 0),
            file=str(path.relative_to(root)).replace("\\", "/"),
            hp_line=find_line(path, r"^  baseMaxHP:"),
        )
        species[sid] = spec
    world["species"] = species
    world["root"] = root
    return world


def compile_move(row):
    mv = P.compile_move(row)
    # The parent compiler only copies HealPercentMaxHP for Support. The resolver
    # heals any category when the field is set (CombatResolver.cs, Support OR healPercent).
    try:
        heal_pct = float(row.get("HealPercentMaxHP") or 0)
    except ValueError:
        heal_pct = 0.0
    if heal_pct > 0:
        mv["heal"] = heal_pct
    mv["_util"] = row.get("UtilityEffects") or ""
    mv["targeting"] = row.get("Targeting") or ""
    mv["trigger"] = row.get("TriggerCondition") or ""
    mv["once_battle"] = (row.get("TriggerOnce") or "").lower() == "true"
    # Engine BlockWindow: third field is turns, hits are forced to 1.
    if mv["wall"]:
        wm = re.search(r"BlockWindow:(\d+)%:(Melee|Ranged|Any):(\d+)", mv["_util"])
        turns = int(wm.group(3)) if wm else 2
        mv["wall"] = dict(mv["wall"], hits=1, turns=max(1, turns))
    if "GainApOnDamageIfSpeedHigher" in mv["_util"]:
        mv["wall_ap"] = 1
    mv["steal"] = 1 if "StealAP:1" in mv["_util"] else 0
    mv["bank"] = 5 if "BankAPUntilNextTurn" in mv["_util"] else 0
    mv["strip"] = "StripAllStatuses" in mv["_util"]
    mv["leak"] = mv["id"] == "memory_leak" or (
        "ArmUtilityWindow:OwnerTurnStart" in mv["_util"] and ":-2:" in mv["_util"]
    )
    mv["heal_all"] = mv["targeting"] in ("AllAllies", "AllEnemies") and mv["heal"] > 0
    mv["ally_stages"] = mv["targeting"] == "AllAllies"
    mv["foe_all"] = mv["targeting"] == "AllEnemies"
    # Streamlined Flow discount amount and threshold, from the utility string.
    dm = re.search(r"MoveAPDiscountWhileHPAbove:(\d+):(\d+)", mv["_util"])
    if dm:
        mv["discount"] = int(dm.group(1))
        mv["discount_hp"] = int(dm.group(2)) / 100
    else:
        mv["discount"] = 0
        mv["discount_hp"] = 1.1
    cm = re.search(r"ChangeStage:MeleeDef:(-?\d+):", mv["_util"])
    mv["self_def_delta"] = int(cm.group(1)) if cm and mv["cat"] == "Passive" else 0
    pm = re.search(r"ChangeStage:Speed:(\d+):(\d+)%:Self:(\d+)", mv["_util"])
    if pm and mv["id"] == "parallel_passive":
        mv["parallel"] = (int(pm.group(1)), int(pm.group(2)) / 100, int(pm.group(3)))
    else:
        mv["parallel"] = None
    mv["uplink"] = mv["id"] == "uplink"
    if (row.get("DamageOverrideAttackStat") or "").lower() == "true":
        mv["atk_stat"] = row.get("DamageAttackStat") or ""
    else:
        mv["atk_stat"] = ""
    return mv


def kit_from_ids(world, ids):
    compiled = []
    for mid in ids:
        row = world["moves"].get(mid)
        if not row:
            continue
        compiled.append(compile_move(row))
    passives = [m["id"] for m in compiled if m["cat"] == "Passive" or m["id"] in (
        "kindling", "patience_passive", "immutable_ledger", "status_resistance", "fox_feint",
        "streamlined_flow", "parallel_passive", "uplink",
    )]
    # fox_feint is an active. Keep it in the active kit and also note it.
    active = [m for m in compiled if m["cat"] != "Passive"]
    return active, [m for m in passives if m != "fox_feint" or any(x["id"] == "fox_feint" and x["cat"] == "Passive" for x in compiled)]


def pick_loadout(pool, priced, spec):
    """Four-slot rebirth-0 loadout. Flagship, passives, then what this body actually swings."""
    members = list(pool["members"])
    flagship = pool["flagship"]
    meta = pool.get("_meta") or {}
    compiled = pool.get("_compiled") or {}
    role = spec.get("role") or ""

    def is_passive(mid):
        return meta.get(mid, {}).get("cat") == "Passive"

    def body_key(mid):
        mv = compiled.get(mid)
        if not mv or mv["power"] <= 0:
            p = priced.get(mid) or {}
            eff = p.get("eff")
            return (1, -(eff if eff is not None else -1e9), mid)
        atk_name = mv.get("atk_stat") or ("MeleeAtk" if mv["melee"] else "RangedAtk")
        atk_key = {"MeleeAtk": "ma", "MeleeDef": "md", "RangedAtk": "ra", "RangedDef": "rd"}.get(atk_name, "ma")
        hits = (mv["hmin"] + mv["hmax"]) / 2
        per = mv["power"] * spec[atk_key] * hits * mv["acc"] / max(1, mv["ap"] + (1 if mv.get("surcharge") else 0))
        return (0, -per, mid)

    protected = set()
    chosen = []
    if flagship in members:
        chosen.append(flagship)
        protected.add(flagship)
    for mid in members:
        if is_passive(mid) and mid not in chosen:
            chosen.append(mid)
            protected.add(mid)
    def raises_atk(mid):
        mv = compiled.get(mid) or {}
        return any(stat in ("MeleeAtk", "RangedAtk") and d > 0 and not me
                   for stat, d, _p, me in mv.get("stages") or [])

    if "uplink" in chosen:
        buffs = [m for m in members if m not in chosen and raises_atk(m)]
        buffs.sort(key=body_key)
        if buffs:
            chosen.append(buffs[0])
            protected.add(buffs[0])
    if role in ("MeleeGuard", "RangedGuard"):
        walls = [m for m in members if compiled.get(m, {}).get("wall")]
        walls.sort(key=lambda m: (-compiled[m]["wall"]["mag"], m))
        if walls and walls[0] not in chosen:
            chosen.append(walls[0])
            protected.add(walls[0])
    while len(chosen) > 4:
        droppable = [m for m in chosen if m not in protected] or [m for m in chosen if m != flagship and not is_passive(m)]
        if not droppable:
            break
        droppable.sort(key=body_key)
        chosen.remove(droppable[-1])
    rest = [m for m in members if m not in chosen and not is_passive(m)]
    rest.sort(key=body_key)
    for mid in rest:
        if len(chosen) >= 4:
            break
        chosen.append(mid)
    selected = set(chosen)
    return [m for m in members if m in selected]


class Unit:
    def __init__(self, spec, kit, passives):
        self.spec = spec
        self.kit = kit
        self.passives = list(passives)
        self.maxhp = spec["hp"]
        self.reset()

    def reset(self):
        self.hp = self.maxhp
        self.ap = 0
        self.alive = True
        self.st = dict(ma=0, md=0, ra=0, rd=0, spd=0, acc=0, eva=0)
        self.statuses = []
        self.wall = None
        self.recharge = {}
        self.sur = 0
        self.feint_used = False
        self.dodge = False
        self.ledger_used = False
        self.drained_this_turn = False
        self.denied = 0
        self.did_damage = False
        self.firewall = False
        self.banked = 0
        self.pending_drain = 0
        self.uplink_paid = set()
        self.actions = []

    def has(self, sid):
        return any(s["id"] == sid and s["dur"] > 0 for s in self.statuses)

    def debuffs(self):
        # MoveResolveProfile.CountStatuses counts every isDebuff row, any origin.
        # Chemistry debuffs (Corroded, Jammed, Cascade Failure) count. Stages do not.
        return sum(1 for s in self.statuses if s["debuff"] and s["dur"] > 0)

    def espd(self):
        return self.spec["spd"] * smult(self.st["spd"])

    def stat_mult(self, key):
        return smult(self.st[key])


def add_stage(u, stat, delta, cap=None):
    if u is None or stat not in STAT_KEYS or delta == 0:
        return 0
    if delta > 0 and u.has("CipherLocked"):
        return 0
    key = STAT_KEYS[stat]
    before = u.st[key]
    desired = before + delta
    if cap not in (None, 0):
        desired = min(cap, desired) if delta > 0 else max(cap, desired)
    desired = max(-6, min(6, desired))
    u.st[key] = desired
    return desired - before


def revert_owned(u, owned):
    for stat, delta in owned:
        add_stage(u, stat, -delta)


def apply_owned_stages(u, raw, repeating_only):
    owned = []
    for part in filter(None, (raw or "").split("|")):
        bits = part.split(":")
        if len(bits) < 2:
            continue
        repeating = len(bits) > 2 and bits[2] == "false"
        if repeating_only != repeating:
            continue
        try:
            delta = int(bits[1])
        except ValueError:
            continue
        if add_stage(u, bits[0], delta):
            owned.append((bits[0], delta))
    return owned


def apply_status(world, u, sid, dur, origin=None):
    if u is None:
        return
    st = world["statuses"].get(sid)
    if st is None or dur <= 0:
        return
    origin = origin or st["origin"]
    for s in u.statuses:
        if s["id"] == sid and s["dur"] > 0:
            s["dur"] = max(s["dur"], dur)
            return
    owned = apply_owned_stages(u, st["stages"], repeating_only=False)
    u.statuses.append(dict(id=sid, dur=dur, debuff=st["debuff"], buff=st["buff"],
                           origin=origin, owned=owned, rug=1))
    if sid == "Slowed":
        # The status row has no stage string. The resolver writes Speed -2 itself.
        got = add_stage(u, "Speed", -2)
        if got:
            u.statuses[-1]["owned"].append(("Speed", got))
    if sid == "Firewall":
        u.firewall = True


def apply_shattered(u):
    chip = max(1, int(u.hp * 0.08))
    chip = min(chip, max(0, u.hp - 1))
    u.hp -= chip
    got = add_stage(u, "MeleeDef", -1)
    u.statuses.append(dict(id="Shattered", dur=2, debuff=True, buff=False, origin="ChemistryOnly",
                           owned=[("MeleeDef", got)] if got else [], rug=1))


def apply_defueled(u):
    for i in range(len(u.statuses) - 1, -1, -1):
        s = u.statuses[i]
        if s["origin"] == "ChemistryOnly" and s["id"] in HARMFUL_CHEM and s["dur"] > 0:
            revert_owned(u, s["owned"])
            if s["id"] == "Firewall":
                u.firewall = False
            u.statuses.pop(i)
            return


def apply_cascade(u):
    """Third application deals 25% max HP and removes the counter. Can KO."""
    if u is None:
        return
    for s in u.statuses:
        if s["id"] == "CascadeFailure" and s["dur"] > 0:
            s["counter"] = s.get("counter", 1) + 1
            if s["counter"] >= 3:
                dmg = max(1, int(u.maxhp * 0.25))
                u.hp -= dmg
                if u.hp <= 0:
                    u.hp, u.alive = 0, False
                revert_owned(u, s["owned"])
                s["dur"] = 0
            return
    u.statuses.append(dict(id="CascadeFailure", dur=99, debuff=True, buff=False,
                           origin="ChemistryOnly", owned=[], rug=1, counter=1))


def apply_reaction(world, actor, target, status, recipient_is_attacker):
    who = actor if recipient_is_attacker else target
    if status == "Shattered":
        apply_shattered(who)
        return
    if status == "Defueled":
        apply_defueled(who)
        return
    if status == "CascadeFailure":
        apply_cascade(who)
        return
    if status in (None, "?", ""):
        return
    st = world["statuses"].get(status)
    dur = st["dur"] if st else 2
    if status == "Anchored":
        dur = 1
    if status == "Amplified":
        dur = 1
    if status == "Splinter":
        dur = 1
    apply_status(world, who, status, dur, origin="ChemistryOnly")
    if status == "Firewall":
        who.firewall = True


def chem_for(world, attacker, move, defender):
    if attacker.spec.get("neutral") or defender.spec.get("neutral"):
        return 1.0, None
    tname = P.resolved_type(move, attacker.spec["type"])
    if tname in ("", "None"):
        return 1.0, None
    ai = TYPES.index(tname) if tname in TYPES else 0
    if ai == 0:
        return 1.0, None
    score = 0
    reaction = None
    for dt in defender.spec["types"]:
        if dt <= 0:
            continue
        cell = world["cells"].get((ai, dt))
        if cell:
            score += 1
            if reaction is None:
                reaction = cell
        elif (dt, ai) in world["cells"]:
            score -= 1
    if score > 0:
        return world["adv"], reaction
    if score < 0:
        return world["dis"], None
    return 1.0, None


def discount_of(u):
    if "streamlined_flow" not in u.passives:
        return 0
    if u.hp <= 0.70 * u.maxhp:
        return 0
    return 1


def cost_of(u, mv):
    base = mv["ap"] + u.sur
    if mv["ap"] <= 0:
        return max(0, base)
    return max(1, base - discount_of(u))


def expected_hp(world, actor, mv, foe):
    """Expected HP from one use, before dividing by AP. Tempo lives in the divisor."""
    if mv["power"] <= 0:
        return 0.0
    hits = (mv["hmin"] + mv["hmax"]) / 2
    cond = mv["cond"] if mv["cond"] > 1 and foe.debuffs() >= mv["cond_n"] else 1.0
    if mv["faster"] and actor.espd() > foe.espd():
        cond = max(cond, mv["faster"])
    cm, _ = chem_for(world, actor, mv, foe)
    atk_name = mv.get("atk_stat") or ("MeleeAtk" if mv["melee"] else "RangedAtk")
    atk_key = STAT_KEYS.get(atk_name, "ma" if mv["melee"] else "ra")
    def_key = "md" if mv["melee"] else "rd"
    atk = actor.spec[atk_key] * actor.stat_mult(atk_key)
    dfn = max(1.0, foe.spec[def_key] * foe.stat_mult(def_key))
    rand = (sum(mv["rand"]) / len(mv["rand"])) if mv["rand"] else 1.0
    spread = 1.5 if mv["aoe"] else 1.0
    tax = 1 if mv["surcharge"] else 0
    # The surcharge is charged to this move so a 4 AP heavy that taxes the next action
    # does not outscore two clean 2 AP hits of the same power per AP.
    _ = tax
    return mv["power"] * (atk / dfn) * hits * mv["acc"] * cond * cm * rand * spread


def best_threat(world, actor, foe):
    best = 0.0
    melee = True
    for mv in actor.kit:
        if mv["power"] <= 0 or actor.recharge.get(mv["id"], 0) > 0:
            continue
        sc = expected_hp(world, actor, mv, foe)
        if sc > best:
            best = sc
            melee = mv["melee"]
    return best, melee


def score_move(world, actor, mv, foes, allies, policy):
    if mv["passive"]:
        return -1
    if mv["feint"] and actor.feint_used:
        return -1
    foe = min(foes, key=lambda f: f.hp)
    if policy == "legacy":
        return P.expected_score(world, actor, mv, foes)
    rules = world.get("_rules") or {}
    damage_only = actor.spec.get("id") in (rules.get("damage_only_ids") or ())
    if rules.get("no_bank_ids") and actor.spec.get("id") in rules["no_bank_ids"] and mv.get("bank"):
        return -1
    threat, threat_melee = best_threat(world, foe, actor)
    sc = expected_hp(world, actor, mv, foe)
    if damage_only:
        return sc
    if mv["wall"] and actor.wall is None:
        blocks = (mv["wall"]["contact"] == "any"
                  or (mv["wall"]["contact"] == "melee" and threat_melee)
                  or (mv["wall"]["contact"] == "ranged" and not threat_melee))
        if blocks:
            wall_sc = threat * mv["wall"]["mag"]
            if actor.spec.get("id") in (rules.get("prefer_wall_ids") or ()):
                wall_sc *= 3
            sc = max(sc, wall_sc)
    if mv["feint"] and not actor.feint_used:
        sc = max(sc, threat * 0.90)
    if mv["heal"] > 0:
        wounded = [a for a in allies if a.alive and a.hp < 0.80 * a.maxhp]
        if wounded:
            missing = max(a.maxhp - a.hp for a in wounded)
            sc = max(sc, missing * mv["heal"] / 100)
    raises_atk = any(stat in ("MeleeAtk", "RangedAtk") and d > 0 and not me for stat, d, _p, me in mv["stages"])
    if raises_atk and any(a.alive and a.st["ma"] < 1 for a in allies):
        mine, _melee = best_threat(world, actor, foe)
        # +1 Atk is x1.5 on later hits. The first rally is worth about one extra hit.
        sc = max(sc, mine * 1.15)
    if (mv["steal"] or mv["drain"]) and mv["power"] <= 0:
        mine, _melee = best_threat(world, actor, foe)
        sc = max(sc, 0.35 * mine * max(mv["steal"], mv["drain"]))
    if mv["leak"]:
        sc = max(sc, threat * 0.30)
    if mv["bank"] and actor.ap >= 2:
        sc = max(sc, 6.0 * min(5, actor.ap))
    if (mv["statuses"] or mv["stages"]) and mv["power"] <= 0:
        sc = max(sc, 14 if foe.debuffs() < 1 else 6)
    if mv["gain"]:
        sc = max(sc, 14.0 * mv["gain"])
    if mv["strip"] and foe.statuses:
        sc = max(sc, 12)
    return sc


def choose(world, actor, foes, allies, policy):
    if policy == "legacy":
        affordable = []
        bankable = []
        for mv in actor.kit:
            if mv["passive"] or (mv["feint"] and actor.feint_used):
                continue
            if actor.recharge.get(mv["id"], 0) > 0:
                continue
            sc = P.expected_score(world, actor, mv, foes)
            if sc < 0:
                continue
            cost = cost_of(actor, mv)
            if actor.ap >= cost:
                affordable.append((sc, mv))
            elif actor.ap + world["ap_turn"] >= cost > actor.ap:
                bankable.append((sc, mv))
        best = max(affordable, default=(0, None), key=lambda x: x[0])
        if bankable:
            top = max(bankable, key=lambda x: x[0])
            if best[1] is None or top[0] > best[0] * 1.25:
                return None
        return best[1]
    affordable = []
    bankable = []
    for mv in actor.kit:
        if mv["passive"] or (mv["feint"] and actor.feint_used):
            continue
        if actor.recharge.get(mv["id"], 0) > 0:
            continue
        sc = score_move(world, actor, mv, foes, allies, policy)
        if sc < 0:
            continue
        cost = cost_of(actor, mv)
        # Per-AP, then cheaper, so two 2 AP hits beat one equal-per-AP 4 AP heavy.
        tax = 1 if mv.get("surcharge") else 0
        per = sc / max(1, cost + tax)
        key = (per, -cost, mv["id"])
        if actor.ap >= cost:
            affordable.append((key, mv))
        elif actor.ap + world["ap_turn"] >= cost > actor.ap:
            bankable.append((key, mv))
    best = max(affordable, default=((0, 0, ""), None), key=lambda x: x[0])
    if bankable and best[1] is not None:
        top = max(bankable, key=lambda x: x[0])
        # Wait a regen only when the heavy's per-AP still wins and the affordable hit is small.
        if top[0][0] > best[0][0] * 1.35 and best[0][0] < 12:
            return None
    elif best[1] is None and bankable:
        return None
    return best[1]


def landed_hit(world, rng, actor, mv, target, allies, cond, cm, rules):
    if rng.random() > mv["acc"] * actor.stat_mult("acc") / max(0.25, target.stat_mult("eva")):
        return False
    if target.dodge:
        target.dodge = False
        actor.hp -= max(1, int(math.floor(actor.maxhp * 0.10)))
        if actor.hp <= 0:
            actor.hp, actor.alive = 0, False
        return False
    _cm, reaction = chem_for(world, actor, mv, target)
    cm = _cm
    if reaction and not (actor.spec.get("neutral") or target.spec.get("neutral")):
        status, recipient = reaction
        on_attacker = recipient == 1
        # Attacker reactions once per action. Defender reactions once per target.
        fresh = (on_attacker and not actor._atk_reacted) or (not on_attacker and id(target) not in actor._def_reacted)
        if fresh:
            apply_reaction(world, actor, target, status, on_attacker)
            if on_attacker:
                actor._atk_reacted = True
            else:
                actor._def_reacted.add(id(target))
    atk_name = mv.get("atk_stat") or ("MeleeAtk" if mv["melee"] else "RangedAtk")
    atk_key = STAT_KEYS.get(atk_name, "ma" if mv["melee"] else "ra")
    def_key = "md" if mv["melee"] else "rd"
    atk = actor.spec[atk_key] * actor.stat_mult(atk_key)
    dfn = max(1, target.spec[def_key] * target.stat_mult(def_key))
    roll = world["rmin"] + (world["rmax"] - world["rmin"]) * rng.random()
    dmg = (mv["power"] * (atk / dfn) * roll + 1) * cm * cond
    if rng.random() < world["crit_p"]:
        dmg *= world["crit_m"]
    if actor.has("Amplified"):
        dmg *= 2
        consume(actor, "Amplified")
    if actor.has("Staggered"):
        dmg *= 0.90
        consume(actor, "Staggered")
    # Splinter's multiplier is chosen once per action in deal(), from the target count.
    if mv.get("_splinter_mult"):
        dmg *= mv["_splinter_mult"]
    if target.has("ExploitMark"):
        dmg *= 1.15
    if target.firewall and not mv["melee"] and not mv["prio"]:
        dmg *= 0.70
        target.firewall = False
    if "immutable_ledger" in target.passives and not target.ledger_used and not rules.get("inert"):
        dmg *= 0.80
        target.ledger_used = True
        target.ap = min(world["ap_cap"], target.ap + 1)
    if target.wall and not mv["prio"]:
        contact = "melee" if mv["melee"] else "ranged"
        w = target.wall
        if w["contact"] in ("any", contact) and w["hits"] > 0:
            dmg *= (1 - w["mag"])
            w["hits"] -= 1
            if w["drain"]:
                actor.ap = max(0, actor.ap - w["drain"])
                actor.drained_this_turn = True
            if w.get("ap") and target.espd() > actor.espd():
                target.ap = min(world["ap_cap"], target.ap + w["ap"])
            if w["hits"] <= 0:
                target.wall = None
    dmg = max(1, int(math.floor(dmg)))
    # Isolated blocks ally healing, not damage.
    target.hp -= dmg
    if actor.has("Siphoned"):
        heal = int(math.floor(dmg * 0.25))
        actor.hp = min(actor.maxhp, actor.hp + heal)
    if target.hp <= 0:
        target.hp, target.alive = 0, False
    elif "kindling" in actor.passives and not rules.get("inert") and not target.has("Kindled"):
        apply_status(world, target, "Kindled", 1, origin="General")
    return True


def consume(u, sid):
    for s in u.statuses:
        if s["id"] == sid and s["dur"] > 0:
            revert_owned(u, s["owned"])
            s["dur"] = 0
    u.statuses = [s for s in u.statuses if s["dur"] > 0]


def deal(world, rng, actor, mv, foes, allies, rules):
    actor._reacted = False
    anchored = actor.has("Anchored")
    living = [f for f in foes if f.alive]
    has_splinter = actor.has("Splinter")
    # Engine: Anchored suppresses spread. Otherwise Splinter hits every foe.
    spread = has_splinter and not anchored
    if anchored and mv["aoe"]:
        targets = [min(living, key=lambda f: f.hp)] if living else []
    elif (mv["aoe"] and not anchored) or spread:
        targets = list(living)
    else:
        targets = [min(living, key=lambda f: f.hp)] if living else []
    if anchored:
        consume(actor, "Anchored")
    splinter_mult = 1.0
    if has_splinter and not anchored:
        splinter_mult = 0.65 if len(targets) > 1 else 1.15
        consume(actor, "Splinter")
    if splinter_mult != 1.0:
        mv = dict(mv, _splinter_mult=splinter_mult)
    else:
        mv = dict(mv, _splinter_mult=0)
    landed_any = False
    actor._atk_reacted = False
    actor._def_reacted = set()
    for t in targets:
        if not t.alive or not actor.alive:
            continue
        n = mv["hmin"] if mv["hmin"] == mv["hmax"] else rng.randint(mv["hmin"], mv["hmax"])
        cond = 1.0
        if mv["cond"] > 1 and t.debuffs() >= max(1, mv["cond_n"]):
            cond = mv["cond"]
        if rules.get("stages_count_as_debuffs") and mv["cond"] > 1:
            drops = int(t.st["md"] < 0) + int(t.st["rd"] < 0) + int(t.st["spd"] < 0) + int(t.st["ma"] < 0)
            if t.debuffs() + drops >= max(1, mv["cond_n"]):
                cond = mv["cond"]
        if mv["faster"] and actor.espd() > t.espd():
            cond = max(cond, mv["faster"])
        if mv["partner"]:
            buffed = sum(1 for a in allies if a is not actor and a.alive and any(v > 0 for v in a.st.values()))
            cond *= min(mv["cap"], 1 + mv["per"] * buffed)
        if mv["rand"]:
            cond *= rng.choice(mv["rand"])
        once_done = False
        hit_landed = False
        for _ in range(n):
            if not t.alive or not actor.alive:
                break
            cm, _reaction = chem_for(world, actor, mv, t)
            if landed_hit(world, rng, actor, mv, t, allies, cond, cm, rules):
                hit_landed = True
                landed_any = True
                if not mv["once"]:
                    for stat, d, p, me in mv["stages"]:
                        if rng.random() < p:
                            add_stage(actor if me else t, stat, d)
                    once_done = True
                for ally in allies:
                    if ally is actor or not ally.alive or rules.get("inert"):
                        continue
                    if "parallel_passive" in ally.passives and rng.random() < 0.25:
                        add_stage(ally, "Speed", 1, cap=2)
        if hit_landed and mv["once"] and not once_done:
            for stat, d, p, me in mv["stages"]:
                if rng.random() < p:
                    add_stage(actor if me else t, stat, d)
        if hit_landed and t.alive:
            for sid, dur, p, me in mv["statuses"]:
                if rng.random() < p:
                    apply_status(world, actor if me else t, sid, dur, origin="General")
    if landed_any and mv["surcharge"]:
        actor.sur = 1
    if landed_any and mv["drain"] and not mv["drain_allies"]:
        for t in targets:
            if t.alive:
                t.ap = max(0, t.ap - mv["drain"])
                t.drained_this_turn = True
    return landed_any


def apply_stage_list(rng, stages, actor, targets):
    for stat, d, p, me in stages:
        if rng.random() >= p:
            continue
        if me:
            add_stage(actor, stat, d)
        else:
            for t in targets:
                add_stage(t, stat, d)


def note_uplink(actor, allies):
    if "uplink" not in actor.passives:
        return
    for ally in allies:
        if ally is actor or not ally.alive:
            continue
        if id(ally) in actor.uplink_paid:
            continue
        actor.uplink_paid.add(id(ally))
        ally.ap = min(10, ally.ap + 1)


def act(world, rng, actor, mv, allies, foes, rules):
    cost = cost_of(actor, mv)
    if actor.ap < cost:
        return
    actor.ap -= cost
    actor.sur = 0
    actor.actions.append(mv["id"])
    if "streamlined_flow" in actor.passives and not rules.get("inert") and not rules.get("no_stream_def") and actor.hp > 0.70 * actor.maxhp:
        add_stage(actor, "MeleeDef", -1, cap=-6)
    if mv["recharge"]:
        actor.recharge[mv["id"]] = mv["recharge"]
    if any(a.has("Leaked") for a in allies):
        tax = max(1, int(math.floor(actor.maxhp * 0.10)))
        actor.hp -= tax
        if actor.hp <= 0:
            actor.hp, actor.alive = 0, False
            return
    if mv["feint"]:
        actor.dodge = True
        actor.feint_used = True
        return
    if mv["wall"]:
        actor.wall = dict(mv["wall"])
        if mv.get("wall_ap"):
            actor.wall["ap"] = 1
        return
    if mv["gain"]:
        actor.ap = min(world["ap_cap"], actor.ap + mv["gain"])
    if mv["bank"] and not mv.get("hit_then_bank"):
        banked = min(mv["bank"], actor.ap)
        actor.ap -= banked
        actor.banked += banked
        return
    if mv["steal"]:
        foe = min((f for f in foes if f.alive), key=lambda f: f.hp)
        taken = min(mv["steal"], foe.ap)
        foe.ap -= taken
        actor.ap = min(world["ap_cap"], actor.ap + taken)
        foe.drained_this_turn = taken > 0
    if mv["leak"]:
        foe = min((f for f in foes if f.alive), key=lambda f: f.hp)
        foe.pending_drain += 2
    if mv["power"] > 0:
        actor.did_damage = True
        deal(world, rng, actor, mv, foes, allies, rules)
        if mv.get("hit_then_bank"):
            banked = min(mv["bank"], actor.ap)
            if banked:
                actor.ap -= banked
                actor.banked += banked
        return
    if mv["heal"] > 0:
        recipients = [a for a in allies if a.alive] if mv["heal_all"] or mv["targeting"] == "AllAllies" else [actor]
        if mv["targeting"] == "SingleAlly":
            living = [a for a in allies if a.alive]
            recipients = [min(living, key=lambda a: a.hp / a.maxhp)] if living else []
        for a in recipients:
            if a.has("Isolated") and a is not actor:
                continue
            a.hp = min(a.maxhp, a.hp + max(1, int(math.floor(a.maxhp * mv["heal"] / 100))))
    stage_targets = foes if not mv["ally_stages"] else [a for a in allies if a.alive and not (a.has("Isolated") and a is not actor)]
    if mv["foe_all"]:
        stage_targets = [f for f in foes if f.alive]
    apply_stage_list(rng, mv["stages"], actor, stage_targets if not any(me for *_s, _d, _p, me in mv["stages"]) else stage_targets)
    # Self stages already handled by the me flag inside apply_stage_list.
    if mv["ally_stages"]:
        note_uplink(actor, allies)
    for sid, dur, p, me in mv["statuses"]:
        if rng.random() >= p:
            continue
        if mv["ally_stages"] or mv["targeting"] == "AllAllies":
            for a in allies:
                if a.alive:
                    apply_status(world, a, sid, dur, origin="General")
        else:
            who = actor if me or mv["targeting"] == "Self" else min((f for f in foes if f.alive), key=lambda f: f.hp)
            apply_status(world, who, sid, dur, origin="General")
    if mv["util_stage"] or "ChangeStage:" in (mv.get("_util") or ""):
        util = mv.get("_util") or ""
        targets = [f for f in foes if f.alive] if mv["foe_all"] or mv["targeting"] == "AllEnemies" else (
            [min((f for f in foes if f.alive), key=lambda f: f.hp)] if foes else []
        )
        for stat, delta, sign in (("Accuracy", -1, "Accuracy:-1"), ("Evasion", -1, "Evasion:-1"),
                                  ("Evasion", 1, "Evasion:1"), ("MeleeAtk", 1, "MeleeAtk:1")):
            if sign in util and "ChangeStage:" + sign.split(":")[0] in util:
                dest = [actor] if "Self" in util and sign.startswith("Evasion:1") else targets
                for t in dest:
                    add_stage(t, stat, delta)
    if mv["strip"]:
        foe = min((f for f in foes if f.alive), key=lambda f: f.hp)
        kept = []
        for s in foe.statuses:
            if s["origin"] == "General" and (s["debuff"] or s["buff"]):
                revert_owned(foe, s["owned"])
            else:
                kept.append(s)
        foe.statuses = kept
    if "Cleanse:" in (mv.get("_util") or ""):
        who = actor if "Self" in (mv.get("_util") or "") else min(
            [a for a in allies if a.alive] or [actor], key=lambda a: a.hp)
        chance = 0.5 if ":0.5" in (mv.get("_util") or "") or ":50%" in (mv.get("_util") or "") else 1.0
        if rng.random() < chance:
            cleanse_general(who, 1)


def cleanse_general(u, n):
    removed = 0
    while removed < n:
        deb = [s for s in u.statuses if s["debuff"] and s["origin"] == "General" and s["dur"] > 0]
        if not deb:
            return
        deb.sort(key=lambda s: -s["dur"])
        gone = deb[0]
        revert_owned(u, gone["owned"])
        u.statuses.remove(gone)
        removed += 1


def end_turn(world, rng, team, rules):
    for u in team:
        if not u.alive:
            continue
        # Passives before status ticks. Patience, then a General cleanse.
        if "patience_passive" in u.passives and not rules.get("inert"):
            cap = rules.get("patience_cap", 6)
            idle = not u.did_damage
            if not rules.get("patience_idle_only") or idle:
                add_stage(u, "MeleeDef", 1, cap=cap)
            if idle:
                u.hp = min(u.maxhp, u.hp + max(1, int(math.floor(u.maxhp * 0.05))))
        if "status_resistance" in u.passives and not rules.get("inert") and rng.random() < 0.5:
            cleanse_general(u, 1)
        if u.wall:
            u.wall["turns"] -= 1
            if u.wall["turns"] <= 0 or u.wall["hits"] <= 0:
                u.wall = None
        # Kindled burns before other status ticks, then the duration tick.
        for s in list(u.statuses):
            if s["id"] == "Kindled" and s["dur"] > 0:
                u.hp -= max(1, int(math.floor(u.maxhp * 0.06)))
                if u.hp <= 0:
                    u.hp, u.alive = 0, False
        if not u.alive:
            continue
        kept = []
        for s in u.statuses:
            st = world["statuses"].get(s["id"])
            if st:
                if s["id"] == "Rugged":
                    u.hp -= max(1, int(math.floor(u.maxhp * (s["rug"] / 16))))
                    s["rug"] = min(15, s["rug"] + 1)
                elif s["id"] == "FOMO":
                    u.hp -= max(1, int(math.floor(u.maxhp * 0.0625)))
                elif s["id"] == "Drip":
                    u.hp = min(u.maxhp, u.hp + max(1, int(round(u.maxhp * 0.06))))
                elif st["eot"] and s["id"] not in ("Kindled", "Leaked", "Rugged", "FOMO"):
                    u.hp -= max(1, int(math.floor(u.maxhp * st["eot"])))
                if u.hp <= 0:
                    u.hp, u.alive = 0, False
                    break
                if st["eot_ap"]:
                    u.ap = max(0, min(world["ap_cap"], u.ap + st["eot_ap"]))
                s["owned"].extend(apply_owned_stages(u, st["stages"], repeating_only=True))
            s["dur"] -= 1
            if s["dur"] > 0:
                kept.append(s)
            else:
                revert_owned(u, s["owned"])
                if s["id"] == "Firewall":
                    u.firewall = False
        if u.alive:
            u.statuses = kept
        for k in list(u.recharge):
            u.recharge[k] -= 1
            if u.recharge[k] <= 0:
                del u.recharge[k]
        # PROPOSAL hook: AP Reserve keeps the action. Leftover AP banks, it is not the click.
        if rules.get("leftover_bank_ids") and u.spec.get("id") in rules["leftover_bank_ids"] and u.ap > 0:
            banked = min(5, u.ap)
            u.ap -= banked
            u.banked += banked
        u.ledger_used = False
        u.did_damage = False
        u.uplink_paid = set()


def start_turn(world, team):
    for u in team:
        if not u.alive:
            continue
        u.ap = min(world["ap_cap"], u.ap + world["ap_turn"])
        if u.banked:
            u.ap = min(world["ap_cap"], u.ap + u.banked + 1)
            u.banked = 0
        if u.pending_drain:
            u.ap = max(0, u.ap - u.pending_drain)
            u.drained_this_turn = True
            u.pending_drain = 0
        else:
            u.drained_this_turn = False
        if u.has("Firewall"):
            u.firewall = True


def _side_units(spec, kit, passive, copies, partner):
    lead = [Unit(spec, kit, passive) for _ in range(copies)]
    if partner is None or copies < 2 or spec.get("starter"):
        if partner is not None and spec.get("starter") and copies >= 2:
            # One starter per team: the second body is the fixed partner, not a second starter.
            return [lead[0], Unit(partner[0], partner[1], partner[2])]
        return lead
    return lead


def battle(world, spec_a, kit_a, pass_a, spec_b, kit_b, pass_b, seed, copies=2, horizon=16, policy="threat", rules=None, partner=None):
    rules = rules or {}
    world["_rules"] = rules
    rng = random.Random(seed)
    A = _side_units(spec_a, kit_a, pass_a, copies, partner)
    B = _side_units(spec_b, kit_b, pass_b, copies, partner)
    first_ko = None
    denial = {id(u): 0 for u in A + B}
    true_lock = False
    side_acted_before_ko = [False, False]
    for turn in range(1, horizon + 1):
        start_turn(world, A)
        start_turn(world, B)
        live = [u for u in A + B if u.alive]

        def bracket(u):
            foes = [x for x in (B if u in A else A) if x.alive]
            if not foes:
                return 0
            mv = choose(world, u, foes, A if u in A else B, policy)
            return 1 if mv and mv["prio"] else 0

        order = sorted(live, key=lambda u: (-bracket(u), -u.espd(), rng.random()))
        for u in order:
            if not u.alive:
                continue
            foes = [x for x in (B if u in A else A) if x.alive]
            allies = A if u in A else B
            if not foes:
                break
            if u.has("GlitchedMind") and rng.random() < 0.5:
                continue
            mv = choose(world, u, foes, allies, policy)
            if mv is None:
                if u.drained_this_turn or u.ap < 2:
                    denial[id(u)] += 1
                    if denial[id(u)] >= 3 and u.drained_this_turn:
                        true_lock = True
                else:
                    denial[id(u)] = 0
                continue
            denial[id(u)] = 0
            side = 0 if u in A else 1
            team = A if side == 0 else B
            if not any(not x.alive for x in team):
                side_acted_before_ko[side] = True
            act(world, rng, u, mv, allies, foes, rules)
        end_turn(world, rng, A, rules)
        end_turn(world, rng, B, rules)
        if first_ko is None and any(not u.alive for u in A + B):
            first_ko = turn
        if not any(u.alive for u in A) or not any(u.alive for u in B):
            a_alive = any(u.alive for u in A)
            b_alive = any(u.alive for u in B)
            winner = 0 if a_alive and not b_alive else 1 if b_alive and not a_alive else None
            world["_last_tempo"] = tuple(side_acted_before_ko)
            return winner, turn, first_ko or turn, true_lock, A, B
    ha = sum(u.hp for u in A if u.alive)
    hb = sum(u.hp for u in B if u.alive)
    winner = 0 if ha > hb else 1 if hb > ha else None
    world["_last_tempo"] = tuple(side_acted_before_ko)
    return winner, horizon + 1, first_ko or horizon + 1, true_lock, A, B


def prepare(root: Path):
    world = load_extended(root)
    priced, ref = load_pricer(root)
    meta = {}
    for mid, row in world["moves"].items():
        meta[mid] = dict(cat=row["Category"], rarity=row["Rarity"], type=row["BaseType"],
                         ap=int(row["APCost"] or 0), power=int(row["Power"] or 0))
    for pool in world["pools"].values():
        pool["_meta"] = meta
    loadouts = {}
    table = {}
    for sid, pool in world["pools"].items():
        if sid not in world["species"]:
            continue
        compiled = {}
        for mid in pool["members"]:
            row = world["moves"].get(mid)
            if row:
                compiled[mid] = compile_move(row)
        pool["_compiled"] = compiled
        ids = pick_loadout(pool, priced, world["species"][sid])
        spec = world["species"][sid]
        kit, passive = kit_from_ids(world, ids)
        # Passives are the Passive-category ids in the loadout, in pool order.
        passive = [m for m in ids if meta.get(m, {}).get("cat") == "Passive"]
        loadouts[sid] = ids
        table[sid] = (spec, kit, passive)
    return world, priced, ref, loadouts, table, meta


def field_from_cells(ids, cells):
    """cells[(a,b)] is a's win rate, a < b in sorted order."""
    rates = {}
    for sid in ids:
        pts = []
        for other in ids:
            if other == sid:
                continue
            if (sid, other) in cells:
                pts.append(cells[(sid, other)])
            else:
                pts.append(1 - cells[(other, sid)])
        rates[sid] = sum(pts) / len(pts) if pts else 0.0
    return rates


def cluster_ci(cell_rates, trials, z=1.96):
    k = len(cell_rates)
    if not k:
        return 0.0, 0.0, 0.0
    mean = sum(cell_rates) / k
    var = sum(p * (1 - p) / trials for p in cell_rates)
    se = math.sqrt(var) / k
    return mean, max(0.0, mean - z * se), min(1.0, mean + z * se)


def play_pair(world, table, a, b, trials, seed, copies, policy, rules_a=None, rules_b=None, kit_override=None):
    sa, ka, pa = table[a]
    sb, kb, pb = table[b]
    if kit_override and a in kit_override:
        ka, pa = kit_override[a]
    if kit_override and b in kit_override:
        kb, pb = kit_override[b]
    rules_a = rules_a or {}
    rules_b = rules_b or {}
    # Rules are global to the battle in this sim (patience cap and so on).
    # A species-specific rule is carried by cloning that species' spec/passives
    # before the call. Here both sides share `rules` when only one side changes
    # a global knob; callers that need one side pass kit_override instead.
    rules = dict(rules_a)
    rules.update(rules_b)
    aw = 0.0
    kos, ends, locks = [], [], 0
    mix_a, mix_b = defaultdict(int), defaultdict(int)
    for t in range(trials):
        w, end, ko, lock, A, B = battle(
            world, sa, ka, pa, sb, kb, pb, seed + t, copies=copies, policy=policy, rules=rules,
        )
        aw += (w == 0) + 0.5 * (w is None)
        kos.append(ko)
        ends.append(end)
        locks += int(bool(lock))
        for u in A:
            for mid in u.actions:
                mix_a[mid] += 1
        for u in B:
            for mid in u.actions:
                mix_b[mid] += 1
    return aw / trials, kos, ends, locks, mix_a, mix_b


def round_robin(world, table, trials, seed, copies=2, policy="threat", rules=None):
    ids = sorted(table)
    cells = {}
    ko = {s: [] for s in ids}
    end = {s: [] for s in ids}
    locks = {s: 0 for s in ids}
    mix = {s: defaultdict(int) for s in ids}
    n = 0
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            rate, kos, ends, lock_n, amix, bmix = play_pair(
                world, table, a, b, trials, seed + n * 100003, copies, policy, rules, rules,
            )
            n += 1
            cells[(a, b)] = rate
            ko[a].extend(kos)
            ko[b].extend(kos)
            end[a].extend(ends)
            end[b].extend(ends)
            locks[a] += lock_n
            locks[b] += lock_n
            for k, v in amix.items():
                mix[a][k] += v
            for k, v in bmix.items():
                mix[b][k] += v
    rates = field_from_cells(ids, cells)
    cis = {}
    for sid in ids:
        pts = []
        for other in ids:
            if other == sid:
                continue
            pts.append(cells[(sid, other)] if (sid, other) in cells else 1 - cells[(other, sid)])
        cis[sid] = cluster_ci(pts, trials)
    return dict(ids=ids, rates=rates, cells=cells, ko=ko, end=end, locks=locks, mix=mix, cis=cis, trials=trials)


def cell_rates(ids, cells, sid):
    out = []
    for other in ids:
        if other == sid:
            continue
        out.append(cells[(sid, other)] if (sid, other) in cells else 1 - cells[(other, sid)])
    return out


def resim_species(world, table, ids, sid, trials, seed, copies, policy, mutate):
    """Replay sid vs the field. mutate(spec, kit, passives) -> (spec, kit, passives, rules)."""
    rates = {}
    # Seed pairs the same way as round_robin: pairing index over sorted pairs.
    pair_seed = {}
    n = 0
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            pair_seed[(a, b)] = seed + n * 100003
            n += 1
    for other in ids:
        if other == sid:
            continue
        a, b = (sid, other) if sid < other else (other, sid)
        base = pair_seed[(a, b)]
        spec, kit, passive = table[sid]
        spec, kit, passive, rules = mutate(spec, kit, passive)
        o_spec, o_kit, o_pass = table[other]
        if sid < other:
            rate, *_rest = play_pair(world, {sid: (spec, kit, passive), other: (o_spec, o_kit, o_pass)},
                                     sid, other, trials, base, copies, policy, rules, {})
        else:
            # play_pair returns the first id's rate. Put sid first by a local table order trick:
            # call battle directly so sid is side A.
            aw = 0.0
            for t in range(trials):
                w, *_rest = battle(world, spec, kit, passive, o_spec, o_kit, o_pass, base + t,
                                   copies=copies, policy=policy, rules=rules)
                aw += (w == 0) + 0.5 * (w is None)
            rate = aw / trials
        rates[other] = rate
    return rates


def median_stats(table):
    keys = ["hp", "ma", "md", "ra", "rd", "spd"]
    out = {}
    for k in keys:
        vals = sorted(spec[k] for spec, _k, _p in table.values())
        out[k] = int(round(statistics.median(vals)))
    return out


def median_generic(world, table, meta, priced):
    powers = []
    for _sid, (_spec, kit, _p) in table.items():
        for mv in kit:
            if mv["power"] > 0 and mv["ap"] == 2:
                powers.append(mv["power"])
    if not powers:
        powers = [40]
    return int(round(statistics.median(powers)))


def ablate(world, table, ids, trials, seed, policy, med_stats, generic_power):
    """Each factor swapped, one species at a time, same pair seeds as the robin."""
    factors = {}
    for sid in ids:
        factors[sid] = {}

        def stats_mut(spec, kit, passive, sid=sid):
            spec = dict(spec)
            for k, v in med_stats.items():
                spec[k] = v
            spec["types"] = [spec["type"]] + ([spec["sec"]] if spec.get("sec") else [])
            return spec, kit, passive, {}

        def passive_mut(spec, kit, passive):
            return spec, kit, passive, {"inert": True}

        def typing_mut(spec, kit, passive):
            spec = dict(spec, neutral=True)
            return spec, kit, passive, {}

        def pool_mut(spec, kit, passive, sid=sid):
            # Same slot count, species type, no riders. Passives stay.
            n = max(1, len(kit))
            melee = spec["ma"] >= spec["ra"]
            generic = dict(
                id="generic", name="Generic", cat="DamagingMelee" if melee else "DamagingRanged",
                type=TYPES[spec["type"]], rarity="Common", power=generic_power, ap=2, acc=0.95,
                hmin=1, hmax=1, recharge=0, melee=melee, aoe=False, prio=False, stages=[], once=False,
                statuses=[], cond=1, cond_n=0, faster=0, partner=False, per=0, cap=1, rand=[],
                drain=0, drain_allies=False, gain=0, surcharge=False, wall=None, heal=0, cleanse=False,
                feint=False, passive=False, util_stage=False, _util="", targeting="SingleEnemy",
                trigger="", once_battle=False, steal=0, bank=0, strip=False, leak=False,
                heal_all=False, ally_stages=False, foe_all=False, discount=0, discount_hp=1.1,
                self_def_delta=0, parallel=None, uplink=False, wall_ap=0,
            )
            return spec, [generic for _ in range(n)], passive, {}

        for name, fn in (("stats", stats_mut), ("passive", passive_mut), ("typing", typing_mut), ("pool", pool_mut)):
            vs = resim_species(world, table, ids, sid, trials, seed, 2, policy, fn)
            factors[sid][name] = sum(vs.values()) / len(vs)
    return factors


def kit_value(ids, priced):
    act_dv = act_ap = pas_dv = 0.0
    parts = []
    for mid in ids:
        p = priced.get(mid)
        if not p:
            parts.append(dict(id=mid, eff=None, dv=None, ap=None))
            continue
        parts.append(dict(id=mid, eff=p["eff"], dv=p["dv"], ap=p["ap"], per_ap=p["per_ap"]))
        if p["ap"] and p["ap"] > 0 and p["cat"] != "Passive":
            act_dv += p["dv"]
            act_ap += p["ap"]
        if p["cat"] == "Passive":
            pas_dv += p["dv"]
    per = None if act_ap <= 0 else act_dv / act_ap
    # Passive value folded into the same per-AP unit by dividing by the loadout's active AP.
    kit = None if per is None else per + (pas_dv / act_ap)
    return dict(per_ap=per, passive_dv=pas_dv, kit=kit, parts=parts, active_ap=act_ap, active_dv=act_dv)


def type_record(world):
    """How many defender types each attacker type beats, from the matrix cells."""
    beats = defaultdict(set)
    for (a, d), _cell in world["cells"].items():
        beats[a].add(d)
    return {TYPES[i]: sorted(TYPES[d] for d in ds) for i, ds in beats.items() if i}


def pool_rule(species, pool_ids, meta, flagship):
    """The learn-pool band. Returns a list of failure strings."""
    sid = species["id"]
    if sid in ("ghost", "cofi_lootwak"):
        return []
    fails = []
    if flagship not in pool_ids:
        fails.append("signature missing")
        return fails
    sig_r = RARITY.index(meta[flagship]["rarity"])
    above = 0
    for mid in pool_ids:
        if mid == flagship:
            continue
        r = RARITY.index(meta[mid]["rarity"])
        if r >= sig_r:
            fails.append(f"{mid} not below signature")
        if species["starter"]:
            continue
        if r > species["rarity_i"]:
            above += 1
            if r != species["rarity_i"] + 1:
                fails.append(f"{mid} more than one step above body")
    if not species["starter"]:
        if len(pool_ids) != 5:
            fails.append(f"wild pool size {len(pool_ids)}")
        if above > 1:
            fails.append("more than one move above the body")
    return fails


def legal_swaps(species, pool, meta, priced, off_types, moves):
    """Damaging, on-type or typeless swaps for the weakest non-signature active."""
    members = list(pool["members"])
    flagship = pool["flagship"]
    initial = set(pool["initial"])
    body = species["rarity_i"]
    sig_r = RARITY.index(meta[flagship]["rarity"]) if flagship in meta else 5
    primary = TYPES[species["type"]]
    allowed_types = {primary, "None"} | set(off_types)
    replaceable = [m for m in members if m != flagship and m not in initial and str(meta.get(m, {}).get("cat", "")).startswith("Damaging")]
    if not replaceable:
        replaceable = [m for m in members if m != flagship and m not in initial and meta.get(m, {}).get("cat") != "Passive"]
    if not replaceable:
        return []

    def eff(mid):
        p = priced.get(mid) or {}
        return p["eff"] if p.get("eff") is not None else -1e9

    victim = min(replaceable, key=lambda m: (eff(m), m))
    out = []
    for mid, row in moves.items():
        if mid in members or mid not in meta:
            continue
        if "BOSS_ONLY" in (row.get("Tags") or ""):
            continue
        if not str(row["Category"]).startswith("Damaging"):
            continue
        if row["BaseType"] not in allowed_types:
            continue
        if int(row["Power"] or 0) <= 0:
            continue
        r = RARITY.index(row["Rarity"])
        if r >= sig_r:
            continue
        if not species["starter"] and r > body + 1:
            continue
        trial = [m for m in members if m != victim] + [mid]
        if pool_rule(species, trial, meta, flagship):
            continue
        if not any(meta[m]["rarity"] == "Common" and str(meta[m]["cat"]).startswith("Damaging") for m in trial if m in meta):
            continue
        gain = eff(mid) - eff(victim)
        if gain <= 0.5:
            continue
        out.append(dict(out_id=victim, in_id=mid, gain=gain, eff=eff(mid), rarity=row["Rarity"],
                        type=row["BaseType"], ap=int(row["APCost"] or 0), power=int(row["Power"] or 0)))
    out.sort(key=lambda d: (-d["gain"], d["in_id"]))
    return out[:5]


def run(root, trials=48, seed=20261028, ablation_trials=None, do_legacy=True):
    root = Path(root)
    ablation_trials = ablation_trials or trials
    world, priced, ref, loadouts, table, meta = prepare(root)
    ids = sorted(table)
    print(f"species {len(ids)} ref {ref:.2f} trials {trials}", flush=True)
    main = round_robin(world, table, trials, seed, copies=2, policy="threat")
    print("main done", flush=True)
    one = round_robin(world, table, trials, seed + 17, copies=1, policy="threat")
    print("1v1 done", flush=True)
    old_policy = round_robin(world, table, max(16, trials // 3), seed, copies=2, policy="legacy")
    print("old policy done", flush=True)
    med = median_stats(table)
    generic = median_generic(world, table, meta, priced)
    abl = ablate(world, table, ids, ablation_trials, seed, "threat", med, generic)
    print("ablation done", flush=True)

    def hopoch_mut(cap=None, idle=False, drop_sr=False, hodl=None, no_patience=False):
        def mut(spec, kit, passive):
            rules = {}
            kit = list(kit)
            passive = list(passive)
            if cap is not None:
                rules["patience_cap"] = cap
            if idle:
                rules["patience_idle_only"] = True
            if no_patience:
                passive = [p for p in passive if p != "patience_passive"]
            if drop_sr:
                passive = [p for p in passive if p != "status_resistance"]
                if "baseline_striker" not in [m["id"] for m in kit]:
                    row = world["moves"].get("baseline_striker")
                    if row:
                        kit = list(kit) + [compile_move(row)]
            if hodl is not None:
                kit = []
                for mv in table["hopoch"][1]:
                    mv = dict(mv)
                    if mv["id"] == "yield_spike":
                        mv["statuses"] = [("HODLed", hodl, 1.0, True)]
                    kit.append(mv)
            return spec, kit, passive, rules
        return mut

    hopoch_variants = {}
    for name, fn in (
        ("cap2", hopoch_mut(cap=2)),
        ("cap3", hopoch_mut(cap=3)),
        ("idle", hopoch_mut(idle=True)),
        ("no_patience", hopoch_mut(no_patience=True)),
        ("no_sr", hopoch_mut(drop_sr=True)),
        ("hodl3", hopoch_mut(hodl=3)),
    ):
        vs = resim_species(world, table, ids, "hopoch", trials, seed, 2, "threat", fn)
        hopoch_variants[name] = sum(vs.values()) / len(vs)
        print(f"hopoch {name} {hopoch_variants[name]:.3f}", flush=True)

    def swap_kit(out_id, in_id):
        def mut(spec, kit, passive):
            kit = [compile_move(world["moves"][in_id]) if mv["id"] == out_id else mv for mv in kit]
            return spec, kit, passive, {}
        return mut

    probes = {}
    probe_specs = {
        "balloom_refined": ("balloom", swap_kit("volatile_shot", "refined_striker")),
        "deghoul_refined": ("deghoul", swap_kit("volatile_shot", "refined_striker")),
        "forkrook_refined": ("forkrook", swap_kit("baseline_shot", "refined_striker")),
        "humpacked_no_def": ("humpacked", lambda spec, kit, passive: (spec, kit, passive, {"no_stream_def": True})),
        "humpacked_ma": ("humpacked", lambda spec, kit, passive: (
            dict(spec, ma=spec["ma"] + 16, md=spec["md"] - 16), kit, passive, {})),
        "balloom_md": ("balloom", lambda spec, kit, passive: (
            dict(spec, md=spec["md"] + 12, hp=spec["hp"] - 12), kit, passive, {})),
        "rattlestake_no_bank": ("rattlestake", lambda spec, kit, passive: (
            spec, [mv for mv in kit if mv["id"] != "ap_reserve"] or kit, passive, {})),
    }
    for name, (sid, fn) in probe_specs.items():
        vs = resim_species(world, table, ids, sid, trials, seed, 2, "threat", fn)
        probes[name] = sum(vs.values()) / len(vs)
        print(f"probe {name} {probes[name]:.3f}", flush=True)

    # Kreechank: count Def drops as the debuff Bug Payoff is waiting on. Note only.
    kree = resim_species(
        world, table, ids, "kreechank", trials, seed, 2, "threat",
        lambda spec, kit, passive: (spec, kit, passive, {"stages_count_as_debuffs": True}),
    )

    legacy = None
    if do_legacy:
        base_world = P.load_world(root)
        legacy = P.round_robin(base_world, base_world["moves"], base_world["pools"], trials=40, seed=seed)
        print("legacy", " ".join(f"{k}:{v:.3f}" for k, v in sorted(legacy["rates"].items(), key=lambda kv: -kv[1])[:6]), flush=True)

    roster = []
    swaps = {}
    for sid in ids:
        spec = world["species"][sid]
        pool = world["pools"][sid]
        kv = kit_value(loadouts[sid], priced)
        fails = pool_rule(spec, pool["members"], meta, pool["flagship"])
        off = [m for m in (pool.get("off") if False else []) ]
        roster.append(dict(
            id=sid, name=spec["name"], rarity=RARITY[spec["rarity_i"]], rarity_i=spec["rarity_i"],
            starter=spec["starter"], role=spec["role"],
            type=TYPES[spec["type"]], sec=TYPES[spec["sec"]],
            hp=spec["hp"], ma=spec["ma"], md=spec["md"], ra=spec["ra"], rd=spec["rd"], spd=spec["spd"],
            net=spec["hp"] + spec["ma"] + spec["md"] + spec["ra"] + spec["rd"] + spec["spd"],
            file=spec["file"], hp_line=spec["hp_line"],
            flagship=pool["flagship"], initial=pool["initial"], pool=pool["members"],
            exclusive=[m for m in pool["members"] if m not in (pool.get("learn") or pool["members"])],
            loadout=loadouts[sid], passives=table[sid][2],
            kit=kv, pool_fails=fails,
        ))
    # off-type from the csv is already on the pool dict as... load_world doesn't keep OffTypeMoves.
    # Re-read.
    off_map = {}
    for row in P.read_csv(root / "Docs/Specs/Combat/Data/SpeciesMovePools.csv"):
        off_map[row["SpeciesId"]] = [m for m in (row.get("OffTypeMoves") or "").split("|") if m]
        # exclusive column
    for rec in roster:
        rec["off_type"] = off_map.get(rec["id"], [])
        pool = world["pools"][rec["id"]]
        swaps[rec["id"]] = legal_swaps(world["species"][rec["id"]], pool, meta, priced, rec["off_type"], world["moves"])

    beats = type_record(world)
    result = dict(
        seed=seed, trials=trials, ablation_trials=ablation_trials, ref=ref,
        generic_power=generic, median_stats=med,
        roster=roster, rates=main["rates"], cis={k: v for k, v in main["cis"].items()},
        cells={f"{a}|{b}": v for (a, b), v in main["cells"].items()},
        ko={s: int(statistics.median(v)) if v else None for s, v in main["ko"].items()},
        end={s: int(statistics.median(v)) if v else None for s, v in main["end"].items()},
        locks=main["locks"],
        mix={s: dict(v) for s, v in main["mix"].items()},
        rates_1v1=one["rates"], cis_1v1={k: list(v) for k, v in one["cis"].items()},
        rates_old_policy=old_policy["rates"],
        ablation=abl,
        hopoch_variants=hopoch_variants,
        probes=probes,
        kreechank_stage_debuff=sum(kree.values()) / len(kree),
        legacy={k: v for k, v in (legacy["rates"].items() if legacy else [])},
        swaps=swaps,
        beats=beats,
        divergences=divergence_lines(root),
    )
    # JSON-friendly cis
    result["cis"] = {k: list(v) for k, v in result["cis"].items()}
    return result


def divergence_lines(root: Path):
    root = Path(root)
    cites = {
        "wall_hits": find_line(root / "Assets/Scripts/Combat/Runtime/Engine/UtilityEffectExecutor.cs", r"hitsRemaining = 1"),
        "wall_import": find_line(root / "Assets/Scripts/Combat/Editor/Importers/Combat2DataImporter.cs", r"effect.hitBudget = 1"),
        "patience_heal": find_line(root / "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", r"ApplyPatienceHeal"),
        "kindling_dur": find_line(root / "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", r'ApplyStatus\(target, StatusId.Kindled, 1'),
        "cleanse_general": find_line(root / "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs", r"status.origin != StatusOrigin.General"),
        "stab_off": find_line(root / "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset", r"enableStab: 0"),
        "resolve_type": find_line(root / "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs", r"public static ChainlingType ResolveAttackType"),
        "streamlined": find_line(root / "Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs", r"MoveAPDiscountWhileHPAbove"),
        "slots4": find_line(root / "Assets/Scripts/Combat/Tests/MoveLoadoutSlotRulesTests.cs", r"ResolveMaxMoveSlots\(0\)"),
    }
    return cites


def main():
    root = Path(sys.argv[1])
    trials = int(sys.argv[2]) if len(sys.argv) > 2 else 48
    quick = "--quick" in sys.argv
    if quick:
        trials = min(trials, 4)
    result = run(root, trials=trials, do_legacy=not quick, ablation_trials=4 if quick else None)
    out = Path("/tmp/species_balance_v1_results.json")
    # kit parts contain non-json-friendly? eff can be None. default=str
    out.write_text(json.dumps(result, indent=1, default=str))
    print("WROTE", out)
    print("--- 2v2 threat policy ---")
    for sid, rate in sorted(result["rates"].items(), key=lambda kv: -kv[1]):
        lo, hi = result["cis"][sid][1], result["cis"][sid][2]
        print(f"{sid:16} {rate:.3f}  [{lo:.3f},{hi:.3f}]  loadout={result['roster'][[r['id'] for r in result['roster']].index(sid)]['loadout']}")


if __name__ == "__main__":
    main()
