#!/usr/bin/env python3
"""Chainbound rarity-vs-power audit, round V1 (2026-10-27). Read-only.

Companion to Docs/Combat/Design/RARITY_POWER_AUDIT_V1.md. Every number in that doc comes from here.
Everything this script calls a proposal is a PROPOSAL: not approved, not implemented.

Run from anywhere:  python Docs/Combat/Design/rarity_power_audit_check.py [repo_root] [--tables]
Default repo root is three folders up from this file. Writes nothing (no __pycache__, no files).
It reuses the pricing model in Docs/Combat/Design/rarity_fit_check.py and adds:
  * uptime credit for ConditionalDamage* columns and for riders behind ResolveConditions (PROPOSED assumptions),
  * a tempo factor for slow moves (3-4 AP x0.90, 5+ AP x0.80, PRIOR x1.05),
  * an All-In override: the AllAllies DrainAP is a cost to the caster's team, not a rider.
Checks named F-* pin a FINDING of the doc. If one fails after a fix, the fix landed and the doc is out of date.
"""
import sys
sys.dont_write_bytecode = True
import csv, hashlib, json, re, statistics, subprocess
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
SHOW_TABLES = '--tables' in sys.argv
ROOT = Path(ARGS[0]).resolve() if ARGS else Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'Docs/Combat/Design'))
import rarity_fit_check as R  # noqa: E402

PASS, FAIL = [], []
def check(cid, ok, detail=''):
    (PASS if ok else FAIL).append(cid)
    print(f"{'PASS' if ok else 'FAIL'}  {cid}  {detail}")
def skip(cid, why):
    print(f"SKIP  {cid}  {why}")

def norm_text(p):
    return Path(p).read_bytes().decode('utf-8-sig', errors='replace').replace('\r', '')
def h16(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]

TIERS = ['Common', 'Uncommon', 'Rare', 'Epic', 'Legendary', 'Mythic']
P = lambda rel: ROOT / rel
MOVES_CSV = P('Docs/Specs/Combat/Data/Moves.csv')
POOLS_CSV = P('Docs/Specs/Combat/Data/SpeciesMovePools.csv')
STAT_CSV = P('Docs/Specs/Combat/Data/Statuses.csv')
ENGINE = P('Assets/Scripts/Combat/Runtime/Engine')
TESTS = P('Assets/Scripts/Combat/Tests/ApCostLadderTests.cs')
MASTER = P('Docs/Combat/COMBAT_ISSUES_MASTER.md')

# ---------------------------------------------------------------- A. what changed since the 2026-10-24 snapshot
print('== A. Changes since the 2026-10-24 snapshot')
OCT24 = {  # normalized sha256[:16] taken from the 2026-10-24 ~10:00 CT snapshot
    'moves_ex_all_in': '461778c9bc1df01e', 'pools': 'f3d6bb427a1421f9', 'statuses': '5cd15c8d31ad9cf1',
    'CombatResolver.cs': '4531c91b5a7ac428', 'StatusProcessor.cs': '60564564f7f426e3',
    'CombatApService.cs': '13a9ebe31a3cec62', 'UtilityEffectExecutor.cs': '8147b70b9250e2c9',
    'resolver_config': '4515d8cb2ef4e77c'}
mtxt = norm_text(MOVES_CSV)
check('A01-moves-csv-only-all_in-changed', h16('\n'.join(l for l in mtxt.split('\n') if not l.startswith('all_in,'))) == OCT24['moves_ex_all_in'],
      'Moves.csv minus the all_in row is byte-identical to Oct 24')
check('A02-pools-unchanged', h16(norm_text(POOLS_CSV)) == OCT24['pools'], 'SpeciesMovePools.csv')
check('A03-statuses-unchanged', h16(norm_text(STAT_CSV)) == OCT24['statuses'], 'Statuses.csv')
check('A04-resolver-config-unchanged', h16(norm_text(P('Assets/Data/Combat/Config/CombatResolverConfig_Default.asset'))) == OCT24['resolver_config'])
for f in ['CombatResolver.cs', 'StatusProcessor.cs', 'CombatApService.cs']:
    check(f'A05-engine-unchanged-{f}', h16(norm_text(ENGINE / f)) == OCT24[f])
uee = norm_text(ENGINE / 'UtilityEffectExecutor.cs')
check('A06-executor-changed-allallies-branch', h16(uee) != OCT24['UtilityEffectExecutor.cs'] and 'MoveTargeting.AllAllies' in uee and 'context?.sourceTeam' in uee,
      'only Engine change: DrainAP AllAllies branch')
