"""The reasoning setting switched on the same scenario requests (folder data/reasoning_comparison/): recompute the readings from the files of this
release, compare them with data/reasoning_comparison/expected/readings.json, and regenerate two table bodies of the paper.

Called by reproduce.py at the top of the release, after data/size_comparison/. Five steps, each reported on one line:
  requests   rebuild the 720 scenario requests and 6 x 720 bodies; with the original names put back, each equals the digest frozen
             before the run
  units      the row files of outputs/ are exactly those of the six models (a row file of no model, or a missing one, is a
             difference); every model's released records are exactly its 1,296 scheduled calls, each once, with the response text
             (a call without a response, and a call whose text is not released, is a row without text)
  reasoning  for every model, the rows of data/reasoning_comparison/reasoning/ are exactly the calls whose used response (the fact at position
             attempt of the row's attempts) returned reasoning text, each once, each with call_id and reasoning_text (null with
             text_withheld) and nothing else; a model with no such call has no file; a missing folder or file is a difference.
             Nothing is computed from these texts
  readings   read every call as the reading script does; take the facts released for every received response (including cut-off
             first answers) for the reasoning setting; take the existing arm of each model from data/size_comparison/ (Study 7's part 1) or
             data/supplementary_comparisons/ (arm A); recompute every entry of expected/readings.json with the rules fixed before the run, including the
             10,000-resample intervals; numbers must be exactly equal
  tables     the bodies that expected/tables.json lists are exactly the .tex files of expected/, and the makers it names are
             exactly the two of MAKERS, each once; regenerate the paper's two tables on the reasoning setting with the table
             maker's own functions (studies7_8_tables) on the recomputed readings; compare from the second line on, byte for byte

The assembly below follows the function that made the readings of record (run in the reading script), entry by entry. The rule of
the reasoning setting (setting in study8_rules) reads the attempt log of each model through two functions of the Study 7 reading
script; here they give the attempt records rebuilt from the released facts (Records below). Standard library only; Python 3.9 or
later.
"""
import common as C
import study7_reproduce as S7P
import study7_rules as R7
import study8_rules as R
import studies7_8_tables as T

B = C.module("data/reasoning_comparison/requests/build_requests.py", "study8_build_requests")


class Records:
    """study7_rules with the two readers of the attempt log that setting() calls answered from the released facts: the folder of a
    model is the model itself, and its attempts on file are the attempt records rebuilt from the facts of every attempt of every
    call (common.response_record)."""

    def __init__(self, responses):
        self.responses = responses

    def __getattr__(self, name):
        return getattr(R7, name)

    def unit_dir(self, package, model):
        return model

    def attempts_on_file(self, model):
        return self.responses[model]


def used_fact(o):
    """The facts of the response that a released output used: the fact at position attempt (counted from 1) of its attempts,
    when that is a received response with the row's finish; otherwise None."""
    pos, attempts = o.get("attempt"), o.get("attempts") or []
    if o.get("record") != "response_received" or type(pos) is not int or not 1 <= pos <= len(attempts):
        return None
    f = attempts[pos - 1]
    return f if f.get("status") == C.RECEIVED and f.get("finish") == o.get("finish") else None


def reasoning_text_ok(r):
    """A row of data/reasoning_comparison/reasoning/ holds call_id and reasoning_text and no other field, the text a string that is not empty; or
    call_id, reasoning_text null and text_withheld with its reason."""
    if set(r) == {"call_id", "reasoning_text"}:
        return isinstance(r["reasoning_text"], str) and bool(r["reasoning_text"].strip())
    return set(r) == {"call_id", "reasoning_text", C.TEXT_WITHHELD} and r["reasoning_text"] is None \
        and r[C.TEXT_WITHHELD] == C.WITHHELD_BECAUSE


def reasoning_rows(models):
    """(rows, problems): for every model of the folder, the rows of data/reasoning_comparison/reasoning/<model>.jsonl.gz are exactly the released
    calls whose used response returned reasoning text (reasoning_text_returned of the fact at position attempt), each once, each
    with its text or without it (reasoning_text_ok). A model with no such call has no file. A missing folder, a missing file and a
    file of no model are problems."""
    folder = C.TOP / "data/reasoning_comparison/reasoning"
    if not folder.is_dir():
        return 0, ["data/reasoning_comparison/reasoning/ is not in this copy of the release"]
    files = {m.replace("/", "__") + ".jsonl.gz": m for m in models}
    n, problems = 0, [f"{p.name}: not a file of a model of this folder" for p in sorted(folder.iterdir()) if p.name not in files]
    for name, model in sorted(files.items()):
        outputs = C.rows_if_present(f"data/reasoning_comparison/outputs/{name}")          # a missing file: the step units names it
        expected = []
        for o in outputs:
            f = used_fact(o)
            if o.get("record") == "response_received" and f is None:
                problems.append(f"{model} {o.get('call_id')}: the used response is not the received attempt at position attempt")
            elif f is not None and f.get("reasoning_text_returned") is True:
                expected.append(o["call_id"])
        path = folder / name
        if not path.is_file():
            if expected:
                problems.append(f"{model}: no file data/reasoning_comparison/reasoning/{name}, but {len(expected)} used responses returned reasoning text")
            continue
        rows = C.rows(f"data/reasoning_comparison/reasoning/{name}")
        n += len(rows)
        if not expected:
            problems.append(f"{model}: a file data/reasoning_comparison/reasoning/{name}, but no used response returned reasoning text")
        got = [r.get("call_id") if isinstance(r, dict) else None for r in rows]
        for cid in C.repeated_calls(rows):
            problems.append(f"{model} {cid}: listed more than once in data/reasoning_comparison/reasoning/")
        for cid in sorted(set(got) - set(expected), key=str):
            problems.append(f"{model} {cid}: a reasoning text of a call whose used response returned none")
        for cid in sorted(set(expected) - set(got)):
            problems.append(f"{model} {cid}: the used response returned reasoning text, and data/reasoning_comparison/reasoning/ has no row for it")
        for r in rows:
            if not (isinstance(r, dict) and reasoning_text_ok(r)):
                problems.append(f"{model} {r.get('call_id') if isinstance(r, dict) else r!r}: not call_id with a reasoning text, "
                                "or call_id with a withheld text, and nothing else")
    return n, problems


