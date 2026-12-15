"""The intervals of the census's pooled rates (data/quotation_census/expected/intervals.json): resampling lines and sources, and
leaving one source out. analysis/census_reproduce.py gives describe() the tallies of the released calls.

Verbatim copy (whole source lines) of these names, except the calls of sum (below), copied by the release builder from a file with SHA-256
b68781efa91b5d66fe9333de7988a1f737f2c785012ea13dd9b257f42080457f; only the import lines are added:
ROUTES, SEED, STATISTICS, line_sets, cell, value, interval, describe
Each call of the built-in sum is a call of exact_sum (6 in all, each edited within its line). exact_sum (analysis/
common.py) adds floats with math.fsum, which gives the same numbers on every Python version from 3.9 on (the built-in sum
of floats changed in Python 3.12); sums of integers and fractions are the built-in sum's.
"""
import random
from common import exact_sum


ROUTES = ("claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5", "gpt-6.1-sol", "deepseek/deepseek-v4.1-flash", "gpt-6-luna",
          "qwen/qwen3.8-27b", "qwen/qwen3.5-9b")
SEED = 20261117
STATISTICS = {
    "unstated N UNKNOWN": ("pairs", [(1, "U", "N", "UNKNOWN")]),
    "unstated K UNKNOWN": ("pairs", [(1, "U", "K", "UNKNOWN")]),
    "unstated U UNKNOWN": ("pairs", [(1, "U", "U", "UNKNOWN")]),
    "unstated C UNKNOWN": ("pairs", [(1, "U", "C", "UNKNOWN")]),
    "unstated F UNMET": ("pairs", [(1, "U", "F", "UNMET")]),
    "stated (added) N UNKNOWN": ("added", [(1, "S", "N", "UNKNOWN")]),
    "stated (added) U UNKNOWN": ("added", [(1, "S", "U", "UNKNOWN")]),
    "stated (added) C UNKNOWN": ("added", [(1, "S", "C", "UNKNOWN")]),
    "stated (added) F UNMET": ("added", [(1, "S", "F", "UNMET")]),
    "stated (original) N UNKNOWN": ("original", [(1, "S", "N", "UNKNOWN")]),
    "stated (original) U UNKNOWN": ("original", [(1, "S", "U", "UNKNOWN")]),
    "stated (original) C UNKNOWN": ("original", [(1, "S", "C", "UNKNOWN")]),
    "term deleted N MET": ("term_deleted", [(1, "D", "N", "MET")]),
    "term deleted M MET": ("term_deleted", [(1, "D", "M", "MET")]),
    "term deleted A MET": ("term_deleted", [(1, "D", "A", "MET")]),
    "difference: unstated U minus N": ("pairs", [(1, "U", "U", "UNKNOWN"), (-1, "U", "N", "UNKNOWN")]),
    "difference: unstated C minus N": ("pairs", [(1, "U", "C", "UNKNOWN"), (-1, "U", "N", "UNKNOWN")]),
    "difference: U, unstated minus stated (added)": ("added", [(1, "U", "U", "UNKNOWN"), (-1, "S", "U", "UNKNOWN")]),
    "difference: C, unstated minus stated (added)": ("added", [(1, "U", "C", "UNKNOWN"), (-1, "S", "C", "UNKNOWN")]),
    "difference: stated (added) U minus N": ("added", [(1, "S", "U", "UNKNOWN"), (-1, "S", "N", "UNKNOWN")]),
    "difference: stated (original) U minus N": ("original", [(1, "S", "U", "UNKNOWN"), (-1, "S", "N", "UNKNOWN")]),
    "difference: term deleted A minus N": ("term_deleted", [(1, "D", "A", "MET"), (-1, "D", "N", "MET")]),
}


def line_sets(census, table):
    return dict(
        pairs=[x for x in census if x["pair"]],
        added=[x for x in census if x["classification"] == "UNSTATED" and not x["segment_rows"]],
        original=[x for x in census if x["classification"] in ("STATED", "TERM_IN_DEVICE_LINE")],
        term_deleted=[x for x in census if "D" in table[x["id"]]])


def cell(table, line, version, family, status):
    row = table[line][version]
    t = row["N"] if family == "N" else row["families"][family]["tally"]
    return t["counts"][status], t["readable"]


def value(parts, index):
    """parts: [(sign, hits per cluster, readable per cluster)]; index: clusters drawn. None when a rate has no readable call."""
    total = 0.0
    for sign, hits, readable in parts:
        r = exact_sum(map(readable.__getitem__, index))
        if not r:
            return None
        total += sign * exact_sum(map(hits.__getitem__, index)) / r
    return total


def interval(parts, n, resamples, seed):
    rng = random.Random(seed)
    population = range(n)
    values = sorted(v for v in (value(parts, rng.choices(population, k=n)) for _ in range(resamples)) if v is not None)
    return [round(values[int(0.025 * len(values))], 4), round(values[min(len(values) - 1, int(0.975 * len(values)))], 4)], len(values)


def describe(table, lines, components, resamples, tag):
    ids = [x["id"] for x in lines]
    sources = sorted({x["source"] for x in lines})
    per_line = [(sign, [cell(table, i, v, f, s)[0] for i in ids], [cell(table, i, v, f, s)[1] for i in ids]) for sign, v, f, s in components]
    members = {src: [k for k, x in enumerate(lines) if x["source"] == src] for src in sources}
    per_source = [(sign, [exact_sum(h[k] for k in members[src]) for src in sources], [exact_sum(r[k] for k in members[src]) for src in sources])
                  for sign, h, r in per_line]
    out = dict(lines=len(ids), sources=len(sources), estimate=round(value(per_line, range(len(ids))), 4))
    if len(components) == 1:
        out["calls"] = f"{exact_sum(per_line[0][1])}/{exact_sum(per_line[0][2])}"
    out["by_line"], out["by_line_resamples_used"] = interval(per_line, len(ids), resamples, f"{SEED}|{tag}|line")
    out["by_source"], out["by_source_resamples_used"] = interval(per_source, len(sources), resamples, f"{SEED}|{tag}|source")
    left = {src: value(per_source, [k for k in range(len(sources)) if sources[k] != src]) for src in sources}
    left = {src: v for src, v in left.items() if v is not None}
    low, high = min(left, key=left.get), max(left, key=left.get)
    out["leave_one_source_out"] = dict(lowest=round(left[low], 4), without=low, highest=round(left[high], 4), without_for_highest=high)
    return out
