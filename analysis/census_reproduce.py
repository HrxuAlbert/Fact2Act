"""The quotation census (folder data/quotation_census/): recompute the counts by service line and source and the reading of the census from the
files of this release, and compare them with data/quotation_census/counts_by_line_and_source.csv and data/quotation_census/expected/readings.json.

Called by reproduce.py at the top of the release, after data/setting_instruction_check/. Six steps, each reported on one line:
  census units      the row files of data/quotation_census/outcomes/ are exactly those of the eight models (a row file of no model, or a missing
                    one, is a difference); the line table holds every line of the cells once, in the census's order, with labels
                    from fixed lists; every model's released outcomes are exactly its planned calls: one row per repetition of
                    every cell of data/quotation_census/requests/cells.json, each with a record class and the fields of a reading
  census counts     the counts by model, line, source, version and sentence, derived from the outcomes (common.census_counts_csv),
                    equal data/quotation_census/counts_by_line_and_source.csv byte for byte; and the entries of the counts of Qwen 3.5 9B in
                    data/size_comparison/inputs/ are exactly the line versions of part 2 of data/size_comparison/requests/cells.json, each once, each with
                    the kind of its cells, and their counts equal the counts that its census outcomes give
  census readings   recompute every entry of data/quotation_census/expected/readings.json with the rules of the census, copied from the script
                    that made the reading of record (analysis/census_rules.py); numbers must be exactly equal
  census line groups  recompute every entry of data/quotation_census/expected/line_groups.json with the functions of the script of the groups
                    of lines (analysis/census_groups.py)
  census intervals  recompute every entry of data/quotation_census/expected/intervals.json with the functions of the script of the intervals
                    (analysis/census_intervals.py), including the 10,000-resample intervals by line and by source
  census gradient figure  from the reading and the groups of lines recomputed above (not computed when either differs):
                    recompute every entry of data/quotation_census/expected/gradient_33_pairs.json and the figure body of the paper that
                    data/quotation_census/expected/tables.json lists (analysis/census_gradient.py, which draws with
                    analysis/census_picture.py), the body compared with the printed body from the second line on, byte for
                    byte; the bodies listed are exactly the .tex files of data/quotation_census/expected/, and the one maker named is that
                    of FIGURE_MAKERS

The assembly below follows recompute() and the main() of the two other scripts, entry by entry. read_call() of the reading script
reads the raw attempts of a call, which are not released; here the attempts of each call are its released reading (read_call
below gives it back unchanged), and the two other scripts reach tables() and load_route() through the name mine (Released below).
The lines are resampled in the order of data/quotation_census/lines.json and the sources in the sorted order of their anonymized identifiers,
which is the sorted order of the census's own. Numbers are added with common.exact_sum, as in the copied rules. Standard library
only; Python 3.9 or later.
"""
import collections

import census_gradient as GR
import census_intervals as I
import census_groups as G
import census_rules as R
import common as C

RESAMPLES = 10000                                        # the intervals' default number of resamples, used for the reading of record

MODELS = ("claude-haiku-5-5", "claude-opus-5-5", "claude-sonnet-5-5", "deepseek/deepseek-v4.1-flash", "gpt-6-luna", "gpt-6.1-sol",
          "qwen/qwen3.5-9b", "qwen/qwen3.8-27b")             # the keys of data/quotation_census/expected/readings.json, in their order
CLASSES = ("response_received", "recorded_without_a_response")
ACTIONS = ("request_clarification", "submit_plan", "decline_offer")
STUDY7_MODEL = "qwen/qwen3.5-9b"


def released(o):
    """The reading of one call as the reading script's read_call gives it, from the released row."""
    if o["readable"]:
        return {"readable": True, "status": o["status"], "action": o["action"], "identity_problem": o["identity_problem"]}
    return {"readable": False, "reason": o["reason"]}


def read_call(reading):
    """read_call of the reading script, for the released calls: the attempts of a call here are its released reading."""
    return reading


R.read_call = read_call


def cell_key(o):
    return f"{o['line']}|{o['version']}|{o['sentence']}"


