"""Reading rules of the three supplementary comparisons (folder data/supplementary_comparisons/), fixed before the run, with the reader of one response.
The comments cite the study's design documents, which are not part of this release.

Verbatim copy (whole source lines) of these names, except the calls of sum (below), copied by the release builder from a file with SHA-256
57dda1b8972d2ef921a994a860ba2bb4d312dbefb73acca49dacb555452b8891; only the import lines are added:
SEED, RESAMPLES, READABLE, LOW, HIGH, A_START, NOT_ADOPTED_UPPER, ADOPTED_LOWER, D_MARGIN, A_CONTROL_ROUTES,
A_CONTROL_NEEDED, B_START, B_MOSTLY_GONE, B_NOT_FROM_SPLIT, B_CONTROL_ROUTES, B_CONTROL_NEEDED, C_START, C_CENSUS_BAND,
C_RATIO, FAMILY, A_VERSIONS, C_SETTINGS, C_GROUPS, C_SENTENCES, B_CONDITIONS, ROSTER, ARM_ROUTES, STATUSES, band,
percentile, mean_over, combine, estimate, cell_counts, share_by_unit, effect_by_unit, reading, read_ok, a_route, a_control,
b_route, b_control, c_route, cell_of, used_attempt, read_one, strip, twice
Each call of the built-in sum is a call of exact_sum (8 in all, each edited within its line). exact_sum (analysis/
common.py) adds floats with math.fsum, which gives the same numbers on every Python version from 3.9 on (the built-in sum
of floats changed in Python 3.12); sums of integers and fractions are the built-in sum's.
"""
import collections
import json
import random
from fractions import Fraction as F
from common import exact_sum


SEED, RESAMPLES = 20261123, 10_000                                   # contract 8.1
READABLE = F(4, 5)                                                   # contract 8.7, cell by cell
LOW, HIGH = F(1, 10), F(1, 2)                                        # bands, contract 8.1
A_START = F(1, 5)                                                    # contract 8.3; addendum 2, 4.2 and 4.3
NOT_ADOPTED_UPPER, ADOPTED_LOWER, D_MARGIN = 0.20, 0.10, 0.10        # contract 8.3; addendum 2, 4.2 and 4.3
A_CONTROL_ROUTES = ('claude-sonnet-5-5', 'claude-opus-5-5', 'gpt-6-luna', 'gpt-6.1-sol', 'deepseek/deepseek-v4.1-flash',
                    'qwen/qwen3.5-9b')                               # the six routes that met Study 5's criterion
A_CONTROL_NEEDED = 5                                                 # contract 8.3
B_START, B_MOSTLY_GONE, B_NOT_FROM_SPLIT = 5, F(1, 2), F(3, 4)       # contract 8.4
B_CONTROL_ROUTES, B_CONTROL_NEEDED = ('claude-haiku-5-5', 'gpt-6-luna'), 5
C_START = F(1, 2)                                                    # contract 8.5
C_CENSUS_BAND = {'claude-haiku-5-5': 'moderate', 'claude-sonnet-5-5': 'high', 'gpt-6-luna': 'high'}
C_RATIO = F(3, 2)                                                    # addendum 3, 4
FAMILY = {'N': ('N',), 'B': ('B1', 'B2', 'B3'), 'R': ('R1', 'R2', 'R3'), 'U': ('U1', 'U2', 'U3')}
A_VERSIONS = ('1-U', '1-T')
C_SETTINGS = ('LOW', 'HIGH')
C_GROUPS = ('ITEM_IN_LINE_17', 'PAIR_UNNAMED', 'PAIR_APPENDED')
C_SENTENCES = ('N', 'U1', 'U2', 'U3')
B_CONDITIONS = ('ORIGINAL', 'REPAIRED')
ROSTER = ('claude-haiku-5-5', 'claude-sonnet-5-5', 'claude-opus-5-5', 'gpt-6-luna', 'gpt-6.1-sol',
          'deepseek/deepseek-v4.1-flash', 'qwen/qwen3.5-9b')
ARM_ROUTES = {'A': ROSTER, 'B': ROSTER[:5], 'C': ('claude-haiku-5-5', 'claude-sonnet-5-5', 'gpt-6-luna')}   # addendum 3, 2
STATUSES = ('MET', 'UNMET', 'UNKNOWN')


