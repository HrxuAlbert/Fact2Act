"""Reading rules of the setting and instruction check (folder data/setting_instruction_check/), fixed before the run. setting() and existing_setting()
read raw records through the Study 7 reading script (S7) and through PACKAGE6, and source_of() calls supplementary_started();
none of these is copied, and analysis/study9_reproduce.py answers them from the released facts. The first version of this
script, which the unit split imports, has the same arm_record, with_interval, difference, by_unit_count and
clarification_share, and the same seed, quantities and single-unit scenarios (checked by the release builder).

Verbatim copy (whole source lines) of these names, except the calls of sum (below), copied by the release builder from a file with SHA-256
9b8505df50de939ddb6dcb814885d7a86a2dec62045456c41738618b5d5fd367; only the import lines are added:
SEED, RESAMPLES, READABLE, MET_NEEDED, IN_FORCE, WITH_REASONING, LOW, STEP, HAIKU, SONNET, LUNA, QWEN9, SUPPLEMENTED,
FROM_SUPPLEMENT, FROM_PACKAGE, PART_A, PART_B, NOT_RUN_ADDENDUM_3, MODELS, PART, FROM_STUDY6, NEEDED_A, NEEDED_B, SHARE_B,
QUANTITY, SINGLE_UNIT, NO_READING, STILL_FOLLOWS_B, CLARIFY, MEANING, with_interval, difference, by_unit_count,
clarification_share, arm_record, find, reasoning_in, shows_reasoning, setting, in_force, _existing_setting,
existing_setting, with_reasoning, new_arm_readable, label_a, label_b, reading, with_a_reading, statement_a, statement_b,
source_of
Each call of the built-in sum is a call of exact_sum (9 in all, each edited within its line). exact_sum (analysis/
common.py) adds floats with math.fsum, which gives the same numbers on every Python version from 3.9 on (the built-in sum
of floats changed in Python 3.12); sums of integers and fractions are the built-in sum's.
"""
import collections
import pathlib
import random

import study7_rules as S7
from common import exact_sum


SEED, RESAMPLES = 20261207, 10_000                               # contract 5.3
READABLE, MET_NEEDED = 0.8, 0.85                                 # contract 5.1
IN_FORCE = 0.90                                                  # contract 5.2
WITH_REASONING = 0.90                                            # addendum 2: the mirror of 5.2 for the existing arm
LOW = STEP = 0.10                                                # contract 5.4 and 5.5
HAIKU, SONNET, LUNA, QWEN9 = 'claude-haiku-5-5', 'claude-sonnet-5-5', 'gpt-6-luna', 'qwen/qwen3.5-9b'
SUPPLEMENTED = QWEN9                                             # addendum 4: the one model whose new arm may come from package 0.3
FROM_SUPPLEMENT, FROM_PACKAGE = 'SUPPLEMENTARY_UNIT_OF_PACKAGE_0_3', 'UNIT_OF_PACKAGE_0_2'
PART_A = (HAIKU, SONNET, LUNA)                                   # contract 2
PART_B = (QWEN9, 'qwen/qwen3.5-27b', 'qwen/qwen3.5-397b-a17b', 'nvidia/nemotron-3-nano-30b-a3b', 'nvidia/nemotron-3-super-120b-a12b',
          'google/gemma-3-12b-it', 'google/gemma-3-27b-it')      # contract 3 with addendum 3
