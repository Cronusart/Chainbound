#!/usr/bin/env python3
"""Chainbound rarity-vs-power audit, round V2 "trim the low tiers" (2026-10-27). Read-only.

Companion to Docs/Combat/Design/RARITY_POWER_AUDIT_V2.md. Every number in that doc comes from here.
Everything this script calls a proposal is a PROPOSAL: not approved, not implemented. It edits nothing.

Run:  python Docs/Combat/Design/rarity_power_v2_check.py [repo_root] [--tables]
Default repo root is three folders up from this file. Writes nothing (no __pycache__, no files).
Reuses the pricing model in Docs/Combat/Design/rarity_fit_check.py with the V1 extensions (uptime credit,
tempo factor, All-In team-cost override), restated in section D so this file stands alone. V1's lift set is
read from rarity_power_audit_check.py (PROPOSALS dict, parsed with ast, never executed) when present.
Adds an exact KO DP (section F1) and a small seeded 2v2 duel engine (section F2).
Checks named F-* pin a FINDING. If one fails after a data change, the change landed and the doc is out of date.
"""
import sys
sys.dont_write_bytecode = True
import ast, csv, hashlib, math, random, re, statistics
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
SHOW_TABLES = '--tables' in sys.argv
HERE = Path(__file__).resolve().parent
ROOT = Path(ARGS[0]).resolve() if ARGS else Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'Docs/Combat/Design'))
import rarity_fit_check as R  # noqa: E402

PASS, FAIL, SKIP = [], [], []
def check(cid, ok, detail=''):
    (PASS if ok else FAIL).append(cid)
    print(f"{'PASS' if ok else 'FAIL'}  {cid}  {detail}")
def skip(cid, why):
    SKIP.append(cid); print(f"SKIP  {cid}  {why}")
def norm_text(p):
    return Path(p).read_bytes().decode('utf-8-sig', errors='replace').replace('\r', '')
def h16(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]

TIERS = ['Common', 'Uncommon', 'Rare', 'Epic', 'Legendary', 'Mythic']
P = lambda rel: ROOT / rel
MOVES_CSV = P('Docs/Specs/Combat/Data/Moves.csv')
POOLS_CSV = P('Docs/Specs/Combat/Data/SpeciesMovePools.csv')
STAT_CSV = P('Docs/Specs/Combat/Data/Statuses.csv')
SPECIES_DIR = P('Assets/Data/Combat/ChainlingSpecies')
PROG_ASSET = P('Assets/Data/Combat/Config/ProgressionConfig_Default.asset')
RESOLVER = P('Assets/Scripts/Combat/Runtime/Services/ChainlingProgression/ChainlingProgressionPoolResolver.cs')
COMBAT_RES = P('Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs')

# ================================================================ A. inputs
print('== A. Inputs')
for p in (MOVES_CSV, POOLS_CSV, PROG_ASSET, RESOLVER, COMBAT_RES):
    print(f'   {p.relative_to(ROOT)}  sha256/16 {h16(norm_text(p))}')
moves, _, _ = R.read_csv(MOVES_CSV)
BY = {r['MoveId']: r for r in moves}
st_rows, _, _ = R.read_csv(STAT_CSV)
ST = {r['StatusId']: r for r in st_rows}
pools = [p for p in csv.DictReader(open(POOLS_CSV, encoding='utf-8-sig')) if p['SpeciesId'] and not p['SpeciesId'].startswith('#')]
check('A01-inputs', len(pools) == 18 and 'all_in' in BY, f'{len(moves)} moves, {len(pools)} species pool rows')
cres = norm_text(COMBAT_RES)
check('A02-one-action-per-active-slot', 'Each team provides one action per active slot.' in cres,
      'CombatResolver: one action per Chainling per turn, so a 4-AP move costs a turn of no action plus the cast')
spec = norm_text(P('Docs/Specs/Combat/COMBAT_Resolution.txt'))
check('A03-ap-plus-2-cap-10', 'Baseline AP gain: +2 per turn at Start of Turn.' in spec and 'HARD CAP: 10 AP' in spec)
V1_PATH = next((p for p in (HERE / 'rarity_power_audit_check.py', ROOT / 'Docs/Combat/Design/rarity_power_audit_check.py',
                            Path('/workspace/balance/rarity_v1/rarity_power_audit_check.py')) if p.exists()), None)
V1 = {}
if V1_PATH:
    for n in ast.walk(ast.parse(norm_text(V1_PATH))):
        if isinstance(n, ast.Assign) and any(getattr(t, 'id', None) == 'PROPOSALS' for t in n.targets):
            V1 = {k: v[0] for k, v in ast.literal_eval(n.value).items()}
check('A04-v1-lift-set-read', len(V1) == 31 and V1.get('all_in') == {'Power': '120'}, f'{len(V1)} V1 proposals from {V1_PATH.name if V1_PATH else None}')

# ================================================================ B. Balloom and All-In
print('\n== B. Balloom, All-In availability')
SIGS = {p['SpeciesId']: p['FlagshipMove'].strip() for p in pools}
def pool_ids(p):
    out = []
    for k in ('LearnableMoves', 'ExclusiveMoves'):
        for m in (p.get(k) or '').split('|'):
            if m and m not in out: out.append(m)
    return out
POOL = {p['SpeciesId']: pool_ids(p) for p in pools}
in_pool = [p['SpeciesId'] for p in pools if 'all_in' in '|'.join(v or '' for v in p.values())]
check('B01-all_in-in-no-species-pool', not in_pool, f'{in_pool}')
SPR = {}
for f in sorted(SPECIES_DIR.glob('*.asset')):
    t = norm_text(f)
    sid = re.search(r'^  speciesId: (\S+)', t, re.M); rr = re.search(r'^  rarity: (\d)', t, re.M)
    if sid and rr: SPR[sid.group(1)] = int(rr.group(1))
common_mythic = sorted(s for s, m in SIGS.items() if SPR.get(s) == 0 and BY[m]['Rarity'] == 'Mythic')
check('F-B02-no-common-body-has-a-mythic-signature', common_mythic == [],
      f'{common_mythic}: RV2-D7/D8 move Balloom and Kreechank to Epic signatures')
common_sig_tiers = {s: BY[m]['Rarity'] for s, m in SIGS.items() if SPR.get(s) == 0}
print('   Common-body signatures: ' + ', '.join(f'{s}={t}' for s, t in sorted(common_sig_tiers.items())))
check('F-B03-kreechank-starts-with-baseline-striker', 'baseline_striker' in (next(p for p in pools if p['SpeciesId'] == 'kreechank')['InitialMoves']),
      'RV2-D8 initial move is baseline_striker')
check('F-B04-balloom-stale-flagship-note-removed', 'Flagship All-In' not in norm_text(SPECIES_DIR / 'Balloom.asset'), 'designNotes refreshed')
gas_alt = sorted(m for m, r in BY.items() if r['BaseType'] == 'Gas' and r['Rarity'] in ('Epic', 'Legendary') and not R.is_boss(r)
                 and m not in SIGS.values())
check('B05-gas-cloud-is-now-the-signature', gas_alt == ['combustive_shift'], f'{gas_alt}; gas_cloud is excluded because RV2-D7 made it the signature')

# ================================================================ C. All-In 98 vs 100 (exact KO DP)
print('\n== C. All-In power 98 vs 100 vs V1 120')
RMIN, RMAX, CP, CM, HP = 0.85, 1.0, 0.0625, 1.5, 124
def hit_dist(power, mult=1.0, steps=21):  # neutral 60 Atk vs 60 Def, no chemistry, no STAB (Meme has no chemistry)
    d = {}
    for i in range(steps):
        u = RMIN + (RMAX - RMIN) * i / (steps - 1)
        base = (power * u + 1.0) * mult
        for dmg, p in ((max(1, math.floor(base)), (1 - CP) / steps), (max(1, math.floor(base * CM)), CP / steps)):
            d[dmg] = d.get(dmg, 0) + p
    return d
def cast_dist(power, hmin=1, hmax=1, acc=95, mult=1.0):
    hd, a, out = hit_dist(power, mult), acc / 100, {}
    ns = range(hmin, hmax + 1)
    for n in ns:
        if hmax <= 1:
            dist = {0: 1 - a}
            for k, v in hd.items(): dist[k] = dist.get(k, 0) + a * v
        else:
            dist = {0: 1.0}
            for _ in range(n):
                nd = {}
                for s, p in dist.items():
                    nd[s] = nd.get(s, 0) + p * (1 - a)
                    for k, v in hd.items(): nd[s + k] = nd.get(s + k, 0) + p * a * v
                dist = nd
        for k, v in dist.items(): out[k] = out.get(k, 0) + v / len(ns)
    return out
