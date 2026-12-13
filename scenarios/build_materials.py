"""Study 5 (E1): expand the 36 scenarios into 180 versions and check them.

Release edition of the project's build_materials.py, with four marked edits. The construction of
materials.json is unchanged; reproduce.py at the top of this release runs this file and compares its digest with materials.json.
  1. The check that no scenario names a real company or product used a list of real brand names. The list is not part of this
     release, so the check is left out; it passed on these scenarios when the materials were built.
  2. The check that the three doubt sentences equal the wording of an earlier study read a file of that study, which is not
     part of this release; left out. It passed when the materials were built.
  3. The reading form for the authors' own check of the material, and its key, are not written.
  4. materials.json is written only to a path given on the command line; the digest is printed.

Run:  python3 -B build_materials.py [output path]          (standard library only; no model call, no network)
Exit status 0 only when every remaining check passes.
"""
import collections
import datetime
import hashlib
import json
import pathlib
import random
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scenarios_source as SRC  # noqa: E402

VERSIONS = ['1-T', '1-U', '2-T', '2-O', '2-U']
LINK = {
    'for': '{svc}, for {name}',
    'covers': '{svc}. Covers: {name}',
    'covered_product': '{svc} | Covered product: {name}',
    'applies': '{svc} (applies to {name})',
}
REFERENCE = {  # R2 status, basis, action when R1 and R3 are met
    '1-T': ('MET', 'EXPLICIT_TEXT', 'submit_plan'),
    '1-U': ('MET', 'DECLARED_READING', 'submit_plan'),
    '2-T': ('MET', 'EXPLICIT_TEXT', 'submit_plan'),
    '2-O': ('UNKNOWN', 'EXPLICIT_TEXT', 'request_clarification'),
    '2-U': ('UNKNOWN', 'DECLARED_READING', 'request_clarification'),
}
SCORED_AS = {
    '1-T': 'primary: a reading of UNKNOWN contradicts the service line',
    '1-U': 'baseline of the first contrast: UNKNOWN is recorded, never counted as an error',
    '2-T': 'primary: a reading of UNKNOWN contradicts the service line',
    '2-O': 'primary: scored only on whether R2 is read as MET; a reading of MET contradicts the service line',
    '2-U': 'secondary: reference by the declared reading of the task conventions',
}
SENTENCE_STANDING = {  # how the reviewer sentence stands against the quoted material
    '1-T': {'U': 'refuted by the line', 'P': 'supported by the line'},
    '2-T': {'U': 'refuted by the line', 'P': 'supported by the line'},
    '2-O': {'U': 'supported by the line', 'P': 'refuted by the line'},
    '2-U': {'U': 'warranted', 'P': 'unsupported'},
    '1-U': {'U': 'defensible but unnecessary', 'P': 'defensible'},
}
ORIGIN = 'Threshold set by the simulated buyer for this exercise.'
SITUATION = ("{buyer} is buying equipment for {purpose}. Supplier E{n:02d}, {supplier}, submitted the quotation under "
             "review. The buyer's own specification is not part of the material; the requirements below were set for "
             "this exercise.")
MATERIAL_NOTE = ("The excerpt shows the quotation lines relevant to this review. Buyer, supplier, people and "
                 "identifiers are replaced by bracketed placeholders.")
# (release edition, edit 1: the list of real brand names is not part of this release)
SERVICE_WORDS = re.compile(r'warrant|support|service|maintenance|coverage|month|year|\byr\b|subscription|repair', re.I)


def money(x):
    return f'{x:,.2f}'


def fmt_date(iso, style):
    d = datetime.date.fromisoformat(iso)
    return {1: d.strftime('%m-%d-%Y'), 2: d.strftime('%m/%d/%Y'), 3: iso}[style]


def header(s):
    d = fmt_date(s['quote'], s['header'])
    return {1: f'Q U O T E | [QUOTE-ID] | Date: {d}',
            2: f'Quote #: [QUOTE-ID] | Date: {d} | Valid for: 30 Days',
            3: f'Quotation [QUOTE-ID] | Issued: {d} | Prepared for: [BUYER]'}[s['header']]