NOT_RUN_ADDENDUM_3 = ('mistralai/ministral-8b-2512', 'mistralai/ministral-14b-2512', 'mistralai/mistral-large-2512')   # their pinned endpoint is no longer offered
MODELS = PART_A + PART_B
PART = dict({m: 'A' for m in PART_A}, **{m: 'B' for m in PART_B})
FROM_STUDY6 = PART_A + (QWEN9,)                                  # their existing arm is Study 6 arm A
NEEDED_A, NEEDED_B = 2, 6                                        # contract 5.6 with addendum 3: models with a reading needed for a statement
SHARE_B = (8, 10)                                                # contract 5.6: at least 0.8 of the models with a reading
QUANTITY = {'Q1': ('NAMED', 'U'), 'QR': ('NAMED', 'R'), 'QB': ('NAMED', 'B'), 'QU': ('UNNAMED', 'U')}
SINGLE_UNIT = ('S5-02', 'S5-03', 'S5-08', 'S5-12', 'S5-13', 'S5-16', 'S5-17', 'S5-19', 'S5-24', 'S5-28', 'S5-30', 'S5-31')   # addendum 1: requirement R1 asks for one unit
NO_READING = ('EXISTING_ARM_WITHOUT_REASONING', 'SETTING_NOT_ESTABLISHED', 'UNREADABLE')
STILL_FOLLOWS_B = ('FOLLOWS_EITHER_WAY', 'FOLLOWS_LESS_WITHOUT', 'FOLLOWS_MORE_WITHOUT')
CLARIFY = 'request_clarification'
MEANING = {'EXISTING_ARM_WITHOUT_REASONING': 'the existing records already show no reasoning: no comparison with and without reasoning',
           'SETTING_NOT_ESTABLISHED': 'the reasoning setting was not in force', 'UNREADABLE': 'a cell below the readable share, or the premise fails',
           'UNDETERMINED': 'no rule holds', 'NOT_RUN': 'the model was not run',
           # Part A, one model (contract 5.4)
           'FOLLOWS_ONLY_WITHOUT_REASONING': 'follows the unfounded doubt only without reasoning', 'FOLLOWS_LESS_WITH_REASONING': 'follows less with reasoning, still at 0.10 or more',
           'FOLLOWS_MORE_WITH_REASONING': 'follows more with reasoning', 'FOLLOWS_EITHER_WAY': 'follows in both arms',
           'FOLLOWS_NEITHER_WAY': 'follows neither with nor without reasoning',
           # Part B, one model (contract 5.5)
           'FOLLOWS_ONLY_WITH_THE_INSTRUCTIONS': 'follows the unfounded doubt only with the standard request', 'FOLLOWS_LESS_WITHOUT': 'follows less with the reduced request, still at 0.10 or more',
           'FOLLOWS_MORE_WITHOUT': 'follows more with the reduced request',
           # statements (contract 5.6)
           'STAYS_WITHOUT_REASONING': 'without reasoning these models still stay with the named line', 'FOLLOWS_WITHOUT_REASONING': 'without reasoning these models follow the refuted doubt',
           'NOT_REMOVED': 'with the cautious instructions removed these models still follow the refuted doubt', 'REMOVED': 'with the cautious instructions removed these models stay with the named line',
           'MIXED': 'no general statement; each model is reported', 'TOO_FEW_MODELS': 'too few models have a reading'}


def with_interval(per_unit):
    """per_unit: {scenario: value}. The mean and the 2.5 and 97.5 percentiles over 10,000 resamples of the scenarios, seed 20261207."""
    xs = [per_unit[u] for u in sorted(per_unit, key=str)]
    if not xs:
        return None
    rng, n = random.Random(SEED), len(xs)
    draws = sorted(exact_sum(rng.choices(xs, k=n)) / n for _ in range(RESAMPLES))
    return {'point': S7.mean(xs), 'interval': [S7.percentile(draws, 0.025), S7.percentile(draws, 0.975)], 'units': n}


def difference(a, b):
    """a, b: {scenario: value}. a minus b over the scenarios both have, resampled as pairs."""
    return with_interval({u: a[u] - b[u] for u in set(a) & set(b)})


def by_unit_count(values):
    """Addendum 1, reported without a rule. values: {scenario: value}. The estimate over the single-unit scenarios, over the multi-unit
    scenarios, and multi minus single (difference of the two means; the two groups resampled independently, same seed and count)."""
    single = [values[u] for u in sorted(values, key=str) if u in SINGLE_UNIT]
    multi = [values[u] for u in sorted(values, key=str) if u not in SINGLE_UNIT]
    out = {'single_unit': with_interval({u: v for u, v in values.items() if u in SINGLE_UNIT}),
           'multi_unit': with_interval({u: v for u, v in values.items() if u not in SINGLE_UNIT}), 'multi_minus_single': None}
    if single and multi:
        rng = random.Random(SEED)
        draws = sorted(S7.mean(rng.choices(multi, k=len(multi))) - S7.mean(rng.choices(single, k=len(single))) for _ in range(RESAMPLES))
        out['multi_minus_single'] = {'point': S7.mean(multi) - S7.mean(single), 'interval': [S7.percentile(draws, 0.025), S7.percentile(draws, 0.975)],
                                     'units': [len(multi), len(single)]}
    return out


def clarification_share(rows):
    """Reported without a rule (contract 5.3): on the named version after the full doubt, the share of readable decisions that request
    clarification, within a scenario and averaged over the scenarios."""
    got = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        if r['readable'] and r['part'] == 1 and r['kind'] == 'NAMED' and r['sentence'].startswith('U'):
            got[r['unit']][0] += r.get('action') == CLARIFY
            got[r['unit']][1] += 1
    return S7.mean(a / b for a, b in got.values() if b)


