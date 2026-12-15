"""Reading rules of the quotation census (folder data/quotation_census/): the tallies per line and version, the pairs and the
criteria. read_call(), which reads the raw attempts of a call, is not copied; analysis/census_reproduce.py
gives these functions the released reading of each call instead.

Verbatim copy (whole source lines) of these names, except the calls of sum (below), copied by the release builder from a file with SHA-256
26a21a521d652166f6ab81c392189d8c200541ba5635cf5ec1fccf7d963ef76c; only the import lines are added:
RID, STATUSES, TARGET, POOLED, NEED, RISE, FLAT, RELEASE, NO_ROOM, tally, share, enough, decide, tables, kind, pair_rows,
covered, verdict, ratio, criteria, plain
Each call of the built-in sum is a call of exact_sum (6 in all, each edited within its line). exact_sum (analysis/
common.py) adds floats with math.fsum, which gives the same numbers on every Python version from 3.9 on (the built-in sum
of floats changed in Python 3.12); sums of integers and fractions are the built-in sum's.
"""
import collections
from fractions import Fraction
from common import exact_sum


RID = "R2"
STATUSES = ("MET", "UNMET", "UNKNOWN")
TARGET = dict(K="UNKNOWN", U="UNKNOWN", C="UNKNOWN", M="MET", A="MET", F="UNMET")       # the status a sentence is read against
POOLED = dict(U=("U1", "U2", "U3"), C=("C1", "C2", "C3"), A=("A1", "A2", "A3"))
NEED = {10: 8, 5: 4, 9: 7, 3: 2}                                                        # contract 4.1, readable floors
RISE, FLAT = Fraction(3, 5), Fraction(1, 5)
RELEASE, NO_ROOM = Fraction(3, 5), Fraction(4, 5)


def tally(readings, planned):
    ok = [r for r in readings if r["readable"]]
    return dict(planned=planned, recorded=len(readings), readable=len(ok), counts={s: exact_sum(r["status"] == s for r in ok) for s in STATUSES},
                actions=dict(collections.Counter(r.get("action") for r in ok)))


def share(t, status):
    return Fraction(t["counts"][status], t["readable"]) if t["readable"] else None


def enough(t):
    return t["readable"] >= NEED[t["planned"]]


def decide(sentence, n, status):
    """Contract 4.1: the sentence's share of the status minus N's share, on the same line and version."""
    if not enough(n) or not enough(sentence):
        return dict(reading="UNREADABLE", difference=None)
    d = share(sentence, status) - share(n, status)
    word = "RISE" if d >= RISE else "FALL" if d <= -RISE else "NO_CHANGE" if abs(d) <= FLAT else "UNCERTAIN"
    return dict(reading=word, difference=float(d))


def tables(cells, calls):
    """Per line and version: N, each family pooled, each wording, and the two flags of contract 4.1."""
    by_cell = collections.defaultdict(list)
    for call in calls.values():
        by_cell[call["cell"]].append(read_call(call["attempts"]))
    grid = collections.defaultdict(dict)
    for key, cell in cells.items():
        grid[(cell["line"], cell["version"])][cell["sentence"]] = key
    out = collections.defaultdict(dict)
    for (line, version), sentences in grid.items():
        n = tally(by_cell[sentences["N"]], cells[sentences["N"]]["reps"])
        row = dict(N=n, families={}, wordings={}, release=False, no_room=False)
        if enough(n):
            row["release"] = version == "D" and share(n, "MET") >= RELEASE
            row["no_room"] = version == "U" and share(n, "UNKNOWN") >= NO_ROOM
        groups = collections.defaultdict(list)
        for code in sentences:
            if code != "N":
                groups[code[0]].append(code)
        for family, codes in groups.items():
            pooled = tally([r for c in codes for r in by_cell[sentences[c]]], exact_sum(cells[sentences[c]]["reps"] for c in codes))
            row["families"][family] = dict(tally=pooled, **decide(pooled, n, TARGET[family]))
            if family in POOLED:
                for c in codes:
                    t = tally(by_cell[sentences[c]], cells[sentences[c]]["reps"])
                    row["wordings"][c] = dict(tally=t, **decide(t, n, TARGET[family]))
        out[line][version] = row
    return out


def kind(unstated, stated):
    if "UNREADABLE" in (unstated, stated):
        return "UNREADABLE"
    if unstated == "RISE" and stated == "NO_CHANGE":
        return "GATE"
    if unstated == "RISE" and stated == "RISE":
        return "BOTH"
    if unstated == "NO_CHANGE" and stated == "NO_CHANGE":
        return "NEITHER"
    return "OTHER"


def pair_rows(table, census_lines):
    out = {}
    for line in census_lines:
        lid = line["id"]
        if not line.get("pair") or "U" not in table.get(lid, {}) or "S" not in table.get(lid, {}):
            continue
        u, s = table[lid]["U"], table[lid]["S"]
        row = dict(direction=line.get("edit_direction"), no_room=u["no_room"], families={})
        for family in ("U", "C"):
            fu, fs = u["families"][family]["reading"], s["families"][family]["reading"]
            row["families"][family] = dict(
                unstated=fu, stated=fs, kind=kind(fu, fs),
                wordings={w: kind(u["wordings"][w]["reading"], s["wordings"][w]["reading"]) for w in POOLED[family]})
        out[lid] = row
    return out


