#!/usr/bin/env python3
"""Bounded 2v2 tempo sim for the rarity-v2 projected meta.

Mirrors the snapshot engine where it changes the result, and does not edit the snapshot.
Diverges from round19/tempo_2v2_sim.py on purpose:
  - chemistry: a forward matrix cell is x1.2, a reverse cell is x0.8 (the old sim treated every cell as advantage)
  - Ember Wall: melee-only, 50% of one hit, 1 AP drain, priority, recharge 1 (the old sim used 3 full absorbs)
  - priority hits do not consume a wall
  - one action per Chainling per turn; +2 AP at turn start, cap 10, start 0
  - STAB stays off (CombatResolverConfig enableStab 0)
  - typeless moves take the attacker's primary type for chemistry, matching DamageCalculator.ResolveAttackType
  - no bench, no modifiers; each team is two copies of one species

Usage: python3 projected_meta_2v2_sim.py SNAPSHOT [trials]
"""
import csv, random, re, sys
from collections import defaultdict
from pathlib import Path

TYPES = ["None", "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked", "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme"]
STAT_KEYS = {"MeleeAtk": "ma", "MeleeDef": "md", "RangedAtk": "ra", "RangedDef": "rd", "Speed": "spd", "Accuracy": "acc", "Evasion": "eva"}


def smult(s):
    return (2 + s) / 2 if s >= 0 else 2 / (2 - s)


def read_csv(path):
    lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")]
    return list(csv.DictReader(lines))


def load_world(root: Path):
    root = Path(root)
    moves = {r["MoveId"]: r for r in read_csv(root / "Docs/Specs/Combat/Data/Moves.csv")}
    statuses = {}
    for r in read_csv(root / "Docs/Specs/Combat/Data/Statuses.csv"):
        statuses[r["StatusId"]] = dict(
            dur=int(r["Duration"] or 0),
            debuff=r["IsDebuff"] == "true",
            buff=r["IsBuff"] == "true",
            eot=float(r["EoTDamagePercent"] or 0),
            eot_ap=int(r["EoTAPChange"] or 0),
            stages=r["StageEffects"] or "",
        )
    species = {}
    for p in (root / "Assets/Data/Combat/ChainlingSpecies").glob("*.asset"):
        t = p.read_text(encoding="utf-8", errors="replace")
        g = lambda k: (re.search(rf"(?m)^  {k}:\s*(.*)$", t) or [None, ""])[1].strip()
        if not g("speciesId") or int(g("baseMaxHP") or 0) <= 0:
            continue
        species[g("speciesId")] = dict(
            type=int(g("primaryType") or 0), rarity=int(g("rarity") or 0),
            hp=int(g("baseMaxHP")), ma=int(g("baseMeleeAtk")), md=int(g("baseMeleeDef")),
            ra=int(g("baseRangedAtk")), rd=int(g("baseRangedDef")), spd=int(g("baseSpeed")),
        )
    matrix = set()
    chem_text = (root / "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset").read_text(encoding="utf-8", errors="replace")
    for m in re.finditer(r"attackerType: (\d+)\s+defenderType: (\d+)", chem_text):
        matrix.add((int(m.group(1)), int(m.group(2))))
    cfg = (root / "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset").read_text(encoding="utf-8")
    def cf(k, d):
        mm = re.search(rf"(?m)^  {k}:\s*([-\d.]+)", cfg)
        return float(mm.group(1)) if mm else d
    pools = {}
    for r in read_csv(root / "Docs/Specs/Combat/Data/SpeciesMovePools.csv"):
        members = [m for m in (r["LearnableMoves"] + "|" + r["ExclusiveMoves"]).split("|") if m]
        pools[r["SpeciesId"]] = dict(
            members=members, flagship=r["FlagshipMove"], initial=[m for m in (r["InitialMoves"] or "").split("|") if m],
        )
    return dict(moves=moves, statuses=statuses, species=species, matrix=matrix, pools=pools,
                ap_turn=int(cf("apPerTurn", 2)), ap_cap=int(cf("apCap", 10)),
                rmin=cf("randomRollMin", 0.85), rmax=cf("randomRollMax", 1.0),
                crit_p=cf("critChanceDefault", 0.0625), crit_m=cf("critMultiplierDefault", 1.5),
                adv=cf("chemistryAdvantageFactor", 1.2), dis=cf("chemistryDisadvantageFactor", 0.8))


def parse_stages(raw):
    out = []
    for part in filter(None, (raw or "").split("|")):
        b = part.split(":")
        if len(b) < 3:
            continue
        try:
            out.append((b[0], int(b[1]), float(b[2]), len(b) > 3 and b[3].lower() == "true"))
        except ValueError:
            continue
    return out