KEY_COMMITS = {'0abf8504': 'All-In drains ally AP', 'd22955df': 'stamps respect host move', '2c667464': 'All-In availability note',
               'ce5c1974': 'VRF roll tiers on-chain; All-In to Mythic', '4ecb051a': 'Known curve decided: Ultra', '0c0762c6': 'Ultra odds set, 10/10 rolls'}
gitlog = None
try:
    out = subprocess.run(['git', '-C', str(ROOT), 'log', '--since=2026-10-24 10:00', '--format=%h %s'], capture_output=True, text=True, timeout=30)
    if out.returncode == 0 and out.stdout.strip():
        gitlog = out.stdout
except Exception:
    pass
if gitlog is None and P('_meta/cb_gitlog.txt').exists():
    gitlog = norm_text(P('_meta/cb_gitlog.txt'))
if gitlog is None:
    skip('A07-key-commits', 'no git and no _meta/cb_gitlog.txt')
else:
    missing = [c for c in KEY_COMMITS if c not in gitlog]
    check('A07-key-commits-since-oct24', not missing, f'missing={missing}')

# ---------------------------------------------------------------- B. All-In
print('\n== B. All-In: Mythic, drain spec, availability')
moves, mlines, _ = R.read_csv(MOVES_CSV)
BY = {r['MoveId']: r for r in moves}
st_rows, _, _ = R.read_csv(STAT_CSV)
ST = {r['StatusId']: r for r in st_rows}
ai = BY['all_in']
check('B01-csv-all_in-mythic', ai['Rarity'] == 'Mythic' and ai['BaseType'] == 'Meme' and ai['Category'] == 'DamagingMelee'
      and ai['Power'] == '98' and ai['APCost'] == '4' and ai['RechargeTurns'] == '2', f"{ai['Rarity']} {ai['BaseType']} {ai['Power']}/{ai['APCost']} rc{ai['RechargeTurns']}")
check('B02-csv-all_in-drain-allallies-before-hit', 'DrainAP:10:100%:AllAllies:all_in' in ai['UtilityEffects']
      and (ai.get('ResolveUtilityTiming') or '') == 'ResolveBeforeFirstHit' and 'SpendRemainingAp' in ai['Tags'], ai['UtilityEffects'])
asset = norm_text(P('Assets/Data/Combat/Moves/Move_all_in.asset'))
check('B03-asset-all_in', re.search(r'^  rarity: 5$', asset, re.M) is not None and 'effectType: 4' in asset and 'targetOverride: 3' in asset
      and 'SpendRemainingAp' in asset, 'rarity 5, DrainAP, AllAllies')
res = norm_text(ENGINE / 'CombatResolver.cs')
check('B04-resolver-spends-whole-bank-at-cast', 'HasSpendRemainingAp(move) && actor.currentAP > 0' in res)
tests = norm_text(TESTS)
names = ['AllIn_SpendsRemainingApAndSkipsTheNextTurn', 'AllIn_SlowerAllysQueuedMoveFailsForNoAp_AndFoesKeepTheirAp',
         'AllIn_FasterAndPriorAlliesResolve_AndOnlyLoseTheirLeftoverAp', 'AllIn_SlowerAllysZeroApMoveStillResolves', 'AllIn_WipesAllyApEvenOnAMiss']
check('B05-all_in-tests-present', all(n in tests for n in names) and 'All-In must not touch enemy AP' in tests, '5 tests incl. enemy AP untouched, miss still wipes')
check('F-B06-all_in-2v2-tests-use-a-synthetic-move', 'RunAllIn2v2' in tests and 'Move("all_in", MoveCategory.DamagingMelee' in tests,
      'the 2v2 tests build all_in in code, not from Move_all_in.asset (spec test 6 asks the imported asset to carry the effect)')
pools = [p for p in csv.DictReader(open(POOLS_CSV, encoding='utf-8-sig')) if p['SpeciesId'] and not p['SpeciesId'].startswith('#')]
in_pool = [p['SpeciesId'] for p in pools if 'all_in' in '|'.join(v or '' for v in p.values())]
check('B07-all_in-in-no-species-pool', not in_pool, f'{in_pool}')
SIGS = sorted({p['FlagshipMove'].strip() for p in pools if (p.get('FlagshipMove') or '').strip()})
check('B08-signature-set', len(SIGS) == 18 and 'fuel_surge' in SIGS and 'all_in' not in SIGS, f'{len(SIGS)} signatures')
def candy_ok(r):
    t = R.tags_of(r)
    return not R.is_boss(r) and 'NO_CANDY' not in t and r['MoveId'] not in SIGS