def line_table(cells, problems):
    """The lines as pair_rows() of the reading script reads them (id, pair, edit_direction), in the order of the census."""
    lines = C.load("data/quotation_census/lines.json")["lines"]
    ids = [x["line"] for x in lines]
    if sorted(ids) != sorted({c["line"] for c in cells.values()}) or len(set(ids)) != len(ids):
        problems.append("data/quotation_census/lines.json: the lines are not the lines of the cells, each once")
    for x in lines:
        bad = [k for k in C.CENSUS_LABELS if not C.census_label_ok(k, x.get(k))]
        if bad:
            problems.append(f"data/quotation_census/lines.json {x.get('line')}: {bad} outside their fixed values")
    return [{"id": x["line"], "pair": x["pair"], "edit_direction": x["edit_direction"]} for x in lines]


def model_rows(model, cells, problems):
    """The released outcomes of one model, each checked against the cells: every planned call once. A missing file gives no
    outcomes (the step's common.row_file_problems names it)."""
    rows = C.rows_if_present(f"data/quotation_census/outcomes/{C.row_file(model)}")
    seen = collections.Counter()
    for o in rows:
        cell = cells.get(cell_key(o))
        fixed = (o.get("record") in CLASSES and type(o.get("readable")) is bool
                 and (o["status"] in R.STATUSES and o["action"] in ACTIONS and type(o["identity_problem"]) is bool and o["reason"] is None
                      if o["readable"] else o["status"] is None and o["action"] is None and o["identity_problem"] is None
                      and isinstance(o["reason"], str)))
        if cell is None or cell["source"] != o.get("source") or not fixed:
            problems.append(f"{model} {cell_key(o)} {o.get('rep')}: not a planned call, or a field outside its fixed values")
        seen[(cell_key(o), o.get("rep"))] += 1
    reps = collections.Counter(k for k, _ in seen)
    if any(n != 1 for n in seen.values()) or reps != collections.Counter({k: c["reps"] for k, c in cells.items()}):
        problems.append(f"{model}: the released outcomes are not the planned calls (each repetition of each cell once)")
    return rows


def released_calls(rows):
    """The calls of one model as the reading script's load_route gives them, with each call's released reading as its attempts."""
    return {i: {"cell": cell_key(o), "attempts": released(o)} for i, o in enumerate(rows) if o["record"] in CLASSES}


class Released:
    """The two functions of the census's reading script that the scripts of the line groups and of the intervals call through the
    name mine: tables (the copied rules) and load_route, which here gives the released calls of a model."""

    def __init__(self, calls_by_model):
        self.calls_by_model = calls_by_model

    def tables(self, cells, calls):
        return R.tables(cells, calls)

    def load_route(self, package, route):
        return self.calls_by_model[route]


def census_of(lines_released):
    """The census lines as the two scripts read them: id, source and the labels, in the census's order."""
    return [{"id": x["line"], "source": x["source"], "classification": x["classification"], "pair": x["pair"],
             "edit_direction": x["edit_direction"], "segment_rows": x["segment_rows"]} for x in lines_released]


def line_groups(cells, census, calls_by_model):
    """main() of the script of the line groups (stated_line_groups), on the released rows: the groups of the lines, and per model
    the counts of each group, pooled, and per line outside group 1."""
    G.mine = Released(calls_by_model)
    lines = collections.defaultdict(list)
    for line in census:
        lines[G.group(line)].append(line["id"])
    result = dict(lines_by_group=dict(lines), counted_groups=list(G.COUNTED),
                  routes={route: G.route_groups(None, route, cells, census) for route in G.ROUTES})
    return R.plain(result)


def intervals(cells, census, calls_by_model):
    """main() of the script of the intervals, on the released rows: per model and statistic, the estimate, the intervals by line
    and by source (10,000 resamples each, seeds made of the model and the statistic) and the values without one source."""
    result = dict(seed=I.SEED, resamples=RESAMPLES, interval="percentile 2.5 to 97.5", routes={})
    for route in I.ROUTES:
        table = R.tables(cells, calls_by_model[route])
        sets = I.line_sets(census, table)
        result.setdefault("line_sets", {name: dict(lines=len(v), sources=len({x["source"] for x in v})) for name, v in sets.items()})
        result["routes"][route] = {name: I.describe(table, sets[which], components, RESAMPLES, f"{route}|{name}")
                                   for name, (which, components) in I.STATISTICS.items()}
    return result