def p_ko_by(dist, hp=HP, casts=6):
    cur, res = {0: 1.0}, []
    for _ in range(casts):
        nd = {}
        for s, p in cur.items():
            for k, v in dist.items():
                t = min(hp, s + k); nd[t] = nd.get(t, 0) + p * v
        cur = nd; res.append(cur.get(hp, 0))
    return res
def exp_casts(dist, hp=HP, maxc=14):
    r, e, prev = p_ko_by(dist, hp, maxc), 0, 0
    for i, p in enumerate(r): e += (i + 1) * (p - prev); prev = p
    return e + (maxc + 1) * (1 - prev)
def row_casts(row):
    return exp_casts(cast_dist(int(row['Power']), int(row['HitMin'] or 1), int(row['HitMax'] or 1), int(row['Accuracy'] or 100) or 100))
AI = {pw: (p_ko_by(cast_dist(pw), casts=2), sum(k * v for k, v in cast_dist(pw).items())) for pw in (98, 100, 120)}
for pw, (pk, mean) in AI.items():
    print(f'   power {pw}: mean {mean:.1f}  P(1HKO) {pk[0]:.3f}  P(2HKO) {pk[1]:.3f}')
check('C01-all_in-live-100', BY['all_in']['Power'] == '100' and BY['all_in']['APCost'] == '4')
check('F-C02-98-to-100-crosses-no-breakpoint', abs(AI[98][0][0] - AI[100][0][0]) < 0.002 and abs(AI[98][0][1] - AI[100][0][1]) < 0.01,
      f'1HKO {AI[98][0][0]:.3f}->{AI[100][0][0]:.3f}, 2HKO {AI[98][0][1]:.3f}->{AI[100][0][1]:.3f}, mean +{AI[100][1] - AI[98][1]:.1f}')
SPHP = {}
for f in sorted(SPECIES_DIR.glob('*.asset')):
    m = re.search(r'^  baseMaxHP: (\d+)', norm_text(f), re.M)
    if m and int(m.group(1)) > 0: SPHP[f.stem] = int(m.group(1))
GRID = sorted(set(SPHP.values()))
def d2(pa, pb):
    return max((abs(p_ko_by(cast_dist(pa), hp, 2)[1] - p_ko_by(cast_dist(pb), hp, 2)[1]), hp) for hp in GRID)
d100, d120 = d2(98, 100), d2(98, 120)
check('F-C03-100-vs-98-on-every-playable-hp', d100[0] < 0.10, f'largest 2HKO change 98->100 is {d100[0]:.3f} at HP {d100[1]}')
d1 = lambda pa, pb: max((p_ko_by(cast_dist(pb), hp, 1)[0] - p_ko_by(cast_dist(pa), hp, 1)[0], hp) for hp in GRID)
o100, o120 = d1(98, 100), d1(98, 120)
check('F-C04-100-adds-no-1HKO-but-120-would', o100[0] < 0.01 and o120[0] > 0.5,
      f'1HKO gain 98->100 {o100[0]:.3f}; 98->120 {o120[0]:.3f} at HP {o120[1]} (V1 lift; Cronus rejected 120)')


# ================================================================ D. pricing core (V1 model, restated) + V2 ladder rule
print('\n== D. Pricing core')
SIGSET = set(SIGS.values())
def candy_ok(r):
    t = R.tags_of(r)
    return not R.is_boss(r) and 'NO_CANDY' not in t and r['MoveId'] not in SIGSET
UPTIME = {  # PROPOSED modelling assumptions for a neutral 2v2 board
    ('HPBelowPercent', '30'): 0.25, ('HPBelowPercent', '40'): 0.30, ('HPBelowPercent', '50'): 0.40,
    ('DebuffCountAtLeast', '1'): 0.50, ('DebuffCountAtLeast', '2'): 0.25, ('APAtMost', '0'): 0.20,
    ('SpeedHigherThanOther', '0'): 0.50, ('StageHigherThanOtherStage', '0'): 0.30, ('NoBuffs', '0'): 0.60}
SCALE_COUNT = {'BuffedPartnerCountAtLeast': 0.5, 'StatusCountAtLeast': 1.0}
def ckey(tok):
    b = tok.split(':')
    return (b[1], b[2]) if len(b) > 2 else ((b[1] if len(b) > 1 else tok), '0')
def upt(tok, scale):
    return min(1.0, UPTIME.get(ckey(tok), 0.0) * scale)
id_hits = {}
for rel in R.RUNTIME_REL:
    for k, v in R.find_all_quoted(ROOT / rel, set(BY)).items():
        id_hits.setdefault(k, v)
REF = 47.64  # Fixed V2 pricing reference; landing the low-tier trims must not move the model's yardstick.
M = R.Model(REF / 2, REF, 124, 0.0625, 1.5, 0.85, 1.0, ST, speed_frac=0.25)
check('D01-reference-hit', abs(REF - 47.64) < 0.05, f'ref 2-AP single hit = {REF:.2f} damage, 1 AP = {REF / 2:.2f}')

def tempo(row):
    ap = int(row['APCost'] or 0)
    f = 0.80 if ap >= 5 else 0.90 if ap >= 3 else 1.0
    return f * (1.05 if 'PRIOR' in R.tags_of(row) else 1.0)

def price(row, scale=1.0, ally_ap=2.0):
    p = R.price_row(row, M, id_hits)
    dmg, rider, ap = p['dmg'], p['rider'], p['ap']
    notes, cond = [], 0.0
    toks = [t for t in (row.get('ResolveConditions') or '').split('|') if t]
    if toks and (row.get('ResolveConditionalPolicy') or '') != 'AlwaysApply' and ckey(toks[0]) in UPTIME:
        open_row = dict(row, ResolveConditions='', ActiveConditionType='None')
        r_open = R.price_row(open_row, M, id_hits)['rider']
        u = upt(toks[0], scale)
        rider = r_open * u
        notes.append(f'gated rider {ckey(toks[0])[0]}@{u:.0%}')
    if row['Category'] in R.DAMAGING and dmg > 0:
        base = R.neutral_damage_mult(row)
        ct = [t for t in (row.get('ConditionalDamageConditions') or '').split('|') if t]
        try: cm = float(row.get('ConditionalDamageMultiplier') or 1)
        except ValueError: cm = 1.0
        if ct and cm > 1 and base < cm:
            u = upt(ct[0], scale); cond += dmg / base * (cm - base) * u; notes.append(f'x{cm:g} @{u:.0%}')
        sc = (row.get('ConditionalDamageScalingCondition') or '').strip()
        try: bpc = float(row.get('ConditionalDamageBonusPerCount') or 0)
        except ValueError: bpc = 0.0
        if sc and bpc:
            n = SCALE_COUNT.get(sc.split(':')[1], 0) * scale
            cap = float(row.get('ConditionalDamageMaxMultiplier') or 9)
            add = min(cap - 1, bpc * n) - max(0.0, base - 1)
            if add > 0: cond += dmg / base * add; notes.append(f'+{bpc:g}/count n={n:g}')
    if row['MoveId'] == 'all_in':
        rider, ap = 0.0, 4 + ally_ap
        notes = [f'team AP 4+{ally_ap:g} (ally drain is a cost)']
    dv = dmg + rider + cond
    tf = tempo(row)
    return dict(id=row['MoveId'], tier=row['Rarity'], type=row['BaseType'], cat=row['Category'], ap=ap,
                apc=int(row['APCost'] or 0), power=int(row['Power'] or 0), dmg=dmg, rider=rider, cond=cond, dv=dv,
                per_ap=dv / ap if ap > 0 else None, eff=dv / ap * tf if ap > 0 else None, tempo=tf,
                shape=R.shape_of(row), burst=dmg + cond, notes=p['notes'] + notes,
                pool=sorted(pp['SpeciesId'] for pp in pools if row['MoveId'] in '|'.join(v or '' for k, v in pp.items() if k != 'SpeciesId').split('|')),
                sig=row['MoveId'] in SIGSET, candy=candy_ok(row))

def is_hit(o):
    return o['cat'] in R.DAMAGING and o['dmg'] > 0 and o['eff'] is not None
def table(rows_by_id=None, scale=1.0):
    src = [dict(BY[k], **rows_by_id[k]) if rows_by_id and k in rows_by_id else BY[k] for k in BY]
    return [price(r, scale) for r in src if not R.is_boss(r)]
def medians(tab, typed=True):
    return {t: statistics.median([o['eff'] for o in tab if is_hit(o) and o['tier'] == t and (o['type'] != 'None') == typed])
            if any(is_hit(o) and o['tier'] == t and (o['type'] != 'None') == typed for o in tab) else None for t in TIERS}