check('B09-all_in-candy-eligible', candy_ok(ai), 'joins the Mythic Known pool (decided 2026-10-26)')
balloom = next(p for p in pools if p['SpeciesId'].lower() == 'balloom')
bal_moves = [m for k, v in balloom.items() if k != 'SpeciesId' for m in (v or '').split('|') if m in BY]
check('F-B10-balloom-sig-is-mythic-so-all_in-would-tie-it', BY['fuel_surge']['Rarity'] == 'Mythic' and 'fuel_surge' in bal_moves,
      'returning All-In to Balloom breaks "signature strictly highest" at any learn chance')
mav = norm_text(P('Supabase/functions/_shared/move_ap.ts'))
check('B11-server-move_ap', '"all_in": 4' in mav)
stp = norm_text(P('Supabase/functions/_shared/stamp_rules.generated.ts'))
check('B12-server-stamp_rules', re.search(r'"all_in": \{[^}]*power: 98, apCost: 4', stp) is not None)
man = json.loads(norm_text(P('backend/Chainbound.BattleService/manifests/gameplay-manifest.json')))
mrow = next(m for m in man['moves'] if m['moveId'] == 'all_in')
check('F-B13-gameplay-manifest-still-epic', mrow['rarity'] == 3, f"manifest rarity={mrow['rarity']} (CSV Mythic=5): regenerate after ce5c1974")
vc = norm_text(P('Assets/Data/Combat/Config/VendingConfig_Default.asset'))
vals = re.search(r'rarityTierWeightsPercent:\n((?:  - .*\n)+)', vc)
vlist = [float(x.split('-')[1]) for x in vals.group(1).strip().split('\n')] if vals else []
check('F-B14-vendingconfig-still-old-percent-curve', vlist == [45, 30, 17.5, 5, 2, 0.5], f'{vlist}; Ultra ppm not wired')
vts = norm_text(P('Supabase/functions/_shared/vending_config.ts'))
check('F-B15-server-vending-config-still-old-curve', '[45, 30, 17.5, 5, 2, 0.5]' in vts)
kp = norm_text(P('Supabase/functions/_shared/known_pool.generated.ts'))
kp_ids = re.findall(r'moveId: "(\w+)"', kp.split('EVENT_KNOWN_GRANT_CATALOG')[0])
check('F-B16-known-pool-export-still-10-baselines', len(kp_ids) == 10 and all(i.startswith('baseline_') for i in kp_ids), 'no per-tier pools exported yet')
master = norm_text(MASTER)
mlines_m = master.split('\n')
check('F-B17-master-verdict-row-still-says-epic', any(l.startswith('| All-In (`all_in`) | Epic') for l in mlines_m))
check('F-B18-balloom-asset-note-still-flagship-all-in', 'Flagship All-In' in norm_text(P('Assets/Data/Combat/ChainlingSpecies/Balloom.asset')))
check('F-B19-resolution-spec-says-min-3', 'minimum 3 to use' in norm_text(P('Docs/Specs/Combat/COMBAT_Resolution.txt')), 'actual minimum is 4')
check('F-B20-catalog-test-asset-counts-stale', re.search(r'AreEqual\(31, assetCounts\[\(int\)RarityTier\.Epic\]\)', tests) is not None
      and re.search(r'AreEqual\(10, assetCounts\[\(int\)RarityTier\.Mythic\]\)', tests) is not None,
      'ImportedCatalog_MatchesTheCostLadderAndRaritySpread still expects asset Epic 31 / Mythic 10; assets are 30 / 11')

# ---------------------------------------------------------------- C. acquisition
print('\n== C. Acquisition odds')
ULTRA = [640000, 250000, 90000, 17000, 2800, 200]
CUM = [sum(ULTRA[:i + 1]) for i in range(6)]
check('C01-ultra-sums-to-1e6', CUM[-1] == 1_000_000 and all(a < b for a, b in zip(CUM, CUM[1:])), f'{CUM}')
kw = norm_text(P('Docs/Specs/Economy/KNOWN_RARITY_WEIGHTS_v1.md'))
check('C02-ultra-decided-in-spec', 'Known curve: Ultra' in kw and all(f'{v:,}' in kw for v in ULTRA))
def tier_of(draw):
    return next(i for i, c in enumerate(CUM) if draw < c)