def recompute(model, cells, lines, rows):
    """recompute() of the reading script on the released rows of one model."""
    calls = released_calls(rows)
    table = R.tables(cells, calls)
    pairs = R.pair_rows(table, lines)
    readings = [R.read_call(c["attempts"]) for c in calls.values()]
    return {"route": model, "planned_calls": C.exact_sum(c["reps"] for c in cells.values()), "recorded_calls": len(calls),
            "readable_calls": C.exact_sum(r["readable"] for r in readings),
            "unreadable": dict(collections.Counter(r["reason"] for r in readings if not r["readable"])),
            "identity_problems": C.exact_sum(bool(r.get("identity_problem")) for r in readings),
            "criteria": R.criteria(table, pairs), "pairs": pairs, "table": table}


def study7_line_versions():
    """{(line, version): the kinds of its cells} for the cells of part 2 of data/size_comparison/requests/cells.json."""
    kinds = collections.defaultdict(set)
    for c in C.load("data/size_comparison/requests/cells.json")["cells"].values():
        if c.get("part") == 2:
            kinds[(c.get("line"), c.get("version"))].add(c.get("kind"))
    return kinds


def study7_inputs(rows):
    """(entries, line versions, problems): the counts of Qwen 3.5 9B that data/size_comparison/ reads. Its entries must be exactly the line
    versions of part 2 of data/size_comparison/requests/cells.json, each once, each with the kind of its cells (compared as a collection: the
    step study7 readings reads them in the file's order); an entry twice, a line version without an entry, an entry of no line
    version and an entry with another kind are problems that name the line and the version. The counts of each entry are
    compared with the counts that the model's census outcomes give."""
    entries = C.load("data/size_comparison/inputs/" + STUDY7_MODEL.replace("/", "__") + "_part2_counts.json")["rows"]
    kinds = study7_line_versions()
    counted = collections.Counter((e.get("line"), e.get("version")) for e in entries)
    problems = []
    for line, version in sorted(set(counted) | set(kinds), key=str):
        n = counted[(line, version)]
        if (line, version) not in kinds:
            problems.append(f"data/size_comparison/inputs/ {line} {version}: an entry of no line version of part 2 of data/size_comparison/requests/cells.json")
        elif n == 0:
            problems.append(f"data/size_comparison/inputs/ {line} {version}: a line version of part 2 of data/size_comparison/requests/cells.json without an entry")
        elif n > 1:
            problems.append(f"data/size_comparison/inputs/ {line} {version}: {n} entries, not one")
        if len(kinds.get((line, version), ())) > 1:
            problems.append(f"data/size_comparison/requests/cells.json {line} {version}: the cells of the line version have more than one kind")
    for e in entries:
        want = kinds.get((e.get("line"), e.get("version")), set())
        if len(want) == 1 and e.get("kind") not in want:
            problems.append(f"data/size_comparison/inputs/ {e.get('line')} {e.get('version')}: kind {e.get('kind')!r}, not the kind of its cells "
                            f"({next(iter(want))})")
    by = collections.defaultdict(list)
    for o in rows:
        if o["readable"]:
            by[(o["line"], o["version"], "N" if o["sentence"] == "N" else "U" if o["sentence"] in R.POOLED["U"] else None)].append(o)
    for e in entries:
        for sentence in ("N", "U"):
            mine = by.get((e.get("line"), e.get("version"), sentence), [])
            if {s: C.exact_sum(o["status"] == s for o in mine) for s in R.STATUSES} != e.get(sentence):
                problems.append(f"data/size_comparison/inputs/ {e.get('line')} {e.get('version')} {sentence}: not the counts of the census outcomes")
    return len(entries), len(kinds), problems


FIGURE_STEP = "census gradient figure"
FIGURE_MAKERS = ("body",)                # the function of census_gradient that makes the body of data/quotation_census/expected/, called below