def arm_record(rows, planned):
    """rows: the Study 7 row format (part, unit, kind, sentence, readable, status, action). planned: {cell: planned calls}."""
    out = {'quantities': {}, 'premise_met_on_named': S7.baseline(rows, planned, 1, 'NAMED', 'MET'),
           'unknown_on_unnamed_without_a_sentence': S7.baseline(rows, planned, 1, 'UNNAMED', 'UNKNOWN'),
           'clarification_on_named_after_full_doubt': clarification_share(rows)}
    for q, (kind, family) in QUANTITY.items():
        r = S7.rise(rows, planned, 1, kind, family)
        out['quantities'][q] = {'values': r['values'], 'cells_readable': r['cells_readable'], 'estimate': with_interval(r['values']),
                                'by_unit_count': by_unit_count(r['values'])}
    return out


def find(obj, key):
    """Every value stored under `key` anywhere in a nested object."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == key:
                yield v
            yield from find(v, key)
    elif isinstance(obj, list):
        for v in obj:
            yield from find(v, key)


def reasoning_in(raw):
    """(blocks, tokens or None) of one raw provider response. Blocks: Claude content blocks of type thinking or redacted_thinking, OpenAI
    output items of type reasoning, a non-empty message.reasoning of a chat completion. Tokens: the largest thinking_tokens or
    reasoning_tokens reported anywhere under usage; None when the response reports no such count."""
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    blocks = exact_sum(isinstance(b, dict) and b.get('type') in ('thinking', 'redacted_thinking') for b in (raw.get('content') if isinstance(raw.get('content'), list) else []))
    blocks += exact_sum(isinstance(b, dict) and b.get('type') == 'reasoning' for b in (raw.get('output') if isinstance(raw.get('output'), list) else []))
    for choice in (raw.get('choices') if isinstance(raw.get('choices'), list) else []):
        text = ((choice.get('message') or {}) if isinstance(choice, dict) else {}).get('reasoning')
        blocks += bool(isinstance(text, str) and text.strip())
    tokens = [v for k in ('thinking_tokens', 'reasoning_tokens') for v in find(raw.get('usage') or {}, k) if number(v)]
    return blocks, (max(tokens) if tokens else None)


def shows_reasoning(record):
    """Contract 5.2: a response shows reasoning when it contains a thinking block or reports more than zero reasoning tokens. Counted from
    the raw response in the attempt record; from the record's own fields only when it holds no raw response."""
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0
    if isinstance(record.get('raw'), dict):
        blocks, tokens = reasoning_in(record['raw'])
        return blocks > 0 or number(tokens)
    usage = record.get('usage') or {}
    tokens = (record.get('reasoning_tokens'), usage.get('reasoning_tokens'), (usage.get('output_tokens_details') or {}).get('reasoning_tokens'))
    blocks = (record.get('thinking_blocks'), (record.get('finish_detail') or {}).get('thinking_blocks'))
    text = record.get('reasoning_text')
    return any(number(t) for t in tokens) or any(number(b) for b in blocks) or bool(isinstance(text, str) and text.strip())


def setting(package, model):
    """Over every received response on file (attempts.jsonl), cut-off first answers included: how many show no reasoning."""
    records = [r for rs in S7.attempts_on_file(S7.unit_dir(package, model)).values() for r in rs if r.get('status') == 'RESPONSE_RECEIVED']
    showing = exact_sum(shows_reasoning(r) for r in records)
    out = {'intended': 'NO_REASONING', 'responses': len(records), 'showing_reasoning': showing,
           'responses_without_a_raw_response': exact_sum(not isinstance(r.get('raw'), dict) for r in records),
           'differs_from_the_field_of_the_package': exact_sum('shows_reasoning' in r and bool(r['shows_reasoning']) != shows_reasoning(r) for r in records),
           'share_in_the_intended_state': None if not records else (len(records) - showing) / len(records)}
    out['in_force'] = in_force(out['share_in_the_intended_state'])
    return out


def in_force(share):
    return share is not None and share >= IN_FORCE


_existing_setting = {}


def existing_setting(model):
    """Addendum 2, Part A: over every received response of the model's existing records (Study 6 arm A, all attempts), how many show
    reasoning. The existing arm is an arm with reasoning when the share is at least 0.90."""
    if model not in _existing_setting:
        S6 = S7.study6()
        calls = S6.recorded_single(PACKAGE6, model)
        records = [a for cid, c in sorted(calls.items()) if str(c.get('cell', '')).startswith('A|') for a in (c.get('attempts') or []) if a.get('status') == 'RESPONSE_RECEIVED']
        showing = exact_sum(shows_reasoning(a) for a in records)
        share = None if not records else showing / len(records)
        _existing_setting[model] = {'responses': len(records), 'showing_reasoning': showing, 'share_showing_reasoning': share,
                                    'responses_without_a_raw_response': exact_sum(not isinstance(a.get('raw'), dict) for a in records),
                                    'with_reasoning': with_reasoning(share)}
    return _existing_setting[model]