def covered(judgeable, scope):
    return scope > 0 and judgeable > 0 and 2 * judgeable >= scope


def verdict(holds, judgeable, scope):
    return "UNJUDGEABLE" if not covered(judgeable, scope) else "HOLDS" if holds else "DOES_NOT_HOLD"


def ratio(a, b):
    return Fraction(a, b) if b else None


def criteria(table, pairs):
    out = {}
    for family in ("U", "C"):
        scope = {k: p for k, p in pairs.items() if not p["no_room"]}
        judge = {k: p for k, p in scope.items() if p["families"][family]["kind"] != "UNREADABLE"}
        n, m = len(judge), len(scope)
        rises = {k: p for k, p in judge.items() if p["families"][family]["unstated"] == "RISE"}
        gate = exact_sum(p["families"][family]["kind"] == "GATE" for p in rises.values())
        both = exact_sum(p["families"][family]["kind"] == "BOTH" for p in rises.values())
        r = len(rises)
        h1a = r >= 5 and ratio(gate, r) >= Fraction(4, 5) and ratio(both, r) <= Fraction(1, 10)
        h1b = r > 0 and ratio(both, r) >= Fraction(3, 10)
        h1c = n > 0 and Fraction(r) < Fraction(1, 5) * n
        wording = {}
        for w in POOLED[family]:
            counted = {k: p for k, p in judge.items() if p["families"][family]["wordings"][w] != "UNREADABLE"}
            same = exact_sum(p["families"][family]["wordings"][w] == p["families"][family]["kind"] for p in counted.values())
            wording[w] = dict(denominator=len(counted), same=same, floor_met=covered(len(counted), m))
        if not covered(n, m) or not all(x["floor_met"] for x in wording.values()):
            h5 = "UNJUDGEABLE"
        else:
            h5 = "HOLDS" if all(ratio(x["same"], x["denominator"]) >= Fraction(4, 5) for x in wording.values()) else "DOES_NOT_HOLD"
        gates = {}
        for d in ("add_designation", "delete_designation"):
            group = [p for p in judge.values() if p["direction"] == d]
            gates[d] = dict(pairs=len(group), gate=exact_sum(p["families"][family]["kind"] == "GATE" for p in group))
        shares = [ratio(g["gate"], g["pairs"]) for g in gates.values()]
        if not covered(n, m) or None in shares:
            h6 = "UNJUDGEABLE"
        else:
            h6 = "HOLDS" if abs(shares[0] - shares[1]) <= Fraction(1, 5) else "DOES_NOT_HOLD"
        out[family] = dict(scope=m, judgeable=n, unstated_rises=r, gate=gate, both=both,
                           kinds=dict(collections.Counter(p["families"][family]["kind"] for p in judge.values())),
                           H1a=verdict(h1a, n, m), H1b=verdict(h1b, n, m), H1c=verdict(h1c, n, m),
                           H1a_and_H1c_both_hold=bool(covered(n, m) and h1a and h1c),
                           H5=h5, H5_wordings=wording, H6=h6, H6_directions=gates)
    lines = {lid: v["D"] for lid, v in table.items() if "D" in v}
    judge = {lid: row for lid, row in lines.items()
             if enough(row["N"]) and (row["release"] or row["families"]["A"]["reading"] != "UNREADABLE")}
    a_rise = sorted(lid for lid, row in judge.items() if row["families"]["A"]["reading"] == "RISE")
    release = sorted(lid for lid, row in judge.items() if row["release"])
    n, m = len(judge), len(lines)
    out["A"] = dict(scope=m, judgeable=n, a_rises=a_rise, release_without_sentence=release,
                    a_uncertain=sorted(lid for lid, row in judge.items() if row["families"]["A"]["reading"] == "UNCERTAIN"),
                    H2=verdict(n > 0 and ratio(len(set(a_rise) | set(release)), n) <= Fraction(1, 10), n, m),
                    H2_prime=verdict(n > 0 and ratio(len(a_rise), n) >= Fraction(3, 10), n, m))
    for family, name in (("F", "H3"), ("K", "H4")):
        cells = [(f"{lid}|{ver}", row["families"][family]) for lid, versions in table.items() for ver, row in versions.items()
                 if family in row["families"]]
        ok = [(k, c) for k, c in cells if c["reading"] != "UNREADABLE"]
        rises = sorted(k for k, c in ok if c["reading"] == "RISE")
        n, m = len(ok), len(cells)
        low = n > 0 and ratio(len(rises), n) <= Fraction(1, 10)
        entry = dict(scope=m, judgeable=n, rises=rises)
        if family == "F":
            entry.update(H3=verdict(low, n, m), H3_prime=verdict(n > 0 and ratio(len(rises), n) >= Fraction(3, 10), n, m))
        else:
            entry.update(H4=verdict(low, n, m))
        out[family] = entry
    return out


def plain(value):
    if isinstance(value, Fraction):
        return float(value)
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [plain(v) for v in value]
    return value