# Reconstruct the audited pre-landing snapshot for historical before/V1/V2 comparisons. The live CSV is V2.
PRE_V2_ROWS = {
    'pickaxe_flurry': {'Power': '14', 'ResolveUtilityTiming': 'AfterEachConfirmedHit'},
    'frost_shards': {'Power': '12', 'MoveEffectsOncePerTarget': ''},
    'zipped_strikes': {'Power': '18', 'MoveEffectsOncePerTarget': '', 'StageChanges': 'Speed:1:0.25:true'},
    'stone_barrage': {'Power': '14', 'MoveEffectsOncePerTarget': ''},
    'compression_burst': {'Power': '20'},
    'refined_volley': {'Power': '22'},
    'baseline_barrage': {'APCost': '2'},
    'civet_beam': {'StageChanges': 'Speed:-1:1.0:false'},
    'refined_striker': {'Power': '42'},
    'ore_strike': {'Power': '52'},
    'stake_strike': {'Power': '52'},
    'partition_shot': {'Power': '52'},
    'solid_strike': {'Power': '52'},
    'frost_shot': {'Power': '52'},
    'scorch_shot': {'Power': '52', 'StageChanges': 'MeleeDef:-1:0.25:false'},
    'seam_cut': {'ConditionalDamageMultiplier': '1.25'},
    'phantom_hack': {'StageChanges': 'MeleeDef:-1:1.0:false|Speed:-1:1.0:false'},
}
PRE_D2_ROWS = {
    'hammer_sync': {'APCost': '4'},
    'cryo_ray': {'APCost': '4'},
    'rapid_strike': {'Power': '26'},
    'lean_hit': {'Power': '26'},
}
PRE_D4_ROWS = {'all_in': {'Power': '98'}}
PRE_D6_ROWS = {
    'extraction_hit': {'Category': 'Passive', 'Targeting': 'Self', 'ContactType': 'None', 'Power': '0', 'APCost': '0', 'Accuracy': '0', 'Tags': 'PAS|TRIG', 'UtilityEffects': '', 'ResolveUtilityTiming': ''},
    'script_loop': {'Category': 'StatusUtility', 'Targeting': 'SingleEnemy', 'ContactType': 'None', 'Power': '0', 'APCost': '1', 'Accuracy': '0', 'Tags': 'UTIL', 'ConditionalDamageMultiplier': '', 'ConditionalDamageConditions': '', 'ConditionalDamageRequireAll': '', 'ConditionalDamageMaxMultiplier': ''},
    'status_resistance': {'Category': 'Passive', 'Targeting': 'Self', 'ContactType': 'None', 'Power': '0', 'APCost': '0', 'Accuracy': '0', 'Tags': 'PAS', 'TriggerCondition': 'None', 'UtilityEffects': ''},
    'viral_surge': {'Category': 'StatusUtility', 'Targeting': 'Self', 'ContactType': 'None', 'Power': '0', 'APCost': '1', 'Accuracy': '0', 'Tags': 'UTIL|APMAN', 'UtilityEffects': '', 'ResolveUtilityTiming': ''},
    'wildcard_swap': {'Category': 'StatusUtility', 'Targeting': 'SingleEnemy', 'ContactType': 'None', 'Power': '0', 'APCost': '2', 'Accuracy': '0', 'Tags': 'UTIL', 'StageChanges': '', 'MoveEffectsOncePerTarget': ''},
}
PRE_SE_ROWS = {
    'multi_thread_shot': {'Power': '12'},
    'yield_spike': {'StatusEffects': ''},
    'crash_routine': {'StatusEffects': ''},
    'deflation_mark': {'StageChanges': 'MeleeAtk:-1:1.0:false'},
    'majority_pressure': {'BaseType': 'Mined', 'StatusEffects': 'FiftyOnePercentAttacked:1:1.0:'},
    'sear_field': {'StatusEffects': 'SearField:1:1.0:'},
}
PRE_AUDIT_ROWS = dict(PRE_V2_ROWS, **PRE_D2_ROWS, **PRE_D4_ROWS, **PRE_D6_ROWS, **PRE_SE_ROWS)
BASE = table(PRE_AUDIT_ROWS)
PB = {o['id']: o for o in BASE}
MED = medians(BASE)
MEDT = medians(BASE, typed=False)
print('   typed hit median eff/AP: ' + ', '.join(f'{t} {MED[t]:.1f}' for t in TIERS))
check('D02-all_in-priced-as-team-cost', PB['all_in']['rider'] == 0 and PB['all_in']['ap'] == 6, f"eff {PB['all_in']['eff']:.1f}, burst {PB['all_in']['burst']:.1f}")
check('D03-all_in-biggest-single-action-burst', PB['all_in']['burst'] == max(o['burst'] for o in BASE if is_hit(o) and o['shape'] == 'single'),
      f"{PB['all_in']['burst']:.1f} dmg = {PB['all_in']['burst'] / 124:.0%} of median HP 124")
check('F-D04-curve-flat-common-to-uncommon', abs(MED['Uncommon'] - MED['Common']) / MED['Common'] < 0.03, f"{MED['Common']:.1f} -> {MED['Uncommon']:.1f}")
check('F-D05-biggest-step-is-uncommon-to-rare', max(range(1, 6), key=lambda i: MED[TIERS[i]] - MED[TIERS[i - 1]]) == 2)
check('F-D06-legendary-median-below-epic-and-rare', MED['Legendary'] < MED['Epic'] and MED['Legendary'] < MED['Rare'], f"R {MED['Rare']:.1f} E {MED['Epic']:.1f} L {MED['Legendary']:.1f}")
check('F-D07-mythic-median-below-epic', MED['Mythic'] < MED['Epic'], f"M {MED['Mythic']:.1f}")
for sc in (0.0, 2.0):
    Ts = table(PRE_AUDIT_ROWS, scale=sc); Ms = medians(Ts)
    check(f'D08-headline-holds-at-uptime-x{sc:g}', Ms['Legendary'] < Ms['Epic'] and Ms['Mythic'] < Ms['Epic'] and Ms['Rare'] - Ms['Uncommon'] > Ms['Epic'] - Ms['Rare'],
          ', '.join(f'{t[0]} {Ms[t]:.1f}' for t in TIERS))
check('D09-typeless-rare-below-typed-common', MEDT['Rare'] < MED['Common'], f"typeless Rare {MEDT['Rare']:.1f} vs typed Common {MED['Common']:.1f}")

# PROPOSED target bands: centres in tempo-adjusted EV per AP for damaging moves; band edges at the midpoints.
CENTRE = {'Common': 16.5, 'Uncommon': 20.0, 'Rare': 24.0, 'Epic': 27.0, 'Legendary': 29.5, 'Mythic': 32.0}
def band(t, typed=True):
    i = TIERS.index(t)
    if not typed:  # typeless tier t sits on the typed band two steps down; Common/Uncommon typeless below Common typed
        if i >= 2: return band(TIERS[i - 2])
        return (11.5, 15.5) if i == 0 else (13.5, 17.5)
    c = [CENTRE[x] for x in TIERS]
    lo = (c[i - 1] + c[i]) / 2 if i else 13.0
    hi = (c[i] + c[i + 1]) / 2 if i < 5 else 35.0
    return (lo, hi)
check('D10-bands-monotone-non-overlapping', all(band(TIERS[i])[1] <= band(TIERS[i + 1])[0] + 1e-9 for i in range(5)))
def flag(o):
    lo, hi = band(o['tier'], o['type'] != 'None')
    if o['eff'] > hi * 1.03: return 'OVER'
    if o['eff'] > hi: return 'edge+'
    if o['eff'] < lo * 0.97: return 'UNDER'
    if o['eff'] < lo: return 'edge-'
    return 'in'
FLAGS = {o['id']: flag(o) for o in BASE if is_hit(o)}
def rivals(o):  # a lower-tier hit landing in or above a higher tier's typed band
    i = TIERS.index(o['tier'])
    return [TIERS[j] for j in range(i + 1, 6) if o['eff'] >= band(TIERS[j])[0]]
RIV = {o['id']: rivals(o) for o in BASE if is_hit(o) and rivals(o) and o['type'] != 'None'}
RIV.update({o['id']: [f'typeless-{t}' for t in TIERS[TIERS.index(o['tier']) + 1:] if o['eff'] >= band(t, False)[0]]
            for o in BASE if is_hit(o) and o['type'] == 'None' and any(o['eff'] >= band(t, False)[0] for t in TIERS[TIERS.index(o['tier']) + 1:])})

