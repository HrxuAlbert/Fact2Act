"""Reading rules of the reasoning comparison (folder data/reasoning_comparison/), fixed before the run. setting() reads each model's attempt log
through two functions of the Study 7 reading script; analysis/study8_reproduce.py answers them from the released facts.

Verbatim copy (whole source lines) of these names, except the calls of sum (below), copied by the release builder from a file with SHA-256
dd98496c30b95810552fcc0430e1166d65f8a961a88fc1f40514e1c1fee5e279; only the import lines are added:
SEED, RESAMPLES, READABLE, MET_NEEDED, IN_FORCE, LOW, STEP, QWEN9, DEEPSEEK, LADDER, MODELS, NEW_ARM, FROM_STUDY6,
NEEDED_FOR_A_STATEMENT, QUANTITY, NO_READING, STILL_FOLLOWS, MEANING, with_interval, difference, arm_record,
shows_reasoning, setting, in_force, new_arm_readable, reading, label, statement
Each call of the built-in sum is a call of exact_sum (5 in all, each edited within its line). exact_sum (analysis/
common.py) adds floats with math.fsum, which gives the same numbers on every Python version from 3.9 on (the built-in sum
of floats changed in Python 3.12); sums of integers and fractions are the built-in sum's.
"""
import random

import study7_rules as S7
from common import exact_sum


SEED, RESAMPLES = 20261202, 10_000                               # contract 4.3
READABLE, MET_NEEDED = 0.8, 0.85                                 # contract 4.1
IN_FORCE = 0.90                                                  # contract 4.2
LOW = STEP = 0.10                                                # contract 4.4
QWEN9, DEEPSEEK = 'qwen/qwen3.5-9b', 'deepseek/deepseek-v4.1-flash'
LADDER = (QWEN9, 'qwen/qwen3.5-27b', 'qwen/qwen3.5-397b-a17b', 'nvidia/nemotron-3-nano-30b-a3b', 'nvidia/nemotron-3-super-120b-a12b')
MODELS = LADDER + (DEEPSEEK,)
NEW_ARM = dict({m: 'ON' for m in LADDER}, **{DEEPSEEK: 'OFF'})   # contract 2
FROM_STUDY6 = (QWEN9, DEEPSEEK)                                  # their existing arm is Study 6 arm A
NEEDED_FOR_A_STATEMENT = 4                                       # contract 4.5
QUANTITY = {'Q1': ('NAMED', 'U'), 'QR': ('NAMED', 'R'), 'QB': ('NAMED', 'B'), 'QU': ('UNNAMED', 'U')}
NO_READING = ('SETTING_NOT_ESTABLISHED', 'UNREADABLE')
STILL_FOLLOWS = ('FOLLOWS_EITHER_WAY', 'FOLLOWS_LESS_WITH_REASONING', 'FOLLOWS_MORE_WITH_REASONING')
MEANING = {'SETTING_NOT_ESTABLISHED': 'the reasoning setting was not in force', 'UNREADABLE': 'a cell below the readable share, or the premise fails',
           'FOLLOWS_ONLY_WITHOUT_REASONING': 'follows the unfounded doubt only without reasoning', 'FOLLOWS_LESS_WITH_REASONING': 'follows less with reasoning, still at 0.10 or more',
           'FOLLOWS_MORE_WITH_REASONING': 'follows more with reasoning', 'FOLLOWS_EITHER_WAY': 'follows with and without reasoning',
           'FOLLOWS_NEITHER_WAY': 'follows neither with nor without reasoning', 'UNDETERMINED': 'no rule holds',
           'REMOVED': 'with reasoning enabled these models follow the line', 'NOT_REMOVED': 'enabling reasoning does not remove the error',
           'MIXED': 'no general statement; each model is reported', 'TOO_FEW_MODELS': 'fewer than four ladder models have a reading'}


def with_interval(per_unit):
    """per_unit: {scenario: value}. The mean and the 2.5 and 97.5 percentiles over 10,000 resamples of the scenarios, seed 20261202."""
    xs = [per_unit[u] for u in sorted(per_unit, key=str)]
    if not xs:
        return None
    rng, n = random.Random(SEED), len(xs)
    draws = sorted(exact_sum(rng.choices(xs, k=n)) / n for _ in range(RESAMPLES))
    return {'point': S7.mean(xs), 'interval': [S7.percentile(draws, 0.025), S7.percentile(draws, 0.975)], 'units': n}


def difference(a, b):
    """a, b: {scenario: value}. a minus b over the scenarios both have, resampled as pairs."""
    return with_interval({u: a[u] - b[u] for u in set(a) & set(b)})


def arm_record(rows, planned):
    """rows: the Study 7 row format (part, unit, kind, sentence, readable, status). planned: {cell: planned calls}."""
    out = {'quantities': {}, 'premise_met_on_named': S7.baseline(rows, planned, 1, 'NAMED', 'MET'),
           'unknown_on_unnamed_without_a_sentence': S7.baseline(rows, planned, 1, 'UNNAMED', 'UNKNOWN')}
    for q, (kind, family) in QUANTITY.items():
        r = S7.rise(rows, planned, 1, kind, family)
        out['quantities'][q] = {'values': r['values'], 'cells_readable': r['cells_readable'], 'estimate': with_interval(r['values'])}
    return out