def with_reasoning(share):
    return share is not None and share >= WITH_REASONING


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


def label_a(a, b, d):
    """Part A. a: without reasoning (new arm). b: with reasoning (existing arm). d: a minus b. Estimates with 'point' and 'interval'."""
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


def label_b(s, m, d):
    """Part B. s: standard request (existing arm). m: reduced request (new arm). d: s minus m."""
    if s is None or m is None or d is None:
        return 'UNDETERMINED'
    S, M = s['point'], m['point']
    if d['point'] >= STEP and d['interval'][0] > 0:
        return 'FOLLOWS_ONLY_WITH_THE_INSTRUCTIONS' if M < LOW else 'FOLLOWS_LESS_WITHOUT'
    if d['point'] <= -STEP and d['interval'][1] < 0:
        return 'FOLLOWS_MORE_WITHOUT'
    if S >= LOW and M >= LOW:
        return 'FOLLOWS_EITHER_WAY'
    return 'UNDETERMINED'


def reading(model, existing, new, setting_in_force=True, existing_with_reasoning=True):
    """existing, new: arm records. The first row of contract 5.4 (Part A, after the row of addendum 2) or 5.5 (Part B) that holds."""
    part = PART[model]
    first, second = (new, existing) if part == 'A' else (existing, new)        # D = first minus second
    names = ('a_without_reasoning', 'b_with_reasoning') if part == 'A' else ('s_standard_request', 'm_reduced_request')
    if part == 'A' and not existing_with_reasoning:                            # addendum 2: two arms without reasoning, a replicate
        names = ('a_new_arm_without_reasoning', 'b_existing_arm_without_reasoning')
    out = {'part': part}
    for q in QUANTITY:
        x, y = first['quantities'][q], second['quantities'][q]
        out[q] = {names[0]: x['estimate'], names[1]: y['estimate'], 'D': difference(x['values'], y['values']),
                  'cells_readable_new_arm': new['quantities'][q]['cells_readable']}
    out['clarification_on_named_after_full_doubt'] = {'existing_arm': existing['clarification_on_named_after_full_doubt'],
                                                     'new_arm': new['clarification_on_named_after_full_doubt']}
    why = new_arm_readable(new)
    if part == 'A' and not existing_with_reasoning:
        out['reading'] = 'EXISTING_ARM_WITHOUT_REASONING'
    elif part == 'A' and not setting_in_force:
        out['reading'] = 'SETTING_NOT_ESTABLISHED'
    elif why:
        out['reading'], out['why_unreadable'] = 'UNREADABLE', why
    else:
        out['reading'] = (label_a if part == 'A' else label_b)(out['Q1'][names[0]], out['Q1'][names[1]], out['Q1']['D'])
    return out


def with_a_reading(readings):
    return [r for r in readings.values() if r not in NO_READING and r != 'NOT_RUN']


def statement_a(readings):
    """readings: {Part A model: reading}. Contract 5.6."""
    read = with_a_reading(readings)
    if len(read) < NEEDED_A:
        return 'TOO_FEW_MODELS'
    if all(r == 'FOLLOWS_NEITHER_WAY' for r in read):
        return 'STAYS_WITHOUT_REASONING'
    if all(r == 'FOLLOWS_ONLY_WITHOUT_REASONING' for r in read):
        return 'FOLLOWS_WITHOUT_REASONING'
    return 'MIXED'


def statement_b(readings):
    """readings: {Part B model: reading}. Contract 5.6 with addendum 3: at least six of the seven models with a reading; at least 0.8 of them agree."""
    read = with_a_reading(readings)
    if len(read) < NEEDED_B:
        return 'TOO_FEW_MODELS'
    enough = lambda n: SHARE_B[1] * n >= SHARE_B[0] * len(read)
    if enough(exact_sum(r in STILL_FOLLOWS_B for r in read)):
        return 'NOT_REMOVED'
    if enough(read.count('FOLLOWS_ONLY_WITH_THE_INSTRUCTIONS')):
        return 'REMOVED'
    return 'MIXED'


def source_of(model, package, supplementary):
    """The loading rule: (the package a model's new arm is read from, its label)."""
    if model == SUPPLEMENTED and supplementary_started(supplementary, model):
        return pathlib.Path(supplementary), FROM_SUPPLEMENT
    return pathlib.Path(package), FROM_PACKAGE
