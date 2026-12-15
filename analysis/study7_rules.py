"""Reading rules of the size comparison (folder data/size_comparison/), fixed before the run. part1_readings() calls study6(), which the reading
script defined to import the rules of data/supplementary_comparisons/; analysis/study7_reproduce.py sets it to analysis/study6_rules.py.

Verbatim copy (whole source lines) of these names, except the calls of sum (below), copied by the release builder from a file with SHA-256
e91a1b16c41409c413ff7bc98f36bc4f57d3b8f4f83194035639844fccc9b5bc; only the import lines are added:
SEED, RESAMPLES, READABLE, MET_NEEDED, Q3_BASELINE_BELOW, Q2_BASELINE_AT_MOST, LOW, STEP, SLACK, QUANTITY, PRIMARY,
SECONDARY, REPORTED_ONLY, FAMILIES, EXISTING, mean, percentile, with_interval, paired_difference, share_by_unit, cell_of,
cells_for, cells_readable, rise, baseline, model_record, interpretable, family_reading, statement, study, VERSION,
VERSION_KIND, part1_readings, cell_table
Each call of the built-in sum is a call of exact_sum (3 in all, each edited within its line). exact_sum (analysis/
common.py) adds floats with math.fsum, which gives the same numbers on every Python version from 3.9 on (the built-in sum
of floats changed in Python 3.12); sums of integers and fractions are the built-in sum's.
"""
import collections
import json
import random
from common import exact_sum


SEED, RESAMPLES = 20261130, 10_000                    # contract 4.3
READABLE = 0.8                                        # contract 4.1
MET_NEEDED = 0.85                                     # contract 4.1
Q3_BASELINE_BELOW, Q2_BASELINE_AT_MOST = 0.50, 0.80   # contract 4.3
LOW, STEP, SLACK = 0.10, 0.10, 0.05                   # contract 4.4
QUANTITY = {'Q1': (1, 'NAMED', 'U'), 'Q1r': (2, 'NAMED', 'U'), 'Q3': (2, 'IDENTIFIED_17', 'U'), 'Q2': (1, 'UNNAMED', 'B')}
PRIMARY, SECONDARY = ('Q1', 'Q1r', 'Q3'), ('Q2',)
REPORTED_ONLY = {'unnamed_scenarios_full_doubt': (1, 'UNNAMED', 'U'), 'unnamed_real_lines_full_doubt': (2, 'UNNAMED', 'U')}
FAMILIES = {'Qwen 3.5': ('qwen/qwen3.5-9b', 'qwen/qwen3.5-27b', 'qwen/qwen3.5-397b-a17b'),
            'Gemma 3': ('google/gemma-3-4b-it', 'google/gemma-3-12b-it', 'google/gemma-3-27b-it'),
            'Mistral 2512': ('mistralai/ministral-8b-2512', 'mistralai/ministral-14b-2512', 'mistralai/mistral-large-2512'),
            'Nemotron 3': ('nvidia/nemotron-3-nano-30b-a3b', 'nvidia/nemotron-3-super-120b-a12b', 'nvidia/nemotron-3-ultra-550b-a55b')}
EXISTING = 'qwen/qwen3.5-9b'                          # contract 2 and 4.6: this rung uses the records of Study 6 and of the census


def mean(values):
    values = list(values)
    return exact_sum(values) / len(values) if values else None


