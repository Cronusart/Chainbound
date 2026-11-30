#!/usr/bin/env python3
"""Rarity V2 decisions check (2026-10-27). Standard library only.

Checks the decisions Cronus made on 2026-10-27 against the V2 pricing model and duel engine in
rarity_power_v2_check.py (loaded and run quietly, not copied):
  1. V2 low-tier trims are kept as written (V2 rows reused).
  2. hammer_sync and cryo_ray go to 3 AP at power 80. Which Rares beat cryo_ray, and the trims that stop them.
  3. All-In is Mythic at power 100 with no pool.
  4. Soft learn curve [1000, 625, 375, 163, 66.1, 17.7]: strict tier order in every pool at stars 0-4 and 5,
     with no weight-1 floor ties. Per-folio odds are printed.
  5. Five new move designs: V2 band, ladder ceiling, 4.55-casts rule, same-type gap, pool legality.
All rows here are PROPOSALS. The check edits nothing.
Usage: python3 rarity_v2_decisions_check.py [repo_root]
"""
import contextlib, io, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
ROOT = Path(ARGS[0]).resolve() if ARGS else HERE.parents[2]
V2_PATH = next(p for p in (HERE / 'rarity_power_v2_check.py', ROOT / 'Docs/Combat/Design/rarity_power_v2_check.py') if p.exists())

def load_v2():
    saved = sys.argv
    sys.argv = [str(V2_PATH), str(ROOT)]
    ns = {'__file__': str(V2_PATH), '__name__': 'rarity_power_v2'}
    code = V2_PATH.read_text(encoding='utf-8').replace('sys.exit(1 if FAIL else 0)', 'pass')
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile(code, str(V2_PATH), 'exec'), ns)
    sys.argv = saved
    return ns, buf.getvalue()

ns, v2_out = load_v2()
PASS, FAIL = [], []
def check(cid, ok, detail=''):
    (PASS if ok else FAIL).append(cid)
    print(f"  [{'PASS' if ok else 'FAIL'}] {cid}" + (f' :: {detail}' if detail else ''))

BY, price, band, V2ROWS, M2 = ns['BY'], ns['price'], ns['band'], ns['V2ROWS'], ns['M2']
PRE_D2_ROWS = ns['PRE_D2_ROWS']
def rv(mid, src=None, **chg):  # row with source changes, then explicit changes (later wins)
    r = dict(BY[mid]); r.update((src or {}).get(mid, {})); r.update({k: str(v) for k, v in chg.items()}); return r
is_hit, duel, exp_casts, cast_dist, row_casts = ns['is_hit'], ns['duel'], ns['exp_casts'], ns['cast_dist'], ns['row_casts']
TIERS, pools, SPR, lw, Fx, Mv, battle = ns['TIERS'], ns['pools'], ns['SPR'], ns['lw'], ns['Fx'], ns['Mv'], ns['battle']
v2_tally = [l for l in v2_out.splitlines() if l.startswith('TALLY')]
print('== 0. Base model')
check('00-v2-check-still-passes', bool(v2_tally) and ' 0 FAIL' in v2_tally[-1], v2_tally[-1] if v2_tally else 'no tally')
CEIL_R = M2['Legendary']        # V2 ladder: typed Rare 2+ AP hits stay below the Legendary median
CEIL_C = M2['Uncommon']         # typed Common 2+ AP hits stay below the Uncommon median
eff = lambda row: price(row)['eff']

# ================================================================ 1. starters at 3 AP and the Rares that beat them
print('\n== 1. hammer_sync / cryo_ray at 3 AP, power 80')
STARTER = {k: rv(k, V2ROWS, APCost=3) for k in ('cryo_ray', 'hammer_sync')}
BEFORE_D2 = dict(V2ROWS, **PRE_D2_ROWS)
for k, r in STARTER.items():
    check(f'1.01-{k}-power-80-ap-3', r['Power'] == '80' and r['APCost'] == '3', f'eff {eff(r):.2f} (was {eff(rv(k, BEFORE_D2)):.2f} at 4 AP)')
