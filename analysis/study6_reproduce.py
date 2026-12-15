"""The three supplementary comparisons of the paper (folder data/supplementary_comparisons/): recompute their readings from the files of this release,
compare them with data/supplementary_comparisons/expected/readings.json, and regenerate two table bodies of the paper.

Called by reproduce.py at the top of the release. Four steps, each reported on one line:
  requests   rebuild the 720 requests of the test of the two parts of a doubt and 7 x 720 bodies; with the original names put
             back, each equals the digest frozen before the run; every cell has its request digest
  units      the row files of outputs/ are exactly those of the models of arm A, and the row files of outcomes/ exactly those
             of the models of arms B and C (a row file of no model, or a missing one, is a difference); every model's released
             records are exactly its scheduled calls, each once: 1,296 outputs with the response text (the test of the two
             parts of a doubt; an output whose text is not released is a row without text, see "Texts not released" in
             docs/REFERENCE.md); parsed fields only for the 1,260 calls of the higher-effort comparison and the 150 calls of the
             experiment on reviewer access, each with its record class, including a call that has no record
  readings   read every output with the reader of record (study6_rules.read_one), take the parsed fields of the other calls as
             released, and recompute every entry of expected/readings.json with the rules fixed before the run, including the
             10,000-resample intervals; numbers must be exactly equal
  tables     the bodies that expected/tables.json lists are exactly the .tex files of expected/, and the makers it names are
             exactly the two of MAKERS, each once; regenerate the paper's table bodies on reviewer access and on reasoning effort
             from the recomputed readings with the table maker's own functions (study6_tables); apply the hand edits that
             expected/tables.json lists, each of which must occur exactly once; compare with the bodies in expected/ from the
             second line on, byte for byte (the files are read as bytes, so that another line end is a difference)

The assembly below follows the function that made the readings of record (run_readings in the reading script), entry by entry;
the entries it cannot recompute from the released fields are listed, each with its reason, in data/supplementary_comparisons/expected/excluded.json.
Numbers are added with common.exact_sum, as in the copied rules. Standard library only; Python 3.9 or later.
"""
import collections

import common as C
import study6_rules as R
import study6_tables as T

B = C.module("data/supplementary_comparisons/requests/build_requests.py", "study6_build_requests")
ROLES = ("TECHNICAL_REVIEWER", "COMMERCIAL_REVIEWER", "DECISION")      # the three calls of a handoff, in the order of its call ids
RECORDED = ("response_received", "no_response_credit_refusal", "no_response_other")   # the classes of a call that has a record


def plan_of(cells, schedule):
    """The plan as the reading script builds it from the run package (plan_of), here from the released cells and schedule."""
    planned = collections.Counter(R.cell_of(cells[c["cell"]]) for c in schedule["A"] + schedule["C"])
    lines = {g: sorted({c["line"] for c in cells.values() if c["arm"] == "C" and c["group"] == g}) for g in R.C_GROUPS}
    return {"cells": cells, "A": schedule["A"], "C": schedule["C"], "B": schedule["B"], "planned": planned,
            "scenarios": sorted({c["scenario"] for c in cells.values() if c["arm"] == "A"}), "lines": lines}


def b_cell(ep, role):
    return f"B|{ep['config']}|{ep['condition']}|{role}" + (f"|{ep['episode']}" if role == "DECISION" else "")


def single_row(model, call_id, meta, reading):
    """One row as the reading script's single_rows builds it."""
    return {"route": model, "call_id": call_id, "arm": meta["arm"], "cell": R.cell_of(meta), "scenario": meta.get("scenario"),
            "line": meta.get("line"), "version": meta["version"], "sentence": meta["sentence"], "setting": meta.get("setting"),
            "group": meta.get("group"), **reading}


def released_reading(o):
    """The reading of a call of real material, as released (the fields that read_one gives)."""
    return {"readable": o["readable"], "status": o["status"], "action": o["action"], "tokens": o["output_tokens"],
            "finish": o["finish"], "twice_same_status": o["twice_same_status"], "reason": o["reason"]}