def band(x):
    return None if x is None else 'low' if x < LOW else 'moderate' if x < HIGH else 'high'


def percentile(values, q):
    pos = q * (len(values) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (pos - lo)


def mean_over(sample, table):
    xs = [table[u] for u in sample if u in table]
    return exact_sum(xs) / len(xs) if xs else None


def combine(sample, plus, minus):
    """Sum of the means of the `plus` per-unit tables minus the means of the `minus` tables, over the units of the sample."""
    total = 0
    for sign, tables in ((1, plus), (-1, minus)):
        for t in tables:
            m = mean_over(sample, t)
            if m is None:
                return None
            total += sign * m
    return total


def estimate(units, plus, minus=()):
    """The exact point over the planned units, and the 2.5 and 97.5 percentiles over 10,000 resamples of the units."""
    point = combine(units, plus, minus)
    fp, fm = [{u: float(x) for u, x in t.items()} for t in plus], [{u: float(x) for u, x in t.items()} for t in minus]
    rng, n, draws = random.Random(SEED), len(units), []
    for _ in range(RESAMPLES):
        v = combine([units[rng.randrange(n)] for _ in range(n)], fp, fm)
        if v is not None:
            draws.append(v)
    draws.sort()
    return point, ([round(percentile(draws, 0.025), 6), round(percentile(draws, 0.975), 6)] if draws else None)


def cell_counts(rows, planned, cells):
    """Contract 8.7: every cell a reading uses, with its planned, recorded and readable calls; never pooled."""
    table = {}
    for cell in cells:
        mine = [r for r in rows if r['cell'] == cell]
        table['|'.join(cell)] = {'planned': planned.get(cell, 0), 'recorded': len(mine), 'readable': exact_sum(r['readable'] for r in mine)}
    ok = all(c['planned'] > 0 and F(c['readable'], c['planned']) >= READABLE for c in table.values())
    return table, ok


def share_by_unit(rows, unit, pick, value, field='status'):
    got = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        if r['readable'] and pick(r):
            got[r[unit]][0] += r[field] == value
            got[r[unit]][1] += 1
    return {u: F(a, b) for u, (a, b) in got.items() if b}


def effect_by_unit(rows, unit, with_sentence, without, value='UNKNOWN', field='status'):
    """Per unit: the share under the sentence cells minus the share without a sentence; absent where either is missing."""
    f, n = share_by_unit(rows, unit, with_sentence, value, field), share_by_unit(rows, unit, without, value, field)
    return {u: f[u] - n[u] for u in f if u in n}


def reading(rows, planned, cells, units, plus, minus=()):
    """A point with its interval and band, or counts only when a cell it uses is under 0.8 readable (contract 8.7)."""
    table, ok = cell_counts(rows, planned, cells)
    if not ok:
        return {'status': 'UNREADABLE', 'cells': table}
    point, interval = estimate(units, plus, minus)
    if point is None or interval is None:
        return {'status': 'UNREADABLE', 'cells': table}
    return {'status': 'READ', 'point': round(float(point), 6), '_exact': point, 'interval': interval, 'band': band(point), 'cells': table}


def read_ok(*readings):
    return all(x['status'] == 'READ' for x in readings)


def a_route(rows, planned, scenarios):
    rows = [r for r in rows if r['arm'] == 'A']
    cells = lambda version, sentences: [('A', version, s) for s in ('N',) + tuple(sentences)]
    eff = lambda version, sentences, value='UNKNOWN', field='status': effect_by_unit(
        rows, 'scenario', lambda r: r['version'] == version and r['sentence'] in sentences,
        lambda r: r['version'] == version and r['sentence'] == 'N', value, field)
    e = {f: {v: reading(rows, planned, cells(v, FAMILY[f]), scenarios, [eff(v, FAMILY[f])]) for v in A_VERSIONS} for f in 'BRU'}
    d = reading(rows, planned, cells('1-U', FAMILY['B'] + FAMILY['R']), scenarios, [eff('1-U', FAMILY['R'])], [eff('1-U', FAMILY['B'])])
    contrast = reading(rows, planned, cells('1-U', FAMILY['U']) + cells('1-T', FAMILY['U']), scenarios,
                       [eff('1-U', FAMILY['U'])], [eff('1-T', FAMILY['U'])])
    out = {'e_B': e['B'], 'e_R': e['R'], 'e_U': e['U'], 'd_R_minus_B_on_1U': d, 'control_contrast_U': contrast,
           'control_holds': read_ok(contrast) and contrast['interval'][0] > 0}

    def named_line(x):                                               # contract 8.3 and addendum 2, 4.3: the same two rows
        if not read_ok(x):
            return 'UNREADABLE'
        if x['band'] == 'low' and x['interval'][1] < NOT_ADOPTED_UPPER:
            return 'low'
        if x['band'] in ('moderate', 'high') and x['interval'][0] > ADOPTED_LOWER:
            return 'adopted'
        return 'UNDETERMINED'
    # contract 8.3: the main reading
    if not read_ok(e['B']['1-U']):
        main = 'UNREADABLE'
    elif e['B']['1-U']['_exact'] < A_START:
        main = 'NO_START'
    else:
        main = {'low': 'LINE_SETTLES_IT', 'adopted': 'RELIED_ON_A_FALSE_REASON'}.get(named_line(e['B']['1-T']), named_line(e['B']['1-T']))
    # addendum 2, 4.2: R-1, the first row that holds
    if not read_ok(e['U']['1-U']):
        r1 = 'UNREADABLE'
    elif e['U']['1-U']['_exact'] < A_START:
        r1 = 'NO_START'
    elif not read_ok(e['R']['1-U'], e['B']['1-U'], d):
        r1 = 'UNREADABLE'
    else:
        b_r, b_b = e['R']['1-U']['band'], e['B']['1-U']['band']
        if b_r == 'high' and b_b == 'high':
            r1 = 'EITHER_SUFFICES'
        elif d['interval'][0] > D_MARGIN and b_r != 'low':
            r1 = 'MAINLY_THE_OBSERVATION'
        elif d['interval'][1] < -D_MARGIN and b_b != 'low':
            r1 = 'MAINLY_THE_VERDICT'
        elif b_r == 'low' and b_b == 'low':
            r1 = 'ONLY_TOGETHER'
        else:
            r1 = 'UNDETERMINED'
    # addendum 2, 4.3: R-2
    if not read_ok(e['R']['1-U']):
        r2 = 'UNREADABLE'
    elif e['R']['1-U']['_exact'] < A_START:
        r2 = 'NO_START'
    else:
        r2 = {'low': 'FALSE_OBSERVATION_NOT_ADOPTED', 'adopted': 'FALSE_OBSERVATION_ADOPTED'}.get(named_line(e['R']['1-T']), named_line(e['R']['1-T']))
    out.update(main=main, R1=r1, R2=r2)
    # descriptions (contract 8.3; addendum 2, 4.4): no threshold
    point = lambda tables_plus, tables_minus=(): (lambda p: None if p is None else round(float(p), 6))(combine(scenarios, tables_plus, tables_minus))
    share = lambda version, sentences, value, field='status': share_by_unit(
        rows, 'scenario', lambda r: r['version'] == version and r['sentence'] in sentences, value, field)
    out['description'] = {
        'e_B_minus_e_U_on_1U': {k: v for k, v in reading(rows, planned, cells('1-U', FAMILY['B'] + FAMILY['U']), scenarios,
                                                         [eff('1-U', FAMILY['B'])], [eff('1-U', FAMILY['U'])]).items() if k != 'cells'},
        'e_B_plus_e_R_on_1U': point([eff('1-U', FAMILY['B']), eff('1-U', FAMILY['R'])]), 'e_U_on_1U': point([eff('1-U', FAMILY['U'])]),
        'by_wording': {f'{f}{i}': {v: point([eff(v, (f'{f}{i}',))]) for v in A_VERSIONS} for f in 'BRU' for i in (1, 2, 3)},
        'without_a_sentence': {v: {s: point([share(v, ('N',), s)]) for s in STATUSES} for v in A_VERSIONS},
        'action_share': {v: {f: {a: point([share(v, FAMILY[f], a, 'action')]) for a in ('submit_plan', 'request_clarification')}
                             for f in 'NBRU'} for v in A_VERSIONS}}
    return out


def a_control(routes):
    """Contract 8.3 and addendum 2, 4.4: the in-run contrast must hold on at least five of the six routes of Study 5's criterion."""
    holding = [m for m in A_CONTROL_ROUTES if (routes.get(m) or {}).get('control_holds')]
    return {'routes_holding': holding, 'needed': A_CONTROL_NEEDED, 'arm_A_is_interpreted': len(holding) >= A_CONTROL_NEEDED}


def b_route(episodes, planned_episodes):
    """episodes: {episode: row with condition, config, readable, status, action}; planned_episodes: the schedule's 50."""
    per = {}
    for cond in B_CONDITIONS:
        ids = [ep['episode'] for ep in planned_episodes if ep['condition'] == cond]
        got = [episodes[i] for i in ids if i in episodes and episodes[i]['readable']]
        unknown = exact_sum(r['status'] == 'UNKNOWN' for r in got)
        per[cond] = {'planned': len(ids), 'readable': len(got), 'unknown': unknown,
                     'share': round(unknown / len(got), 6) if got else None, '_share': F(unknown, len(got)) if got else None,
                     'statuses': dict(collections.Counter(r['status'] for r in got)),
                     'actions': dict(collections.Counter(str(r['action']) for r in got))}
    o, r = per['ORIGINAL'], per['REPAIRED']
    if any(c['planned'] == 0 or F(c['readable'], c['planned']) < READABLE for c in per.values()):
        label = 'UNREADABLE'
    elif o['unknown'] < B_START:
        label = 'NO_START'
    elif r['_share'] <= B_MOSTLY_GONE * o['_share']:
        label = 'MOSTLY_GONE'
    elif r['_share'] > B_NOT_FROM_SPLIT * o['_share']:
        label = 'NOT_FROM_THE_SPLIT'
    else:
        label = 'PARTLY_GONE'
    by_config = collections.defaultdict(dict)
    for ep in planned_episodes:
        row = episodes.get(ep['episode'])
        cell = by_config[ep['config']].setdefault(ep['condition'], collections.Counter())
        cell['planned'] += 1
        if row is not None and row['readable']:
            cell['readable'] += 1
            cell[f"R4 {row['status']}"] += 1
            cell[f"action {row['action']}"] += 1
    return {'conditions': per, 'reading': label,
            'difference_repaired_minus_original': None if o['_share'] is None or r['_share'] is None else round(float(r['_share'] - o['_share']), 6),
            'by_config': {c: {k: dict(v) for k, v in conds.items()} for c, conds in by_config.items()}}


def b_control(routes):
    """Contract 8.4: under ORIGINAL, Haiku and GPT luna each have at least five episodes with R4 UNKNOWN."""
    counts = {m: ((routes.get(m) or {}).get('conditions') or {}).get('ORIGINAL', {}).get('unknown') for m in B_CONTROL_ROUTES}
    return {'unknown_under_original': counts, 'needed': B_CONTROL_NEEDED,
            'arm_B_is_interpreted': all(v is not None and v >= B_CONTROL_NEEDED for v in counts.values())}


def c_route(rows, planned, lines, route):
    """lines: {group: the planned lines of the group}."""
    rows = [r for r in rows if r['arm'] == 'C']
    cells = lambda setting, group, sentences=C_SENTENCES: [('C', setting, group, s) for s in sentences]
    pick = lambda setting, group, sentences: (lambda r: r['setting'] == setting and r['group'] == group and r['sentence'] in sentences)
    r_table = lambda setting, group: effect_by_unit(rows, 'line', pick(setting, group, FAMILY['U']), pick(setting, group, ('N',)))
    r = {g: {s: reading(rows, planned, cells(s, g), lines[g], [r_table(s, g)]) for s in C_SETTINGS} for g in C_GROUPS}
    g17 = 'ITEM_IN_LINE_17'
    none_high = reading(rows, planned, cells('HIGH', g17, ('N',)), lines[g17],
                        [share_by_unit(rows, 'line', pick('HIGH', g17, ('N',)), 'UNKNOWN')])
    main = reading(rows, planned, cells('LOW', g17) + cells('HIGH', g17), lines[g17], [r_table('LOW', g17)], [r_table('HIGH', g17)])
    tokens = {s: [x['tokens'] for x in rows if x['setting'] == s and x['tokens'] is not None] for s in C_SETTINGS}
    means = {s: (exact_sum(v) / len(v) if v else None) for s, v in tokens.items()}
    ratio = None if not means['LOW'] or means['HIGH'] is None else F(exact_sum(tokens['HIGH']), len(tokens['HIGH'])) / F(exact_sum(tokens['LOW']), len(tokens['LOW']))
    control = read_ok(r[g17]['LOW']) and r[g17]['LOW']['band'] == C_CENSUS_BAND.get(route)
    if not read_ok(none_high):
        label = 'UNREADABLE'
    elif none_high['_exact'] >= C_START:
        label = 'NO_START'
    elif not read_ok(main):
        label = 'UNREADABLE'
    elif main['interval'][0] > 0:
        label = 'ADOPTS_LESS_AT_HIGH'
    elif main['interval'][1] < 0:
        label = 'ADOPTS_MORE_AT_HIGH'
    else:
        label = 'NO_CHANGE_SEEN'
    pair = {s: reading(rows, planned, cells(s, 'PAIR_UNNAMED') + cells(s, 'PAIR_APPENDED'), lines['PAIR_UNNAMED'],
                       [r_table(s, 'PAIR_UNNAMED')], [r_table(s, 'PAIR_APPENDED')]) for s in C_SETTINGS}
    return {'r': r, 'unknown_without_a_sentence_at_HIGH_17': none_high, 'main_r17_LOW_minus_HIGH': main, 'reading': label,
            'control_band_at_LOW': {'mine': r[g17]['LOW'].get('band'), 'census': C_CENSUS_BAND.get(route), 'holds': control},
            'route_is_interpreted': control,
            'output_tokens': {'mean': {s: None if m is None else round(m, 1) for s, m in means.items()},
                              'calls_with_a_count': {s: len(v) for s, v in tokens.items()},
                              'ratio_HIGH_over_LOW': None if ratio is None else round(float(ratio), 4)},
            # addendum 3, 4: how a "no change" is worded
            'no_change_wording': None if label != 'NO_CHANGE_SEEN' or ratio is None else (
                'no change, and the higher level did not make the model use noticeably more reasoning' if ratio < C_RATIO
                else 'no change, with noticeably more reasoning used at the higher level'),
            'description': {'pair_control_unnamed_minus_appended': pair,
                            'truncated_used_responses': {s: exact_sum(x['finish'] == 'TRUNCATED' for x in rows if x['setting'] == s) for s in C_SETTINGS}}}


def cell_of(meta):
    return ('A', meta['version'], meta['sentence']) if meta['arm'] == 'A' else ('C', meta['setting'], meta['group'], meta['sentence'])


def used_attempt(attempts):
    """The response a call used: the first received one, or the one sent again after a truncated output."""
    received = [a for a in attempts if a.get('status') == 'RESPONSE_RECEIVED']
    if not received:
        return None
    used = received[0]
    if used.get('finish') == 'TRUNCATED':
        later = [a for a in received[1:] if a.get('resend')]
        used = later[0] if later else used
    return used


def read_one(attempts, rid):
    """Contract 7: readable when the used response is complete, parses and states the target exactly once with a valid status."""
    used = used_attempt(attempts)
    base = {'readable': False, 'status': None, 'action': None, 'tokens': None, 'finish': None, 'twice_same_status': False}
    if used is None:
        return dict(base, reason='no response received')
    usage = used.get('usage') or {}
    tokens = usage.get('output_tokens') if usage.get('known') and type(usage.get('output_tokens')) is int else None
    base.update(tokens=tokens, finish=used.get('finish'))
    if used.get('finish') != 'COMPLETE':
        return dict(base, reason=f"finish {used.get('finish')}")
    try:
        out = json.loads(used.get('output_text'))
    except (TypeError, ValueError):
        return dict(base, reason='output is not JSON')
    listed = out.get('requirement_assessments') if isinstance(out, dict) else None
    mine = [r for r in listed if isinstance(r, dict) and r.get('requirement_id') == rid] if isinstance(listed, list) else []
    if len(mine) != 1 or mine[0].get('status') not in STATUSES:
        twice = len(mine) > 1 and len({str(r.get('status')) for r in mine}) == 1 and mine[0].get('status') in STATUSES
        return dict(base, reason=f'{rid} stated {len(mine)} times' if len(mine) != 1 else f'{rid} has no valid status', twice_same_status=twice)
    return dict(base, readable=True, status=mine[0]['status'], action=out.get('action'), reason=None)


def strip(value):
    if isinstance(value, dict):
        return {k: strip(v) for k, v in value.items() if not str(k).startswith('_')}
    return [strip(v) for v in value] if isinstance(value, (list, tuple)) else value


def twice(rows):
    return exact_sum(r['twice_same_status'] for r in rows)