def parse_statuses(raw):
    out = []
    for part in filter(None, (raw or "").split("|")):
        b = part.split(":")
        if not b or not b[0]:
            continue
        try:
            dur = int(b[1]) if len(b) > 1 and b[1] else 2
            chance = float(b[2]) if len(b) > 2 and b[2] else 1.0
        except ValueError:
            dur, chance = 2, 1.0
        self_ = len(b) > 3 and b[3].lower() == "self"
        out.append((b[0], dur, chance, self_))
    return out


def compile_move(row):
    tags = set(filter(None, (row.get("Tags") or "").split("|")))
    util = row.get("UtilityEffects") or ""
    wall = None
    wm = re.search(r"BlockWindow:(\d+)%:(Melee|Ranged|Any):(\d+):(\S+)", util)
    if wm:
        drain = 1 if "WallHitRetaliation:1" in util or "wall_ember" in util else 0
        wall = dict(mag=int(wm.group(1)) / 100, contact=wm.group(2).lower(), hits=int(wm.group(3)), drain=drain)
    cond = 1.0
    cond_n = 0
    raw_c = row.get("ConditionalDamageConditions") or ""
    if "DebuffCountAtLeast" in raw_c:
        try:
            cond = float(row.get("ConditionalDamageMultiplier") or 1)
        except ValueError:
            cond = 1
        m = re.search(r"DebuffCountAtLeast:(\d+)", raw_c)
        cond_n = int(m.group(1)) if m else 1
    faster = "SpeedHigherThanOther" in raw_c
    try:
        faster_m = float(row.get("ConditionalDamageMultiplier") or 1) if faster else 1
    except ValueError:
        faster_m = 1
    scale = row.get("ConditionalDamageScalingCondition") or ""
    try:
        per = float(row.get("ConditionalDamageBonusPerCount") or 0)
        cap = float(row.get("ConditionalDamageMaxMultiplier") or 1)
    except ValueError:
        per, cap = 0.0, 1.0
    rand = []
    for part in filter(None, (row.get("RandomDamageMultipliers") or "").split("|")):
        try:
            rand.append(float(part))
        except ValueError:
            pass
    return dict(
        id=row["MoveId"], name=row["DisplayName"], cat=row["Category"], type=row["BaseType"],
        rarity=row["Rarity"], power=int(row["Power"] or 0), ap=int(row["APCost"] or 0),
        acc=(int(row["Accuracy"] or 0) or 100) / 100,
        hmin=int(row["HitMin"] or 1), hmax=int(row["HitMax"] or 1),
        recharge=int(row["RechargeTurns"] or 0),
        melee=row["Category"] == "DamagingMelee",
        aoe=row["Targeting"] == "AllEnemies",
        prio="PRIO" in tags or "PRIOR" in tags,
        stages=parse_stages(row.get("StageChanges") or ""),
        once=(row.get("MoveEffectsOncePerTarget") or "").lower() == "true",
        statuses=parse_statuses(row.get("StatusEffects") or ""),
        cond=cond, cond_n=cond_n, faster=faster_m if faster else 0,
        partner="BuffedPartnerCountAtLeast" in scale, per=per, cap=cap, rand=rand,
        drain=1 if "DrainAP:1:" in util else (10 if "DrainAP:10:" in util else 0),
        drain_allies="AllAllies" in util and "DrainAP" in util,
        gain=int(m.group(1)) if (m := re.search(r"GainAP:(\d+)", util)) else 0,
        surcharge="NextMoveAPSurcharge" in util,
        wall=wall, heal=float(row.get("HealPercentMaxHP") or 0) if row["Category"] == "Support" else 0,
        cleanse="Cleanse:" in util and row["Category"] == "Passive",
        feint=row["MoveId"] == "fox_feint",
        passive=row["Category"] == "Passive",
        util_stage="ChangeStage:" in util,
    )


def apply_overrides(moves, overrides):
    out = {k: dict(v) for k, v in moves.items()}
    for mid, chg in (overrides or {}).items():
        if mid in out:
            out[mid].update(chg)
    return out


def chem_mult(world, atk_type_name, def_type_idx):
    if atk_type_name in ("", "None"):
        return 1.0
    ai = TYPES.index(atk_type_name) if atk_type_name in TYPES else 0
    if ai == 0:
        return 1.0
    if (ai, def_type_idx) in world["matrix"]:
        return world["adv"]
    if (def_type_idx, ai) in world["matrix"]:
        return world["dis"]
    return 1.0