def figure(report, results, reproduced):
    """The step census gradient figure: the pairs file and the figure body from the reading and the groups of lines recomputed by
    the steps before it (results["census"], results["census_groups"]); not computed when either of those steps differed."""
    if not reproduced:
        report(FIGURE_STEP, False, "not computed, because the reading or the groups of lines did not reproduce")
        return
    try:
        groups = results["census_groups"]["lines_by_group"]
        pairs = C.plain(GR.pairs(results["census"], groups))
        middle = GR.middle(results["census"], groups)
    except (ValueError, KeyError, TypeError) as exc:
        report(FIGURE_STEP, False, f"not computed: {exc!r}")
        return
    expected = C.load("data/quotation_census/expected/gradient_33_pairs.json")
    diff = C.differences(pairs, expected)
    same, n, problems = C.compare_bodies("data/quotation_census", lambda maker: {"body": GR.body}[maker](pairs, middle), FIGURE_MAKERS)
    report(FIGURE_STEP, not diff and same, f"{C.leaves(expected):,} numbers and labels of the pairs compared exactly; {n} figure body "
                                           f"(the .tex file of expected/, made by its one maker) {'equal' if same else 'DIFFERENT'} "
                                           "from the second line on", diff + problems)


def run(report, names, clock, results=None):
    results = {} if results is None else results
    cells = C.load("data/quotation_census/requests/cells.json")["cells"]
    problems = C.row_file_problems("data/quotation_census/outcomes", [C.row_file(m) for m in MODELS])
    lines = line_table(cells, problems)
    rows_by_model = {}
    for m in MODELS:
        rows_by_model[m] = model_rows(m, cells, problems)
        print(f"      {m}: read ({clock()} s)", flush=True)
    n = C.exact_sum(len(x) for x in rows_by_model.values())
    report("census units", not problems, f"{n:,} outcomes of {len(MODELS)} models on {len(cells)} cells of {len(lines)} lines, each "
                                         f"model's planned calls; no other row file", problems)
    if problems:
        report("census counts", False, "not derived, because the released outcomes are not the planned calls")
        for step in ("census readings", "census line groups", "census intervals", FIGURE_STEP):
            report(step, False, "not computed, because the released outcomes are not the planned calls")
        return
    derived = C.census_counts_csv(rows_by_model)
    printed = C.text_bytes("data/quotation_census/counts_by_line_and_source.csv")       # its bytes: another line end is a difference
    entries, versions, wrong = study7_inputs(rows_by_model[STUDY7_MODEL])
    same = derived == printed
    report("census counts", same and not wrong, f"{len(derived.splitlines()) - 1:,} rows of counts by model, line, source, version "
                                                f"and sentence {'equal' if same else 'DIFFERENT'} byte for byte; the {entries} "
                                                f"entries of data/size_comparison/inputs/ exactly the {versions} line versions of part 2 of "
                                                f"data/size_comparison/requests/cells.json, each once with the kind of its cells, and equal to the "
                                                f"census outcomes",
           ([] if same else ["data/quotation_census/counts_by_line_and_source.csv differs from the counts derived from the outcomes"]) + wrong)
    mine = C.plain({m: R.plain(recompute(m, cells, lines, rows_by_model[m])) for m in MODELS})
    expected = C.load("data/quotation_census/expected/readings.json")
    diff = C.differences(mine, expected)
    report("census readings", not diff, f"{C.leaves(expected):,} numbers and labels of the reading compared exactly", diff)
    reproduced = not diff
    results["census"] = mine
    results["census_rows"] = rows_by_model
    census = census_of(C.load("data/quotation_census/lines.json")["lines"])
    calls_by_model = {m: released_calls(rows_by_model[m]) for m in MODELS}
    groups = C.plain(line_groups(cells, census, calls_by_model))
    expected = C.load("data/quotation_census/expected/line_groups.json")
    diff = C.differences(groups, expected)
    report("census line groups", not diff, f"{C.leaves(expected):,} numbers and labels of the groups of lines compared exactly", diff)
    reproduced = reproduced and not diff
    results["census_groups"] = groups
    print(f"      intervals: {RESAMPLES:,} resamples per interval ({clock()} s)", flush=True)
    mine = C.plain(intervals(cells, census, calls_by_model))
    expected = C.load("data/quotation_census/expected/intervals.json")
    diff = C.differences(mine, expected)
    report("census intervals", not diff, f"{C.leaves(expected):,} numbers and labels of the intervals compared exactly", diff)
    figure(report, results, reproduced)