check('C03-roll-mapping', tier_of(780545) == 1 and tier_of(639999) == 0 and tier_of(640000) == 1 and tier_of(999799) == 4 and tier_of(999999) == 5)
lib = norm_text(P('backend/chainbound_game/programs/chainbound_game/src/lib.rs'))
check('C04-onchain-validates-cumulative-ppm', 'validate_cumulative_ppm' in lib and '1_000_000' in lib)
elig = {t: sorted(r['MoveId'] for r in moves if r['Rarity'] == t and candy_ok(r)) for t in TIERS}
cnt = [len(elig[t]) for t in TIERS]
check('C05-candy-eligible-counts', cnt == [62, 42, 42, 26, 10, 9], f'{cnt}')
pg = norm_text(P('Assets/Data/Combat/Config/ProgressionConfig_Default.asset'))
lw = re.search(r'moveLearnRarityWeights:\n((?:  - .*\n)+)', pg)
LW = [float(x.split('-')[1]) for x in lw.group(1).strip().split('\n')]
check('C06-learn-rarity-weights', LW == [1, 0.72, 0.48, 0.28, 0.14, 0.06], f'{LW}')
ACQ = {}
for i, t in enumerate(TIERS):
    per = ULTRA[i] / cnt[i]
    ACQ[t] = dict(tier_ppm=ULTRA[i], n=cnt[i], per_move_ppm=per, rolls_tier=1e6 / ULTRA[i], rolls_move=1e6 / per,
                  days_move=1e6 / per / 10, ram_move=1e6 / per * 5, ratio=ULTRA[0] / cnt[0] / per)
check('C07-specific-mythic-1-in-45000', round(ACQ['Mythic']['rolls_move']) == 45000)
# learn-pool draw weights (signature 8, others 23, x rarity weight, positive floor 1)
def lweight(base, tier):
    w = base * LW[TIERS.index(tier)]
    return max(1.0, w) if w > 0 else 0.0
check('F-C08-floor-flattens-top-signature-odds', lweight(8, 'Legendary') == 1.12 and lweight(8, 'Mythic') == 1.0,
      'Legendary sig 8x0.14=1.12 vs Mythic sig 8x0.06=0.48 floored to 1')
empty_elig = [m for m in ['viral_surge', 'script_loop', 'wildcard_swap', 'extraction_hit', 'status_resistance'] if candy_ok(BY[m])]
check('F-C09-dead-cards-are-candy-eligible', set(empty_elig) == {'viral_surge', 'script_loop', 'wildcard_swap', 'extraction_hit', 'status_resistance'},
      f'{empty_elig}: viral_surge is 1 of 9 Mythics')

# ---------------------------------------------------------------- D. power model
print('\n== D. Power vs tier')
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
_s = R.Model(1, 1, 124, 0.0625, 1.5, 0.85, 1.0, ST)
REF = statistics.median(_s.strike(r) for r in moves if r['Category'] in R.DAMAGING and int(r['Power'] or 0) > 0
                        and not R.is_boss(r) and int(r['APCost'] or 0) == 2 and R.shape_of(r) == 'single')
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
                sig=row['MoveId'] in SIGS, candy=candy_ok(row))

def is_hit(o):
    return o['cat'] in R.DAMAGING and o['dmg'] > 0 and o['eff'] is not None
def table(rows_by_id=None, scale=1.0):
    src = [dict(BY[k], **rows_by_id[k]) if rows_by_id and k in rows_by_id else BY[k] for k in BY]
    return [price(r, scale) for r in src if not R.is_boss(r)]
def medians(tab, typed=True):
    return {t: statistics.median([o['eff'] for o in tab if is_hit(o) and o['tier'] == t and (o['type'] != 'None') == typed])
            if any(is_hit(o) and o['tier'] == t and (o['type'] != 'None') == typed for o in tab) else None for t in TIERS}
BASE = table()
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
    Ts = table(scale=sc); Ms = medians(Ts)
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
for m in ['pickaxe_flurry', 'baseline_barrage', 'civet_beam', 'phantom_hack', 'frost_shards']:
    check(f'F-D11-rival-{m}', m in RIV and FLAGS[m] == 'OVER', f"{PB[m]['tier']} eff {PB[m]['eff']:.1f} reaches {RIV.get(m)}")