# ================================================================ E. V2 trim set vs V1 lift set
print('\n== E. V2 trim set (PROPOSED) vs V1 lift set')
V2 = {  # move: (row changes, why). High tiers keep their power; only phantom_hack (Epic outlier) loses rider value.
 'pickaxe_flurry': ({'Power': '12', 'ResolveUtilityTiming': 'AfterMoveComplete'}, 'Atk +1 once per use, not per hit; 14 -> 12'),
 'frost_shards': ({'Power': '11', 'MoveEffectsOncePerTarget': 'true'}, '12 -> 11; Speed -1 rolls once per target, not per shard'),
 'zipped_strikes': ({'Power': '17', 'MoveEffectsOncePerTarget': 'true', 'StageChanges': 'Speed:1:0.2:true'}, '18 -> 17; self Speed +1 25% -> 20%, once per use'),
 'stone_barrage': ({'Power': '13', 'MoveEffectsOncePerTarget': 'true'}, '14 -> 13; Speed -1 once per target'),
 'compression_burst': ({'Power': '18'}, '20 -> 18'),
 'refined_volley': ({'Power': '18'}, 'typeless Common 22 -> 18'),
 'baseline_barrage': ({'APCost': '3'}, 'typeless Uncommon AP 2 -> 3 (same as refined_barrage; power 7 at 2 AP would beat refined_barrage)'),
 'civet_beam': ({'StageChanges': 'Speed:-1:0.75:false'}, 'AoE Speed -1 100% -> 75% (Cofi only, NO_CANDY)'),
 'refined_striker': ({'Power': '40'}, 'typeless Uncommon 42 -> 40'),
 'ore_strike': ({'Power': '47'}, '52 -> 47 (Kodiax signature and initial move)'),
 'stake_strike': ({'Power': '47'}, '52 -> 47'),
 'partition_shot': ({'Power': '47'}, '52 -> 47'),
 'solid_strike': ({'Power': '46'}, '52 -> 46 (keeps Speed -1 25%)'),
 'frost_shot': ({'Power': '46'}, '52 -> 46 (keeps Speed -1 25%)'),
 'scorch_shot': ({'Power': '46', 'StageChanges': 'MeleeDef:-1:0.1:false'}, '52 -> 46; Def -1 25% -> 10%'),
 'seam_cut': ({'ConditionalDamageMultiplier': '1.15'}, 'power 46 kept (power 43-45 loses 3HKO); x1.25 when faster -> x1.15'),
 'phantom_hack': ({'StageChanges': 'MeleeDef:-1:0.5:false'}, 'power 52 kept; drop Speed -1, Def -1 100% -> 50% (NoBuffs gate kept)'),
}
V2ROWS = {k: v[0] for k, v in V2.items()}
for k, (chg, why) in V2.items():
    check(f'E00-target-exists-{k}', k in BY and all(c in BY[k] for c in chg), why)
POST_TRIM_PRE_D6 = dict(PRE_D2_ROWS, **PRE_D6_ROWS, **PRE_SE_ROWS)
TB, T1, T2 = BASE, table(dict(PRE_AUDIT_ROWS, **V1)), table(POST_TRIM_PRE_D6)
P1, P2 = {o['id']: o for o in T1}, {o['id']: o for o in T2}
M1, M2 = medians(T1), medians(T2)
def typed_hits(tab, t, min_ap=1):
    return sorted(o['eff'] for o in tab if is_hit(o) and o['tier'] == t and o['type'] != 'None' and o['apc'] >= min_ap)
def spread(tab, t):
    v = typed_hits(tab, t)
    q = statistics.quantiles(v, n=4) if len(v) >= 4 else [v[0], statistics.median(v), v[-1]]
    return v[0], q[0], q[2], v[-1]
def overlap(tab, med):  # lower-tier typed hits at or above the NEXT tier's median
    return {TIERS[i]: [o['id'] for o in tab if is_hit(o) and o['type'] != 'None' and o['tier'] == TIERS[i] and o['eff'] >= med[TIERS[i + 1]]] for i in range(5)}
OV = {n: overlap(tab, med) for n, tab, med in (('before', TB, MED), ('V1', T1, M1), ('V2', T2, M2))}
print('   tier       median before/V1/V2     IQR before | V1 | V2                         overlaps (>= next median) before/V1/V2')
for t in TIERS:
    sb, s1, s2 = spread(TB, t), spread(T1, t), spread(T2, t)
    print(f'   {t:10s} {MED[t]:5.1f} {M1[t]:5.1f} {M2[t]:5.1f}   {sb[1]:4.1f}-{sb[2]:4.1f} | {s1[1]:4.1f}-{s1[2]:4.1f} | {s2[1]:4.1f}-{s2[2]:4.1f}'
          f'   {len(OV["before"].get(t, [])) if t != "Mythic" else "-"}/{len(OV["V1"].get(t, [])) if t != "Mythic" else "-"}/{len(OV["V2"].get(t, [])) if t != "Mythic" else "-"}')
check('E01-v2-keeps-high-tier-medians', all(abs(M2[t] - MED[t]) < 0.05 for t in ('Legendary', 'Mythic')) and abs(M2['Epic'] - MED['Epic']) < 0.6,
      f"E {MED['Epic']:.1f}->{M2['Epic']:.1f}, L {M2['Legendary']:.1f}, M {M2['Mythic']:.1f}")
check('E02-v2-rare-median-trimmed', M2['Rare'] < MED['Rare'] - 1.5, f"R {MED['Rare']:.1f} -> {M2['Rare']:.1f}")
# V2 ladder rule (PROPOSED): every typed C/U/R hit of 2+ AP sits strictly below the next tier's V2 median
# (Rare is measured against the kept Legendary median). 1-AP hits are judged per action (section F), not per AP.
CEIL = {'Common': M2['Uncommon'], 'Uncommon': M2['Rare'], 'Rare': M2['Legendary']}
for t, c in CEIL.items():
    bad = [(o['id'], round(o['eff'], 2)) for o in T2 if is_hit(o) and o['tier'] == t and o['type'] != 'None' and o['apc'] >= 2 and o['eff'] >= c]
    check(f'E03-v2-ladder-{t}-below-next-median', not bad, f'ceiling {c:.2f}: {bad}')
    badb = [o['id'] for o in TB if is_hit(o) and o['tier'] == t and o['type'] != 'None' and o['apc'] >= 2 and o['eff'] >= {'Common': MED['Uncommon'], 'Uncommon': MED['Rare'], 'Rare': MED['Legendary']}[t]]
    print(f'      before: {len(badb)} {t} hits at/above the next median: {badb}')
one_ap = [(o['id'], round(o['eff'], 1)) for o in T2 if is_hit(o) and o['type'] != 'None' and o['apc'] == 1 and o['tier'] in CEIL and o['eff'] >= CEIL[o['tier']]]
check('F-E04-one-ap-rares-left-alone', sorted(i for i, _ in one_ap) == ['lean_hit', 'rapid_strike'], f'{one_ap}: per-AP eff overrates 1-AP hits when each slot gets one action; see F')
tl_over = [(o['id'], o['tier'], round(o['eff'], 1)) for o in T2 if is_hit(o) and o['type'] == 'None' and flag(o) == 'OVER']
check('E05-v2-no-typeless-over-band', not tl_over, f'{tl_over}')
ty_over = [(o['id'], o['tier'], round(o['eff'], 1)) for o in T2 if is_hit(o) and o['type'] != 'None' and flag(o) == 'OVER' and o['tier'] in ('Common', 'Uncommon', 'Rare', 'Epic')]
check('E06-v2-no-typed-C-to-E-over-band', not ty_over, f'{ty_over}')
check('F-E07-trims-cannot-fix-the-top-inversion', M2['Epic'] > M2['Legendary'] and M2['Epic'] > M2['Mythic'],
      f"V2 E {M2['Epic']:.1f} > L {M2['Legendary']:.1f}, M {M2['Mythic']:.1f}: lifting or re-tiering the top is still a separate decision")
check('F-E08-v2-step-sizes', M2['Uncommon'] - M2['Common'] > MED['Uncommon'] - MED['Common'] and M2['Rare'] - M2['Uncommon'] < MED['Rare'] - MED['Uncommon'],
      f"C->U {MED['Uncommon'] - MED['Common']:.2f} -> {M2['Uncommon'] - M2['Common']:.2f}; U->R {MED['Rare'] - MED['Uncommon']:.2f} -> {M2['Rare'] - M2['Uncommon']:.2f}")
low = lambda n: sum(len(OV[n][t]) for t in ('Common', 'Uncommon', 'Rare'))
check('E09-v2-clears-low-tier-overlaps', low('V2') == 0 and low('before') > 0,
      f"C/U/R hits at/above next median: before {low('before')}, V1 {low('V1')}, V2 {low('V2')}; E/L overlaps left by V2 = {len(OV['V2']['Epic'])}+{len(OV['V2']['Legendary'])} (top inversion)")
RIV2 = {o['id']: rivals(o) for o in T2 if is_hit(o) and o['type'] != 'None' and rivals(o)}
RIV1 = {o['id']: rivals(o) for o in T1 if is_hit(o) and o['type'] != 'None' and rivals(o)}
RIV0 = {o['id']: rivals(o) for o in TB if is_hit(o) and o['type'] != 'None' and rivals(o)}
print(f'   V1-band rivals (typed): before {len(RIV0)}, V1 {len(RIV1)}, V2 {len(RIV2)}: V2 left = {sorted(RIV2)}')
check('E10-v2-band-rivals-down', len(RIV2) < len(RIV0) and len(RIV2) <= len(RIV1), f'{sorted(RIV2)}')
if SHOW_TABLES:
    print('\n   move               tier  type        eff before   V1     V2')
    for k in V2:
        print(f"   {k:18s} {PB[k]['tier'][:4]}  {PB[k]['type']:10s} {PB[k]['eff']:6.1f} {P1[k]['eff']:6.1f} {P2[k]['eff']:6.1f}")

