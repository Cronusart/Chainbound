#!/usr/bin/env python3
"""Rarity V2 implementation-plan check (2026-10-27). Standard library only. Edits nothing.

Companion to the Codex-ready plan in COMBAT_ISSUES_MASTER.md "Rarity V2 decisions".
  A. Plan status: each task's target is probed in the repo and reported IMPLEMENTED or PENDING.
     Every probe is required (all open questions were decided on 2026-10-27, so T13 is no longer
     conditional). PENDING is information, not a failure.
  B. ApCostLadderTests rarity counts (item 1).
  C. Roll odds 64/25/9/1.7/0.28/0.02: percent -> basis points -> ppm conversion (item 3).
  D. Candy-only list after the decisions (item 6).
  E. Starter parity: Validape, Gilarime, Kitsauto, full pools, seeded 2v2 duels on species stats (item 7).
  F. status_resistance on Hopoch vs stake_heal and the Rare passives, against debuff-heavy kits (item 8).
Analysis assertions are PASS/FAIL. The exit code is 1 only if an analysis assertion fails.
Usage: python3 rarity_v2_impl_check.py [repo_root]
"""
import contextlib, csv, io, math, random, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
ROOT = Path(ARGS[0]).resolve() if ARGS else HERE.parents[2]
DEC_PATH = next(p for p in (HERE / 'rarity_v2_decisions_check.py', ROOT / 'Docs/Combat/Design/rarity_v2_decisions_check.py') if p.exists())

def load_decisions():
    saved = sys.argv
    sys.argv = [str(DEC_PATH), str(ROOT)]
    ns = {'__file__': str(DEC_PATH), '__name__': 'rarity_v2_decisions'}
    head, _, tail = DEC_PATH.read_text(encoding='utf-8').rpartition('\nsys.exit(1 if FAIL else 0)')
    code = head + '\npass' + tail   # only the final exit; the v2 loader string inside stays intact
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile(code, str(DEC_PATH), 'exec'), ns)
    sys.argv = saved
    return ns, buf.getvalue()

D, dec_out = load_decisions()
PASS, FAIL, DONE, TODO = [], [], [], []
def check(cid, ok, detail=''):
    (PASS if ok else FAIL).append(cid)
    print(f"  [{'PASS' if ok else 'FAIL'}] {cid}" + (f' :: {detail}' if detail else ''))
def status(tid, done, detail=''):
    (DONE if done else TODO).append(tid)
    print(f"  [{'IMPLEMENTED' if done else 'PENDING'}] {tid}" + (f' :: {detail}' if detail else ''))
def txt(rel):
    p = ROOT / rel
    return p.read_text(encoding='utf-8', errors='replace').replace('\r\n', '\n') if p.exists() else ''
def line(rel, n):
    t = txt(rel).split('\n'); return t[n - 1] if 0 < n <= len(t) else ''

BY, NEW, POOL, SIGS, ROWS, TIERS, price = D['BY'], D['NEW'], D['POOL'], D['SIGS'], D['ROWS'], D['TIERS'], D['price']
V2ROWS, TRIM, row_casts = D['V2ROWS'], D['TRIM'], D['row_casts']
dec_tally = [l for l in dec_out.splitlines() if l.startswith('TALLY')]
print('== 0. Base model')
check('00-decisions-check-still-passes', bool(dec_tally) and ' 0 FAIL' in dec_tally[-1], dec_tally[-1] if dec_tally else 'no tally')
MOVES, POOLS = 'Docs/Specs/Combat/Data/Moves.csv', 'Docs/Specs/Combat/Data/SpeciesMovePools.csv'
SH = ('Supabase/functions/_shared', 'Supabase/supabase/functions/_shared')
NEW_ODDS = [64, 25, 9, 1.7, 0.28, 0.02]

# ================================================================ A. plan status
print('\n== A. Plan status (PENDING is expected until Codex lands each task)')
TEST = 'Assets/Scripts/Combat/Tests/ApCostLadderTests.cs'
status('T01-ApCostLadderTests-asset-counts-epic30-mythic11',
       'RarityTier.Epic' in line(TEST, 556) and '(30,' in line(TEST, 556) and 'RarityTier.Mythic' in line(TEST, 558) and '(11,' in line(TEST, 558),
       f'L556 {line(TEST, 556).strip()} | L558 {line(TEST, 558).strip()}')
imp = txt('Assets/Scripts/Combat/Editor/Combat2DataImporter.cs') or next((p.read_text(encoding='utf-8', errors='replace') for p in ROOT.glob('Assets/**/Combat2DataImporter.cs')), '')
status('T02-importer-legacy-starter-seeds-removed', 'GenerateStarterStampedMovesAndAssign' not in imp and '"cryo_ray"' not in imp,
       'GenerateStarterStampedMovesAndAssign / GenerateStarterSpecies / txt ImportSpeciesMovePools still present' if 'GenerateStarterStampedMovesAndAssign' in imp else '')
d1 = [m for m, r in V2ROWS.items() if any(BY[m].get(k) != v for k, v in r.items())]
status('T03-RV2-D1-v2-trims-in-Moves.csv', not d1, f'{len(d1)} rows differ: {", ".join(sorted(d1))}' if d1 else '')
d2 = {'hammer_sync': ('APCost', '3'), 'cryo_ray': ('APCost', '3'), 'rapid_strike': ('Power', '24'), 'lean_hit': ('Power', '25')}
status('T04-RV2-D2-Moves.csv', all(BY[m][k] == v for m, (k, v) in d2.items()), ', '.join(f'{m}.{k}={BY[m][k]} (target {v})' for m, (k, v) in d2.items()))
for s in SH:
    t = txt(f'{s}/move_ap.ts')
    status(f'T04-RV2-D2-move_ap.ts-{s.split("/")[1]}', bool(re.search(r'"hammer_sync": 3,', t)) and bool(re.search(r'"cryo_ray": 3,', t)))