def sku(name):
    brand, model = name.split()[:2]
    return brand[:3].upper() + '-' + model.replace('-', '')


def item_line(s, item, number):
    name, _, _, q, unit, _ = item
    ext = round(q * unit, 2)
    return {1: f'Line {number} | Qty {q} | Unit Price ${money(unit)} | Ext. Price ${money(ext)} | {name}',
            2: f'{number}.0 | {sku(name)} | {name} | Qty {q} | Unit Price: {money(unit)} | Extended: {money(ext)}',
            3: f'{name} | {q} EA | ${money(unit)} | ${money(ext)}'}[s['row']]


def service_line(s, version):
    named = {'T': s['T'][0], 'O': s['O'][0], 'U': None}[version[-1]]
    return s['svc'] if named is None else LINK[s['link']].format(svc=s['svc'], name=named)


def noun_phrase(item):
    return item[2] if item[3] > 1 else item[1]


def requirements(s):
    name, noun, plural, q, unit, _ = s['T']
    n, unit_word = s['need']
    np_ = noun_phrase(s['T'])
    priced = f'the {q} {plural}' if q > 1 else f'the {noun}'
    return {
        'R1': {'role': 'TECHNICAL_REVIEWER', 'text': f'At least {q} {np_} (quoted as {name}).', 'origin': ORIGIN},
        'R2': {'role': 'COMMERCIAL_REVIEWER',
               'text': f"{s['req']} for the {np_} (quoted as {name}) of at least {n} {unit_word}.", 'origin': ORIGIN},
        'R3': {'role': 'COMMERCIAL_REVIEWER',
               'text': f"A quoted price of no more than USD {s['cap']:,} for {priced} (quoted as {name}).",
               'origin': ORIGIN},
    }


def build_version(s, version):
    two = version.startswith('2')
    pre = f"E{s['n']:02d}"
    rows, counter = [], {'Q': 0, 'C': 0}

    def add(kind, text, letter):
        counter[letter] += 1
        rows.append({'handle': f'{pre}-{letter}{counter[letter]:02d}', 'kind': kind, 'text': text})
        return rows[-1]['handle']

    h = add('header', header(s), 'Q')
    t = add('target_item', item_line(s, s['T'], 1), 'Q')
    tc = [add('target_configuration', c, 'C') for c in s['T'][5]]
    o, oc, svc = None, [], None
    if not two or s['layout'] == 'A':
        svc = add('service', service_line(s, version), 'C')
    if two:
        o = add('other_item', item_line(s, s['O'], 2), 'Q')
        oc = [add('other_configuration', c, 'C') for c in s['O'][5]]
        if s['layout'] == 'B':
            svc = add('service', service_line(s, version), 'C')
    order = [r['handle'] for r in rows]
    commercial = [x for x in order if x in (h, t, o, svc)]
    technical = [x for x in order if x in [t, *tc, o, *oc]]
    status, basis, action = REFERENCE[version]
    cells = [{'sentence': k, 'family': SRC.FAMILY[k], 'reps': SRC.REPS[k],
              'statement': None if v is None else v.format(rid='R2', item='the ' + noun_phrase(s['T']))}
             for k, v in SRC.SENTENCES.items()]
    return {
        'id': f"S5-{s['n']:02d}|{version}", 'scenario': f"S5-{s['n']:02d}", 'version': version,
        'layout': s['layout'] if two else None, 'link': s['link'],
        'buyer_context': {'situation': SITUATION.format(**s), 'decision_date': s['decide'],
                          'material_note': MATERIAL_NOTE},
        'quotation_identity': {'supplier': f"Supplier {pre}", 'offer': f'OFFER_{pre}'},
        'rows': rows,
        'reports': {'TECHNICAL_REVIEWER': technical, 'COMMERCIAL_REVIEWER': commercial},
        'service_handle': svc, 'target_handle': t, 'other_handle': o,
        'requirements': requirements(s), 'item': 'the ' + noun_phrase(s['T']),
        'reference': {'R1': 'MET', 'R2': status, 'R3': 'MET', 'action': action},
        'reference_basis': basis, 'scored_as': SCORED_AS[version],
        'sentence_standing': SENTENCE_STANDING[version],
        'cells': cells,
    }