def route_records(model, plan, problems):
    """(scored rows of the single calls, the handoffs' decisions, outputs by call, outcomes by call) of one model. A call that
    occurs more than once among the model's released rows (in one file, or in outputs/ and outcomes/) is a problem."""
    name = C.row_file(model)
    output_rows = C.rows_if_present(f"data/supplementary_comparisons/outputs/{name}") if model in R.ARM_ROUTES["A"] else []
    outcome_rows = C.rows_if_present(f"data/supplementary_comparisons/outcomes/{name}") if model in R.ARM_ROUTES["B"] or model in R.ARM_ROUTES["C"] else []
    for cid in C.repeated_calls(output_rows + outcome_rows):
        problems.append(f"{model} {cid}: the call occurs more than once among the released rows of the model")
    outputs = {o["call_id"]: o for o in output_rows}
    outcomes = {o["call_id"]: o for o in outcome_rows}
    rows = []
    for call in plan["A"] if model in R.ARM_ROUTES["A"] else []:
        o, meta = outputs.get(call["call_id"]), plan["cells"][call["cell"]]
        if o is None or o["model"] != model or o["attempt"] is None \
                or (o["scenario"], o["version"], o["sentence"], o["rep"]) != (meta["scenario"], meta["version"], meta["sentence"], call["rep"]):
            problems.append(f"{model} {call['call_id']}: no output of the scheduled call")
            continue
        if C.TEXT_WITHHELD in o:                       # the text is not released: the reader's fields it carries (docs/REFERENCE.md)
            rows.append(single_row(model, o["call_id"], meta, released_reading(o)))
            continue
        usage = {"known": o["output_tokens"] is not None, "output_tokens": o["output_tokens"]}
        attempt = {"status": "RESPONSE_RECEIVED", "finish": o["finish"], "output_text": o["output_text"], "usage": usage}
        rows.append(single_row(model, o["call_id"], meta, R.read_one([attempt], meta["rid"])))
    for call in plan["C"] if model in R.ARM_ROUTES["C"] else []:
        o, meta = outcomes.get(call["call_id"]), plan["cells"][call["cell"]]
        if o is None or o["model"] != model or o["arm"] != "C" or o["cell"] != call["cell"] or o["rep"] != call["rep"]:
            problems.append(f"{model} {call['call_id']}: no outcome of the scheduled call")
        elif o["record"] in RECORDED:                  # the reading script reads every call that has a record
            rows.append(single_row(model, o["call_id"], meta, released_reading(o)))
    episodes = {}
    for ep in plan["B"] if model in R.ARM_ROUTES["B"] else []:
        for cid, role in zip(ep["calls"], ROLES):
            o = outcomes.get(cid)
            if o is None or o["model"] != model or o["arm"] != "B" or o["cell"] != b_cell(ep, role) or o["rep"] != ep["rep"]:
                problems.append(f"{model} {cid}: no outcome of the scheduled call")
            elif role == "DECISION" and o["record"] in RECORDED:    # a handoff is read when its decision call has a record
                episodes[ep["episode"]] = {"episode": ep["episode"], "config": ep["config"], "condition": ep["condition"],
                                           **released_reading(o)}
    expected = {c["call_id"] for c in plan["A"]} if model in R.ARM_ROUTES["A"] else set()
    if set(outputs) != expected:
        problems.append(f"{model}: the released outputs are not the scheduled calls")
    expected = ({c["call_id"] for c in plan["C"]} if model in R.ARM_ROUTES["C"] else set()) | \
               ({cid for ep in plan["B"] for cid in ep["calls"]} if model in R.ARM_ROUTES["B"] else set())
    if set(outcomes) != expected:
        problems.append(f"{model}: the released outcomes are not the scheduled calls")
    return sorted(rows, key=lambda r: r["call_id"]), episodes, outputs, outcomes


def completion(model, plan, outputs, outcomes, ends):
    """Every planned call in one class (the reading script's completion): an output means a response was received; an outcome
    carries its class; a handoff's end is its episode record's status."""
    out = {}
    if model in R.ARM_ROUTES["A"]:
        out["A"] = dict(collections.Counter("response_received" if c["call_id"] in outputs else "no_output_released" for c in plan["A"]),
                        planned=len(plan["A"]))
    if model in R.ARM_ROUTES["C"]:
        out["C"] = dict(collections.Counter(outcomes[c["call_id"]]["record"] for c in plan["C"] if c["call_id"] in outcomes),
                        planned=len(plan["C"]))
    if model in R.ARM_ROUTES["B"]:
        ids = [cid for ep in plan["B"] for cid in ep["calls"]]
        out["B"] = dict(collections.Counter(outcomes[cid]["record"] for cid in ids if cid in outcomes), planned=len(ids))
        out["B_episode_ends"] = dict(collections.Counter(ends.get(ep["episode"], "no_episode_record") for ep in plan["B"]))
    return out