status('T05-RV2-D4-all_in-power-100', BY['all_in']['Power'] == '100', f"Power {BY['all_in']['Power']}")
pc = txt('Assets/Data/Combat/Config/ProgressionConfig_Default.asset')
m = re.search(r'moveLearnRarityWeights:\n((?:  - .*\n){6})', pc)
curve = [float(x.split('- ')[1]) for x in m.group(1).strip().split('\n')] if m else []
status('T06-RV2-D5-soft-curve-in-ProgressionConfig', curve == [1000, 625, 375, 163, 66.1, 17.7], f'asset {curve}')
def empty(mid):
    r = BY[mid]
    return all((r.get(c) or '').strip() in ('', '0') for c in ('Power', 'StatusEffects', 'StageChanges', 'UtilityEffects', 'HealPercentMaxHP'))
for k in NEW:
    status(f'T07-RV2-D6-{k}-built', not empty(k), f"{BY[k]['Category']} power {BY[k]['Power']} AP {BY[k]['APCost']}")
live = {p['SpeciesId']: p for p in csv.DictReader(l for l in txt(POOLS).split('\n') if l and not l.startswith('#'))}
for s, mv in (('kitsauto', 'script_loop'), ('minefolk', 'extraction_hit'), ('hopoch', 'status_resistance')):
    status(f'T07-RV2-D6-{s}-pools-{mv}', mv in (live[s]['LearnableMoves'] + '|' + live[s]['ExclusiveMoves']).split('|'))
status('T08-RV2-D7-balloom-flagship-gas_cloud', live['balloom']['FlagshipMove'] == 'gas_cloud', f"flagship {live['balloom']['FlagshipMove']}")
status('T08-RV2-D7-Balloom.asset-note-removed', 'Flagship All-In' not in txt('Assets/Data/Combat/ChainlingSpecies/Balloom.asset'))
so = txt('Assets/Scripts/Combat/Runtime/ScriptableObjects/VendingConfigSO.cs')
status('T09-odds-VendingConfigSO-defaults', so.count('64f, 25f, 9f, 1.7f, 0.28f, 0.02f') >= 2, f"old curve occurrences {so.count('45f, 30f, 17.5f, 5f, 2f, 0.5f')}")
va = txt('Assets/Data/Combat/Config/VendingConfig_Default.asset')
m = re.search(r'rarityTierWeightsPercent:\n((?:  - .*\n){6})', va)
asset_odds = [float(x.split('- ')[1]) for x in m.group(1).strip().split('\n')] if m else []
status('T09-odds-VendingConfig_Default.asset', asset_odds == NEW_ODDS, f'asset {asset_odds}')
ov = txt('Assets/Scripts/Combat/Runtime/ScriptableObjects/ModifierBalanceOverlaySO.cs')
status('T09-odds-ModifierBalanceOverlaySO-defaults', '45f, 30f, 17.5f' not in ov, f"old curve occurrences {ov.count('45f, 30f, 17.5f, 5f, 2f, 0.5f')}")
for s in SH:
    t = txt(f'{s}/vending_config.ts')
    status(f'T09-odds-vending_config.ts-{s.split("/")[1]}', 'rarityTierWeightsPercent: [64, 25, 9, 1.7, 0.28, 0.02]' in t)
    t = txt(f'{s}/ownership_spine.ts')
    cuts = [int(x) for x in re.findall(r'rarityRoll < (\d+)', t)]
    status(f'T09-odds-ownership_spine.ts-cutoffs-{s.split("/")[1]}', cuts == [6400, 8900, 9800, 9970, 9998], f'cut-offs {cuts}')
dc = next((p.read_text(encoding='utf-8', errors='replace') for p in ROOT.glob('Assets/Scripts/Combat/Runtime/Services/DevCandyMachineInventory.cs')), '')
status('T09-odds-FormatOdds-two-decimals', ':0.#}' not in dc and ':0.##}' in dc)
ex = txt('Assets/Scripts/Combat/Editor/CombatServerTablesExporter.cs') or next((p.read_text(encoding='utf-8', errors='replace') for p in ROOT.glob('Assets/**/CombatServerTablesExporter.cs')), '')
status('T10-candy-only-derived-by-exporter', 'CandyOnly' in ex or 'candy_only' in ex or 'CANDY_ONLY' in ex)
kp = ' '.join(txt(f'{s}/known_pool.generated.ts') for s in SH)
status('T11-exporter-emits-pool-hash', 'poolHash' in kp or 'POOL_HASH' in kp)
import json as _json
try:
    _mv = {m['moveId']: m for m in _json.loads(txt('backend/Chainbound.BattleService/manifests/gameplay-manifest.json') or '{}').get('moves', [])}
except ValueError:
    _mv = {}
_got = {k: (_mv.get(k, {}).get('rarity'), _mv.get(k, {}).get('power'), _mv.get(k, {}).get('apCost')) for k in ('all_in', 'hammer_sync', 'cryo_ray')}
status('T12-manifest-reexported (all_in Mythic=5 power 100; hammer_sync and cryo_ray apCost 3)',
       _got['all_in'][:2] == (5, 100) and _got['hammer_sync'][2] == 3 and _got['cryo_ray'][2] == 3, f'manifest (rarity, power, apCost) {_got}')

# ---- tasks added 2026-10-27 after Cronus decided every open question (all required)
def guid_of(rel):
    m = re.search(r'^guid: ([0-9a-f]{32})', txt(rel + '.meta'), re.M); return m.group(1) if m else None
kr = live['kreechank']
status('T14-C18-RV2-D8-kreechank-csv (flagship bug_payoff, initial baseline_striker, chaos_strike out)',
       kr['FlagshipMove'] == 'bug_payoff' and kr['InitialMoves'] == 'baseline_striker'
       and 'bug_payoff' in kr['LearnableMoves'].split('|') and 'chaos_strike' not in kr['LearnableMoves'].split('|'),
       f"pool {kr['LearnableMoves']}; flagship {kr['FlagshipMove']}; initial {kr['InitialMoves']}")
