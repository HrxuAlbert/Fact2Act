"""Rebuild the requests of the setting and instruction check (data/setting_instruction_check/) and the body each model was sent; check both against the
digests frozen before the run.

    python3 data/setting_instruction_check/requests/build_requests.py                        rebuild and check (exit status 0: all equal)
    python3 data/setting_instruction_check/requests/build_requests.py body <model> <cell>    print the body one model was sent for one cell

Each cell has two requests. STANDARD is the request of the test of the two parts of a doubt, unchanged:
data/supplementary_comparisons/requests/build_requests.py rebuilds it from data/scenarios/materials.json and data/supplementary_comparisons/requests/request_template.json. REDUCED is
the same request with four of the evidence conventions removed and the instruction cut to its first sentence, by the rule of
reduction.json in this folder. The three closed-weight models (Part A) were sent the standard request, the seven open-weight
models (Part B) the reduced one (routes.json). A body of Part A is the body that data/supplementary_comparisons/requests/build_requests.py builds for the
model, with its reasoning setting replaced by the one routes.json gives. A body of Part B is an OpenRouter chat-completions body
with the system text and the input (compact JSON with sorted keys) as the two messages, the output schema as the structured-output
format, and the output cap and request fields that routes.json gives. The check puts the six original names back before it
compares a request or a body with its frozen digest. Standard library only; Python 3.9 or later.
"""
import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOP = HERE.parents[2]
if str(TOP / "analysis") not in sys.path:
    sys.path.insert(0, str(TOP / "analysis"))
import names as N                                       # noqa: E402


def load(rel):
    return json.loads((TOP / rel).read_text(encoding="utf-8"))


def study6():
    """data/supplementary_comparisons/requests/build_requests.py, which rebuilds the 720 standard requests; loaded once, under its own name."""
    name = "study6_build_requests"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, str(TOP / "data/supplementary_comparisons/requests/build_requests.py"))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
    return sys.modules[name]


def routes():
    """{model: its part, the request it was sent, and the fields of its body}."""
    return load("data/setting_instruction_check/requests/routes.json")["routes"]


def reduction():
    return load("data/setting_instruction_check/requests/reduction.json")


def conventions_sha256(entries):
    return hashlib.sha256(json.dumps(entries, ensure_ascii=False).encode("utf-8")).hexdigest()


def reduce(request, rule=None):
    """The reduced request: the evidence conventions, which must be the list with the digest of reduction.json, lose the entries at
    its positions; the instruction, which must be its frozen instruction, becomes the reduced one; nothing else changes. ValueError
    when the list or the instruction is not the one the run reduced."""
    rule = rule or reduction()
    out = copy.deepcopy(request)
    entries = out["input"]["evidence_conventions"]
    if conventions_sha256(entries) != rule["conventions_sha256"]:
        raise ValueError("the evidence conventions are not the list that the run reduced")
    out["input"]["evidence_conventions"] = [e for i, e in enumerate(entries, 1) if i not in rule["removed"]]
    if out["input"]["instruction"] != rule["instruction_frozen"]:
        raise ValueError("the instruction is not the one that the run reduced")
    out["input"]["instruction"] = rule["instruction_reduced"]
    return out


def cells(materials=None, spec=None, rule=None):
    """The 720 cells, each with its standard request (request) and its reduced request (reduced)."""
    return {key: dict(c, reduced=reduce(c["request"], rule)) for key, c in study6().cells(materials, spec).items()}


def request_of(cell, model, table=None):
    """The request one model was sent for one cell."""
    return cell["reduced"] if (table or routes())[model]["request"] == "REDUCED" else cell["request"]


def body(model, req, table=None):
    """The body one model was sent for one request."""
    r = (table or routes())[model]
    s6 = study6()
    if r["interface"] == "study6":
        out = s6.body(model, req)
        for field, value in r["setting"].items():
            out[field] = copy.deepcopy(value)
        return out
    messages = [{"role": "system", "content": req["system"]}, {"role": "user", "content": s6.user_message(req)}]
    out = {"model": model, "messages": messages,
           "response_format": {"type": "json_schema", "json_schema": {"name": s6.SCHEMA_NAME, "strict": True, "schema": req["output_schema"]}},
           "max_tokens": r["max_tokens"]}
    out.update(copy.deepcopy(r["request_fields"]))
    return out


def check(built=None, names=None, listed=None, table=None):
    """Every rebuilt request (standard and reduced) and every body, with the original names put back, against the digests frozen in
    the run package before the run; every cell has both request digests and, for every model, its body digest."""
    s6 = study6()
    built = built or cells()
    names = names or N.load(str(TOP / "data/name_map.json"))
    listed = listed or load("data/setting_instruction_check/requests/cells.json")
    table = table or routes()
    frozen = load("data/setting_instruction_check/requests/request_sha256.json")["requests"]
    bodies = load("data/setting_instruction_check/requests/body_sha256.json")["routes"]
    keys = sorted(listed["cells"])
    originals = {k: dict(request=names.undo_value(c["request"]), reduced=names.undo_value(c["reduced"])) for k, c in built.items()}
    standard_equal = s6_sum(s6.request_sha256(originals[k]["request"]) == frozen["STANDARD"].get(k) for k in keys if k in originals)
    reduced_equal = s6_sum(s6.request_sha256(originals[k]["reduced"]) == frozen["REDUCED"].get(k) for k in keys if k in originals)
    bodies_equal = {m: s6_sum(s6.body_sha256(body(m, request_of(originals[k], m, table), table)) == bodies.get(m, {}).get(k)
                              for k in keys if k in originals) for m in table}
    every_cell = (set(frozen["STANDARD"]) == set(frozen["REDUCED"]) == set(keys) and set(bodies) == set(table)
                  and all(set(v) == set(keys) for v in bodies.values()))
    ok = (sorted(built) == keys and len(keys) == 720 and standard_equal == reduced_equal == 720 and every_cell
          and all(n == 720 for n in bodies_equal.values()))
    return dict(requests=len(keys), standard_equal=standard_equal, reduced_equal=reduced_equal, bodies_equal=bodies_equal,
                models=len(table), every_cell_listed=every_cell, ok=ok)


def s6_sum(flags):
    """How many of the flags hold (an integer count)."""
    return len([f for f in flags if f])


def main(argv):
    if argv[:1] == ["body"] and len(argv) == 3:
        print(json.dumps(body(argv[1], request_of(cells()[argv[2]], argv[1])), ensure_ascii=False, indent=1))
        return 0
    result = check()
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
