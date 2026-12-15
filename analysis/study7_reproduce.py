"""Model size within four open-weight families (folder data/size_comparison/): recompute the readings from the files of this release, compare
them with data/size_comparison/expected/readings.json, and regenerate four table bodies of the paper.

Called by reproduce.py at the top of the release, after data/supplementary_comparisons/. Four steps, each reported on one line:
  requests   rebuild the 720 scenario requests and 11 x 720 bodies; with the original names put back, each equals the digest frozen
             before the run; every cell (720 scenario cells and 332 cells on real lines) has its request digest and its body digests
  units      the row files of outputs/ and of outcomes/ are each exactly those of the eleven models (a row file of no model, or
             a missing one, is a difference); every model's released records are exactly its scheduled calls, each once: 1,296
             calls on the scenarios with the response text (a call without a response, and a call whose text is not released,
             is a row without text) and 1,577 calls on real lines with parsed fields only
  readings   read every call as the reading script does (study6_rules.read_one on the response a call used; the parsed fields of a
             call on real lines as released), add the records of Qwen 3.5 9B (the scenario calls in data/supplementary_comparisons/outputs/, the counts by
             line in data/size_comparison/inputs/), and recompute every entry of expected/readings.json with the rules fixed before the run,
             including the 10,000-resample intervals; numbers must be exactly equal
  tables     the bodies that expected/tables.json lists are exactly the .tex files of expected/, and the makers it names are
             exactly the four of MAKERS, each once; regenerate the paper's tables on size within a family, on clarification
             requests, on the verdict and the observation separately and together, and on the pooled counts on real lines, with
             the table maker's own functions (studies7_8_tables) on the recomputed readings of data/supplementary_comparisons/ and data/size_comparison/ and, for the
             last, on the released rows of part 2; apply the hand edits that expected/tables.json lists; compare from the second
             line on, byte for byte

The assembly below follows the function that made the readings of record (run in the reading script), entry by entry. Rows are
built in the reading script's order (the schedule's order; for the records of data/supplementary_comparisons/, the order of the call identifiers).
Numbers are added with common.exact_sum, as in the copied rules. Standard library only; Python 3.9 or later.
"""
import collections
import pathlib
import sys

import common as C
import study6_reproduce as S6P
import study6_rules as R6
import study7_rules as R
import studies7_8_tables as T

B = C.module("data/size_comparison/requests/build_requests.py", "study7_build_requests")
R.study6 = lambda: R6          # part1_readings() calls study6(): the reading rules of data/supplementary_comparisons/, copied from the script it imported
CLASSES = ("response_received", "recorded_without_a_response", "attempted_without_a_call_record", "no_record")


def plan_of(cells, schedule):
    """The plan as the reading script builds it (plan_of): the calls of both parts in the schedule's order, the planned calls per
    cell (part, kind, sentence), and the scenarios."""
    calls = list(schedule.get("P1") or []) + list(schedule.get("P2") or [])
    planned = collections.Counter((cells[c["cell"]]["part"], cells[c["cell"]]["kind"], cells[c["cell"]]["sentence"]) for c in calls)
    return {"cells": cells, "calls": calls, "planned": planned,
            "scenarios": sorted({c["scenario"] for c in cells.values() if c["part"] == 1})}


def same_call(o, call, meta):
    if meta["part"] == 1:
        return (o.get("scenario"), o.get("version"), o.get("sentence")) == (meta["scenario"], meta["version"], meta["sentence"])
    return o.get("cell") == call["cell"]