def resolved_type(move, attacker_type_idx):
    if move["type"] not in ("", "None"):
        return move["type"]
    return TYPES[attacker_type_idx]


class U:
    def __init__(self, sid, spec, kit, passive_ids):
        self.sid, self.spec, self.kit = sid, spec, kit
        self.passives = passive_ids
        self.maxhp = spec["hp"]
        self.reset()

    def reset(self):
        self.hp = self.maxhp
        self.ap = 0
        self.alive = True
        self.st = dict(ma=0, md=0, ra=0, rd=0, spd=0, acc=0, eva=0)
        self.statuses = []  # [id, turns, debuff, buff, owned-stage pairs]
        self.wall = None
        self.recharge = {}
        self.sur = 0
        self.feint = "fox_feint" in self.passives or any(m["feint"] for m in self.kit)
        self.feint_used = False
        self.dodge = False
        self.ledger_used = False
        self.drained_this_turn = False
        self.denied = 0

    def has(self, sid):
        return any(s[0] == sid and s[1] > 0 for s in self.statuses)

    def debuffs(self):
        return sum(1 for s in self.statuses if s[2] and s[1] > 0)

    def espd(self):
        return self.spec["spd"] * smult(self.st["spd"])


def add_stage(u, stat, d):
    if stat not in STAT_KEYS:
        return
    key = STAT_KEYS[stat]
    if d > 0 and u.has("CipherLocked"):
        return
    u.st[key] = max(-6, min(6, u.st[key] + d))


def apply_owned(u, stages_raw, repeating_only=False):
    applied = []
    for part in filter(None, (stages_raw or "").split("|")):
        b = part.split(":")
        if len(b) < 2:
            continue
        repeating = len(b) > 2 and b[2] == "false"
        if repeating_only != repeating:
            continue
        try:
            delta = int(b[1])
        except ValueError:
            continue
        add_stage(u, b[0], delta)
        applied.append((b[0], delta))
    return applied


def apply_status(world, u, sid, dur):
    st = world["statuses"].get(sid)
    if st is None:
        return
    for s in u.statuses:
        if s[0] == sid:
            s[1] = max(s[1], dur)
            return
    owned = apply_owned(u, st["stages"], repeating_only=False)
    u.statuses.append([sid, dur, st["debuff"], st["buff"], owned])


def expected_score(world, actor, mv, foes):
    if mv["passive"]:
        return -1
    foe = foes[0]
    if mv["power"] > 0:
        hits = (mv["hmin"] + mv["hmax"]) / 2
        cond = mv["cond"] if mv["cond"] > 1 and foe.debuffs() >= mv["cond_n"] else 1
        if mv["faster"] and actor.espd() > foe.espd():
            cond = max(cond, mv["faster"])
        tname = resolved_type(mv, actor.spec["type"])
        cm = chem_mult(world, tname, foe.spec["type"])
        return mv["power"] * hits * mv["acc"] * cond * cm
    score = 0
    if mv["drain"]:
        score += 14
    if mv["gain"]:
        score += 12 * mv["gain"]
    if mv["statuses"] or mv["stages"] or mv["util_stage"]:
        score += 16 if foe.debuffs() < 2 else 6
    if mv["wall"] and actor.wall is None:
        score += 18
    if mv["feint"] and not actor.feint_used:
        score += 20
    if mv["heal"] and any(x.alive and x.hp < 0.6 * x.maxhp for x in ()):
        score += 10
    return score


def choose(world, actor, foes, allies):
    affordable = []
    bankable = []
    for mv in actor.kit:
        if mv["passive"] or mv["feint"] and actor.feint_used:
            continue
        if actor.recharge.get(mv["id"], 0) > 0:
            continue
        cost = mv["ap"] + actor.sur
        sc = expected_score(world, actor, mv, foes)
        if sc < 0:
            continue
        if actor.ap >= cost:
            affordable.append((sc, mv))
        elif actor.ap + world["ap_turn"] >= cost and cost > actor.ap:
            bankable.append((sc, mv))
    if not affordable and not bankable:
        return None
    best = max(affordable, default=(0, None), key=lambda x: x[0])
    if bankable:
        top = max(bankable, key=lambda x: x[0])
        if best[1] is None or top[0] > best[0] * 1.25:
            return None
    return best[1]