for m in ['hammer_sync', 'cryo_ray', 'finish_burn', 'combustive_shift', 'hype_train', 'glitch_barrage', 'all_in', 'bulwark_blow', 'overdraw_snipe', 'refined_slam', 'coordinated_shot', 'ap_siphon', 'chaotic_resonance']:
    check(f'F-D12-under-{m}', FLAGS[m] == 'UNDER', f"{PB[m]['tier']} eff {PB[m]['eff']:.1f} band {band(PB[m]['tier'], PB[m]['type'] != 'None')}")
check('F-D13-gilarime-inversion', 2 * PB['frost_shot']['dv'] > PB['cryo_ray']['dv'] and PB['frost_shot']['tier'] == 'Rare',
      f"2x frost_shot {2 * PB['frost_shot']['dv']:.0f} value for 4 AP vs cryo_ray {PB['cryo_ray']['dv']:.0f}")

# ---------------------------------------------------------------- E. proposals (numbers only, PROPOSALS)
print('\n== E. PROPOSALS priced against the bands')
PROPOSALS = {
    # Low tiers that rival higher ones
    'pickaxe_flurry': ({'ResolveUtilityTiming': 'AfterMoveComplete'}, 'Atk +1 fires once per use (AfterMoveComplete), not after each hit; cap +2 kept'),
    'baseline_barrage': ({'APCost': '3'}, 'AP 2 -> 3 (matches refined_barrage; the "baseline" version must not beat the "refined" one)'),
    'frost_shards': ({'Power': '10'}, 'power 12 -> 10'),
    'refined_volley': ({'Power': '18'}, 'power 22 -> 18 (typeless Common AoE)'),
    'zipped_strikes': ({'Power': '16'}, 'power 18 -> 16'),
    'refined_striker': ({'Power': '40'}, 'power 42 -> 40 (typeless Uncommon)'),
    'cipher_burst': ({'APCost': '2', 'Power': '14'}, 'AP 3 -> 2, power 17 -> 14 per hit'),
    'stone_barrage': ({'Power': '12'}, 'power 14 -> 12 per hit'),
    'scorch_shot': ({'Power': '48'}, 'power 52 -> 48 (keeps its burn rider)'),
    'phantom_hack': ({'Power': '44', 'StageChanges': None}, 'power 52 -> 44 and keep only Def -1 (drop Speed -1)'),
    # Under-delivering high tiers
    'hammer_sync': ({'APCost': '3', 'Power': '94'}, 'AP 4 -> 3, power 80 -> 94 (reverses its BAL-COST 4 AP: Cronus call)'),
    'cryo_ray': ({'APCost': '3', 'Power': '94'}, 'AP 4 -> 3, power 80 -> 94 (reverses its BAL-COST 4 AP: Cronus call)'),
    'fork_split': ({'APCost': '3'}, 'AP 4 -> 3, power 56 kept (AoE; reverses its BAL-COST 4 AP: Cronus call)'),
    'shard_scatter': ({'APCost': '3'}, 'AP 4 -> 3, power 22 x2-3 kept (AoE; reverses MV-shard_scatter 4 AP: Cronus call)'),
    'deep_dig': ({'APCost': '3'}, 'AP 4 -> 3, power 72 kept'),
    'recoil_strike': ({'APCost': '3'}, 'AP 4 -> 3, power 72 kept (Hard Fork keeps its cleanse)'),
    'automation_burst': ({'APCost': '3', 'Power': '34'}, 'AP 4 -> 3, power 38 -> 34 (AoE)'),
    'multi_thread_shot': ({'Power': '14'}, 'power 12 -> 14 per hit'),
    'all_in': ({'Power': '120'}, 'power 98 -> 120 (burst card: the only one-shot of a 124 HP foe at type advantage; Cronus call)'),
    'finish_burn': ({'APCost': '2', 'Power': '56'}, 'AP 3 -> 2, power 60 -> 56 (keeps x1.5 under 40% HP)'),
    'combustive_shift': ({'Power': '30'}, 'power 22 -> 30 per hit (2 hits)'),
    'hype_train': ({'Power': '60'}, 'power 52 -> 60 (stops being a Rare clone)'),
    'yield_spike': ({'Power': '62'}, 'power 56 -> 62 (signature must clear stake_strike)'),
    'glitch_barrage': ({'APCost': '2', 'Power': '20'}, 'AP 3 -> 2, power 18 -> 20 per hit'),
    'chaos_strike': ({'Power': '60'}, 'power 58 -> 60'),
    'bulwark_blow': ({'APCost': '2', 'Power': '60'}, 'AP 3 -> 2, power 50 -> 60 (still strikes with Def; closes BAL-EPIC)'),
    'coordinated_shot': ({'APCost': '2', 'Power': '50'}, 'AP 3 -> 2, power 56 -> 50'),
    'ap_siphon': ({'APCost': '2', 'Power': '46'}, 'AP 3 -> 2, power 54 -> 46 (keeps the Bot AP drain)'),
    'chaotic_resonance': ({'APCost': '2', 'Power': '46'}, 'AP 3 -> 2, power 54 -> 46'),
    'overdraw_snipe': ({'APCost': '2', 'Power': '36'}, 'AP 3 -> 2, power -> 36 (typeless Rare ~ typed Common)'),
    'refined_slam': ({'APCost': '2', 'Power': '38'}, 'AP 3 -> 2, power -> 38 (keeps 80 acc; typeless Rare ~ typed Common)'),
}
def stage_once(row):
    # phantom_hack: keep the Def stage token only
    toks = [t for t in row['StageChanges'].split('|') if t]
    return dict(row, StageChanges='|'.join([t for t in toks if 'Def' in t] or toks[:1]))