def model_rows(folder, model, plan, problems):
    """One row per scheduled call, in the schedule's order, as the reading script's study7_rows builds it, from the released
    records of one model (outputs/ and, where the folder has calls on real lines, outcomes/). A call that occurs more than once
    among these records (in one file, or in outputs/ and outcomes/) is a problem. A missing file gives no records (the step's
    common.row_file_problems names it)."""
    name = C.row_file(model)
    records = C.rows_if_present(f"{folder}/outputs/{name}")
    if any(c["part"] == 2 for c in plan["cells"].values()):
        records += C.rows_if_present(f"{folder}/outcomes/{name}")
    for cid in C.repeated_calls(records):
        problems.append(f"{model} {cid}: the call occurs more than once among the released rows of the model")
    released = {o["call_id"]: o for o in records}
    rows = []
    for call in plan["calls"]:
        cid, meta = call["call_id"], plan["cells"][call["cell"]]
        o = released.get(cid)
        if o is None or o.get("model") != model or o.get("rep") != call["rep"] or not same_call(o, call, meta) or o.get("record") not in CLASSES:
            problems.append(f"{model} {cid}: no released record of the scheduled call")
            continue
        reading = C.scenario_reading(o, meta["rid"], R6.read_one) if meta["part"] == 1 else C.released_reading(o)
        rows.append(dict({"model": model, "call_id": cid, "part": meta["part"], "unit": meta["scenario"] if meta["part"] == 1 else meta["line"],
                          "kind": meta["kind"], "sentence": meta["sentence"], "recorded": o["record"] in C.WITH_A_CALL_RECORD,
                          "record": o["record"], "attempts": o["attempts"]}, **reading))
    if set(released) != {c["call_id"] for c in plan["calls"]}:
        problems.append(f"{model}: the released records are not the scheduled calls")
    return rows


def existing_part1(model):
    """The reading script's existing_part1: the scenario calls of data/supplementary_comparisons/ (arm A) of one model, read there, with their planned calls
    per cell and the scenarios."""
    listed = C.load("data/supplementary_comparisons/requests/cells.json")
    plan6 = S6P.plan_of(listed["cells"], C.load("data/supplementary_comparisons/requests/schedule.json"))
    problems = []
    rows6 = S6P.route_records(model, plan6, problems)[0]
    rows = [{"part": 1, "unit": r["scenario"], "kind": R.VERSION_KIND[r["version"]], "sentence": r["sentence"], "readable": r["readable"],
             "status": r["status"], "action": r["action"]} for r in rows6 if r["arm"] == "A"]
    planned = {(1, R.VERSION_KIND[c[1]], c[2]): n for c, n in plan6["planned"].items() if c[0] == "A"}
    return rows, planned, plan6["scenarios"], problems


def existing_record(model):
    """The reading script's existing_record: part 1 with its plan (data/supplementary_comparisons/), part 2 from the counts by line (data/size_comparison/inputs/)."""
    rows, planned, scenarios, problems = existing_part1(model)
    entries = C.load("data/size_comparison/inputs/" + model.replace("/", "__") + "_part2_counts.json")["rows"]
    one, two = R.model_record(rows, planned), R.model_record(C.existing_rows(entries))
    return {"quantities": dict(one["quantities"], **two["quantities"]), "reported_only": dict(one["reported_only"], **two["reported_only"]),
            "baseline": dict(one["baseline"], **two["baseline"]), "part1_study6_readings": R.part1_readings(rows, planned, scenarios)}, problems


class Reader:
    """The two functions of the Study 7 reading script that the table maker's real_line_counts imports and calls (plan_of and
    study7_rows), answered from the released rows: the plan of data/size_comparison/ and each model's rows, read above."""

    def __init__(self, plan, rows_by_model):
        self.plan, self.rows_by_model = plan, rows_by_model

    def plan_of(self, package=None):
        return self.plan

    def study7_rows(self, plan, model):
        return self.rows_by_model[model], {}, []


def real_line_counts(src, plan, rows_by_model):
    """The table maker's real_line_counts on the released rows of part 2. It imports the Study 7 reading script by name and adds
    its folder to the import path; here the name answers from the released rows (Reader), and the import path is restored."""
    saved_path, saved = list(sys.path), sys.modules.get("study7_readings")
    sys.modules["study7_readings"] = Reader(plan, rows_by_model)
    T.D, T.PACKAGE7 = pathlib.PurePosixPath("released-rows"), None
    try:
        return T.real_line_counts(src)
    finally:
        sys.path[:] = saved_path
        if saved is None:
            sys.modules.pop("study7_readings", None)
        else:
            sys.modules["study7_readings"] = saved