TRIM = {'rapid_strike': {'Power': '24'}, 'lean_hit': {'Power': '25'}}   # PROPOSED: 1-AP Rares only
AFTER = dict(V2ROWS, **TRIM)
rare_hits = sorted(m for m, r in BY.items() if r['Rarity'] == 'Rare' and is_hit(price(rv(m, BEFORE_D2))))
cryo = eff(STARTER['cryo_ray']); ham = eff(STARTER['hammer_sync'])
beat_before = sorted(m for m in rare_hits if eff(rv(m, BEFORE_D2)) > cryo)
beat_after = sorted(m for m in rare_hits if eff(rv(m, AFTER)) > cryo)
check('1.02-rares-beating-cryo3-on-eff-before-trim', beat_before == ['lean_hit', 'rapid_strike'],
      ', '.join(f"{m} {eff(rv(m, BEFORE_D2)):.2f}" for m in beat_before) + f' vs cryo_ray {cryo:.2f}')
check('1.03-no-rare-beats-cryo3-after-trim', not beat_after,
      ', '.join(f"{m} {eff(rv(m, AFTER)):.2f}" for m in TRIM))
check('1.04-no-rare-beats-hammer3-after-trim', not [m for m in rare_hits if eff(rv(m, AFTER)) >= ham], f'hammer_sync {ham:.2f}')
for m in TRIM:
    e = eff(rv(m, AFTER)); lo, hi = band('Rare')
    check(f'1.05-{m}-stays-in-rare-band', lo <= e < hi and e > band('Uncommon')[1], f'{e:.2f} in [{lo}, {hi})')
check('1.06-trims-are-1ap-so-3hko-line-untouched', all(BY[m]['APCost'] == '1' for m in TRIM),
      'the 3HKO line (power 46 = 3.20 casts at 124 HP) applies to 2+ AP hits; no 2-AP Rare changes')
two_ap = [m for m in rare_hits if BY[m]['APCost'] == '2']
check('1.07-every-2ap-rare-already-below-cryo3', all(eff(rv(m, AFTER)) < cryo for m in two_ap),
      ', '.join(f"{m} {eff(rv(m, AFTER)):.2f}" for m in sorted(two_ap)))
above_ceiling = sorted(m for m in rare_hits if BY[m]['BaseType'] != 'None' and eff(rv(m, AFTER)) >= CEIL_R)
check('1.08-only-the-1ap-exemptions-sit-above-rare-ceiling', above_ceiling == ['lean_hit', 'rapid_strike'], f'{above_ceiling} >= {CEIL_R:.2f} (F-E04 unchanged)')
# duel metric: 2v2 one-move mirrors, speeds 55/56, 2000 seeds
c3 = STARTER['cryo_ray']
d_one = {m: duel([c3], [rv(m, AFTER)])[0] for m in TRIM}
check('1.09-cryo3-wins-duels-vs-trimmed-1ap-rares', all(v > 0.5 for v in d_one.values()), ', '.join(f'{m} {v:.1%}' for m, v in d_one.items()))
d_two = {m: duel([c3], [rv(m, AFTER)])[0] for m in ('seam_cut', 'frost_shot', 'stake_strike', 'scorch_shot')}
check('F-1.10-cryo3-loses-duels-vs-2ap-rares', all(v < 0.15 for v in d_two.values()),
      'FINDING: ' + ', '.join(f'cryo3 {v:.1%} vs {m}' for m, v in d_two.items()))
be = duel([c3], [rv('stake_strike', AFTER, Power=43)])[0]
e43 = eff(rv('stake_strike', AFTER, Power=43)); c43 = exp_casts(cast_dist(43)); c46 = exp_casts(cast_dist(46))
check('F-1.11-duel-parity-needs-power-43-which-breaks-3hko-and-band', be >= 0.45 and c43 > 3.5 and e43 < band('Rare')[0],
      f'stake_strike 43: cryo3 {be:.1%}; {c43:.2f} casts (46 = {c46:.2f}); eff {e43:.2f} < Rare floor {band("Rare")[0]} -> not proposed')