# ================================================================ F1. KO floors (exact DP, 124 HP, neutral stats)
print('\n== F1. KO floors')
def row2(mid, src):
    return dict(BY[mid], **src.get(mid, {}))
EC = {n: {o['id']: row_casts(row2(o['id'], src)) for o in TB if is_hit(o)} for n, src in (('before', PRE_AUDIT_ROWS), ('V1', dict(PRE_AUDIT_ROWS, **V1)), ('V2', POST_TRIM_PRE_D6))}
rare_single = [k for k in V2 if BY[k]['Rarity'] == 'Rare' and BY[k]['APCost'] == '2' and BY[k]['HitMax'] in ('1', '')]
worst = max(rare_single, key=lambda k: EC['V2'][k])
check('F1-01-trimmed-rares-keep-3HKO', all(EC['V2'][k] <= 3.205 for k in rare_single),
      f"worst {worst} {EC['V2'][worst]:.2f} casts (before {EC['before'][worst]:.2f}); P(KO<=3) at 46/47 = "
      f"{p_ko_by(cast_dist(46), casts=3)[2]:.3f}/{p_ko_by(cast_dist(47), casts=3)[2]:.3f}, 52 = {p_ko_by(cast_dist(52), casts=3)[2]:.3f}")
lines = {pw: exp_casts(cast_dist(pw)) for pw in (43, 44, 45, 46)}
check('F-F1-02-3HKO-line-is-power-46', lines[46] <= 3.205 and lines[45] > 3.3, ', '.join(f'{k}: {v:.2f}' for k, v in lines.items()) + ' (why seam_cut keeps 46 and trims its x1.25 instead)')
commons = [o['id'] for o in T2 if is_hit(o) and o['tier'] == 'Common' and o['type'] != 'None' and o['apc'] >= 2 and o['shape'] != 'spread']
wc = max(commons, key=lambda k: EC['V2'][k])
check('F1-03-typed-commons-stay-4HKO-ish', EC['V2'][wc] <= 4.55, f'{len(commons)} typed single-target Commons, slowest {wc} {EC["V2"][wc]:.2f} casts')
for k in ('frost_shards', 'zipped_strikes', 'stone_barrage'):
    check(f'F-F1-04-v1-cut-slows-{k}', EC['V1'][k] > EC['V2'][k] + 0.1 and EC['V1'][k] >= 4.6,
          f"E[casts] before {EC['before'][k]:.2f}, V1 {EC['V1'][k]:.2f}, V2 {EC['V2'][k]:.2f}")
STARTERS = {p['SpeciesId']: p['InitialMoves'].split('|')[0] for p in pools if p['SpeciesId'] in ('validape', 'gilarime', 'kitsauto')}
floor = EC['before'][STARTERS['validape']]
check('F1-05-starter-initial-moves-no-slower-than-validape', all(EC['V2'][m] <= floor + 1e-9 for m in STARTERS.values()),
      ', '.join(f"{s} {m} {EC['before'][m]:.2f}->{EC['V2'][m]:.2f}" for s, m in STARTERS.items()))
for k in ('pickaxe_flurry', 'compression_burst'):
    print(f"   {k}: E[casts] {EC['before'][k]:.2f} -> {EC['V2'][k]:.2f}")

# ================================================================ F2. seeded 2v2 duel engine
print('\n== F2. 2v2 duels (seeded; neutral 124 HP, Atk = Def = 60, no chemistry, one action per slot per turn)')
def smult(s): return (2 + s) / 2 if s >= 0 else 2 / (2 - s)
class Mv:
    def __init__(s, row):
        s.id = row['MoveId']; s.power = int(row['Power'] or 0); s.ap = int(row['APCost'] or 0)
        s.acc = (int(row['Accuracy'] or 100) or 100) / 100; s.hmin = int(row['HitMin'] or 1); s.hmax = int(row['HitMax'] or 1)
        s.melee = row['Category'] == 'DamagingMelee'; s.spread = row.get('Targeting') in ('AllEnemies', 'Field', 'AllAdjacentEnemies')
        s.once = (row.get('MoveEffectsOncePerTarget') or '').lower() == 'true'
        s.stages = [(b[0], int(b[1]), float(b[2]), b[3].lower() == 'true') for b in (t.split(':') for t in (row.get('StageChanges') or '').split('|') if t)]
        s.gate_nobuffs = 'NoBuffs' in (row.get('ResolveConditions') or '')
        s.faster = float(row.get('ConditionalDamageMultiplier') or 1) if 'SpeedHigherThanOther' in (row.get('ConditionalDamageConditions') or '') else 1.0
        s.partner = float(row.get('ConditionalDamageBonusPerCount') or 0) if 'BuffedPartnerCountAtLeast' in (row.get('ConditionalDamageScalingCondition') or '') else 0.0
        u = row.get('UtilityEffects') or ''
        s.self_atk = None
        if u.startswith('ChangeStage:MeleeAtk'):
            b = u.split(':'); s.self_atk = (int(b[2]), int(b[5]), (row.get('ResolveUtilityTiming') or '') == 'AfterEachConfirmedHit')
        s.surcharge = int(u.split(':')[1]) if u.startswith('NextMoveAPSurcharge') else 0
class Fx:
    def __init__(s, kit, spd): s.kit, s.spd, s.maxhp, s.atk, s.dfn = kit, spd, HP, 60, 60
    def reset(s):
        s.hp, s.ap, s.alive, s.sur, s.cap = s.maxhp, 0, True, 0, 0
        s.st = dict(MeleeAtk=0, RangedAtk=0, MeleeDef=0, RangedDef=0, Speed=0)
    def espd(s): return s.spd * smult(s.st['Speed'])
def stage(f, stat, d): f.st[stat] = max(-6, min(6, f.st[stat] + d))
def cast(rng, a, mv, targets, partner):
    for t in targets:
        if not t.alive: continue
        if mv.hmax <= 1 and rng.random() > mv.acc: continue
        n = mv.hmin if mv.hmin == mv.hmax else mv.hmin + int(rng.random() * (mv.hmax - mv.hmin + 1))
        cond = 1.0
        if mv.faster > 1 and a.espd() > t.espd(): cond *= mv.faster
        if mv.partner and partner and partner.alive and any(v > 0 for v in partner.st.values()): cond *= 1 + mv.partner
        nobuff, landed = not any(v > 0 for v in t.st.values()), 0
        for _ in range(n):
            if not t.alive: break
            if mv.hmax > 1 and rng.random() > mv.acc: continue
            atk = a.atk * smult(a.st['MeleeAtk' if mv.melee else 'RangedAtk'])
            dfn = t.dfn * smult(t.st['MeleeDef' if mv.melee else 'RangedDef'])
            base = (mv.power * atk / dfn * (RMIN + (RMAX - RMIN) * rng.random()) + 1.0) * cond
            if rng.random() < CP: base *= CM
            t.hp -= max(1, math.floor(base)); landed += 1
            if t.hp <= 0: t.hp, t.alive = 0, False
            if not mv.once:
                for stat, dl, p, me in mv.stages:
                    if (not mv.gate_nobuffs or nobuff) and rng.random() < p: stage(a if me else t, stat, dl)
            if mv.self_atk and mv.self_atk[2] and a.cap < mv.self_atk[1]: stage(a, 'MeleeAtk', mv.self_atk[0]); a.cap += 1
        if landed and mv.once:
            for stat, dl, p, me in mv.stages:
                if (not mv.gate_nobuffs or nobuff) and rng.random() < p: stage(a if me else t, stat, dl)
        if landed and mv.self_atk and not mv.self_atk[2] and a.cap < mv.self_atk[1]: stage(a, 'MeleeAtk', mv.self_atk[0]); a.cap += 1
def battle(seed, A, B, horizon=30):
    rng = random.Random(seed)
    for f in A + B: f.reset()
    for turn in range(1, horizon + 1):
        live = [f for f in A + B if f.alive]
        for f in live: f.ap = min(10, f.ap + 2)
        for f in sorted(live, key=lambda f: (-f.espd(), rng.random())):
            if not f.alive: continue
            mine, foes = (A, B) if f in A else (B, A)
            foes = [x for x in foes if x.alive]
            if not foes: break
            mv = next((m for m in f.kit if f.ap >= m.ap + f.sur), None)  # first affordable move; a kit of one heavy banks AP
            if mv is None: continue
            f.ap -= mv.ap + f.sur; f.sur = mv.surcharge
            tgt = min(foes, key=lambda x: (x.hp, foes.index(x)))
            cast(rng, f, mv, foes if mv.spread else [tgt], next((x for x in mine if x is not f), None))
        a, b = any(x.alive for x in A), any(x.alive for x in B)
        if not (a and b): return (0 if a else 1 if b else None), turn
    ha, hb = sum(x.hp for x in A), sum(x.hp for x in B)
    return (0 if ha > hb else 1 if hb > ha else None), horizon + 1