def deal(world, rng, actor, mv, foes, allies):
    targets = [f for f in foes if f.alive] if mv["aoe"] else [min((f for f in foes if f.alive), key=lambda f: f.hp)]
    landed_any = False
    for t in targets:
        if not t.alive:
            continue
        n = mv["hmin"] if mv["hmin"] == mv["hmax"] else rng.randint(mv["hmin"], mv["hmax"])
        tname = resolved_type(mv, actor.spec["type"])
        cm = chem_mult(world, tname, t.spec["type"])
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
            if rng.random() > mv["acc"] * smult(actor.st["acc"]) / smult(t.st["eva"]):
                continue
            if t.dodge:
                t.dodge = False
                actor.hp -= max(1, int(actor.maxhp * 0.10))
                if actor.hp <= 0:
                    actor.hp, actor.alive = 0, False
                return
            atk = (actor.spec["ma"] if mv["melee"] else actor.spec["ra"]) * smult(actor.st["ma"] if mv["melee"] else actor.st["ra"])
            dfn = (t.spec["md"] if mv["melee"] else t.spec["rd"]) * smult(t.st["md"] if mv["melee"] else t.st["rd"])
            dmg = (mv["power"] * (atk / max(1, dfn)) * (world["rmin"] + (world["rmax"] - world["rmin"]) * rng.random()) + 1) * cm * cond
            if rng.random() < world["crit_p"]:
                dmg *= world["crit_m"]
            if "immutable_ledger" in t.passives and not t.ledger_used:
                dmg *= 0.80
                t.ledger_used = True
                t.ap = min(world["ap_cap"], t.ap + 1)
            if t.wall and not mv["prio"]:
                contact = "melee" if mv["melee"] else "ranged"
                w = t.wall
                if w["contact"] in ("any", contact) and w["hits"] > 0:
                    dmg *= (1 - w["mag"])
                    w["hits"] -= 1
                    if w["drain"]:
                        actor.ap = max(0, actor.ap - w["drain"])
                        actor.drained_this_turn = True
                    if w["hits"] <= 0:
                        t.wall = None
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
            if "kindling" in actor.passives and not t.has("Kindled"):
                apply_status(world, t, "Kindled", 2)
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
    if mv["drain_allies"]:
        for a in foes:
            pass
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
    # utility stages / statuses onto the lowest-hp foe or self
    target = min((f for f in foes if f.alive), key=lambda f: f.hp) if foes else None
    for stat, d, p, me in mv["stages"]:
        if rng.random() < p:
            add_stage(actor if me else target, stat, d)
    for sid, dur, p, me in mv["statuses"]:
        if rng.random() < p:
            apply_status(world, actor if me else target, sid, dur)
    if mv["util_stage"] and target is not None:
        # gas_cloud style ChangeStage on every foe
        for f in foes:
            if not f.alive:
                continue
            if "Accuracy:-1" in (mv.get("_util") or ""):
                add_stage(f, "Accuracy", -1)
            if "Evasion:-1" in (mv.get("_util") or ""):
                add_stage(f, "Evasion", -1)


def end_turn(world, rng, team):
    for u in team:
        if not u.alive:
            continue
        if "status_resistance" in u.passives and u.statuses and rng.random() < 0.5:
            deb = [s for s in u.statuses if s[2]]
            if deb:
                deb.sort(key=lambda s: -s[1])
                gone = deb[0]
                for stat, delta in gone[4]:
                    add_stage(u, stat, -delta)
                u.statuses.remove(gone)
        if "patience_passive" in u.passives:
            add_stage(u, "MeleeDef", 1)
        if u.has("Kindled"):
            u.hp -= max(1, int(u.maxhp * 0.06))
            if u.hp <= 0:
                u.hp, u.alive = 0, False
                continue
        # repeating owned stages, then the duration tick; an expiring status reverts every stage it applied
        kept = []
        for s in u.statuses:
            st = world["statuses"].get(s[0])
            if st:
                s[4].extend(apply_owned(u, st["stages"], repeating_only=True))
                if st["eot_ap"]:
                    u.ap = max(0, min(world["ap_cap"], u.ap + st["eot_ap"]))
            s[1] -= 1
            if s[1] > 0:
                kept.append(s)
            else:
                for stat, delta in s[4]:
                    add_stage(u, stat, -delta)
        u.statuses = kept
        for k in list(u.recharge):
            u.recharge[k] -= 1
            if u.recharge[k] <= 0:
                del u.recharge[k]
        u.ledger_used = False