MAKERS = ("tab_study8", "tab_study8_secondary")     # the functions of studies7_8_tables that make the bodies of data/reasoning_comparison/expected/,
                                                    # called at the end of run()


def run(report, names, clock, results=None):
    results = {} if results is None else results
    listed, routes = C.load("data/reasoning_comparison/requests/cells.json"), B.routes()
    check = B.check(B.cells(), names, listed, routes)
    report("study8 requests", check["ok"], f"{check['requests_equal']} of {check['requests']} scenario requests and "
                                           f"{C.exact_sum(check['bodies_equal'].values())} of {len(routes) * check['requests']} bodies of "
                                           f"{len(routes)} models equal to the frozen digests")

    plan = S7P.plan_of(listed["cells"], C.load("data/reasoning_comparison/requests/schedule.json"))
    problems, rows_by_model = C.row_file_problems("data/reasoning_comparison/outputs", [C.row_file(m) for m in R.MODELS]), {}
    if set(R.MODELS) != set(routes):
        problems.append("the models of routes.json are not the models of the reading rules")
    for m in R.MODELS:
        rows_by_model[m] = S7P.model_rows("data/reasoning_comparison", m, plan, problems)
        print(f"      {m}: read ({clock()} s)", flush=True)
    lost = C.exact_sum(r["record"] != "response_received" for rows in rows_by_model.values() for r in rows)
    report("study8 units", not problems, f"{C.exact_sum(len(x) for x in rows_by_model.values()):,} outputs of {len(R.MODELS)} models, each "
                                         f"model's scheduled calls ({lost} of them without a response); no other row file", problems)

    n, wrong = reasoning_rows(R.MODELS)
    report("study8 reasoning", not wrong, f"{n:,} reasoning texts: for every model, exactly the calls whose used response returned "
                                          "reasoning text, each once", wrong)
    if problems:
        report("study8 readings", False, "not computed, because the released records are not the scheduled calls")
        report("study8 tables", False, "not regenerated, because the readings were not computed")
        return
    if "study7_rows" not in results:
        report("study8 readings", False, "not computed, because the records of data/size_comparison/ were not read")
        report("study8 tables", False, "not regenerated, because the readings were not computed")
        return

    R.S7 = Records({m: {r["call_id"]: [C.response_record(f) for f in r["attempts"]] for r in rows} for m, rows in rows_by_model.items()})
    plan7, rows7 = results["study7_plan"], results["study7_rows"]
    models, labels, problems = {}, {}, []
    for m in R.MODELS:
        rows = rows_by_model[m]
        table = R7.cell_table(rows, plan["planned"])
        new = R.arm_record(rows, plan["planned"])
        setting = R.setting(None, m)
        if m in R.FROM_STUDY6:
            rows_e, planned_e, _, wrong = S7P.existing_part1(m)
            problems += wrong
        else:
            rows_e = [r for r in rows7[m] if r["part"] == 1]
            planned_e = {c: n for c, n in plan7["planned"].items() if c[0] == 1}
        existing = R.arm_record(rows_e, planned_e)
        models[m] = {"new_arm_reasoning": R.NEW_ARM[m], "completion": C.completion_counts(rows), "cells": table,
                     "cells_under_0.8": sorted(k for k, v in table.items() if v["readable"] < R.READABLE * v["planned"]),
                     "setting": setting, "new_arm": new, "existing_arm": existing,
                     "study6_readings_new_arm": {k: v for k, v in R7.part1_readings(rows, plan["planned"], plan["scenarios"]).items()
                                                 if k in ("main", "R1", "R2")},
                     "reading": R.reading(m, existing, new, setting["in_force"])}
        labels[m] = models[m]["reading"]["reading"]
    mine = C.plain({"models": models, "readings": labels, "statement": R.statement({m: labels[m] for m in R.LADDER}),
                    "deepseek": labels[R.DEEPSEEK], "meaning": R.MEANING})
    expected = C.load("data/reasoning_comparison/expected/readings.json")
    diff = problems + C.differences(mine, expected)
    report("study8 readings", not diff, f"{C.leaves(expected):,} numbers and labels of the readings compared exactly", diff)
    results["study8"] = mine
    ok, n, problems = C.compare_bodies("data/reasoning_comparison", lambda maker: getattr(T, maker)({"study8": mine}), MAKERS)
    report("study8 tables", ok, f"{n} table bodies of the paper (the .tex files of expected/, one for each table maker of the folder) "
                                "regenerated from the recomputed readings, equal from the second line on", problems)