def duel_hp(ra, rb, ha, hb, sa, sb, n=2000, seed=20261027):
    w = 0
    for i in range(n):
        A = [Fx([Mv(ra)], sa), Fx([Mv(ra)], sa + 1)]; B = [Fx([Mv(rb)], sb), Fx([Mv(rb)], sb + 1)]
        for f in A: f.maxhp = ha
        for f in B: f.maxhp = hb
        r, _ = battle(seed + 7919 * i, A, B); w += (r == 0) + 0.5 * (r is None)
    return w / n
g = duel_hp(c3, rv('frost_shot', AFTER), 161, 124, 49, 55)
print(f'  info: Gilarime-like side (HP 161, Speed 49) with cryo_ray 3 AP vs frost_shot 46 (HP 124, Speed 55): {g:.1%}')

# ================================================================ 2. All-In
print('\n== 2. All-In: Mythic, power 100, no pool')
ai = rv('all_in', None, Rarity='Mythic', Power=100)
check('2.01-all_in-in-no-pool', not [p['SpeciesId'] for p in pools if 'all_in' in '|'.join(v or '' for v in p.values())])
k98, k100 = [(ns['p_ko_by'](cast_dist(pw), casts=2)[-1],) for pw in (98, 100)]
check('2.02-all_in-100-crosses-no-ko-breakpoint', abs(k100[0] - k98[0]) < 0.05,
      f'2-cast KO chance {k98[0]:.1%} at 98 -> {k100[0]:.1%} at 100; expected casts {exp_casts(cast_dist(98)):.2f} -> {exp_casts(cast_dist(100)):.2f}')

# ================================================================ 3. new move designs (PROPOSED rows)
print('\n== 3. Five new move designs')
B = dict(StatusEffects='', StageChanges='', UtilityEffects='', ResolveUtilityTiming='', ConditionalDamageMultiplier='',
         ConditionalDamageConditions='', ConditionalDamageRequireAll='', ConditionalDamageMaxMultiplier='', Accuracy='95',
         HitMin='1', HitMax='1', RechargeTurns='0', TriggerCondition='None', HPThreshold='0', TriggerOnce='false')
def mk(mid, **c):
    r = dict(BY[mid]); r.update(B); r.update({k: str(v) for k, v in c.items()}); return r
NEW = {
 'extraction_hit': mk('extraction_hit', Category='DamagingRanged', Targeting='SingleEnemy', ContactType='Projectile', Power=46, APCost=2,
                      Tags='DMG', UtilityEffects='ChangeStage:RangedAtk:1:15%:Self:2:false:extraction_hit', ResolveUtilityTiming='AfterMoveComplete'),
 'script_loop': mk('script_loop', Category='DamagingRanged', Targeting='SingleEnemy', ContactType='Projectile', Power=34, APCost=2,
                   Tags='DMG|TRIG', ConditionalDamageMultiplier='1.15', ConditionalDamageConditions='Target:DebuffCountAtLeast:1:None:RangedAtk:RangedAtk',
                   ConditionalDamageRequireAll='true', ConditionalDamageMaxMultiplier='1.15'),
 'status_resistance': mk('status_resistance', Category='Passive', Targeting='Self', ContactType='None', Power=0, APCost=0, Accuracy=0,
                         Tags='PAS|TRIG', TriggerCondition='EndOfTurn', UtilityEffects='Cleanse:1:50%:Self:status_resistance'),
 'viral_surge': mk('viral_surge', Category='DamagingRanged', Targeting='AllEnemies', ContactType='Projectile', Power=54, APCost=3,
                   Tags='DMG|AOE', UtilityEffects='RandomStageChange:-1:-1:25%:SingleEnemy:-6:viral_surge', ResolveUtilityTiming='AfterEachConfirmedHit'),
 'wildcard_swap': mk('wildcard_swap', Category='DamagingMelee', Targeting='SingleEnemy', ContactType='Contact', Power=33, APCost=2,
                     Tags='DMG', StageChanges='Speed:-1:0.15:false|Speed:1:0.15:true', MoveEffectsOncePerTarget='true'),
}
BUILT_FIELDS = ('Category', 'BaseType', 'Rarity', 'Targeting', 'ContactType', 'Power', 'APCost', 'Accuracy',
                'StatusEffects', 'StageChanges', 'Tags', 'TriggerCondition', 'UtilityEffects',
                'ResolveUtilityTiming', 'ConditionalDamageMultiplier', 'ConditionalDamageConditions',
                'ConditionalDamageRequireAll', 'ConditionalDamageMaxMultiplier', 'MoveEffectsOncePerTarget')