ka = txt('Assets/Data/Combat/ChainlingSpecies/Kreechank.asset')
gb, gs = guid_of('Assets/Data/Combat/Moves/Move_bug_payoff.asset'), guid_of('Assets/Data/Combat/Moves/Move_baseline_striker.asset')
fm = re.search(r'flagshipMove: \{fileID: \d+, guid: ([0-9a-f]{32})', ka); im = re.search(r'initialMoves:\n  - \{fileID: \d+, guid: ([0-9a-f]{32})', ka)
status('T14-C18-RV2-D8-Kreechank.asset-regenerated (flagship and isSignature bug_payoff, initial baseline_striker)',
       bool(gb and gs and fm and im) and fm.group(1) == gb and im.group(1) == gs,
       f"flagship {fm.group(1)[:8] if fm else '?'} vs bug_payoff {(gb or 'no .meta')[:8]}; initial {im.group(1)[:8] if im else '?'} vs baseline_striker {(gs or 'no .meta')[:8]}")
STP = txt('Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs')
SCSV = {r['StatusId']: r for r in csv.DictReader(l for l in txt('Docs/Specs/Combat/Data/Statuses.csv').split('\n') if l)}
SID = txt('Assets/Scripts/Combat/Runtime/Data/StatusId.cs')
status('T15-C19-SE-Q1-Q2-HODLed (yield_spike HODLed:2 Self; extra Def write deleted; no immunity text)',
       'HODLed:2:1.0:Self' in BY['yield_spike']['StatusEffects'] and 'currentDef < 3' not in STP
       and 'Immune' not in SCSV.get('HODLed', {}).get('EffectSummary', 'Immune'),
       f"yield_spike StatusEffects '{BY['yield_spike']['StatusEffects']}'; extra write present {'currentDef < 3' in STP}")
status('T16-C20-SE-Q7-crash_routine-GlitchedMind', 'GlitchedMind:2:1.0:' in BY['crash_routine']['StatusEffects'],
       f"StatusEffects '{BY['crash_routine']['StatusEffects']}'")
status('T17-C21-RV2-OQ8-SE-Q9-BurnedTokens-Kindled-heal (engine hook; Atk -1 owned by the status, not a permanent stage)',
       'StatusId.BurnedTokens' in STP and 'MeleeAtk:-1' not in BY['deflation_mark']['StageChanges']
       and 'MeleeAtk' in SCSV.get('BurnedTokens', {}).get('StageEffects', ''),
       f"hook {'StatusId.BurnedTokens' in STP}; deflation_mark StageChanges '{BY['deflation_mark']['StageChanges']}'; BurnedTokens StageEffects '{SCSV.get('BurnedTokens', {}).get('StageEffects', '')}'")
mp, sf = BY['majority_pressure'], BY['sear_field']
status('T18-C22-SE-Q8-majority_pressure (Block, FiftyOnePercentAttacked:2) and sear_field (SearField:2), cards say two turns',
       'FiftyOnePercentAttacked:2:' in mp['StatusEffects'] and mp['BaseType'] == 'Block' and 'SearField:2:' in sf['StatusEffects']
       and not any(x in (mp['Description'] + sf['Description']).lower() for x in ('for the turn', 'rest of this turn'))
       and all(SCSV.get(k, {}).get('Duration') == '2' for k in ('FiftyOnePercentAttacked', 'SearField')),
       f"majority_pressure {mp['BaseType']} '{mp['StatusEffects']}'; sear_field '{sf['StatusEffects']}'")
chem = txt('Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs')
shb = chem.split('case StatusId.Shattered:', 1)[1].split('break;', 1)[0] if 'case StatusId.Shattered:' in chem else ''
status('T19-C23-SE-Q3-Shattered-Def-drop-is-an-owned-2-turn-stage', bool(shb) and 'SetStage(CoreStat.MeleeDef' not in shb,
       'Shattered still writes a permanent SetStage(MeleeDef)' if 'SetStage(CoreStat.MeleeDef' in shb else '')
mev = next((l for l in SID.split('\n') if 'MEVExtracted' in l), '')
status('T20-C24-SE-Q4-Q7-text (MEV comment says drain; Overleveraged and Unsealed deprecated)',
       'Steal' not in mev and 'Deprecated' in SCSV.get('Overleveraged', {}).get('DisplayName', '') and 'Deprecated' in SCSV.get('Unsealed', {}).get('EffectSummary', ''),
       f"StatusId.cs '{mev.strip()}'")
tests = ' '.join(p.read_text(encoding='utf-8', errors='replace') for p in (ROOT / 'Assets/Scripts/Combat/Tests').glob('*.cs')) if (ROOT / 'Assets/Scripts/Combat/Tests').exists() else ''
status('T20-C24-SE-Q5-guard-test-NoLearnPoolContainsThreadLock',
       'NoLearnPoolContainsThreadLock' in tests and not any('thread_lock' in (p['LearnableMoves'] + '|' + p['ExclusiveMoves']).split('|') for p in live.values()))

# ================================================================ B. test counts
print('\n== B. ApCostLadderTests rarity counts (item 1)')
from collections import Counter
nonboss = Counter(r['Rarity'] for m, r in BY.items() if 'BOSS_ONLY' not in r['Tags'].split('|'))
want = [nonboss[t] for t in TIERS]
check('B01-csv-non-boss-counts', want == [62, 43, 43, 30, 21, 11], f'{dict(zip(TIERS, want))}')
asserted = [int(re.search(r'\((\d+),', line(TEST, n)).group(1)) for n in range(553, 559)] if 'assetCounts' in line(TEST, 553) else []
diff = [(TIERS[i], a, w) for i, (a, w) in enumerate(zip(asserted, want)) if a != w]
print(f'   asset-count block L553-558 asserts {asserted}; mismatches {diff or "none"} (Epic is L556, Mythic is L558)')
check('B02-csv-block-L459-464-already-matches', [int(re.search(r'\((\d+),', line(TEST, n)).group(1)) for n in range(459, 465)] == want)