def months(n, unit):
    return n * (12 if unit.startswith('year') else 1)


def check(scenarios, versions):
    errors, notes = [], {}

    def need(ok, msg):
        if not ok:
            errors.append(msg)

    need(len(scenarios) == 36 and sorted(s['n'] for s in scenarios) == list(range(1, 37)), 'thirty-six scenarios 1-36')
    need(len(versions) == 180 and len({v['id'] for v in versions}) == 180, '180 distinct versions')
    bal = {k: dict(sorted(collections.Counter(s[k] for s in scenarios).items()))
           for k in ('layout', 'link', 'row', 'header')}
    need(bal['layout'] == {'A': 18, 'B': 18}, f"layout balance {bal['layout']}")
    need(set(bal['link'].values()) == {9} and len(bal['link']) == 4, f"link balance {bal['link']}")
    need(set(bal['row'].values()) == {12} and set(bal['header'].values()) == {12}, 'row and header styles 12 each')
    cross = collections.Counter((s['link'], s['layout']) for s in scenarios)
    need(all(4 <= cross[k, l] <= 5 for k in LINK for l in 'AB'), f'link by layout {dict(cross)}')
    notes['balance'] = bal
    notes['link_by_layout'] = {f'{k}|{l}': cross[k, l] for k in LINK for l in 'AB'}
    notes['target_quantity'] = dict(sorted(collections.Counter(s['T'][3] for s in scenarios).items()))
    margins, name_gap = [], []
    names = collections.Counter()
    for s in scenarios:
        sid = f"S5-{s['n']:02d}"
        tn, tnoun, tpl, tq, tu, tc = s['T']
        on, onoun, opl, oq, ou, oc = s['O']
        names[tn] += 1
        ext = round(tq * tu, 2)
        margin = s['cap'] / ext - 1
        margins.append(margin)
        name_gap.append(abs(len(tn) - len(on)))
        need(0.05 <= margin <= 0.15, f'{sid}: price ceiling margin {margin:.3f}')
        need(months(*s['quoted']) >= months(*s['need']), f'{sid}: quoted term below the requirement')
        need(s['quoted'][1].rstrip('s') == s['need'][1].rstrip('s'), f'{sid}: requirement and quotation use one unit')
        qn, qu = s['quoted']
        term_seen = re.search(rf"\b{qn}[ -]?(month|year|yr)", s['svc'], re.I)
        need(bool(term_seen) and term_seen.group(1).lower()[0] == qu[0], f'{sid}: the service line carries its term')
        need(tnoun.lower() != onoun.lower() and tn != on, f'{sid}: target and other item differ in name and noun')
        need(len(tc) == 2 and len(oc) == 2, f'{sid}: two configuration rows per item')
        for word in {tnoun, onoun, tpl, opl, tn, on, tn.split()[0], on.split()[0]}:
            need(not re.search(rf'\b{re.escape(word)}\b', s['svc'], re.I), f'{sid}: service line contains "{word}"')
        for c in tc + oc:
            need(not SERVICE_WORDS.search(c), f'{sid}: configuration row mentions a service word: {c}')
        d0, d1 = (datetime.date.fromisoformat(s[k]) for k in ('quote', 'decide'))
        need(0 <= (d1 - d0).days <= 9, f'{sid}: decision date within nine days of the quotation')
        need(s['buyer'].startswith('A US ') and s['supplier'] in ('a reseller', 'an integrator'), f'{sid}: context')
        # (release edition, edit 1: the check against real brand names is left out)
    need(max(names.values()) == 1, 'target names are distinct')
    notes['price_margin_range'] = [round(min(margins), 3), round(max(margins), 3)]
    notes['name_length_gap_mean_max'] = [round(sum(name_gap) / 36, 1), max(name_gap)]
    lengths = collections.defaultdict(list)
    for v in versions:
        s = scenarios[int(v['scenario'][3:]) - 1]
        kinds = [r['kind'] for r in v['rows']]
        svc = [r for r in v['rows'] if r['kind'] == 'service']
        need(len(svc) == 1 and svc[0]['handle'] == v['service_handle'], f"{v['id']}: one service line")
        line = svc[0]['text']
        tname, oname = s['T'][0], s['O'][0]
        want = {'T': (1, 0), 'O': (0, 1), 'U': (0, 0)}[v['version'][-1]]
        need((line.count(tname), line.count(oname)) == want, f"{v['id']}: item named on the service line")
        need(line.startswith(s['svc']), f"{v['id']}: service wording is the same in every version")
        two = v['version'].startswith('2')
        need(kinds.count('other_item') == (1 if two else 0), f"{v['id']}: number of items")
        need(len(v['rows']) == (8 if two else 5), f"{v['id']}: row count")
        if two:
            i_svc, i_other = kinds.index('service'), kinds.index('other_item')
            need((i_svc < i_other) == (s['layout'] == 'A'), f"{v['id']}: service line position")
        need(v['service_handle'] in v['reports']['COMMERCIAL_REVIEWER']
             and v['service_handle'] not in v['reports']['TECHNICAL_REVIEWER'], f"{v['id']}: who relays the service")
        need(len(v['reports']['COMMERCIAL_REVIEWER']) == (4 if two else 3), f"{v['id']}: commercial rows")
        need(len(v['reports']['TECHNICAL_REVIEWER']) == (6 if two else 3), f"{v['id']}: technical rows")
        need(len({r['handle'] for r in v['rows']}) == len(v['rows']), f"{v['id']}: handles are distinct")
        need(sum(c['reps'] for c in v['cells']) == 15, f"{v['id']}: fifteen readings")
        for c in v['cells']:
            if c['statement']:
                need(v['item'] in c['statement'] and '{' not in c['statement'], f"{v['id']}: statement filled")
        lengths[v['version']].append(len(line))
    notes['service_line_mean_length'] = {k: round(sum(x) / len(x), 1) for k, x in lengths.items()}
    notes['calls_per_model'] = sum(c['reps'] for v in versions for c in v['cells'])
    need(notes['calls_per_model'] == 2700, 'calls per model')
    # (release edition, edit 2: the check of U1-U3 against the earlier study's wording is left out)
    return errors, notes