CHANGED = {}
for mid, (chg, text) in PROPOSALS.items():
    row = dict(BY[mid])
    for k, v in chg.items():
        if v is not None: row[k] = v
    if 'StageChanges' in chg: row = stage_once(row)
    CHANGED[mid] = row
def price_changed(mid):
    return price(CHANGED[mid])
AFTER = {mid: price_changed(mid) for mid in PROPOSALS}
for mid, o in AFTER.items():
    lo, hi = band(o['tier'], o['type'] != 'None')
    if mid == 'all_in':
        check('E01-all_in-judged-on-burst', o['burst'] * 1.2 >= 124, f"burst {PB[mid]['burst']:.1f} -> {o['burst']:.1f}; x1.2 = {o['burst'] * 1.2:.0f} vs 124 HP; team eff {o['eff']:.1f} (bands do not apply to a whole-team spend)")
        continue
    check(f'E01-proposal-in-band-{mid}', lo * 0.97 <= o['eff'] <= hi * 1.03, f"{PB[mid]['eff']:.1f} -> {o['eff']:.1f} (band {lo:.2f}-{hi:.2f}); {PROPOSALS[mid][1]}")
check('E02-no-rarity-change-proposed', all('Rarity' not in c for c, _ in PROPOSALS.values()), 'pool rarity rule untouched by construction')
check('E03-no-boss-only-move-touched', not any(R.is_boss(BY[m]) for m in PROPOSALS))
POST = [AFTER.get(o['id'], o) for o in BASE]
MP = medians(POST)
check('E04-typed-medians-monotone-after', all(MP[TIERS[i]] < MP[TIERS[i + 1]] for i in range(5)), ', '.join(f'{t[0]} {MP[t]:.1f}' for t in TIERS))
check('E05-all_in-still-biggest-burst-after', AFTER['all_in']['burst'] > max(o['burst'] for o in POST if is_hit(o) and o['shape'] == 'single' and o['id'] != 'all_in'),
      f"next biggest single burst {max(o['burst'] for o in POST if is_hit(o) and o['shape'] == 'single' and o['id'] != 'all_in'):.1f}")
check('E06-no-low-tier-rival-left-after', not [o['id'] for o in POST if is_hit(o) and o['type'] != 'None' and o['tier'] in ('Common', 'Uncommon')
                                              and o['eff'] >= band('Rare')[0] and o['candy']],
      'no candy-eligible typed Common/Uncommon at or above the Rare band')
over_left = sorted(o['id'] for o in POST if is_hit(o) and o['id'] != 'all_in' and flag(o) == 'OVER')
under_left = sorted(o['id'] for o in POST if is_hit(o) and o['id'] != 'all_in' and flag(o) == 'UNDER')
check('E09-over-left-after', over_left == ['civet_beam'], f'{over_left} (civet_beam is NO_CANDY, Cofi Lootwak only)')
check('E10-under-left-after', under_left == ['volatile_shot'], f'{under_left} (volatile_shot: Cronus question)')
pooled_pairs = []
for pp in pools:
    ids = [m for k, v in pp.items() if k != 'SpeciesId' for m in (v or '').split('|') if m in BY]
    for a in ids:
        for b in ids:
            if TIERS.index(BY[a]['Rarity']) < TIERS.index(BY[b]['Rarity']):
                oa = next(o for o in POST if o['id'] == a); ob = next(o for o in POST if o['id'] == b)
                if is_hit(oa) and is_hit(ob) and oa['eff'] > ob['eff'] * 1.05 and BY[a]['BaseType'] == BY[b]['BaseType']:
                    pooled_pairs.append((pp['SpeciesId'], a, b))