NSIM = 2000
def duel(ka, kb, sa=55, sb=55, n=NSIM, seed=20261027):
    wins, turns = 0, 0
    for i in range(n):
        A = [Fx([Mv(r) for r in ka], sa), Fx([Mv(r) for r in ka], sa + 1)]
        B = [Fx([Mv(r) for r in kb], sb), Fx([Mv(r) for r in kb], sb + 1)]
        w, t = battle(seed + 7919 * i, A, B); wins += (w == 0) + 0.5 * (w is None); turns += t
    return wins / n, turns / n
def rv(mid, src=None, **chg):
    return dict(BY[mid], **(src or {}).get(mid, {}), **{k: str(v) for k, v in chg.items()})
SRC = {'before': PRE_AUDIT_ROWS, 'V1': dict(PRE_AUDIT_ROWS, **V1), 'V2': POST_TRIM_PRE_D6}
# TTK mirrors
MIRROR = {'Common': ['pickaxe_flurry', 'frost_shards', 'zipped_strikes', 'stone_barrage', 'compression_burst', 'gas_bump'],
          'Rare': ['frost_shot', 'solid_strike', 'stake_strike', 'scorch_shot', 'ore_strike'],
          'starter': list(STARTERS.values())}
TTK = {}
for grp, ids in MIRROR.items():
    for n, src in SRC.items():
        TTK[(grp, n)] = statistics.mean(duel([rv(m, src)], [rv(m, src)])[1] for m in ids)
    print(f"   mirror {grp:8s} mean turns  before {TTK[(grp, 'before')]:.2f}  V1 {TTK[(grp, 'V1')]:.2f}  V2 {TTK[(grp, 'V2')]:.2f}")
check('F2-01-v2-common-fights-do-not-drag', TTK[('Common', 'V2')] - TTK[('Common', 'before')] < 0.6 and TTK[('Common', 'V2')] < TTK[('Common', 'V1')] + 0.01,
      f"Common mirrors {TTK[('Common', 'before')]:.2f} -> V2 {TTK[('Common', 'V2')]:.2f} (V1 {TTK[('Common', 'V1')]:.2f})")
check('F2-02-v2-rare-fights-do-not-drag', TTK[('Rare', 'V2')] - TTK[('Rare', 'before')] < 0.4, f"Rare mirrors {TTK[('Rare', 'before')]:.2f} -> {TTK[('Rare', 'V2')]:.2f}")
check('F2-03-starter-fights-do-not-drag', TTK[('starter', 'V2')] - TTK[('starter', 'before')] < 0.4, f"starters {TTK[('starter', 'before')]:.2f} -> {TTK[('starter', 'V2')]:.2f}")
# starters stay usable against each other
SV = {(a, b): duel([rv(STARTERS[a], PRE_D2_ROWS)], [rv(STARTERS[b], PRE_D2_ROWS)])[0] for a in STARTERS for b in STARTERS if a < b}
SB = {(a, b): duel([rv(STARTERS[a], PRE_AUDIT_ROWS)], [rv(STARTERS[b], PRE_AUDIT_ROWS)])[0] for a in STARTERS for b in STARTERS if a < b}
print('   starter initial-move duels (row side win %), before -> V2: ' + ', '.join(f'{a} v {b} {SB[(a, b)]:.0%}->{SV[(a, b)]:.0%}' for a, b in SV))
dev = lambda d: max(abs(v - 0.5) for v in d.values())
check('F2-04-v2-does-not-widen-starter-gaps', dev(SV) <= dev(SB) + 0.01, f'widest gap before {dev(SB):.2f}, V2 {dev(SV):.2f}')
check('F-F2-05-validape-initial-move-loses-every-starter-duel', all(v > 0.8 for (a, b), v in SV.items() if b == 'validape'),
      'baseline_striker (typeless Common) vs frost_shards / blade_flurry; pre-existing, Validape leans on hammer_sync')
# tier distinctness: a trimmed Rare kit vs the strongest trimmed Common kit
for n in ('before', 'V2'):
    TTK[('RvC', n)] = duel([rv('frost_shot', SRC[n])], [rv('pickaxe_flurry', SRC[n])])[0]
    TTK[('RvCg', n)] = duel([rv('stake_strike', SRC[n])], [rv('gas_bump', SRC[n])])[0]
check('F2-06-rare-still-beats-common', TTK[('RvC', 'V2')] > 0.6 and TTK[('RvCg', 'V2')] > 0.6,
      f"frost_shot v pickaxe_flurry {TTK[('RvC', 'before')]:.0%} -> {TTK[('RvC', 'V2')]:.0%}; stake_strike v gas_bump {TTK[('RvCg', 'before')]:.0%} -> {TTK[('RvCg', 'V2')]:.0%}")

# ================================================================ F3. is an AP cut still justified after the trims?
print('\n== F3. AP question (hammer_sync, cryo_ray, fork_split, shard_scatter) after the V2 trims')
for k in ('hammer_sync', 'cryo_ray', 'fork_split', 'shard_scatter'):
    print(f"   {k:14s} {BY[k]['Rarity']:9s} {BY[k]['Power']}/{BY[k]['APCost']}AP eff {P2[k]['eff']:5.1f}   V2 medians U {M2['Uncommon']:.1f} R {M2['Rare']:.1f}")
check('F-F3-01-single-target-4ap-signatures-stay-below-trimmed-rares', all(P2[k]['eff'] < M2['Rare'] - 3 for k in ('hammer_sync', 'cryo_ray')),
      f"hammer_sync {P2['hammer_sync']['eff']:.1f}, cryo_ray {P2['cryo_ray']['eff']:.1f} < R {M2['Rare']:.1f}")
check('F-F3-02-aoe-4ap-signatures-clear-trimmed-rares', all(P2[k]['eff'] > M2['Rare'] for k in ('fork_split', 'shard_scatter')),
      f"fork_split {P2['fork_split']['eff']:.1f}, shard_scatter {P2['shard_scatter']['eff']:.1f} > R {M2['Rare']:.1f}: no per-AP case for an AP cut")
two_rare = 2 * P2['frost_shot']['dv']
check('F-F3-03-gilarime-inversion-survives-the-trim', two_rare > P2['cryo_ray']['dv'],
      f"2x frost_shot(46) {two_rare:.1f} value for 4 AP vs cryo_ray {P2['cryo_ray']['dv']:.1f}; before {2 * PB['frost_shot']['dv']:.1f}")
HV = {'live AP4/80': rv('cryo_ray', PRE_D2_ROWS), 'V1 AP3/94': rv('cryo_ray', V1), 'AP3/80': rv('cryo_ray', APCost=3)}
FOES = {'Common gas_bump': rv('gas_bump'), 'Rare frost_shot 52 (before)': rv('frost_shot', PRE_V2_ROWS), 'Rare frost_shot 46 (V2)': rv('frost_shot', V2ROWS),
        'Rare stake_strike 47 (V2)': rv('stake_strike', V2ROWS)}
HD = {(h, f): duel([hr], [fr])[0] for h, hr in HV.items() for f, fr in FOES.items()}
print('   heavy-only kit (banks to its heavy) vs a 2-AP spam kit, same speed, heavy side win %:')
for h in HV: print(f'     cryo_ray {h:12s} ' + ' | '.join(f'{f}: {HD[(h, f)]:.0%}' for f in FOES))
check('F-F3-04-trims-barely-help-the-heavy', HD[('live AP4/80', 'Rare frost_shot 46 (V2)')] - HD[('live AP4/80', 'Rare frost_shot 52 (before)')] < 0.05
      and HD[('live AP4/80', 'Rare frost_shot 46 (V2)')] < 0.15,
      f"live cryo_ray vs Rare spam {HD[('live AP4/80', 'Rare frost_shot 52 (before)')]:.0%} -> {HD[('live AP4/80', 'Rare frost_shot 46 (V2)')]:.0%}")
BE = {}
for pw in (46, 44, 42, 40, 38, 36, 34):
    BE[pw] = duel([HV['live AP4/80']], [rv('stake_strike', Power=pw)])[0]
be = max(pw for pw, v in BE.items() if v >= 0.45)
check('F-F3-05-break-even-needs-common-level-rares', be <= 38 and exp_casts(cast_dist(be)) > 4.0,
      f"live cryo_ray reaches 45% only when Rare spam power <= {be} ({exp_casts(cast_dist(be)):.2f} casts, a 4HKO Common): " + ', '.join(f'{k}:{v:.0%}' for k, v in BE.items()))