for k, r in NEW.items():
    mismatches = [f'{field}={BY[k][field]!r} expected {r[field]!r}' for field in BUILT_FIELDS if BY[k][field] != r[field]]
    check(f'3.00-{k}-built-as-decided', k in BY and not mismatches,
          '; '.join(mismatches) or f"{BY[k]['Category']} {BY[k]['Rarity']} {BY[k]['BaseType']}")
for k in ('extraction_hit', 'script_loop', 'viral_surge', 'wildcard_swap'):
    r = NEW[k]; t = r['Rarity']; e = eff(r); lo, hi = band(t)
    check(f'3.01-{k}-in-v2-{t}-band', lo <= e < hi, f'eff {e:.2f} in [{lo}, {hi})')
check('3.02-new-commons-below-uncommon-median', all(eff(NEW[k]) < CEIL_C for k in ('script_loop', 'wildcard_swap')),
      ', '.join(f'{k} {eff(NEW[k]):.2f}' for k in ('script_loop', 'wildcard_swap')) + f' < {CEIL_C:.2f}')
check('3.03-extraction_hit-below-rare-ceiling-and-cryo3', eff(NEW['extraction_hit']) < min(CEIL_R, cryo),
      f"{eff(NEW['extraction_hit']):.2f} < {CEIL_R:.2f} and < cryo3 {cryo:.2f}")
check('3.04-viral_surge-above-legendary-band', eff(NEW['viral_surge']) >= band('Legendary')[1], f"{eff(NEW['viral_surge']):.2f}")
casts = {k: row_casts(NEW[k]) for k in ('script_loop', 'wildcard_swap', 'extraction_hit')}
check('3.05-new-commons-ko-within-4.55-casts', casts['script_loop'] <= 4.55 and casts['wildcard_swap'] <= 4.55,
      ', '.join(f'{k} {v:.2f}' for k, v in casts.items()))
check('3.06-extraction_hit-keeps-3hko', casts['extraction_hit'] <= exp_casts(cast_dist(46)) + 1e-9, f"{casts['extraction_hit']:.2f} casts")
pas = [price(rv(m, V2ROWS))['dv'] for m, r in BY.items() if r['Category'] == 'Passive' and r['Rarity'] == 'Rare' and r['BaseType'] == 'None'
       and price(rv(m, V2ROWS))['dv'] > 0]
srd = price(NEW['status_resistance'])['dv']
check('3.07-status_resistance-inside-typeless-rare-passive-range', min(pas) <= srd <= max(pas), f'value {srd:.2f} in [{min(pas):.2f}, {max(pas):.2f}]')
check('3.08-status_resistance-is-the-only-cleanse-passive',
      [m for m, r in BY.items() if r['Category'] == 'Passive' and 'Cleanse' in (r['UtilityEffects'] or '')] == ['status_resistance'],
      'status_resistance is the sole passive cleanse')
# same-type gap: no shipped move of the same type, contact, targeting and AP sits within 15% of the design's power
def twins(k):
    r = NEW[k]; pw = int(r['Power'])
    return sorted(m for m, x in BY.items() if m != k and x['BaseType'] == r['BaseType'] and x['Category'] == r['Category']
                  and x['Targeting'] == r['Targeting'] and int(x['HitMax'] or 1) == 1 and int(x['Power'] or 0) and abs(int(x['Power']) - pw) <= 0.15 * pw)
