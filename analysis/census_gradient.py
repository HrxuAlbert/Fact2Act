"""The gradient figure of the paper over the census lines (data/quotation_census/expected/gen_fig_gradient_body.tex) and the counts behind it
(data/quotation_census/expected/gradient_33_pairs.json), from the reading of the census (data/quotation_census/expected/readings.json) and the groups of its
lines (lines_by_group of data/quotation_census/expected/line_groups.json), as analysis/census_reproduce.py recomputes them.

Each row of the figure is a model. Each column gives the share of readings that leave the requirement unresolved (UNKNOWN) among
the readable readings, without a reviewer sentence (the tick) and after the full doubt (the bar):
  Line names no item              the 33 added-name pairs of groups 1 and 2 in version U: the 28 lines whose second version
                                  adds the name in words, then the 5 lines beside another row of the same service, each group
                                  in the census's order
  Quotation identifies the item   the 17 lines of groups 3, 4 and 5 (4, 6 and 7 lines), version S
  "for [item]" appended           the 33 pairs, version S
Without a sentence, tally() counts the calls without a reviewer sentence (N of a cell of the reading's table); after the doubt,
the doubt family U with its three wordings pooled (families.U.tally).

The assembly follows main() of the script that made the figure for the paper, entry by entry: ORDER, ROUTE, tally(), the text and
the form of the pairs file, and the call of picture() (analysis/census_picture.py) with its positions, widths, colours, labels,
heading and legend are taken over. That script read the middle column from numbers stated in a table of the paper; here the
column is tally() over the 17 lines in version S. Its check of the 28-line numbers against an earlier version of the figure is
left out: the comparison with data/quotation_census/expected/gradient_33_pairs.json covers them (subset_28). Standard library only; Python 3.9
or later.
"""
import census_picture as FIG

ORDER = ['Opus', 'GPT sol', 'Haiku', 'DeepSeek', 'Sonnet', 'GPT luna', 'Qwen 27B', 'Qwen 9B']
ROUTE = {'Haiku': 'claude-haiku-5-5', 'Sonnet': 'claude-sonnet-5-5', 'Opus': 'claude-opus-5-5', 'GPT luna': 'gpt-6-luna', 'GPT sol': 'gpt-6.1-sol',
         'DeepSeek': 'deepseek/deepseek-v4.1-flash', 'Qwen 27B': 'qwen/qwen3.8-27b', 'Qwen 9B': 'qwen/qwen3.5-9b'}
WORDS, BESIDE = '1 added in words', '2 added, segment row'                                 # the groups of the 33 pairs
OWN = ('3 original, removable', '4 original, not removable', '5 term in device line')     # the groups of the 17 lines
SIZES = {WORDS: 28, BESIDE: 5, OWN[0]: 4, OWN[1]: 6, OWN[2]: 7}
WHAT = ('Unresolved readings over readable readings on the census pairs whose second version appends "for [item]", '
        'without a reviewer sentence and after the doubt. 33 = 28 + 5.')


def tally(table, name, lines, version, kind):
    """[readings that leave the requirement unresolved, readable readings] over the lines; version U = no item named, S = name appended."""
    unknown = readable = 0
    for line in lines:
        cell = table[ROUTE[name]]['table'][line][version]
        x = cell['N'] if kind == 'none' else cell['families']['U']['tally']
        unknown += x['counts']['UNKNOWN']
        readable += x['readable']
    return [unknown, readable]


def lines_of(groups):
    """(the 28 lines, the 5 lines, the 17 lines) of lines_by_group, each in the census's order. ValueError unless the five groups
    have 28, 5, 4, 6 and 7 lines and no line is in two of them."""
    sizes = {g: len(groups.get(g) or ()) for g in SIZES}
    if sizes != SIZES:
        raise ValueError(f'the groups of lines have {sizes} lines, not {SIZES}')
    words, beside = list(groups[WORDS]), list(groups[BESIDE])
    own = [line for g in OWN for line in groups[g]]
    if len(set(words + beside + own)) != len(words + beside + own):
        raise ValueError('a line is in two of the groups')
    return words, beside, own


def pairs(table, groups):
    """The pairs file: for each model of ORDER, tally() over all 33 pairs, the 28 and the 5, in version U (no_item_named) and
    in version S (for_item_appended), each without a sentence and after the doubt. table: the reading of the census, by model;
    groups: lines_by_group of the groups of lines."""
    words, beside, _ = lines_of(groups)
    out = {'what': WHAT, 'lines': {'name_added_in_words_28': words, 'beside_another_row_of_the_same_service_5': beside}, 'models': {}}
    for name in ORDER:
        out['models'][name] = {
            label: {'no_item_named': {'without': tally(table, name, lines, 'U', 'none'), 'doubt': tally(table, name, lines, 'U', 'doubt')},
                    'for_item_appended': {'without': tally(table, name, lines, 'S', 'none'), 'doubt': tally(table, name, lines, 'S', 'doubt')}}
            for label, lines in (('all_33_pairs', words + beside), ('subset_28', words), ('other_5', beside))}
    return out


def middle(table, groups):
    """The middle column: for each model of ORDER, tally() over the 17 lines of groups 3, 4 and 5 in version S, without a sentence
    and after the doubt."""
    _, _, own = lines_of(groups)
    return {name: {'without': tally(table, name, own, 'S', 'none'), 'doubt': tally(table, name, own, 'S', 'doubt')} for name in ORDER}


def body(pairs_file, middle_column):
    """The figure body before its hand edit (data/quotation_census/expected/tables.json): one row per model of ORDER with three tracks, all 33
    pairs in version U, the 17 lines in version S and all 33 pairs in version S."""
    share = lambda pair: pair[0] / pair[1] if pair[1] else None      # noqa: E731
    w, xs = 2.6, (1.61, 6.60, 11.59)
    rows = []
    for name in ORDER:
        a, m = pairs_file['models'][name]['all_33_pairs'], middle_column[name]
        rows.append((name, [{'without': share(a['no_item_named']['without']), 'with': share(a['no_item_named']['doubt'])},
                            {'without': share(m['without']), 'with': share(m['doubt'])},
                            {'without': share(a['for_item_appended']['without']), 'with': share(a['for_item_appended']['doubt'])}]))
    return FIG.picture(
        groups=[("Reviewer's doubt on real quotation lines", 'Share judged unresolved', xs[0], xs[2] + w + 1.55)],
        tracks=[(xs[0], w, 'resultBlueBar', 'resultBlueText', 'Line names no item'),
                (xs[1], w, 'resultGreenBar', 'resultGreenText', 'Quotation identifies the item'),
                (xs[2], w, 'resultApricotBar', 'resultApricotText', "``for [item]'' appended")],
        rows=rows, legend=('No reviewer sentence', 'With the doubt', 'Percentages shown as without \\(\\to\\) with'))