check('F-F3-06-ap3-is-what-lets-a-legendary-beat-a-common', HD[('live AP4/80', 'Common gas_bump')] < 0.55 and HD[('AP3/80', 'Common gas_bump')] > 0.7,
      f"vs gas_bump: AP4/80 {HD[('live AP4/80', 'Common gas_bump')]:.0%}, AP3/80 {HD[('AP3/80', 'Common gas_bump')]:.0%}, V1 AP3/94 {HD[('V1 AP3/94', 'Common gas_bump')]:.0%}")
# Cronus's rule: a slow side banking for a heavy must not auto-win against a faster side landing two 2-AP hits with riders
FAST = {'frost_shot 46 (Speed -1 25%)': rv('frost_shot', V2ROWS), 'frost_shards 11 (Speed -1 20%)': rv('frost_shards', V2ROWS)}
TR = {(h, f): duel([hr], [fr], sa=50, sb=60)[0] for h, hr in HV.items() for f, fr in FAST.items()}
print('   tempo race, heavy side Speed 50 vs faster side Speed 60, heavy side win %: ' + '; '.join(f'{h} v {f} {v:.0%}' for (h, f), v in TR.items()))
check('F3-07-no-heavy-variant-auto-wins-the-tempo-race',
      all(v < 0.5 for (h, f), v in TR.items() if f.startswith('frost_shot')) and all(v < 0.65 for v in TR.values()),
      f"vs faster Rare max {max(v for (h, f), v in TR.items() if f.startswith('frost_shot')):.0%}; vs faster Common max {max(TR.values()):.0%} "
      '(a Legendary edging a Common, not an auto-win; threshold: < 50% vs Rare, < 65% vs Common)')
OTH = {k: duel([rv(k, PRE_D2_ROWS)], [rv('frost_shot', V2ROWS)])[0] for k in ('fork_split', 'hammer_sync', 'all_in')}
check('F-F3-08-every-4ap-hit-loses-the-duel-to-trimmed-rares', all(v < 0.15 for v in OTH.values()),
      f"{ {k: round(v, 3) for k, v in OTH.items()} }: one action per slot makes a 4-AP move cost a whole turn; the x0.90 tempo factor understates that")

# ================================================================ G. the nine named moves, re-checked
print('\n== G. Named re-checks (before / V1 / V2)')
NAMED = ['pickaxe_flurry', 'frost_shards', 'zipped_strikes', 'stone_barrage', 'refined_volley', 'baseline_barrage', 'civet_beam', 'scorch_shot', 'phantom_hack']
for k in NAMED:
    b, a1, a2 = PB[k], P1[k], P2[k]
    lo, hi = band(b['tier'], b['type'] != 'None')
    print(f"   {k:16s} {b['tier'][:4]} {b['type']:8s} eff {b['eff']:5.1f} / {a1['eff']:5.1f} / {a2['eff']:5.1f}  band {lo:.1f}-{hi:.1f}  "
          f"flag {flag(b)} / {flag(a1)} / {flag(a2)}  E[casts] {EC['before'][k]:.2f} / {EC['V1'][k]:.2f} / {EC['V2'][k]:.2f}  V2: {V2[k][1]}")
    check(f'G-{k}-v2-not-over-band', flag(a2) != 'OVER' and a2['eff'] <= b['eff'] + 1e-9, f"{flag(b)} -> {flag(a2)}")
nc = [k for k in NAMED if PB[k]['tier'] == 'Common' and PB[k]['type'] != 'None']
check('G10-named-typed-commons-still-4HKO-and-scorch-3HKO', all(EC['V2'][k] <= 4.55 for k in nc) and EC['V2']['scorch_shot'] <= 3.205,
      ', '.join(f"{k} {EC['V2'][k]:.2f}" for k in nc) + f"; scorch_shot {EC['V2']['scorch_shot']:.2f} (V2 trims pickaxe_flurry/scorch_shot further than V1 did)")
check('G11-phantom_hack-back-inside-epic-band', band('Epic')[0] <= P2['phantom_hack']['eff'] <= band('Epic')[1] and P2['phantom_hack']['power'] == 52,
      f"34.0 -> {P2['phantom_hack']['eff']:.1f} (V1 cut it to {P1['phantom_hack']['eff']:.1f}, below the Epic band)")

# ================================================================ H. volatile_shot
print('\n== H. volatile_shot')
vs = P2['volatile_shot']
vs_free = price(dict(BY['volatile_shot'], UtilityEffects=''))
gas_self = sorted(m for m, r in BY.items() if r['BaseType'] == 'Gas' and not R.is_boss(r)
                  and ('NextMoveAPSurcharge' in (r['UtilityEffects'] or '') or (r['HpCostPercent'] or '0') not in ('', '0')))
print(f"   {BY['volatile_shot']['Rarity']} Gas {BY['volatile_shot']['Power']}/{BY['volatile_shot']['APCost']}AP, '{BY['volatile_shot']['UtilityEffects']}'")
check('H01-volatile_shot-surcharge-is-a-cost', 'NextMoveAPSurcharge:1:100%:Self' in BY['volatile_shot']['UtilityEffects'] and vs['eff'] < vs_free['eff'],
      f"eff {vs['eff']:.1f} with the +1 AP self-surcharge priced as a cost, {vs_free['eff']:.1f} if it were free; band {band('Uncommon')[0]:.1f}-{band('Uncommon')[1]:.1f}")
check('H02-volatile_shot-fits-gas-self-trade-profile', BY['volatile_shot']['BaseType'] == 'Gas' and 'volatile_shot' in gas_self,
      f'Gas moves that trade own AP/HP for output: {gas_self}')
check('F-H03-volatile_shot-never-over-even-if-surcharge-ignored', flag(vs_free) != 'OVER' and flag(vs) in ('UNDER', 'edge-', 'in'),
      f'flag {flag(vs)} (free: {flag(vs_free)}): no case for moving it up a tier; leave as is')

# ================================================================ I. no-effect moves out of candy
print('\n== I. Candy exclusions (empty / no-effect moves)')
PAYLOAD = ('Power', 'StatusEffects', 'StageChanges', 'HealPercentMaxHP', 'UtilityEffects', 'HpCostPercent')
def empty(r):
    return all((r.get(c) or '').strip() in ('', '0') for c in PAYLOAD)
EMPTY = sorted(m for m, r in BY.items() if candy_ok(r) and empty(r) and m not in id_hits)
check('I01-candy-eligible-empty-moves', EMPTY == [],
      ', '.join(f"{m} ({BY[m]['Rarity']})" for m in EMPTY))
check('I02-decided-moves-have-payload', all(not empty(BY[m]) for m in ('extraction_hit', 'script_loop', 'status_resistance', 'viral_surge', 'wildcard_swap')),
      'all five RV2-D6 moves are built from ordinary authored payloads')
kwt = norm_text(P('Docs/Specs/Economy/KNOWN_RARITY_WEIGHTS_v1.md'))
impl = any('knownPoolExcludeIds' in norm_text(f) for f in (ROOT / 'Assets/Scripts').rglob('*.cs')) or \
       any('knownPoolExcludeIds' in norm_text(f) for f in (ROOT / 'Supabase/functions').rglob('*.ts'))
check('F-I03-exclude-hook-is-spec-only', 'knownPoolExcludeIds' in kwt and not impl, 'KNOWN_RARITY_WEIGHTS_v1.md names knownPoolExcludeIds; no code reads it yet')
ULTRA = [640000, 250000, 90000, 17000, 2800, 200]
CNT0 = [sum(1 for r in moves if r['Rarity'] == t and candy_ok(r)) for t in TIERS]
CNT1 = [CNT0[i] - sum(1 for m in EMPTY if BY[m]['Rarity'] == t) for i, t in enumerate(TIERS)]
check('I04-counts-after-exclusion', CNT0 == [62, 42, 42, 24, 10, 11] and CNT1 == CNT0, f'{CNT0} -> {CNT1}')
odds = [round(1e6 / (ULTRA[i] / CNT1[i])) for i in range(6)]
check('I05-specific-move-odds', odds == [97, 168, 467, 1412, 3571, 55000],
      'rolls per specific move with no stub exclusion: ' + ', '.join(f'{t[0]} 1/{o:,}' for t, o in zip(TIERS, odds)))

# ================================================================ J. learn weights (Mythic hardest; aligned to Ultra)
print('\n== J. Learn-pool weights')
def rti(x):  # Mathf.RoundToInt -> Math.Round, ties to even (Python round)
    return int(round(x))
def lw(authored, rw):
    return max(1, rti(authored * rw)) if authored > 0 and rw > 0 else 0
