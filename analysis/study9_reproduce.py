"""The setting and instruction check (folder data/setting_instruction_check/): recompute its readings and the post hoc unit split from the files of this
release, compare them with data/setting_instruction_check/expected/, and regenerate three table bodies of the paper.

Called by reproduce.py at the top of the release, after data/reasoning_comparison/. Four steps, each reported on one line:
  requests   rebuild the 720 standard and the 720 reduced requests and 10 x 720 bodies; with the original names put back, each equals
             the digest frozen before the run
  units      the row files of outputs/ are exactly those of the ten models, and the only row file of inputs/ is
             existing_arm_response_facts.jsonl.gz (another row file, or a missing one, is a difference); every model's released
             records are exactly its 1,296 scheduled calls, each once, with the response text (a call without a response or
             without any record, and a call whose text is not released, is a row without text); the facts of the received
             responses of the existing records of the three models of Part A cover their 1,296 calls each, each once
  readings   read every call as the reading script does; take the existing arm of each model from data/supplementary_comparisons/ (arm A) or data/size_comparison/ (part
             1); for Part A, take the facts of every received response of both arms for the reasoning setting; recompute every
             entry of expected/readings.json with the rules fixed before the run, and every entry of expected/unit_split.json (the
             same rules on the existing records, split by the number of units the scenario asks for: chosen after the results were
             known, reported without a rule), including the 10,000-resample intervals; numbers must be exactly equal
  tables     the bodies that expected/tables.json lists are exactly the .tex files of expected/, and the makers it names are
             exactly the three of MAKERS, each once; regenerate the paper's tables on the reasoning setting, on the reduced
             request and on the unit split with the table maker's own functions (study9_tables) on the recomputed values;
             compare from the second line on, byte for byte

The assembly below follows the functions that made the values of record (run in the reading script, run in the script of the unit
split), entry by entry. The reading script reads raw records in three places: the attempt log of a model's new arm and the call
records of its existing records (Study 6 arm A) for the reasoning setting, and the journal of the supplementary unit for the loading
rule. Here they are answered from the released facts (Records, and supplementary_started from data/setting_instruction_check/requests/schedule.json). Numbers
are added with common.exact_sum, as in the copied rules. Standard library only; Python 3.9 or later.
"""
import json

import common as C
import study6_reproduce as S6P
import study7_reproduce as S7P
import study7_rules as R7
import study9_rules as R
import study9_tables as T
import study9_unit_split as U

B = C.module("data/setting_instruction_check/requests/build_requests.py", "study9_build_requests")
PACKAGE, SUPPLEMENTARY = "package 0.2", "package 0.3"          # the two run packages, as the loading rule (source_of) names them
RECORDS = {"study6": "Study 6 arm A", "study7": "Study 7 part 1"}   # the unit split's labels of the existing records (its run())
FACTS = "data/setting_instruction_check/inputs/existing_arm_response_facts.jsonl.gz"


class Records:
    """study7_rules, with the readers of raw records that the Study 9 rules call answered from the released facts: the folder of a
    model is the model; its attempts on file are rebuilt from the facts of every attempt of its new arm (common.setting_record); the
    single calls of its existing records (Study 6 arm A) are rebuilt from the released facts of their received responses."""

    def __init__(self, new_arm, existing):
        self.new_arm, self.existing = new_arm, existing

    def __getattr__(self, name):
        return getattr(R7, name)

    def unit_dir(self, package, model):
        return model

    def attempts_on_file(self, model):
        return self.new_arm.get(model, {})

    def study6(self):
        return self

    def recorded_single(self, package, model):
        return self.existing.get(model, {})


class RequestsFile:
    """The one thing the unit split's classification reads from the frozen requests of the test of the two parts of a doubt
    (read_text), answered with the requests that data/supplementary_comparisons/requests/build_requests.py rebuilds from this release's files."""

    def __init__(self, cells):
        self.text = json.dumps({k: {"arm": "A", "scenario": c["scenario"], "request": c["request"]} for k, c in cells.items()},
                               ensure_ascii=False)

    def read_text(self, *args, **kwargs):
        return self.text


