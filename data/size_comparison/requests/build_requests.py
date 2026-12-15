"""Rebuild the requests of the calls on authored scenarios in this study folder, and the body each model was sent; check both
against the digests frozen before the run. The same script is in data/size_comparison/requests/ and data/reasoning_comparison/requests/; it works on the folder it
is in.

    python3 data/size_comparison/requests/build_requests.py                        rebuild and check (exit status 0: all equal)
    python3 data/size_comparison/requests/build_requests.py body <model> <cell>    print the body one model was sent for one cell

The requests are the 720 requests of the test of the two parts of a doubt, unchanged: data/supplementary_comparisons/requests/build_requests.py rebuilds
them from data/scenarios/materials.json and data/supplementary_comparisons/requests/request_template.json. Every model of this folder was called through
OpenRouter's chat completions, pinned to one endpoint. A body holds the request's system text and its input (compact JSON with
sorted keys) as the two messages, the output schema as the structured-output format, the output cap, and the request fields that
routes.json in this folder gives for the model: the provider pin, the reasoning field where one was sent, the sampling values, and
the router plugin that was switched off. The check puts the six original names back before it compares a request or a body with
its frozen digest. The requests that quote real quotation lines (data/size_comparison/, part 2) are listed by digest only. Standard library
only; Python 3.9 or later.
"""
import copy
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOP = HERE.parents[2]
STUDY = "data/" + HERE.parent.name
if str(TOP / "analysis") not in sys.path:
    sys.path.insert(0, str(TOP / "analysis"))
import names as N                                       # noqa: E402


def load(rel):
    return json.loads((TOP / rel).read_text(encoding="utf-8"))


def study6():
    """data/supplementary_comparisons/requests/build_requests.py, which rebuilds the 720 requests; loaded once, under its own name."""
    name = "study6_build_requests"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, str(TOP / "data/supplementary_comparisons/requests/build_requests.py"))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
    return sys.modules[name]


def routes():
    """{model: max_tokens and the request fields of its body} (and, in data/size_comparison/, whether the model has a reasoning switch)."""
    return load(f"{STUDY}/requests/routes.json")["routes"]


def cells(materials=None, spec=None):
    """The 720 cells of the test of the two parts of a doubt with their requests, as data/supplementary_comparisons/requests/build_requests.py builds them."""
    return study6().cells(materials, spec)


def body(model, req, table=None):
    """The chat-completions body one model was sent for one request."""
    r = (table or routes())[model]
    s6 = study6()
    messages = [{"role": "system", "content": req["system"]}, {"role": "user", "content": s6.user_message(req)}]
    out = {"model": model, "messages": messages,
           "response_format": {"type": "json_schema", "json_schema": {"name": s6.SCHEMA_NAME, "strict": True, "schema": req["output_schema"]}},
           "max_tokens": r["max_tokens"]}
    out.update(copy.deepcopy(r["request_fields"]))
    return out


def check(built=None, names=None, listed=None, table=None):
    """Every rebuilt request and body, with the original names put back, against the digests frozen in the run package before the
    run; every cell of this folder has its request digest and, for every model, its body digest."""
    s6 = study6()
    built = built or cells()
    names = names or N.load(str(TOP / "data/name_map.json"))
    listed = listed or load(f"{STUDY}/requests/cells.json")
    table = table or routes()
    frozen = load(f"{STUDY}/requests/request_sha256.json")["requests"]
    bodies = load(f"{STUDY}/requests/body_sha256.json")["routes"]
    authored = sorted(k for k, c in listed["cells"].items() if c["part"] == 1)
    originals = {k: names.undo_value(c["request"]) for k, c in built.items()}
    requests_equal = sum(s6.request_sha256(originals[k]) == frozen.get(k) for k in authored if k in originals)
    bodies_equal = {m: sum(s6.body_sha256(body(m, originals[k], table)) == bodies.get(m, {}).get(k) for k in authored if k in originals)
                    for m in table}
    every_cell = (set(frozen) == set(listed["cells"]) and set(bodies) == set(table)
                  and all(set(v) == set(listed["cells"]) for v in bodies.values()))
    ok = (sorted(built) == authored and len(authored) == 720 and requests_equal == 720 and every_cell
          and all(n == 720 for n in bodies_equal.values()))
    return dict(requests=len(authored), requests_equal=requests_equal, bodies_equal=bodies_equal, models=len(table),
                requests_with_digests=len(frozen), every_cell_listed=every_cell, ok=ok)


def main(argv):
    if argv[:1] == ["body"] and len(argv) == 3:
        print(json.dumps(body(argv[1], cells()[argv[2]]["request"]), ensure_ascii=False, indent=1))
        return 0
    result = check()
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