res = norm_text(RESOLVER)
check('J01-resolver-formula', 'Mathf.Max(1, Mathf.RoundToInt(authoredWeight * rarityWeight))' in res and 'source.weightAtStarFive' in res,
      'weight = Max(1, RoundToInt(authored x rarityWeight)); signature uses weightAtStarFive at 5 stars')
cfgso = norm_text(next((ROOT / 'Assets/Scripts').rglob('ProgressionConfigSO.cs')))
check('J02-no-upper-clamp-on-rarity-weight', 'GetMoveLearnRarityWeight' in cfgso and 'Clamp01' not in cfgso.split('GetMoveLearnRarityWeight')[1][:600],
      'large weights are legal; NormalizeFloatArray only floors at 0')
asset_ok, bad_assets = 0, []
for f in sorted(SPECIES_DIR.glob('*.asset')):
    t = norm_text(f)
    sid = re.search(r'^  speciesId: (\S+)', t, re.M)
    if 'progressionMovePool:' not in t or not sid or sid.group(1) not in POOL: continue
    seg = t.split('progressionMovePool:')[1]
    seg = seg[:re.search(r'^  \w', seg, re.M).start()] if re.search(r'^  \w', seg, re.M) else seg
    ents = re.findall(r'weight: (\d+)\n\s+useWeightAtStarFive: (\d)\n\s+weightAtStarFive: (\d+)\n\s+isSignature: (\d)\n\s+poolTag: \d+\n\s+minStar: (\d)\n\s+maxStar: (\d)\n\s+excludeIfOwned: (\d)', seg)
    sig = [e for e in ents if e[3] == '1']; oth = [e for e in ents if e[3] == '0']
    if len(ents) == 5 and len(sig) == 1 and sig[0][:3] == ('8', '1', '24') and all(e[0] == '23' and e[1] == '0' for e in oth) \
       and all(e[4:] == ('0', '5', '0') for e in ents): asset_ok += 1
    else: bad_assets.append(f.stem)
check('J03-assets-5-entries-sig-8-24-others-23', asset_ok == 18 and not bad_assets, f'{asset_ok} species assets match; off: {bad_assets}')
LW_NOW = [float(x.split('-')[1]) for x in re.search(r'moveLearnRarityWeights:\n((?:  - .*\n)+)', norm_text(PROG_ASSET)).group(1).strip().split('\n')]
LW_NEW = [u / 64 for u in ULTRA]  # PROPOSED: Ultra ppm / 64 -> [10000, 3906.25, 1406.25, 265.625, 43.75, 3.125]
check('J04-proposed-weights-are-ultra-ratios', LW_NEW == [10000, 3906.25, 1406.25, 265.625, 43.75, 3.125]
      and all(abs(LW_NEW[i] / LW_NEW[i + 1] - ULTRA[i] / ULTRA[i + 1]) < 1e-12 for i in range(5)), f'now {LW_NOW}')
def shares(p, s5, W):
    ent = []
    for m in POOL[p['SpeciesId']]:
        sg = m == SIGS[p['SpeciesId']]
        a = (24 if s5 else 8) if sg else 23
        ent.append((m, TIERS.index(BY[m]['Rarity']), sg, lw(a, W[TIERS.index(BY[m]['Rarity'])])))
    tot = sum(e[3] for e in ent)
    return [(m, ti, sg, w, w / tot) for m, ti, sg, w in ent]
def strict(sh):
    return all(a[3] > b[3] for a in sh for b in sh if a[1] < b[1])
def cross(W, s5):
    allsh = [e for p in pools for e in shares(p, s5, W)]
    my = [e[4] for e in allsh if e[1] == 5]; lg = [e[4] for e in allsh if e[1] == 4]
    return (max(my) if my else 0.0), min(lg)
SQRT = [round(1000 * (u / ULTRA[0]) ** 0.5, 1) for u in ULTRA]  # softer option: half the Ultra log-slope
ORDER = {}
for name, W in (('current', LW_NOW), ('proposed', LW_NEW), ('soft', SQRT)):
    for s5 in (False, True):
        ok = all(strict(shares(p, s5, W)) for p in pools)
        mx, mn = cross(W, s5)
        ORDER[(name, s5)] = (ok and mx < mn, mx, mn)
        print(f"   {name:8s} {'5 stars  ' if s5 else 'stars 0-4'}: strict per pool {ok}; max Mythic share {mx:.4%} vs min Legendary share {mn:.4%}")
check('J05-current-soft-curve-keeps-strict-order', ORDER[('current', False)][0] and ORDER[('current', True)][0],
      f"stars 0-4: Mythic {ORDER[('current', False)][1]:.2%} < Legendary {ORDER[('current', False)][2]:.2%}; "
      f"5 stars: {ORDER[('current', True)][1]:.2%} < {ORDER[('current', True)][2]:.2%}")
check('J05b-current-is-the-decided-soft-curve', LW_NOW == SQRT, f'{LW_NOW}')
check('J05-proposed-passes-tier-order-both-regimes', ORDER[('proposed', False)][0] and ORDER[('proposed', True)][0])
check('J05c-soft-option-passes-tier-order-both-regimes', ORDER[('soft', False)][0] and ORDER[('soft', True)][0], f'soft weights {SQRT}')
bl = {s5: shares(next(p for p in pools if p['SpeciesId'] == 'balloom'), s5, LW_NOW) for s5 in (False, True)}
balloom_sig = [e for e in bl[False] if e[2]][0]
check('J06-balloom-epic-signature-uses-soft-weight', balloom_sig[0] == 'gas_cloud' and balloom_sig[3] == 1304,
      f"gas_cloud weight {balloom_sig[3]}, {balloom_sig[4]:.3%} per draw at stars 0-4")
print('\n   per-draw shares, proposed weights (stars 0-4 | 5 stars); signature marked *')
for p in pools:
    a, b = shares(p, False, LW_NEW), shares(p, True, LW_NEW)
    print(f"   {p['SpeciesId']:13s} " + '  '.join(f"{m}{'*' if sg else ''} {TIERS[ti][0]} w{w} {s:.4%}|{b[i][4]:.4%}" for i, (m, ti, sg, w, s) in enumerate(a)))
if SHOW_TABLES:
    print('\n   per-draw shares, current weights (stars 0-4 | 5 stars)')
    for p in pools:
        a, b = shares(p, False, LW_NOW), shares(p, True, LW_NOW)
        print(f"   {p['SpeciesId']:13s} " + '  '.join(f"{m}{'*' if sg else ''} {TIERS[ti][0]} w{w} {s:.2%}|{b[i][4]:.2%}" for i, (m, ti, sg, w, s) in enumerate(a)))
GATE = {'next-star folio': 0.2, 'five-star mastery': 0.5}
bmy = [e for e in shares(next(p for p in pools if p['SpeciesId'] == 'balloom'), False, LW_NEW) if e[2]][0]
bmy5 = [e for e in shares(next(p for p in pools if p['SpeciesId'] == 'balloom'), True, LW_NEW) if e[2]][0]
print(f"   Balloom gas_cloud proposed: {bmy[4]:.4%} per draw (x0.2 gate = 1 in {1 / (bmy[4] * 0.2):,.0f} folios); five-star {bmy5[4]:.4%} (x0.5 = 1 in {1 / (bmy5[4] * 0.5):,.0f})")
bsoft = [e for e in shares(next(p for p in pools if p['SpeciesId'] == 'balloom'), False, SQRT) if e[2]][0]
bsoft5 = [e for e in shares(next(p for p in pools if p['SpeciesId'] == 'balloom'), True, SQRT) if e[2]][0]
check('F-J07-balloom-gas-cloud-soft-curve-is-1-in-325-folios', round(1 / (bsoft[4] * 0.2)) == 325,
      f"soft option: gas_cloud {bsoft[4]:.3%} per draw (1 in {1 / (bsoft[4] * 0.2):,.0f} folios), five-star {bsoft5[4]:.3%} (1 in {1 / (bsoft5[4] * 0.5):,.0f})")
SOFT = [1, 0.39, 0.14, 0.0266, 0.00438, 0.000313]  # same Ultra ratios, scaled to Common 1: RoundToInt collapses the top
soft_ok = all(strict(shares(p, s5, SOFT)) for p in pools for s5 in (False, True))
check('F-J08-ultra-ratios-need-large-integers', not soft_ok, 'the same ratios at Common = 1 round Legendary and Mythic to weight 1 and break the order; hence x10000')
check('J09-config-hash-changes', 'learnRarity' in norm_text(next((ROOT / 'Assets/Scripts').rglob('BalanceConfigHashUtility.cs'))),
      'BalanceConfigHashUtility hashes the learn weights: server config sync needed')

# ================================================================ tally
print(f'\nTALLY: {len(PASS)} PASS / {len(FAIL)} FAIL / {len(SKIP)} SKIP')
if FAIL: print('FAILED: ' + ', '.join(FAIL))
sys.exit(1 if FAIL else 0)