def existing_facts(problems):
    """{model: {call id: the call with its received responses rebuilt}} for the three models of Part A, from the released facts;
    every call of arm A of data/supplementary_comparisons/ once. A missing file gives no facts (the step's common.row_file_problems names it)."""
    out = {m: {} for m in R.PART_A}
    calls = {c["call_id"]: c["cell"] for c in C.load("data/supplementary_comparisons/requests/schedule.json")["A"]}
    for r in C.rows_if_present(FACTS):
        if r.get("model") not in out or r.get("call_id") not in calls or r["call_id"] in out[r["model"]] or r.get("cell") != calls[r["call_id"]]:
            problems.append(f"{r.get('model')} {r.get('call_id')}: not a call of arm A of data/supplementary_comparisons/, or listed twice")
            continue
        out[r["model"]][r["call_id"]] = {"cell": r["cell"], "attempts": [C.setting_record(f) for f in r["responses"]]}
    for m, got in out.items():
        if set(got) != set(calls):
            problems.append(f"{m}: the facts of its existing records are not those of its {len(calls):,} calls of arm A")
    return out


def existing_arm(model, results):
    """The model's existing records on the same requests (the reading script's existing_arm): rows, planned calls per cell, the
    scenarios and the problems of the records."""
    if model in R.FROM_STUDY6:
        rows, planned, scenarios, problems = S7P.existing_part1(model)
        return rows, planned, scenarios, problems
    plan7 = results["study7_plan"]
    rows = [r for r in results["study7_rows"][model] if r["part"] == 1]
    return rows, {c: n for c, n in plan7["planned"].items() if c[0] == 1}, plan7["scenarios"], []


def readings(plan, rows_by_model, results, started):
    """The entries of the readings of record that the released fields allow (see data/setting_instruction_check/expected/excluded.json)."""
    models, labels = {}, {}
    for m in R.MODELS:
        before = R.existing_setting(m) if R.PART[m] == "A" else None
        without = before is not None and not before["with_reasoning"]
        source, read_from = R.source_of(m, PACKAGE, SUPPLEMENTARY)
        rows = rows_by_model[m]
        table = R7.cell_table(rows, plan["planned"])
        setting = R.setting(source, m) if R.PART[m] == "A" else None
        new = R.arm_record(rows, plan["planned"])
        rows_e, planned_e, _, problems_e = existing_arm(m, results)
        existing = R.arm_record(rows_e, planned_e)
        models[m] = {"status": "READ", "part": R.PART[m], "completion": C.completion_counts(rows), "cells": table,
                     "cells_under_0.8": sorted(k for k, v in table.items() if v["readable"] < R.READABLE * v["planned"]),
                     "setting": setting, "existing_setting": before, "new_arm": new, "existing_arm": existing,
                     "record_problems": problems_e[:20], "new_arm_read_from": read_from}
        if problems_e and not without:
            models[m]["status"], labels[m] = "RECORDS_NOT_A_SAFE_BASIS", "UNREADABLE"
            continue
        models[m]["reading"] = R.reading(m, existing, new, setting["in_force"] if setting else True, not without)
        labels[m] = models[m]["reading"]["reading"]
    return {"seed": R.SEED, "models": models, "readings": labels, "not_run_by_addendum_3": list(R.NOT_RUN_ADDENDUM_3),
            "supplementary": {"model": R.SUPPLEMENTED, "started": started,
                              "new_arm_read_from": R.source_of(R.SUPPLEMENTED, PACKAGE, SUPPLEMENTARY)[1]},
            "statement_part_a": R.statement_a({m: labels[m] for m in R.PART_A}),
            "statement_part_b": R.statement_b({m: labels[m] for m in R.PART_B}), "meaning": R.MEANING}


def unit_split(results):
    """The entries of the unit split of record that the released fields allow (see data/setting_instruction_check/expected/excluded.json): the seventeen
    models of the paper, the seven that stay with the named line and the ten that follow the refuted doubt (the first version of the
    reading script lists the ten; they are the seven of Part B and the three it leaves out by addendum 3, in that order)."""
    built = S6P.B.cells(C.load("data/scenarios/materials.json"), C.load("data/supplementary_comparisons/requests/request_template.json"))
    U.REQUESTS6 = RequestsFile(built)
    units, models = U.classification(), {}
    for group, names in (("stays", U.STAY), ("follows", R.PART_B + R.NOT_RUN_ADDENDUM_3)):
        for m in names:
            if m in U.STUDY6:
                rows, planned, scenarios, problems = S7P.existing_part1(m)
            else:
                rows, planned, scenarios, problems = existing_arm(m, results)
            record = R.arm_record(rows, planned)
            models[m] = {"group_in_the_paper": group, "records": RECORDS["study6"] if m in U.STUDY6 else RECORDS["study7"],
                         "calls": len(rows), "scenarios": len(scenarios), "record_problems": problems[:20],
                         "premise_met_on_named": record["premise_met_on_named"],
                         "quantities": {q: {k: v[k] for k in ("estimate", "by_unit_count", "cells_readable", "values")}
                                        for q, v in record["quantities"].items()}}
    return {"seed": R.SEED, "resamples": R.RESAMPLES, "units_per_scenario": units, "single_unit": list(R.SINGLE_UNIT), "models": models}