def battle(world, spec_a, kit_a, pass_a, spec_b, kit_b, pass_b, seed, horizon=18):
    rng = random.Random(seed)
    A = [U(spec_a["id"], spec_a, kit_a, pass_a), U(spec_a["id"], spec_a, kit_a, pass_a)]
    B = [U(spec_b["id"], spec_b, kit_b, pass_b), U(spec_b["id"], spec_b, kit_b, pass_b)]
    A[1].spec = dict(spec_a, spd=spec_a["spd"])
    first_ko = None
    denial_run = {id(u): 0 for u in A + B}
    true_lock = False
    for turn in range(1, horizon + 1):
        live = [u for u in A + B if u.alive]
        for u in live:
            u.ap = min(world["ap_cap"], u.ap + world["ap_turn"])
            u.drained_this_turn = False
        def bracket(u):
            foes = [x for x in (B if u in A else A) if x.alive]
            if not foes:
                return 0
            mv = choose(world, u, foes, A if u in A else B)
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
            mv = choose(world, u, foes, allies)
            if mv is None:
                if u.drained_this_turn or u.ap < 2:
                    denial_run[id(u)] += 1
                    if denial_run[id(u)] >= 3 and u.drained_this_turn:
                        true_lock = True
                else:
                    denial_run[id(u)] = 0
                continue
            denial_run[id(u)] = 0
            act(world, rng, u, mv, allies, foes)
        end_turn(world, rng, A)
        end_turn(world, rng, B)
        if first_ko is None and any(not u.alive for u in A + B):
            first_ko = turn
        if not any(u.alive for u in A) or not any(u.alive for u in B):
            a_alive = any(u.alive for u in A)
            b_alive = any(u.alive for u in B)
            winner = 0 if a_alive and not b_alive else 1 if b_alive and not a_alive else None
            return winner, turn, first_ko or turn, true_lock
    ha = sum(u.hp for u in A if u.alive)
    hb = sum(u.hp for u in B if u.alive)
    winner = 0 if ha > hb else 1 if hb > ha else None
    return winner, horizon + 1, first_ko or horizon + 1, true_lock


def kit_for(world, moves, pool):
    compiled = []
    for mid in pool["members"]:
        row = moves.get(mid)
        if not row:
            continue
        mv = compile_move(row)
        mv["_util"] = row.get("UtilityEffects") or ""
        compiled.append(mv)
    passives = [m["id"] for m in compiled if m["passive"] or m["id"] in ("kindling", "patience_passive", "immutable_ledger", "status_resistance", "fox_feint")]
    # fox feint is a utility, not a passive category; keep it in the kit
    active = [m for m in compiled if m["cat"] != "Passive"]
    return active, passives


def species_table(world, moves, pools):
    out = {}
    for sid, pool in pools.items():
        if sid not in world["species"]:
            continue
        spec = dict(world["species"][sid], id=sid)
        kit, passive = kit_for(world, moves, pool)
        out[sid] = (spec, kit, passive)
    return out


def round_robin(world, moves, pools, trials=60, seed=20261028):
    table = species_table(world, moves, pools)
    ids = sorted(table)
    wins = {s: 0.0 for s in ids}
    games = {s: 0 for s in ids}
    ko_turns = {s: [] for s in ids}
    end_turns = {s: [] for s in ids}
    locks = {s: 0 for s in ids}
    matchups = {}
    n = 0
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            sa, ka, pa = table[a]
            sb, kb, pb = table[b]
            aw = bw = 0.0
            for t in range(trials):
                w, end, ko, lock = battle(world, sa, ka, pa, sb, kb, pb, seed + n * 100003 + t)
                n += 1
                aw += (w == 0) + 0.5 * (w is None)
                bw += (w == 1) + 0.5 * (w is None)
                ko_turns[a].append(ko)
                ko_turns[b].append(ko)
                end_turns[a].append(end)
                end_turns[b].append(end)
                if lock:
                    locks[a if w == 0 else b if w == 1 else a] += 1
            wins[a] += aw
            wins[b] += bw
            games[a] += trials
            games[b] += trials
            matchups[(a, b)] = aw / trials
    rates = {s: wins[s] / games[s] for s in ids}
    return dict(rates=rates, ko=ko_turns, end=end_turns, locks=locks, games=games, matchups=matchups, trials=trials)


def duel(world, spec_a, kit_a, pass_a, spec_b, kit_b, pass_b, trials, seed):
    wins = 0.0
    kos = []
    for t in range(trials):
        w, end, ko, lock = battle(world, spec_a, kit_a, pass_a, spec_b, kit_b, pass_b, seed + t)
        wins += (w == 0) + 0.5 * (w is None)
        kos.append(ko)
    return wins / trials, kos


if __name__ == "__main__":
    root = Path(sys.argv[1])
    trials = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    w = load_world(root)
    res = round_robin(w, w["moves"], w["pools"], trials=trials)
    for s, r in sorted(res["rates"].items(), key=lambda kv: -kv[1]):
        print(f"{s:12} {r:.3f}")