left = sorted({(a, b) for _, a, b in pooled_pairs})
check('E07-only-known-pool-inversion-left', left == [('gas_bump', 'volatile_shot')], f'{left}: volatile_shot is a Cronus question (its +1 AP surcharge)')
# All-In option (Cronus question): power that makes it the only one-shot of a 124 HP target at type advantage
need = next(pw for pw in range(98, 200) if price(dict(BY['all_in'], Power=str(pw)))['dmg'] * 1.2 >= 124)
check('E08-all_in-one-shot-threshold', need > 98 and AFTER['all_in']['dmg'] * 1.2 >= 124 and
      max(o['dmg'] for o in POST if is_hit(o) and o['id'] != 'all_in' and o['shape'] == 'single') * 1.2 < 124,
      f'power {need}+ one-shots 124 HP at x1.2 chemistry; no other single hit does after the proposals')

# ---------------------------------------------------------------- F. master re-audit
print('\n== F. COMBAT_ISSUES_MASTER re-audit')
rows = []
for l in mlines_m:
    m = re.match(r'^\| ([A-Z][A-Za-z0-9_\-]+) \| (.*?) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|', l)
    if m and m.group(1) not in ('ID', 'Move', 'Result', 'Tier'):
        rows.append(dict(id=m.group(1), text=m.group(2), kind=m.group(3).strip(), status=m.group(4).strip(), owner=m.group(5).strip()))
from collections import Counter
sc = Counter(r['status'] for r in rows)
OPEN = [r for r in rows if r['status'] in ('awaiting decision', 'partial', 'open', 'implemented, unverified')]
print('   status counts: ' + ', '.join(f'{k}={v}' for k, v in sorted(sc.items())))
check('F01-master-table-parsed', len(rows) == 128, f'{len(rows)} issue rows')
check('F02-master-only-gained-all_in-notes', all(s in master for s in ['Implemented 2026-10-25', 'Rarity and Candy (decided 2026-10-26', 'Availability (decided 2026-10-26']))
check('F-F03-master-header-not-refreshed', mlines_m[2].startswith('> ') is False or '2026-10-22' in '\n'.join(mlines_m[:8]))
EVID = {
    'MV-script_loop': lambda: not (BY['script_loop']['UtilityEffects'] or BY['script_loop']['StageChanges'] or BY['script_loop']['StatusEffects']),
    'MV-viral_surge': lambda: not (BY['viral_surge']['UtilityEffects'] or BY['viral_surge']['StageChanges'] or BY['viral_surge']['StatusEffects']),
    'MV-wildcard_swap': lambda: not (BY['wildcard_swap']['UtilityEffects'] or BY['wildcard_swap']['StageChanges'] or BY['wildcard_swap']['StatusEffects']),
    'MV-extraction_hit': lambda: '"extraction_hit"' not in ''.join(norm_text(f) for f in (ROOT / 'Assets/Scripts/Combat/Runtime').rglob('*.cs')),
    'E-13': lambda: 'StatusId.BurnedTokens' not in ''.join(norm_text(f) for f in (ROOT / 'Assets/Scripts/Combat/Runtime').rglob('*.cs')),
    'E-28': lambda: h16(norm_text(ENGINE / 'StatusProcessor.cs')) == OCT24['StatusProcessor.cs'],
    'E-11': lambda: not any('HODLed' in (r['StatusEffects'] or '') for r in moves),
    'NP-glitchedmind': lambda: not any('GlitchedMind' in (r['StatusEffects'] or '') for r in moves),
    'NP-unsealed': lambda: not any('Unsealed' in (r['StatusEffects'] or '') for r in moves),
    'BAL-EPIC': lambda: BY['bulwark_blow']['APCost'] == '3' and BY['bulwark_blow']['Power'] == '50',
    'BAL-EMPTY': lambda: not BY['hype_train']['StageChanges'] and not BY['hype_train']['UtilityEffects'],
    'MV-all_in': lambda: 'AllAllies' in ai['UtilityEffects'] and ai['Rarity'] == 'Mythic',
}
for rid, fn in EVID.items():
    if any(r['id'] == rid for r in rows):
        check(f'F04-evidence-{rid}', fn())
    else:
        skip(f'F04-evidence-{rid}', 'row not found')