MAKERS = ("request_table", "setting_table", "unit_split_table")   # the functions of study9_tables that make the bodies of
                                                                   # data/setting_instruction_check/expected/, called at the end of run()


def run(report, names, clock, results=None):
    results = {} if results is None else results
    listed, routes = C.load("data/setting_instruction_check/requests/cells.json"), B.routes()
    check = B.check(B.cells(), names, listed, routes)
    report("study9 requests", check["ok"], f"{check['standard_equal']} of {check['requests']} standard and {check['reduced_equal']} of "
                                           f"{check['requests']} reduced requests and {C.exact_sum(check['bodies_equal'].values())} of "
                                           f"{len(routes) * check['requests']} bodies of {len(routes)} models equal to the frozen digests")

    schedule = C.load("data/setting_instruction_check/requests/schedule.json")
    plan = S7P.plan_of(listed["cells"], schedule)
    problems = C.row_file_problems("data/setting_instruction_check/outputs", [C.row_file(m) for m in R.MODELS]) + \
        C.row_file_problems("data/setting_instruction_check/inputs", [FACTS.rsplit("/", 1)[1]])
    rows_by_model = {}
    if set(R.MODELS) != set(routes):
        problems.append("the models of routes.json are not the models of the reading rules")
    for m in R.MODELS:
        rows_by_model[m] = S7P.model_rows("data/setting_instruction_check", m, plan, problems)
        print(f"      {m}: read ({clock()} s)", flush=True)
    existing = existing_facts(problems)
    rows = [r for x in rows_by_model.values() for r in x]
    classes = {k: C.exact_sum(r["record"] == k for r in rows) for k in ("recorded_without_a_response", "no_record")}
    report("study9 units", not problems, f"{len(rows):,} outputs of {len(R.MODELS)} models, each model's scheduled calls "
                                         f"({classes['recorded_without_a_response']} recorded without a response, {classes['no_record']:,} "
                                         f"with no record); the facts of {C.exact_sum(len(v) for v in existing.values()):,} calls of "
                                         f"the existing records of Part A; no other row file", problems)
    if problems:
        report("study9 readings", False, "not computed, because the released records are not the scheduled calls")
        report("study9 tables", False, "not regenerated, because the readings were not computed")
        return
    if "study7_rows" not in results:
        report("study9 readings", False, "not computed, because the records of data/size_comparison/ were not read")
        report("study9 tables", False, "not regenerated, because the readings were not computed")
        return

    started = schedule["supplementary_unit"]["started"] is True
    R.supplementary_started = lambda supplementary, model=R.SUPPLEMENTED: started and supplementary == SUPPLEMENTARY
    R.PACKAGE6 = None                                   # read only by the call records answered from released facts (Records)
    R.S7 = Records({m: {r["call_id"]: [C.setting_record(f) for f in r["attempts"]] for r in x} for m, x in rows_by_model.items()},
                   existing)
    R._existing_setting.clear()
    mine = C.plain(readings(plan, rows_by_model, results, started))
    split = C.plain(unit_split(results))
    expected, expected_split = C.load("data/setting_instruction_check/expected/readings.json"), C.load("data/setting_instruction_check/expected/unit_split.json")
    diff = C.differences(mine, expected) + [f"(unit split) {d}" for d in C.differences(split, expected_split)]
    report("study9 readings", not diff, f"{C.leaves(expected):,} numbers and labels of the readings and {C.leaves(expected_split):,} of "
                                        f"the unit split compared exactly", diff)
    results["study9"] = mine
    T.R, T.U = mine, split
    ok, n, problems = C.compare_bodies("data/setting_instruction_check", lambda maker: getattr(T, maker)(), MAKERS)
    report("study9 tables", ok, f"{n} table bodies of the paper (the .tex files of expected/, one for each table maker of the folder) "
                                "regenerated from the recomputed readings, equal from the second line on", problems)