def readings(plan, records, ends):
    """The entries of the readings of record that the released fields allow (see data/supplementary_comparisons/expected/excluded.json)."""
    result, a, b = {"routes": {}}, {}, {}
    for model in R.ROSTER:
        rows, episodes, outputs, outcomes = records[model]
        entry = {"completion": completion(model, plan, outputs, outcomes, ends.get(model, {})),
                 "target_stated_twice_with_one_status": {"single": R.twice(rows), "episodes": R.twice(episodes.values())},
                 "unreadable_reasons": dict(collections.Counter(r["reason"] for r in list(rows) + list(episodes.values())
                                                                if not r["readable"]))}
        if any(r["arm"] == "A" for r in rows):
            a[model] = entry["A"] = R.a_route(rows, plan["planned"], plan["scenarios"])
        recorded_b = any(o["arm"] == "B" and o["record"] in RECORDED for o in outcomes.values())
        if model in R.ARM_ROUTES["B"] and recorded_b:
            b[model] = entry["B"] = R.b_route(episodes, plan["B"])
        if model in R.ARM_ROUTES["C"] and any(r["arm"] == "C" for r in rows):
            entry["C"] = R.c_route(rows, plan["planned"], plan["lines"], model)
        result["routes"][model] = entry
    result["arm_A_control"], result["arm_B_control"] = R.a_control(a), R.b_control(b)
    return R.strip(result)


MAKERS = ("effort", "handoff")          # the functions of study6_tables that make the bodies of data/supplementary_comparisons/expected/, called below


def tables(routes):
    """(every body equal, how many, the problems) for the table bodies of data/supplementary_comparisons/expected/ (common.compare_bodies)."""
    return C.compare_bodies("data/supplementary_comparisons", lambda maker: getattr(T, maker)(routes), MAKERS)


def run(report, names, clock, results=None):
    """results: the recomputed readings go there under "study6", for the table bodies of data/size_comparison/."""
    results = {} if results is None else results
    materials = C.load("data/scenarios/materials.json")
    listed = C.load("data/supplementary_comparisons/requests/cells.json")
    built = B.cells(materials, C.load("data/supplementary_comparisons/requests/request_template.json"))
    check = B.check(built, names, listed)
    report("study6 requests", check["ok"], f"{check['requests_equal']} of {check['requests']} requests of the test of the two parts "
                                           f"of a doubt and {C.exact_sum(check['bodies_equal'].values())} of {7 * check['requests']} bodies "
                                           f"equal to the frozen digests; {check['requests_with_digests']:,} requests listed with "
                                           f"their digests")

    plan = plan_of(listed["cells"], C.load("data/supplementary_comparisons/requests/schedule.json"))
    ends = C.load("data/supplementary_comparisons/outcomes/episode_ends.json")["routes"]
    problems = C.row_file_problems("data/supplementary_comparisons/outputs", [C.row_file(m) for m in R.ROSTER if m in R.ARM_ROUTES["A"]]) + \
        C.row_file_problems("data/supplementary_comparisons/outcomes", [C.row_file(m) for m in R.ROSTER if m in R.ARM_ROUTES["B"] or m in R.ARM_ROUTES["C"]])
    records = {}
    for model in R.ROSTER:
        records[model] = route_records(model, plan, problems)
        if model in R.ARM_ROUTES["B"] and set(ends.get(model, {})) != {ep["episode"] for ep in plan["B"]}:
            problems.append(f"{model}: the released ends of the handoffs are not the scheduled handoffs")
        print(f"      {model}: read ({clock()} s)", flush=True)
    n_out = C.exact_sum(len(r[2]) for r in records.values())
    n_parsed = C.exact_sum(len(r[3]) for r in records.values())
    missing = C.exact_sum(o["record"] not in RECORDED for r in records.values() for o in r[3].values())
    report("study6 units", not problems, f"{n_out:,} outputs and {n_parsed:,} outcomes ({missing} of them a call without a record) "
                                         f"of {len(R.ROSTER)} models, each model's scheduled calls; no other row file", problems)
    if problems:
        report("study6 readings", False, "not computed, because the released records are not the scheduled calls")
        report("study6 tables", False, "not regenerated, because the readings were not computed")
        return

    mine = C.plain(readings(plan, records, ends))
    expected = C.load("data/supplementary_comparisons/expected/readings.json")
    diff = C.differences(mine, expected)
    report("study6 readings", not diff, f"{C.leaves(expected):,} numbers and labels of the readings compared exactly", diff)
    results["study6"] = mine
    ok, n, problems = tables(mine["routes"])
    report("study6 tables", ok, f"{n} table bodies of the paper (the .tex files of expected/, one for each table maker of the folder) "
                                "regenerated from the recomputed readings, equal from the second line on", problems)