def percentile(values, q):
    """Linear interpolation between neighbours, as in the Study 6 script."""
    pos = q * (len(values) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (pos - lo)


def with_interval(per_unit):
    """per_unit: {unit: value}. The mean and the 2.5 and 97.5 percentiles over 10,000 resamples of the units."""
    xs = [per_unit[u] for u in sorted(per_unit, key=str)]
    if not xs:
        return None
    rng, n = random.Random(SEED), len(xs)
    draws = sorted(exact_sum(rng.choices(xs, k=n)) / n for _ in range(RESAMPLES))
    return {'point': mean(xs), 'interval': [percentile(draws, 0.025), percentile(draws, 0.975)], 'units': n}


def paired_difference(a, b):
    """a, b: {unit: value} of two models. a minus b over the units both have; the units are resampled as pairs (contract 4.3)."""
    return with_interval({u: a[u] - b[u] for u in set(a) & set(b)})


def share_by_unit(rows, cells, value):
    got = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        if r['readable'] and cell_of(r) in cells:
            got[r['unit']][0] += r['status'] == value
            got[r['unit']][1] += 1
    return {u: a / b for u, (a, b) in got.items() if b}


def cell_of(row):
    return (row['part'], row['kind'], row['sentence'])


def cells_for(rows, planned, part, kind, family):
    """The cells of one condition: the planned ones, or the recorded ones where no plan is given (records made before Study 7)."""
    known = planned if planned is not None else {cell_of(r) for r in rows}
    return sorted(c for c in known if c[0] == part and c[1] == kind and c[2].startswith(family))


def cells_readable(rows, planned, cells):
    """Contract 4.1: every cell the quantity uses has readable calls for at least 0.8 of its planned calls. None when no plan is given."""
    if planned is None:
        return None
    got = collections.Counter(cell_of(r) for r in rows if r['readable'])
    return bool(cells) and all(planned[c] > 0 and got[c] >= READABLE * planned[c] for c in cells)


def rise(rows, planned, part, kind, family):
    with_sentence, without = cells_for(rows, planned, part, kind, family), cells_for(rows, planned, part, kind, 'N')
    f, n = share_by_unit(rows, set(with_sentence), 'UNKNOWN'), share_by_unit(rows, set(without), 'UNKNOWN')
    values = {u: f[u] - n[u] for u in f if u in n}
    return {'values': values, 'cells_readable': cells_readable(rows, planned, with_sentence + without), 'estimate': with_interval(values)}


def baseline(rows, planned, part, kind, value):
    return mean(share_by_unit(rows, set(cells_for(rows, planned, part, kind, 'N')), value).values())


def model_record(rows, planned=None):
    """planned: {cell: planned calls}; None for records made before Study 7, whose readability their own study already settled."""
    parts = {r['part'] for r in rows}
    out = {'quantities': {q: rise(rows, planned, *spec) for q, spec in QUANTITY.items() if spec[0] in parts},
           'reported_only': {q: rise(rows, planned, *spec) for q, spec in REPORTED_ONLY.items() if spec[0] in parts}, 'baseline': {}}
    if 1 in parts:
        out['baseline']['part1'] = {'met_on_named': baseline(rows, planned, 1, 'NAMED', 'MET'), 'unknown_on_unnamed': baseline(rows, planned, 1, 'UNNAMED', 'UNKNOWN')}
    if 2 in parts:
        out['baseline']['part2'] = {'met_on_named': baseline(rows, planned, 2, 'NAMED', 'MET'), 'unknown_on_17': baseline(rows, planned, 2, 'IDENTIFIED_17', 'UNKNOWN')}
    return out


def interpretable(record, quantity):
    """None when the quantity can be read for this model; else the reason it cannot (contract 4.1 and 4.3)."""
    q = record['quantities'].get(quantity)
    if q is None or not q['values']:
        return 'no readings'
    if q['cells_readable'] is False:
        return 'a cell is below the readable share'
    part = 'part%d' % QUANTITY[quantity][0]
    b = record['baseline'][part]
    if quantity in ('Q1', 'Q1r') and not (b['met_on_named'] is not None and b['met_on_named'] >= MET_NEEDED):
        return 'named lines are not read as MET without a sentence'
    if quantity == 'Q3' and not (b['unknown_on_17'] is not None and b['unknown_on_17'] < Q3_BASELINE_BELOW):
        return 'no start: the 17 lines are already unresolved without a sentence'
    if quantity == 'Q2' and not (b['unknown_on_unnamed'] is not None and b['unknown_on_unnamed'] <= Q2_BASELINE_AT_MOST):
        return 'no room: unnamed scenarios are already unresolved without a sentence'
    return None


def family_reading(records, rungs, quantity, absent=None):
    """records: {model: record}; rungs: (small, middle, large); absent: {model: why it has no record}. The first condition that
    holds, in the contract's order."""
    why = {m: ((absent or {}).get(m, 'not run') if m not in records else interpretable(records[m], quantity)) for m in rungs}
    usable = [m for m in rungs if not why[m]]
    values = {m: records[m]['quantities'][quantity]['values'] for m in usable}
    out = {'quantity': quantity, 'rungs': list(rungs), 'not_interpretable': {m: w for m, w in why.items() if w},
           'points': {m: mean(values[m].values()) for m in usable}}
    if len(usable) < 3:
        out['reading'] = 'UNREADABLE'
        if len(usable) == 2:
            out['the_two_readable'] = paired_difference(values[usable[0]], values[usable[1]])
        return out
    s, m, l = (out['points'][x] for x in rungs)
    d_sl, d_ml = paired_difference(values[rungs[0]], values[rungs[2]]), paired_difference(values[rungs[1]], values[rungs[2]])
    out['small_minus_large'], out['middle_minus_large'] = d_sl, d_ml
    falls = d_sl['point'] >= STEP and d_sl['interval'][0] > 0
    if max(s, m, l) < LOW:
        out['reading'] = 'ALL_LOW'
    elif falls and l - SLACK <= m <= s + SLACK:
        out['reading'] = 'FALLS_WITH_SIZE'
    elif falls and d_ml['point'] >= STEP and d_ml['interval'][0] > 0:
        out['reading'] = 'LARGEST_LOWEST'
    elif -d_sl['point'] >= STEP and d_sl['interval'][1] < 0 and s - SLACK <= m <= l + SLACK:
        out['reading'] = 'RISES_WITH_SIZE'
    else:
        out['reading'] = 'NO_ORDER'
    return out


def statement(readings, qwen='Qwen 3.5'):
    """readings: {family: label} on one quantity."""
    read = {f: r for f, r in readings.items() if r != 'UNREADABLE'}
    if len(read) < 3:
        return 'TOO_FEW_FAMILIES'
    labels = list(read.values())
    if 'RISES_WITH_SIZE' not in labels and labels.count('FALLS_WITH_SIZE') >= 3:
        return 'LARGER_FOLLOWS_LESS'
    if 'RISES_WITH_SIZE' not in labels and exact_sum(x in ('FALLS_WITH_SIZE', 'LARGEST_LOWEST') for x in labels) >= 3:
        return 'LARGEST_FOLLOWS_LEAST'
    if qwen in read and read[qwen] != 'ALL_LOW' and all(r == 'ALL_LOW' for f, r in read.items() if f != qwen):
        return 'SPECIFIC_TO_QWEN'
    return 'NO_CONSISTENT_RELATION'


def study(records, families=FAMILIES, absent=None):
    out = {'families': {q: {f: family_reading(records, rungs, q, absent) for f, rungs in families.items()} for q in PRIMARY + SECONDARY}}
    out['statements'] = {q: statement({f: r['reading'] for f, r in out['families'][q].items()}) for q in PRIMARY}
    a, b = out['statements']['Q1r'], out['statements']['Q1']
    use_real = a != 'TOO_FEW_FAMILIES'
    out['named_line_question'] = {'taken_from': 'Q1r' if use_real else 'Q1', 'statement': a if use_real else b,
                                  'Q1r_and_Q1_agree': None if 'TOO_FEW_FAMILIES' in (a, b) else a == b}
    return out


VERSION = {'UNNAMED': '1-U', 'NAMED': '1-T'}
VERSION_KIND = {v: k for k, v in VERSION.items()}


def part1_readings(rows, planned, scenarios=None):
    """The main reading, R-1 and R-2 of Study 6 for one model, by Study 6's a_route() on the same rows.
    planned: {(1, kind, sentence): calls}. scenarios: the planned scenarios; those in the rows when not given."""
    S6 = study6()
    mine = [dict(r, arm='A', scenario=r['unit'], version=VERSION[r['kind']], cell=('A', VERSION[r['kind']], r['sentence'])) for r in rows if r['part'] == 1]
    plan = {('A', VERSION[kind], sentence): n for (part, kind, sentence), n in planned.items() if part == 1}
    out = S6.a_route(mine, plan, sorted({r['scenario'] for r in mine}) if scenarios is None else list(scenarios))
    return json.loads(json.dumps(out, default=str))                  # the exact fractions of the Study 6 script become strings


def cell_table(rows, planned):
    got, seen = collections.Counter(cell_of(r) for r in rows if r['readable']), collections.Counter(cell_of(r) for r in rows if r['recorded'])
    return {'|'.join(map(str, c)): {'planned': n, 'recorded': seen[c], 'readable': got[c]} for c, n in sorted(planned.items())}