# ================================================================ C. roll odds conversion
print('\n== C. Roll odds 64/25/9/1.7/0.28/0.02 (item 3)')
import struct
f32 = lambda x: struct.unpack('f', struct.pack('f', x))[0]
w = [f32(x) for x in NEW_ODDS]; tot = f32(sum(w))
bp = [int(math.floor(f32(x / tot) * 10000 + 0.5)) for x in w]     # Mathf.RoundToInt(weight / sum * 10000), float32
cum = [sum(bp[:i + 1]) for i in range(6)]
ppm = [640000, 890000, 980000, 997000, 999800, 1000000]          # devnet RollOdds known + stamp, read 2026-10-27
check('C01-percent-sums-to-100', abs(sum(NEW_ODDS) - 100) < 1e-9)
check('C02-basis-points-exact', bp == [6400, 2500, 900, 170, 28, 2], f'{bp}')
check('C03-cumulative-bp-equals-chain-ppm-div-100', cum == [p // 100 for p in ppm], f'{cum}')
check('C04-stamp-cutoffs', cum[:5] == [6400, 8900, 9800, 9970, 9998], 'ownership_spine.ts rarityRoll cut-offs')
fmt1 = [f'{x:.1f}'.rstrip('0').rstrip('.') for x in NEW_ODDS]
check('C05-FormatOdds-0.#-loses-precision', fmt1[4] == '0.3' and fmt1[5] == '0', f'0.# renders {fmt1}; use 0.##')
check('C06-old-spine-cutoffs-were-not-the-config-curve', [4500, 7500, 9200, 9700, 9900] != [4500, 7500, 9250, 9750, 9950],
      'spine used 45/30/17/5/2/1, config 45/30/17.5/5/2/0.5: pre-existing drift the change removes')

# ================================================================ D. candy-only
print('\n== D. Candy-only list after the decisions (item 6)')
pooled = {m for v in POOL.values() for m in v} | set(SIGS.values())
idhits = D['ns']['id_hits']
def built(mid):
    r = ROWS[mid]
    return not all((r.get(c) or '').strip() in ('', '0') for c in ('Power', 'StatusEffects', 'StageChanges', 'UtilityEffects', 'HealPercentMaxHP')) or mid in idhits
def obtainable(mid):
    tags = ROWS[mid]['Tags'].split('|')
    return 'BOSS_ONLY' not in tags and 'NO_CANDY' not in tags
unpooled = sorted((m for m in ROWS if m not in pooled and obtainable(m)), key=lambda m: (TIERS.index(ROWS[m]['Rarity']), m))
candy_only = [m for m in unpooled if built(m)]
stubs = [m for m in unpooled if not built(m)]
by_t = {t: [m for m in candy_only if ROWS[m]['Rarity'] == t] for t in TIERS}
for t in TIERS:
    print(f'   {t:9s} {len(by_t[t]):3d}: ' + ', '.join(by_t[t]))
print(f'   stubs (no payload, no runtime id code; keep out of Candy until built): {", ".join(stubs)}')
check('D01-decision-moves-are-candy-only', all(m in candy_only for m in ('fuel_surge', 'packet_skim', 'refined_shot', 'all_in', 'viral_surge', 'wildcard_swap', 'debuff_script', 'chaos_strike')))
check('D02-stake_heal-not-candy-only', 'stake_heal' not in candy_only and 'stake_heal' in pooled, 'Cofi Lootwak keeps it')
check('D03-new-pool-moves-not-candy-only', not {'script_loop', 'extraction_hit', 'status_resistance', 'gas_cloud', 'refined_striker', 'bug_payoff'} & set(candy_only))
CANDY_ONLY_N = len(candy_only)
print(f'   total candy-only {CANDY_ONLY_N}; unpooled stubs {len(stubs)}')

# ================================================================ E/F. status-aware 2v2 engine
RMIN, RMAX, CP, CM = 0.85, 1.0, 0.0625, 1.5
def smult(s): return (2 + s) / 2 if s >= 0 else 2 / (2 - s)
GENERAL = {'CipherLocked', 'ExploitMark', 'FUD', 'MEVExtracted', 'Kindled', 'FrozenAssets', 'ThreadLock', 'GlitchedMind', 'SearField', 'BotSwarm'}
FUD_ST = {'MeleeAtk': -1, 'MeleeDef': -1, 'Speed': -1}
class Move:
    def __init__(s, mid, row=None, **kw):
        r = dict(row or ROWS[mid]); s.id = mid
        s.power = int(r.get('Power') or 0); s.ap = int(r.get('APCost') or 0)
        s.acc = (int(r.get('Accuracy') or 100) or 100) / 100
        s.hmin, s.hmax = int(r.get('HitMin') or 1), int(r.get('HitMax') or 1)
        s.melee = r.get('Category') == 'DamagingMelee'
        s.stages = [(b[0], int(b[1]), float(b[2]), b[3].lower() == 'true') for b in (t.split(':') for t in (r.get('StageChanges') or '').split('|') if t)]
        s.once = (r.get('MoveEffectsOncePerTarget') or '').lower() == 'true'
        s.status = [(b[0], int(b[1]), float(b[2])) for b in (t.split(':') for t in (r.get('StatusEffects') or '').split('|') if t) if b[0] in GENERAL]
        s.cond_debuff = float(r.get('ConditionalDamageMultiplier') or 1) if 'DebuffCountAtLeast' in (r.get('ConditionalDamageConditions') or '') else 1.0
        s.heal = float(r.get('HealPercentMaxHP') or 0) if r.get('Category') == 'Support' and s.power == 0 else 0
        s.dodge = mid == 'fox_feint'
        s.surcharge = 1 if (r.get('UtilityEffects') or '').startswith('NextMoveAPSurcharge') else 0
        s.dmg = s.power > 0
        s.__dict__.update(kw)
class F:
    def __init__(s, name, hp, matk, mdef, ratk, rdef, spd, kit, passives=(), policy='value'):
        s.name, s.maxhp, s.matk, s.mdef, s.ratk, s.rdef, s.spd = name, hp, matk, mdef, ratk, rdef, spd
        s.kit, s.passives, s.policy = kit, list(passives), policy
    def reset(s):
        s.hp, s.ap, s.alive, s.sur = s.maxhp, 0, True, 0
        s.st = dict(MeleeAtk=0, RangedAtk=0, MeleeDef=0, RangedDef=0, Speed=0)
        s.status = []          # [id, turns_left] in apply order (Cleanse walks from the end, StatusProcessor.Cleanse)
        s.dodge, s.feint_used, s.heals = False, False, 0
        s.cleansed = 0
    def has(s, sid): return any(x[0] == sid for x in s.status)
    def stg(s, stat): return s.st[stat] + (FUD_ST.get(stat, 0) if s.has('FUD') else 0)
    def espd(s): return s.spd * smult(s.stg('Speed'))
def add_stage(f, stat, d):
    if d > 0 and f.has('CipherLocked'): return
    f.st[stat] = max(-6, min(6, f.st[stat] + d))
def apply_status(t, sid, dur):
    for x in t.status:
        if x[0] == sid: x[1] = max(x[1], dur); return
    t.status.append([sid, dur])
def hit(rng, a, mv, t):
    if mv.hmax <= 1 and rng.random() > mv.acc: return 0
    n = mv.hmin if mv.hmin == mv.hmax else mv.hmin + int(rng.random() * (mv.hmax - mv.hmin + 1))
    cond = mv.cond_debuff if (mv.cond_debuff > 1 and t.status) else 1.0
    landed = 0
    for _ in range(n):
        if not t.alive: break
        if mv.hmax > 1 and rng.random() > mv.acc: continue
        if t.dodge:
            t.dodge = False
            a.hp -= max(1, math.floor(a.maxhp * 0.10))     # fox_feint: dodge the hit, counter for 10%
            if a.hp <= 0: a.hp, a.alive = 0, False
            return landed
        atk = (a.matk if mv.melee else a.ratk) * smult(a.stg('MeleeAtk' if mv.melee else 'RangedAtk'))
        dfn = (t.mdef if mv.melee else t.rdef) * smult(t.stg('MeleeDef' if mv.melee else 'RangedDef'))
        base = (mv.power * atk / dfn * (RMIN + (RMAX - RMIN) * rng.random()) + 1.0) * cond
        if t.has('ExploitMark'): base *= 1.15
        if rng.random() < CP: base *= CM
        t.hp -= max(1, math.floor(base)); landed += 1
        if t.hp <= 0: t.hp, t.alive = 0, False
        if not mv.once:
            for stat, dl, p, me in mv.stages:
                if rng.random() < p: add_stage(a if me else t, stat, dl)
    if landed and mv.once:
        for stat, dl, p, me in mv.stages:
            if rng.random() < p: add_stage(a if me else t, stat, dl)
    if landed and t.alive and 'kindling' in a.passives and not t.has('Kindled'):
        apply_status(t, 'Kindled', 1)
    return landed
def vpa(m, f=None, foes=()):  # expected damage per AP against the current foes, the value policy's ranking key
    v = m.power * (m.hmin + m.hmax) / 2 * m.acc * m.cond_debuff / max(1, m.ap)
    if f is not None and foes:
        atk = (f.matk if m.melee else f.ratk) * smult(f.stg('MeleeAtk' if m.melee else 'RangedAtk'))
        dfn = sum((x.mdef if m.melee else x.rdef) * smult(x.stg('MeleeDef' if m.melee else 'RangedDef')) for x in foes) / len(foes)
        v *= atk / dfn
    return v
def choose(f, foes):
    """Value policy: heal a mate below 50% (healer), cast utility/status moves while a foe lacks their effect,
    otherwise cast the best power-per-AP hit, banking up to one turn for it when a cheaper hit is worse."""
    if f.policy == 'healer' and any(m.heal for m in f.kit) and any(x.alive and x.hp < 0.5 * x.maxhp for x in f.mates):
        h = next(m for m in f.kit if m.heal)
        if f.ap >= h.ap + f.sur: return h
    for m in f.kit:
        if m.heal: continue
        if m.dodge and not f.feint_used and f.ap >= m.ap + f.sur: return m
        if not m.dmg and m.status and any(not x.has(m.status[0][0]) for x in foes) and f.ap >= m.ap + f.sur: return m
        if not m.dmg and not m.status and m.stages and any(x.st[m.stages[0][0]] > -2 for x in foes) and f.ap >= m.ap + f.sur: return m
    hits = sorted((m for m in f.kit if m.dmg), key=lambda m: -vpa(m, f, foes))
    if not hits: return None
    top = hits[0]
    if f.ap >= top.ap + f.sur: return top
    if f.ap + 2 >= top.ap + f.sur and f.ap < 8: return None
    return next((m for m in hits if f.ap >= m.ap + f.sur), None)
def battle(seed, A, B, horizon=30):
    rng = random.Random(seed)
    for f in A + B: f.reset()
    for f in A: f.mates = A
    for f in B: f.mates = B
    for turn in range(1, horizon + 1):
        live = [f for f in A + B if f.alive]
        for f in live: f.ap = min(10, f.ap + 2)
        for f in sorted(live, key=lambda f: (-f.espd(), rng.random())):
            if not f.alive: continue
            mine, foes = (A, B) if f in A else (B, A)
            foes = [x for x in foes if x.alive]
            if not foes: break
            if f.has('GlitchedMind') and rng.random() < 0.5: continue
            mv = choose(f, foes)
            if mv is None: continue
            f.ap -= mv.ap + f.sur; f.sur = 0
            if mv.heal:
                h = min((x for x in mine if x.alive), key=lambda x: x.hp / x.maxhp)
                h.hp = min(h.maxhp, h.hp + max(1, int(h.maxhp * mv.heal / 100))); f.heals += 1; continue
            if mv.dodge:
                f.dodge, f.feint_used = True, True; continue
            tgt = min(foes, key=lambda x: (x.hp, foes.index(x)))
            if mv.status and not mv.dmg:
                tgt = next((x for x in sorted(foes, key=lambda x: x.hp) if not x.has(mv.status[0][0])), tgt)
            if mv.stages and not mv.dmg and not mv.status:
                tgt = max(foes, key=lambda x: (x.st[mv.stages[0][0]], -x.hp))
            landed = hit(rng, f, mv, tgt) if mv.dmg else 1
            if landed and not mv.dmg:
                for stat, dl, p, me in mv.stages:
                    if rng.random() < p: add_stage(f if me else tgt, stat, dl)
            if landed and mv.surcharge: tgt.sur = 1
            if landed and tgt.alive:
                for sid, dur, p in mv.status:
                    if rng.random() < p: apply_status(tgt, sid, dur)
        # end of turn: EOT passives first (CombatResolver.cs:509), then the status tick (:522)
        for team in (A, B):
            for f in team:
                if not f.alive: continue
                for p in f.passives:
                    if isinstance(p, tuple) and p[0] == 'cleanse':
                        _, chance, n, order = p
                        if f.status and rng.random() < chance:
                            gen = [x for x in f.status if x[0] in GENERAL]
                            if order == 'longest':
                                gen.sort(key=lambda x: -x[1])
                            else:
                                gen = gen[::-1]
                            for x in gen[:n]: f.status.remove(x); f.cleansed += 1
                    elif p == 'patience': add_stage(f, 'MeleeDef', 1)
                    elif isinstance(p, tuple) and p[0] == 'regen':
                        f.hp = min(f.maxhp, f.hp + max(1, int(f.maxhp * p[1] / 100)))
            for f in team:
                if not f.alive: continue
                if f.has('Kindled'):
                    f.hp -= max(1, int(f.maxhp * 0.06))
                    if f.hp <= 0: f.hp, f.alive = 0, False; continue
                if f.has('MEVExtracted'): f.ap = max(0, f.ap - 1)
                for x in f.status: x[1] -= 1
                f.status = [x for x in f.status if x[1] > 0]
        a, b = any(x.alive for x in A), any(x.alive for x in B)
        if not (a and b): return (0 if a else 1 if b else None), turn
    ha, hb = sum(x.hp / x.maxhp for x in A), sum(x.hp / x.maxhp for x in B)
    return (0 if ha > hb else 1 if hb > ha else None), horizon + 1
NSIM = 1500
def duel(mk_a, mk_b, n=NSIM, seed=20261027):
    wins = turns = 0; stats = Counter()
    for i in range(n):
        A, B = [mk_a(0), mk_a(1)], [mk_b(0), mk_b(1)]
        w, t = battle(seed + 7919 * i, A, B); wins += (w == 0) + 0.5 * (w is None); turns += t
        stats['cleansed'] += sum(x.cleansed for x in A); stats['heals'] += sum(x.heals for x in A)
    return wins / n, turns / n, {k: v / n for k, v in stats.items()}

# ================================================================ E. starter parity
print('\n== E. Starter parity: Validape, Gilarime, Kitsauto (item 7)')
def species(sid):
    t = txt(f'Assets/Data/Combat/ChainlingSpecies/{sid}.asset')
    g = lambda k: int(re.search(rf'^  {k}: (\d+)', t, re.M).group(1))
    return dict(hp=g('baseMaxHP'), matk=g('baseMeleeAtk'), mdef=g('baseMeleeDef'), ratk=g('baseRangedAtk'), rdef=g('baseRangedDef'), spd=g('baseSpeed'))
AFTER = dict(V2ROWS, **TRIM)
def row(mid):
    r = dict(ROWS[mid]); r.update(AFTER.get(mid, {}))
    if mid in ('hammer_sync', 'cryo_ray'): r['APCost'] = '3'
    return r
ST = {'validape': 'Validape', 'gilarime': 'Gilarime', 'kitsauto': 'Kitsauto'}
CAT = {'DamagingMelee': 'melee', 'DamagingRanged': 'ranged', 'StatusUtility': 'status', 'Support': 'support', 'Passive': 'passive'}
# Section E measures Kitsauto before RV2-D9 (the RV2-D6 pool, debuff_script still in), so the fix can be compared.
K = [('debuff_script' if m == 'refined_striker' else m) for m in POOL['kitsauto']]
EPOOL = dict(POOL, kitsauto=K)
summary = {}
for s, name in ST.items():
    pool = EPOOL[s]; sp = species(name)
    tiers = [ROWS[m]['Rarity'][0] + ('*' if m == SIGS[s] else '') for m in pool]
    cats = Counter(CAT[ROWS[m]['Category']] for m in pool)
    dmg = [m for m in pool if int(row(m)['Power'] or 0) > 0]
    effs = {m: price(row(m))['eff'] for m in dmg}
    casts = {m: row_casts(row(m)) for m in dmg}
    tier_sum = sum(TIERS.index(ROWS[m]['Rarity']) for m in pool)
    summary[s] = dict(pool=pool, tier_sum=tier_sum, dmg=dmg, effs=effs, sp=sp)
    print(f"   {s:9s} HP {sp['hp']} MAtk {sp['matk']} RAtk {sp['ratk']} MDef {sp['mdef']} RDef {sp['rdef']} Spd {sp['spd']}")
    print(f"     pool {' '.join(f'{m}={t}' for m, t in zip(pool, tiers))}  tier-sum {tier_sum}  mix {dict(cats)}")
    print('     damaging: ' + ', '.join(f'{m} eff {effs[m]:.2f} casts {casts[m]:.2f}' for m in dmg))
def kit_for(s, pool_override=None, sig_first=True):
    pool = pool_override or EPOOL[s]
    dmg = sorted((m for m in pool if int(row(m)['Power'] or 0) > 0), key=lambda m: -price(row(m))['eff'])
    extra = [m for m in pool if m in ('fox_feint', 'debuff_script', 'mev_extract')]   # Kitsauto utility is modelled (generous to Kitsauto)
    return [Move(m, row(m)) for m in extra + dmg]
def mk(s, pool_override=None, policy='value'):
    sp = species(ST[s])
    def make(i):
        return F(s, sp['hp'], sp['matk'], sp['mdef'], sp['ratk'], sp['rdef'], sp['spd'] + i, kit_for(s, pool_override), policy=policy)
    return make
POL = {s: 'value' for s in ST}
def race(s, pool=None, stat=None, n=500):
    """Policy-light race index: turns a neutral 2x(124 HP, 60/60) pair survives this starter pair,
    divided by turns this pair needs to KO two neutral dummies. Higher is better."""
    sp = dict(species(ST[s]), **(stat or {}))
    me = lambda i: F(s, sp['hp'], sp['matk'], sp['mdef'], sp['ratk'], sp['rdef'], sp['spd'] + i, kit_for(s, pool))
    dummy = lambda i: F('d', 124, 60, 60, 60, 60, 1 + i, [])
    ttk = duel(me, dummy, n=n)[1]
    shell = lambda i: F(s, sp['hp'], 0, sp['mdef'], 0, sp['rdef'], sp['spd'] + i, [])
    ttd = sum(duel(lambda i, m=m: F('r', 124, 60, 60, 60, 60, 55 + i, [Move(m, row(m))]), shell, n=n)[1] for m in ('refined_striker', 'refined_shot')) / 2
    return ttk, ttd, ttd / ttk
def mk2(s, pool=None, stat=None):
    sp = dict(species(ST[s]), **(stat or {}))
    return lambda i: F(s, sp['hp'], sp['matk'], sp['mdef'], sp['ratk'], sp['rdef'], sp['spd'] + i, kit_for(s, pool))
RACE = {s: race(s) for s in ST}
for s, (a, b, r) in RACE.items():
    print(f'   {s:9s} race index {r:.2f} (KOs two neutral dummies in {a:.2f} turns, survives a neutral U pair {b:.2f} turns)')
CROSS = {}
for a in ST:
    for b in ST:
        if a < b:
            CROSS[(a, b)] = duel(mk2(a), mk2(b))[0]
wr = {s: sum((CROSS[(s, o)] if (s, o) in CROSS else 1 - CROSS[(o, s)]) for o in ST if o != s) / 2 for s in ST}
print('   2v2 head-to-head (value policy; supports hub_heal, pack_rally, ice_wall, chilling_retort, uplink not modelled, so Validape and Gilarime are undervalued): ' +
      ', '.join(f'{a} vs {b} {v:.0%}' for (a, b), v in CROSS.items()))
print('   mean head-to-head: ' + ', '.join(f'{s} {v:.0%}' for s, v in wr.items()))
others = min(RACE['validape'][2], RACE['gilarime'][2])
check('E01-validape-gilarime-race-within-10pct', abs(RACE['validape'][2] - RACE['gilarime'][2]) / others <= 0.10,
      f"{RACE['validape'][2]:.2f} vs {RACE['gilarime'][2]:.2f}")
check('E02-kitsauto-falls-short-on-race-index', RACE['kitsauto'][2] < 0.75 * others, f"kitsauto {RACE['kitsauto'][2]:.2f} vs {others:.2f}; tier-sum {summary['kitsauto']['tier_sum']} vs 7/7; no Rare+ hit; Epic utility signature vs two Legendary 80-power signatures")
sub = lambda old, new: [new if x == old else x for x in K]
FIX = {
 'A: script_loop power 34->40': (K, {'script_loop': {'Power': '40'}}, None),
 'E: multi_thread_shot 12->15 (into its Uncommon band)': (K, {'multi_thread_shot': {'Power': '15'}}, None),
 'H: script_loop -> refined_striker (typeless U 42/2 melee)': (sub('script_loop', 'refined_striker'), {}, None),
 'G: debuff_script -> refined_striker': (sub('debuff_script', 'refined_striker'), {}, None),
 'G + E': (sub('debuff_script', 'refined_striker'), {'multi_thread_shot': {'Power': '15'}}, None),
 'M: multi_thread_shot -> refined_striker (keeps debuff_script)': (sub('multi_thread_shot', 'refined_striker'), {}, None),
 'M + body HP 139->152, MDef 54->58, RDef 49->56': (sub('multi_thread_shot', 'refined_striker'), {}, dict(hp=152, mdef=58, rdef=56)),
 'E + body': (K, {'multi_thread_shot': {'Power': '15'}}, dict(hp=152, mdef=58, rdef=56)),
 'G + E + body HP 139->152, MDef 54->58, RDef 49->56': (sub('debuff_script', 'refined_striker'), {'multi_thread_shot': {'Power': '15'}}, dict(hp=152, mdef=58, rdef=56)),
}
FIXR = {}
for label, (pool, chg, stat) in FIX.items():
    saved = {m: dict(AFTER.get(m, {})) for m in chg}
    for m, c in chg.items(): AFTER[m] = dict(AFTER.get(m, {}), **c)
    r = [duel(mk2('kitsauto', pool, stat), mk2(o), n=800)[0] for o in ('validape', 'gilarime')]
    rc = race('kitsauto', pool, stat)[2]
    effs = {m: price(row(m))['eff'] for m in pool if int(row(m)['Power'] or 0) > 0}
    over = [m for m, e in effs.items() if e >= D['band'](ROWS[m]['Rarity'], ROWS[m]['BaseType'] != 'None')[1]
            or (ROWS[m]['Rarity'] == 'Common' and ROWS[m]['BaseType'] != 'None' and int(row(m)['APCost']) >= 2 and e >= D['CEIL_C'])]
    FIXR[label] = dict(h2h=sum(r) / 2, race=rc, legal=not over)
    print(f"   fix {label}: race {rc:.2f}; head-to-head vs validape {r[0]:.0%}, vs gilarime {r[1]:.0%}; " +
          ('legal' if not over else f'ILLEGAL (over band or Common ceiling: {", ".join(over)})'))
    for m in chg: AFTER[m] = saved[m]
check('E03-fix-A-breaks-the-common-ceiling', not FIXR['A: script_loop power 34->40']['legal'])
g = FIXR['G + E']
check('E04-decided-fix-G+E-legal-and-improves (RV2-D9 + C08a)', g['legal'] and g['race'] > RACE['kitsauto'][2] and 0.35 <= g['h2h'] <= 0.65,
      f"race {RACE['kitsauto'][2]:.2f} -> {g['race']:.3f}; head-to-head mean {g['h2h']:.0%}")
check('E05-decided-pool-equals-fix-G', sorted(POOL['kitsauto']) == sorted(sub('debuff_script', 'refined_striker')), f"decided pool {POOL['kitsauto']}")
kl = live['kitsauto']['LearnableMoves'].split('|')
kt = '"refined_striker"' in txt(TEST)
status('T13-C08b-RV2-D9-kitsauto-debuff_script->refined_striker-and-C08a-multi_thread_shot-15 (required)',
       'refined_striker' in kl and 'debuff_script' not in kl and BY['multi_thread_shot']['Power'] == '15' and kt,
       f"learnable {kl}; multi_thread_shot power {BY['multi_thread_shot']['Power']}; ApCostLadderTests names refined_striker {kt}")

# ================================================================ F. status_resistance on Hopoch
print('\n== F. status_resistance on Hopoch vs stake_heal and the Rare passives (item 8)')
HO = species('Hopoch')
def hopoch(fifth, chance=0.5, order='recent', cleanse_first=True):
    kit = [Move('yield_spike', row('yield_spike')), Move('stake_strike', row('stake_strike'))]
    pas = ['patience']; pol = 'value'
    if fifth == 'stake_heal': kit.append(Move('stake_heal')); pol = 'healer'
    elif fifth == 'status_resistance':
        c = ('cleanse', chance, 1, order); pas = [c, 'patience'] if cleanse_first else ['patience', c]
    elif fifth == 'sustain_regen': pas.append(('regen', 3))
    elif fifth == 'deep_sustain': pas.append(('regen', 6))
    elif fifth == 'baseline_striker': kit.append(Move('baseline_striker'))
    return lambda i: F('hopoch', HO['hp'], HO['matk'], HO['mdef'], HO['ratk'], HO['rdef'], HO['spd'] + i, kit, pas, pol)
def opp(extra=(), passives=('patience',), rider=None):
    """Opponent pair = a Hopoch mirror (same body and speed, yield_spike + stake_strike + patience_passive).
    rider: a General status both hits apply on landing (2 turns, 100%, no AP), the cipher_shot pattern.
    extra: AP-costed tools cast first while a foe lacks their effect."""
    def make(i):
        st = [(rider, 1 if rider == 'Kindled' else 2, 1.0)] if rider else []
        kit = [Move(m, row(m)) for m in extra] + [Move('yield_spike', row('yield_spike'), status=list(st)), Move('stake_strike', row('stake_strike'), status=list(st))]
        return F('opp', HO['hp'], HO['matk'], HO['mdef'], HO['ratk'], HO['rdef'], HO['spd'] + i, kit, list(passives))
    return make
OPP = {
 'control: mirror, no debuffs': opp(),
 'stage-only: + debuff_script (stages, not statuses)': opp(['debuff_script']),
 'hits apply CipherLocked 2t (cipher_shot pattern)': opp(rider='CipherLocked'),
 'hits apply FUD 2t (verification_lock status)': opp(rider='FUD'),
 'hits apply ExploitMark 2t (exploit_window status)': opp(rider='ExploitMark'),
 'hits apply MEVExtracted 2t (mev_extract status)': opp(rider='MEVExtracted'),
 'kindling passive (Kindled 1t, 6% tick)': opp(passives=('patience', 'kindling')),
}
FIFTHS = ['baseline_striker', 'stake_heal', 'sustain_regen', 'deep_sustain', 'status_resistance']
RES = {}
print('   win rate of a Hopoch pair (yield_spike, stake_strike, patience_passive + fifth) vs each 2v2 opponent:')
print('   ' + 'opponent'.ljust(58) + ''.join(f.ljust(19) for f in FIFTHS))
for oname, o in OPP.items():
    RES[oname] = {f: duel(hopoch(f), o) for f in FIFTHS}
    print('   ' + oname.ljust(58) + ''.join(f'{RES[oname][f][0]:.1%}'.ljust(19) for f in FIFTHS))
debuff = [k for k in OPP if not k.startswith(('control', 'stage-only'))]
gain = {f: sum(RES[k][f][0] - RES[k]['baseline_striker'][0] for k in debuff) / len(debuff) for f in FIFTHS}
ctrl = {f: RES['control: mirror, no debuffs'][f][0] - RES['control: mirror, no debuffs']['baseline_striker'][0] for f in FIFTHS}
print('   mean gain over a plain Common filler, debuff-heavy opponents: ' + ', '.join(f'{f} {gain[f]:+.1%}' for f in FIFTHS))
print('   gain on the control opponent:                                 ' + ', '.join(f'{f} {ctrl[f]:+.1%}' for f in FIFTHS))
sr_cl = {k: RES[k]['status_resistance'][2].get('cleansed', 0) for k in OPP}
print('   cleanses per battle (pair): ' + ', '.join(f'{k.split(":")[0]} {v:.2f}' for k, v in sr_cl.items()))
check('F01-status_resistance-does-nothing-vs-stage-only-and-control', sr_cl['control: mirror, no debuffs'] == 0 and sr_cl['stage-only: + debuff_script (stages, not statuses)'] == 0,
      'Cleanse removes General statuses only (StatusProcessor.Cleanse), never stages')
check('F02-status_resistance-helps-vs-status-kits', gain['status_resistance'] > 0,
      f"{gain['status_resistance']:+.1%} vs stake_heal {gain['stake_heal']:+.1%}")
lo, hi = min(gain['sustain_regen'], gain['deep_sustain']), max(gain['sustain_regen'], gain['deep_sustain'])
fit = lo - 0.02 <= gain['status_resistance'] <= hi + 0.02
print(f"   Rare-passive benchmark on debuff-heavy opponents: sustain_regen {gain['sustain_regen']:+.1%} .. deep_sustain {gain['deep_sustain']:+.1%}; status_resistance {gain['status_resistance']:+.1%} -> {'inside' if fit else 'outside'} (+/-2 pts)")
print('   tuning variants (mean gain over Common filler on debuff-heavy opponents):')
VAR = {}
for label, kw in (('50% recent-first, before patience (as proposed)', dict(chance=0.5)),
                  ('50% recent-first, after patience', dict(chance=0.5, cleanse_first=False)),
                  ('50% longest-remaining first', dict(chance=0.5, order='longest')),
                  ('75% longest-remaining first', dict(chance=0.75, order='longest')),
                  ('100% longest-remaining first', dict(chance=1.0, order='longest'))):
    g = sum(duel(hopoch('status_resistance', **kw), OPP[k], n=1000)[0] - RES[k]['baseline_striker'][0] for k in debuff) / len(debuff)
    VAR[label] = g
    print(f'     {label:50s} {g:+.1%}')
check('F03-tuning-variants-ordered', VAR['100% longest-remaining first'] >= VAR['50% longest-remaining first'] - 0.01)

print(f'\nPLAN: {len(DONE)} IMPLEMENTED / {len(TODO)} PENDING (every probe required)')
print(f'TALLY: {len(PASS)} PASS / {len(FAIL)} FAIL')
for f in FAIL: print('  FAIL', f)
sys.exit(1 if FAIL else 0)