def readings(plan, models, rows_by_model, existing):
    """The entries of the readings of record that the released fields allow (see data/size_comparison/expected/excluded.json)."""
    records, out = {R.EXISTING: existing}, {}
    for m in models:
        rows = rows_by_model[m]
        out[m] = {"completion": C.completion_counts(rows), "cells": R.cell_table(rows, plan["planned"])}
        records[m] = dict(R.model_record(rows, plan["planned"]), part1_study6_readings=R.part1_readings(rows, plan["planned"], plan["scenarios"]))
        out[m]["record"] = records[m]
        out[m]["interpretable"] = {q: R.interpretable(records[m], q) or "yes" for q in R.QUANTITY}
    return dict({"models": out, "existing_rung": {R.EXISTING: records[R.EXISTING]}}, **R.study(records, absent={}))


MAKERS = ("tab_actions", "tab_real_lines", "tab_size", "tab_parts17")   # the functions of studies7_8_tables that make the bodies
                                                                         # of data/size_comparison/expected/, called by make() in run()


def run(report, names, clock, results=None):
    results = {} if results is None else results
    listed, routes = C.load("data/size_comparison/requests/cells.json"), B.routes()
    check = B.check(B.cells(), names, listed, routes)
    report("study7 requests", check["ok"], f"{check['requests_equal']} of {check['requests']} scenario requests and "
                                           f"{C.exact_sum(check['bodies_equal'].values())} of {len(routes) * check['requests']} bodies of "
                                           f"{len(routes)} models equal to the frozen digests; {check['requests_with_digests']:,} "
                                           f"requests listed with their digests")

    plan = plan_of(listed["cells"], C.load("data/size_comparison/requests/schedule.json"))
    models = [m for rungs in R.FAMILIES.values() for m in rungs if m != R.EXISTING]
    problems, rows_by_model = [p for folder in ("data/size_comparison/outputs", "data/size_comparison/outcomes")
                               for p in C.row_file_problems(folder, [C.row_file(m) for m in models])], {}
    if set(models) != set(routes):
        problems.append("the models of routes.json are not the models of the reading rules")
    for m in models:
        rows_by_model[m] = model_rows("data/size_comparison", m, plan, problems)
        print(f"      {m}: read ({clock()} s)", flush=True)
    n1 = C.exact_sum(r["part"] == 1 for rows in rows_by_model.values() for r in rows)
    n2 = C.exact_sum(r["part"] == 2 for rows in rows_by_model.values() for r in rows)
    lost = C.exact_sum(r["record"] != "response_received" for rows in rows_by_model.values() for r in rows)
    report("study7 units", not problems, f"{n1:,} outputs and {n2:,} outcomes of {len(models)} models, each model's scheduled calls "
                                         f"({lost} of them without a response); no other row file", problems)
    results["study7_plan"], results["study7_rows"] = plan, rows_by_model
    if problems:
        report("study7 readings", False, "not computed, because the released records are not the scheduled calls")
        report("study7 tables", False, "not regenerated, because the readings were not computed")
        return

    existing, problems = existing_record(R.EXISTING)
    mine = C.plain(readings(plan, models, rows_by_model, existing))
    expected = C.load("data/size_comparison/expected/readings.json")
    diff = problems + C.differences(mine, expected)
    report("study7 readings", not diff, f"{C.leaves(expected):,} numbers and labels of the readings compared exactly", diff)
    results["study7"] = mine
    if "study6" not in results:
        report("study7 tables", False, "not regenerated, because the readings of data/supplementary_comparisons/ were not computed")
        return
    src = {"study6": results["study6"], "study7": mine,
           "fact2act_study7_roster.json": {"routes": {m: {"reasoning_switch": r["reasoning_switch"]} for m, r in routes.items()}}}

    def make(maker):
        if maker == "tab_real_lines":
            return T.tab_real_lines(src, real_line_counts(src, plan, rows_by_model))
        return getattr(T, maker)(src)
    ok, n, problems = C.compare_bodies("data/size_comparison", make, MAKERS)
    report("study7 tables", ok, f"{n} table bodies of the paper (the .tex files of expected/, one for each table maker of the folder) "
                                "regenerated from the recomputed readings, equal from the second line on", problems)