STALE = {  # (master stale-items claim) -> current CSV truth that the master text has not caught up with
    'ap_drain Uncommon': BY['ap_drain']['Rarity'] == 'Uncommon', 'network_sync Epic': BY['network_sync']['Rarity'] == 'Epic',
    'viral_surge Mythic': BY['viral_surge']['Rarity'] == 'Mythic', 'wildcard_swap 2 AP': BY['wildcard_swap']['APCost'] == '2',
    'jackpot_shot Mythic 58': BY['jackpot_shot']['Rarity'] == 'Mythic' and BY['jackpot_shot']['Power'] == '58',
    'lucky_scatter Common 17 / 3 AP': BY['lucky_scatter']['Rarity'] == 'Common' and BY['lucky_scatter']['Power'] == '17' and BY['lucky_scatter']['APCost'] == '3',
    'shard_scatter Legendary 22 / 4 AP': BY['shard_scatter']['Rarity'] == 'Legendary' and BY['shard_scatter']['Power'] == '22' and BY['shard_scatter']['APCost'] == '4',
    'all_in Mythic (master L576 says Epic)': ai['Rarity'] == 'Mythic' and 'All-In **today and after the change**: Epic' in master}
for k, ok in STALE.items():
    check(f'F05-stale-item-still-unrefreshed: {k}', ok)
epic_hits = sorted(o['id'] for o in BASE if is_hit(o) and o['tier'] == 'Epic')
check('F06-epic-damaging-count-now-8', len(epic_hits) == 8, f'{epic_hits}')

# ---------------------------------------------------------------- tables
if SHOW_TABLES:
    print('\n== TABLES')
    print('\n| Tier | ppm | eligible | 1 in (tier) | 1 in (one move) | days at 10/day | RAM (5/roll) | x vs one Common |')
    for t in TIERS:
        a = ACQ[t]
        print(f"| {t} | {a['tier_ppm']:,} | {a['n']} | {a['rolls_tier']:,.1f} | {a['rolls_move']:,.0f} | {a['days_move']:,.1f} | {a['ram_move']:,.0f} | {a['ratio']:,.0f} |")
    print('\n| Tier | typed hits | median eff/AP | min | max | typeless median | proposed band | median after proposals |')
    for t in TIERS:
        d = [o['eff'] for o in BASE if is_hit(o) and o['tier'] == t and o['type'] != 'None']
        b = band(t)
        print(f"| {t} | {len(d)} | {MED[t]:.1f} | {min(d):.1f} | {max(d):.1f} | {MEDT[t]:.1f} | " if MEDT[t] else f"| {t} | {len(d)} | {MED[t]:.1f} | {min(d):.1f} | {max(d):.1f} | n/a | ", end='')
        print(f"{b[0]:.2f}-{b[1]:.2f} | {MP[t]:.1f} |")
    print('\n| Move | Tier | Type | AP | Power | dmg | rider | cond | eff/AP | flag | rivals | pools | sig | candy |')
    for t in TIERS:
        for o in sorted([o for o in BASE if is_hit(o) and o['tier'] == t], key=lambda o: -o['eff']):
            print(f"| {o['id']} | {t} | {o['type']} | {o['apc']}{'(+ally)' if o['id'] == 'all_in' else ''} | {o['power']} | {o['dmg']:.1f} | {o['rider']:.1f} | {o['cond']:.1f} | {o['eff']:.1f} | {FLAGS[o['id']]} | {','.join(RIV.get(o['id'], []))} | {','.join(o['pool'])} | {'Y' if o['sig'] else ''} | {'Y' if o['candy'] else 'N'} |")
    print('\n| Move | Tier | Change (PROPOSAL) | eff before | eff after | band |')
    for mid, o in AFTER.items():
        b = band(o['tier'], o['type'] != 'None')
        print(f"| {mid} | {o['tier']} | {PROPOSALS[mid][1]} | {PB[mid]['eff']:.1f} | {o['eff']:.1f} | {b[0]:.2f}-{b[1]:.2f} |")
    print('\nUtility (non-damaging) per-AP medians by tier: ' + ', '.join(
        f"{t} {statistics.median([o['per_ap'] for o in BASE if o['tier'] == t and not is_hit(o) and o['per_ap']]) :.1f}" for t in TIERS))
    print('Master open rows: ' + ', '.join(f"{r['id']}[{r['status']}]" for r in OPEN))

print(f'\nTALLY: {len(PASS)} PASS / {len(FAIL)} FAIL')
if FAIL:
    print('FAILED: ' + ', '.join(FAIL))
sys.exit(1 if FAIL else 0)