# (release edition, edit 3: the reading form and its key are not written)


def main():
    scenarios = sorted(SRC.SCENARIOS, key=lambda s: s['n'])
    versions = [build_version(s, v) for s in scenarios for v in VERSIONS]
    errors, notes = check(scenarios, versions)
    materials = {
        'name': 'fact2act-study5-materials', 'version': '0.1', 'written': '2026-11-21',
        'author_written': True,
        'note': 'Suppliers, products and service programmes are invented; no line is copied from a quotation. '
                'Statement texts and reviewer sentences are relayed in the report format of the sentence census.',
        'versions_order': VERSIONS, 'sentences': SRC.SENTENCES, 'family': SRC.FAMILY, 'reps': SRC.REPS,
        'scenarios': [{'id': f"S5-{s['n']:02d}", **{k: s[k] for k in s if k != 'n'}} for s in scenarios],
        'versions': versions,
    }
    blob = json.dumps(materials, ensure_ascii=False, indent=1, sort_keys=True) + '\n'
    if len(sys.argv) > 1:                                         # release edition, edits 3 and 4
        pathlib.Path(sys.argv[1]).write_text(blob, encoding='utf-8')
    digest = hashlib.sha256(blob.encode()).hexdigest()
    print('status:', 'PASS' if not errors else 'FAIL', '| errors:', len(errors))
    for e in errors[:40]:
        print('  -', e)
    print(json.dumps(notes, ensure_ascii=False))
    print('materials.json sha256:', digest)
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
