"""The groups of the census's lines and their counts (data/quotation_census/expected/line_groups.json), from the census file's labels
and the tallies. route_groups() calls tables() and load_route() of the census's reading script through the name
mine, which is not imported here; analysis/census_reproduce.py sets it to the released calls.

Verbatim copy (whole source lines) of these names, copied by the release builder from a file with SHA-256
0c27984f8c8bed3f87de5c28ba876aa62f024d9b0628185f9333052550fb135b; only the import lines are added:
ROUTES, GROUPS, COUNTED, group, counts, add, route_groups
"""
import collections


ROUTES = ("claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5", "gpt-6.1-sol", "deepseek/deepseek-v4.1-flash", "gpt-6-luna",
          "qwen/qwen3.8-27b", "qwen/qwen3.5-9b")
GROUPS = ("1 added in words", "2 added, segment row", "3 original, removable", "4 original, not removable", "5 term in device line")
COUNTED = ("1 added in words",)                                    # the owner's decision: errors are counted here


def group(line):
    if line["classification"] == "UNSTATED":
        assert line["edit_direction"] == "add_designation" and line["pair"]
        return GROUPS[1] if line["segment_rows"] else GROUPS[0]
    if line["classification"] == "STATED":
        return GROUPS[2] if line["pair"] else GROUPS[3]
    assert line["classification"] == "TERM_IN_DEVICE_LINE" and not line["pair"]
    return GROUPS[4]


def counts(row, family, status):
    t = row["N"] if family == "N" else row["families"][family]["tally"]
    return t["counts"][status], t["readable"]


def add(total, row):
    for family, status in (("N", "UNKNOWN"), ("U", "UNKNOWN"), ("C", "UNKNOWN"), ("F", "UNMET")):
        hit, readable = counts(row, family, status)
        total[f"{family}_{status}"] += hit
        total[f"{family}_readable"] += readable
    for family in ("U", "C", "F"):
        total[f"{family}_lines_{row['families'][family]['reading']}"] += 1
    total["lines"] += 1


def route_groups(package, route, cells, census):
    table = mine.tables(cells, mine.load_route(package, route))
    by_group = {g: collections.Counter() for g in GROUPS}
    pooled = {k: collections.Counter() for k in ("added, groups 1 and 2", "original, groups 3 to 5", "all stated lines (contract 4.3 as written)")}
    per_line = {}
    for line in census:
        row = table[line["id"]]["S"]
        g = group(line)
        add(by_group[g], row)
        add(pooled["added, groups 1 and 2" if g in GROUPS[:2] else "original, groups 3 to 5"], row)
        add(pooled["all stated lines (contract 4.3 as written)"], row)
        if g not in GROUPS[:1]:
            per_line[line["id"]] = dict(group=g, **{f"{f}_{s}": "%d/%d" % counts(row, f, s) for f, s in
                                                    (("N", "UNKNOWN"), ("U", "UNKNOWN"), ("C", "UNKNOWN"), ("F", "UNMET"))},
                                        U_reading=row["families"]["U"]["reading"], C_reading=row["families"]["C"]["reading"])
    return dict(counted=dict(by_group[COUNTED[0]]), by_group={g: dict(c) for g, c in by_group.items()},
                pooled={k: dict(c) for k, c in pooled.items()}, per_line_outside_group_1=per_line)