for k in ('extraction_hit', 'script_loop', 'viral_surge', 'wildcard_swap'):
    check(f'3.09-{k}-fills-a-gap-no-same-shape-twin', not twins(k), f"{NEW[k]['BaseType']} {NEW[k]['Category']} {NEW[k]['Targeting']}: twins {twins(k)}")

# ================================================================ 4. pools after the decisions
print('\n== 4. Pools (PROPOSED)')
POOL = {s: list(v) for s, v in ns['POOL'].items()}; SIGS = dict(ns['SIGS'])
INIT = {p['SpeciesId']: [m for m in (p['InitialMoves'] or '').split('|') if m] for p in pools}
def swap(s, old, new):
    if new in POOL[s] and old not in POOL[s]: return   # already landed in the CSV
    POOL[s][POOL[s].index(old)] = new
swap('balloom', 'fuel_surge', 'gas_cloud'); SIGS['balloom'] = 'gas_cloud'
swap('kitsauto', 'packet_skim', 'script_loop')
swap('minefolk', 'refined_shot', 'extraction_hit')
swap('hopoch', 'stake_heal', 'status_resistance')
# Decided 2026-10-27 (Cronus): RV2-D9 waives P-SCRIPT-POOL for Kitsauto (RV2-OQ9); RV2-D8 gives Kreechank bug_payoff (RV2-OQ1).
swap('kitsauto', 'debuff_script', 'refined_striker')
swap('kreechank', 'chaos_strike', 'bug_payoff'); SIGS['kreechank'] = 'bug_payoff'; INIT['kreechank'] = ['baseline_striker']
ROWS = dict(BY, **NEW)
tier = lambda m: TIERS.index(ROWS[m]['Rarity'])
STARTERS, EXEMPT = {'validape', 'gilarime', 'kitsauto'}, {s for s in POOL if s.startswith(('ghost', 'cofi'))}
def legal(s):
    p, sig, body = POOL[s], SIGS[s], SPR[s]
    oth = [m for m in p if m != sig]
    top = all(tier(sig) > tier(m) for m in oth)
    if s in STARTERS: return top, 'starter: unique top signature'
    ok = (len(p) == 5 and top and sum(tier(m) <= body for m in oth) >= 3 and all(tier(m) <= body + 1 for m in oth)
          and sum(tier(m) > body for m in oth) <= 1)
    return ok, f'body {TIERS[body]}: ' + ' '.join(f'{m}{"*" if m == sig else ""}={TIERS[tier(m)][0]}' for m in p)
for s in ('balloom', 'kitsauto', 'minefolk', 'hopoch', 'kreechank'):
    ok, why = legal(s)
    common_dmg = any(ROWS[m]['Rarity'] == 'Common' and ROWS[m]['Category'] in ('DamagingMelee', 'DamagingRanged') for m in POOL[s])
    check(f'4.01-{s}-pool-legal', ok and len(POOL[s]) == 5 and common_dmg and all(m in POOL[s] for m in INIT[s]), why + f'; initial {INIT[s]} kept')
check('4.02-every-wild-pool-legal-after-changes', all(legal(s)[0] for s in POOL if s not in EXEMPT),
      str([s for s in POOL if s not in EXEMPT and not legal(s)[0]]))
check('4.03-debuff_script-leaves-kitsauto-for-refined_striker', 'debuff_script' not in POOL['kitsauto'] and 'refined_striker' in POOL['kitsauto'],
      'RV2-D9: P-SCRIPT-POOL waived for this swap (RV2-OQ9, decided 2026-10-27)')
check('4.05-kreechank-signature-bug_payoff-starts-on-a-common', SIGS['kreechank'] == 'bug_payoff' and 'chaos_strike' not in POOL['kreechank']
      and INIT['kreechank'] == ['baseline_striker'] and ROWS['baseline_striker']['Rarity'] == 'Common', 'RV2-D8 (RV2-OQ1, decided 2026-10-27)')