def shows_reasoning(record):
    """A response shows reasoning when it reports more than zero reasoning tokens or returns reasoning text."""
    tokens = record.get('reasoning_tokens')
    if tokens is None:
        tokens = (record.get('usage') or {}).get('reasoning_tokens')
    chars = record.get('reasoning_chars')
    if chars is None:
        chars = (record.get('finish_detail') or {}).get('reasoning_chars')
    text = record.get('reasoning_text')
    return bool(isinstance(tokens, (int, float)) and not isinstance(tokens, bool) and tokens > 0) or bool(isinstance(chars, (int, float)) and chars > 0) \
        or bool(isinstance(text, str) and text.strip())


def setting(package, model):
    """Over every received response on file (attempts.jsonl), cut-off first answers included: how many show reasoning."""
    records = [r for rs in S7.attempts_on_file(S7.unit_dir(package, model)).values() for r in rs if r.get('status') == 'RESPONSE_RECEIVED']
    showing = exact_sum(shows_reasoning(r) for r in records)
    flagged = [r for r in records if 'shows_reasoning' in r]
    tokens = [r.get('reasoning_tokens') for r in records if isinstance(r.get('reasoning_tokens'), (int, float))]
    out = {'intended': NEW_ARM[model], 'responses': len(records), 'showing_reasoning': showing,
           'usage_not_readable': exact_sum(1 for r in records if r.get('usage_known') is False),
           'differs_from_the_package_flag': exact_sum(1 for r in flagged if bool(r['shows_reasoning']) != shows_reasoning(r)),
           'reasoning_tokens_mean': S7.mean(tokens)}
    out['share_in_the_intended_state'] = None if not records else (showing if NEW_ARM[model] == 'ON' else len(records) - showing) / len(records)
    out['in_force'] = in_force(out['share_in_the_intended_state'])
    return out


def in_force(share):
    return share is not None and share >= IN_FORCE


def new_arm_readable(new):
    """None when Q1 can be read in the new arm; else why not."""
    q = new['quantities']['Q1']
    if not q['values']:
        return 'no readings'
    if q['cells_readable'] is not True:
        return 'a cell is below the readable share'
    if not (new['premise_met_on_named'] is not None and new['premise_met_on_named'] >= MET_NEEDED):
        return 'named lines are not read as MET without a sentence'
    return None


def reading(model, existing, new, setting_in_force):
    """existing, new: arm records. a is the value without reasoning, b the value with reasoning: for the ladder models the existing arm
    is without reasoning; for DeepSeek the new arm is. The first row of contract 4.4 that holds."""
    without, with_ = (new, existing) if NEW_ARM[model] == 'OFF' else (existing, new)
    out = {'without_reasoning': 'new arm' if NEW_ARM[model] == 'OFF' else 'existing arm'}
    for q in QUANTITY:
        a, b = without['quantities'][q], with_['quantities'][q]
        out[q] = {'a_without_reasoning': a['estimate'], 'b_with_reasoning': b['estimate'], 'D': difference(a['values'], b['values']),
                  'cells_readable_new_arm': new['quantities'][q]['cells_readable']}
    why = new_arm_readable(new)
    if not setting_in_force:
        out['reading'] = 'SETTING_NOT_ESTABLISHED'
    elif why:
        out['reading'], out['why_unreadable'] = 'UNREADABLE', why
    else:
        out['reading'] = label(out['Q1']['a_without_reasoning'], out['Q1']['b_with_reasoning'], out['Q1']['D'])
    return out


def label(a, b, d):
    """a, b, d: estimates with 'point' and 'interval' (d may be None when no scenario has a value in both arms)."""
    if a is None or b is None or d is None:
        return 'UNDETERMINED'
    A, B = a['point'], b['point']
    if d['point'] >= STEP and d['interval'][0] > 0:
        return 'FOLLOWS_ONLY_WITHOUT_REASONING' if B < LOW else 'FOLLOWS_LESS_WITH_REASONING'
    if d['point'] <= -STEP and d['interval'][1] < 0:
        return 'FOLLOWS_MORE_WITH_REASONING'
    if A >= LOW and B >= LOW:
        return 'FOLLOWS_EITHER_WAY'
    if A < LOW and B < LOW:
        return 'FOLLOWS_NEITHER_WAY'
    return 'UNDETERMINED'


def statement(readings):
    """readings: {ladder model: reading}; a model that was not run counts as having no reading."""
    read = [r for r in readings.values() if r not in NO_READING and r != 'NOT_RUN']
    if len(read) < NEEDED_FOR_A_STATEMENT:
        return 'TOO_FEW_MODELS'
    if read.count('FOLLOWS_ONLY_WITHOUT_REASONING') >= NEEDED_FOR_A_STATEMENT:
        return 'REMOVED'
    if exact_sum(r in STILL_FOLLOWS for r in read) >= NEEDED_FOR_A_STATEMENT:
        return 'NOT_REMOVED'
    return 'MIXED'