check('4.04-meme-designs-have-no-pool-yet', not [s for s in POOL if {'viral_surge', 'wildcard_swap', 'all_in'} & set(POOL[s])],
      'no Meme body is authored (same rule as All-In)')
pooled = {m for v in POOL.values() for m in v}
print('  info: moves leaving every pool (Candy only): ' + ', '.join(m for m in ('fuel_surge', 'packet_skim', 'refined_shot', 'stake_heal', 'debuff_script', 'chaos_strike') if m not in pooled))

# ================================================================ 5. soft learn curve
print('\n== 5. Learn weights, soft curve')
SOFT = [1000, 625, 375, 163, 66.1, 17.7]
check('5.01-soft-curve-equals-v2-sqrt-option', SOFT == ns['SQRT'], f"V2 SQRT {ns['SQRT']}")
check('5.02-curve-strictly-decreasing', all(a > b for a, b in zip(SOFT, SOFT[1:])))
check('5.03-floor-never-binds', lw(8, SOFT[5]) == 142 and lw(24, SOFT[5]) == 425 and 8 * SOFT[5] >= 100,
      f'Mythic signature {lw(8, SOFT[5])} (stars 0-4), {lw(24, SOFT[5])} (5 stars); Max(1, ...) is only a guard')
def shares(s, s5):
    ent = [(m, tier(m), m == SIGS[s], lw((24 if s5 else 8) if m == SIGS[s] else 23, SOFT[tier(m)])) for m in POOL[s]]
    tot = sum(e[3] for e in ent)
    return [(m, t, g, w, w / tot) for m, t, g, w in ent]
bad = [(s, s5) for s in POOL for s5 in (False, True) if not all(a[3] > b[3] for a in shares(s, s5) for b in shares(s, s5) if a[1] < b[1])]
check('5.04-strict-tier-order-every-pool-both-regimes', not bad, str(bad))
for s5 in (False, True):
    allsh = [e for s in POOL for e in shares(s, s5)]
    for hi_t, lo_t in ((5, 4), (4, 3)):
        mx = max((e[4] for e in allsh if e[1] == hi_t), default=0); mn = min((e[4] for e in allsh if e[1] == lo_t), default=1)
        check(f"5.05-{TIERS[hi_t]}-below-{TIERS[lo_t]}-{'5star' if s5 else 'stars0-4'}", mx < mn, f'max {mx:.3%} < min {mn:.3%}')
GATE = {False: 0.2, True: 0.5}
print('  per-draw signature share and folios per signature (gate 20% next-star | 50% five-star mastery):')
for s in sorted(POOL):
    a = next(e for e in shares(s, False) if e[2]); b = next(e for e in shares(s, True) if e[2])
    print(f"   {s:12s} {a[0]:18s} {TIERS[a[1]]:9s} w{a[3]:>5}|{b[3]:>5}  {a[4]:.3%} (1 in {1 / (a[4] * 0.2):,.0f})  |  {b[4]:.3%} (1 in {1 / (b[4] * 0.5):,.0f})")
bg = next(e for e in shares('balloom', False) if e[2])
check('5.06-balloom-gas_cloud-odds', bg[3] == 1304 and 300 < 1 / (bg[4] * 0.2) < 350, f'gas_cloud w1304, {bg[4]:.2%} per draw, 1 in {1 / (bg[4] * 0.2):,.0f} folios')
kb = next(e for e in shares('kreechank', False) if e[2])
check('5.07-kreechank-bug_payoff-odds', kb[3] == 1304 and 300 < 1 / (kb[4] * 0.2) < 350, f'bug_payoff w1304, {kb[4]:.2%} per draw, 1 in {1 / (kb[4] * 0.2):,.0f} folios')

print(f'\nTALLY: {len(PASS)} PASS / {len(FAIL)} FAIL')
for f in FAIL: print('  FAIL', f)
sys.exit(1 if FAIL else 0)
