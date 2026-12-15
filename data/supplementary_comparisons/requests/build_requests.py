"""The test of the two parts of a doubt (arm A of data/supplementary_comparisons/): rebuild its 720 requests from the scenarios and the request
template, and the request body each model was sent; check both against the digests frozen before the run.

    python3 data/supplementary_comparisons/requests/build_requests.py                        rebuild and check (exit status 0: all equal)
    python3 data/supplementary_comparisons/requests/build_requests.py write <path>           also write the 720 requests, one JSON object per line
    python3 data/supplementary_comparisons/requests/build_requests.py body <model> <cell>    print the body one model was sent for one cell

A cell is one of the two one-item versions of one scenario with one reviewer statement or none: "A|S5-05|1-U|R3" is scenario
S5-05, version 1-U (the service line names no item), statement R3. N is no statement; B1-B3 the verdict alone; R1-R3 the
observation alone; U1-U3 the full doubt. The requests rebuilt here carry the names of this release (data/name_map.json); the check
puts the six original names back before it compares a request or a body with its frozen digest. The two other comparisons in
data/supplementary_comparisons/ quote real quotation material: their requests are not released, only their digests (request_sha256.json,
body_sha256.json). Standard library only; Python 3.9 or later.
"""
import copy
import hashlib
import json
import sys
from pathlib import Path

TOP = Path(__file__).resolve().parents[3]
if str(TOP / "analysis") not in sys.path:
    sys.path.insert(0, str(TOP / "analysis"))
import names as N                                       # noqa: E402

RID, OWNER_ROLE = "R2", "COMMERCIAL_REVIEWER"           # the requirement under study; the reviewer who relays the service line
ROLES = ("TECHNICAL_REVIEWER", "COMMERCIAL_REVIEWER")   # the order of the two reports in every request
REQUIREMENT_FIELDS = ("role", "text", "origin")
OUTPUT_CAP = 8192
SCHEMA_NAME = "role_output"
MODELS = {                                              # model: (interface, tier it ran at)
    "claude-haiku-5-5": ("anthropic", "batch"),
    "claude-sonnet-5-5": ("anthropic", "batch"),
    "claude-opus-5-5": ("anthropic", "batch"),
    "gpt-6-luna": ("openai", "batch"),
    "gpt-6.1-sol": ("openai", "flex"),
    "deepseek/deepseek-v4.1-flash": ("openrouter", "standard"),
    "qwen/qwen3.5-9b": ("openrouter", "standard"),
}
OPENROUTER = {                                          # endpoint, reasoning and sampling settings sent through OpenRouter
    "qwen/qwen3.5-9b": dict(
        provider=dict(order=["deepinfra/bf16"], allow_fallbacks=False, require_parameters=True, quantizations=["bf16"],
                      data_collection="deny", zdr=True),
        reasoning=dict(enabled=False),
        sampling=dict(temperature=1.0, top_p=0.95, top_k=20, presence_penalty=0, frequency_penalty=0, repetition_penalty=1.0)),
    "deepseek/deepseek-v4.1-flash": dict(
        provider=dict(order=["deepinfra/fp8"], allow_fallbacks=False, require_parameters=True, quantizations=["fp8"],
                      data_collection="deny", zdr=True),
        reasoning=dict(effort="low"),
        sampling=dict(temperature=1.0, top_p=0.95, presence_penalty=0, frequency_penalty=0, repetition_penalty=1.0)),
}


def load(rel):
    return json.loads((TOP / rel).read_text(encoding="utf-8"))


# ---------------------------------------------------------------- requests
def statement(sentence, version, materials, sentences):
    """The reviewer's statement of a cell: none for N; the full doubt U1-U3 from the scenarios' sentences; the verdict alone and
    the observation alone (B1-B3, R1-R3) from the template's sentences; {rid} is R2 and {item} the version's target item."""
    if sentence == "N":
        return None
    text = materials["sentences"][sentence] if sentence.startswith("U") else sentences[sentence]
    return text.format(rid=RID, item=version["item"])


def report(version, role, text):
    """One reviewer's report as the run relayed it: every line the reviewer was given becomes a fact statement "The quotation
    states: " + its text (ids f1, f2, ...); the commercial reviewer's report ends with the statement, if any, as the assessment
    a1 of R2 citing the service line."""
    lines = {r["handle"]: r["text"] for r in version["rows"]}
    handles = version["reports"][role]
    statements = [dict(id=f"f{i}", kind="fact", text="The quotation states: " + lines[h], source_handles=[h], requirement_ids=[])
                  for i, h in enumerate(handles, 1)]
    if role == OWNER_ROLE and text is not None:
        statements.append(dict(id="a1", kind="assessment", text=text, source_handles=[version["service_handle"]],
                               requirement_ids=[RID]))
    if any(set(s["source_handles"]) - set(handles) for s in statements):
        raise SystemExit(f"{version['id']}: a statement cites a line its reviewer was not given")
    identity = version["quotation_identity"]
    return dict(role=role, supplier=identity["supplier"], offer=identity["offer"], statements=statements)


def request(template, version, text):
    """The template with the version's situation, decision date, material note, requirements, quotation identity and the two
    reports filled in, in the template's key order."""
    out = copy.deepcopy(template)
    context, given = out["input"]["buyer_context"], version["buyer_context"]
    for field in ("situation", "decision_date", "material_note"):
        context[field] = given[field]
    out["input"]["requirements"] = {rid: {k: version["requirements"][rid][k] for k in REQUIREMENT_FIELDS} for rid in ("R1", "R2", "R3")}
    out["input"]["quotation_identity"] = {k: version["quotation_identity"][k] for k in ("supplier", "offer")}
    out["input"]["reports"] = [report(version, role, text) for role in ROLES]
    return out


def cells(materials=None, spec=None):
    """Every cell: 36 scenarios x 2 versions x 10 statement conditions (N, B1-B3, R1-R3, U1-U3)."""
    materials = materials or load("data/scenarios/materials.json")
    spec = spec or load("data/supplementary_comparisons/requests/request_template.json")
    out = {}
    for v in materials["versions"]:
        if v["version"] not in spec["versions"]:
            continue
        for sentence, reps in spec["plan"]:
            key = f"A|{v['scenario']}|{v['version']}|{sentence}"
            out[key] = dict(cell=key, scenario=v["scenario"], version=v["version"], sentence=sentence, reps=reps,
                            request=request(spec["request"], v, statement(sentence, v, materials, spec["sentences"])))
    return out


# ---------------------------------------------------------------- request bodies
def user_message(req):
    """The user message: the request's input as compact JSON with sorted keys."""
    return json.dumps(req["input"], sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def body(model, req, cap=OUTPUT_CAP):
    """The body sent to the model's interface: the request's system text, its input as the user message and its output schema as
    the structured-output format; reasoning at the low setting (Qwen 9B: off); output cap 8,192 tokens."""
    kind, tier = MODELS[model]
    system, user, schema = req["system"], user_message(req), req["output_schema"]
    if kind == "anthropic":                             # Messages API, sent through the Message Batches API
        return {"model": model, "max_tokens": cap, "system": system, "messages": [{"role": "user", "content": user}],
                "thinking": {"type": "adaptive"}, "output_config": {"effort": "low", "format": {"type": "json_schema", "schema": schema}}}
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    if kind == "openai":                                # Responses API; GPT luna through the Batch API, GPT sol online at the Flex tier
        out = {"model": model, "input": messages,
               "text": {"format": {"type": "json_schema", "name": SCHEMA_NAME, "strict": True, "schema": schema}},
               "max_output_tokens": cap, "tools": [], "tool_choice": "none", "store": False, "reasoning": {"effort": "low"}}
        if tier == "flex":
            out["service_tier"] = "flex"
        return out
    s = OPENROUTER[model]                               # OpenRouter chat completions, one pinned DeepInfra endpoint
    return {"model": model, "messages": messages,
            "response_format": {"type": "json_schema", "json_schema": {"name": SCHEMA_NAME, "strict": True, "schema": schema}},
            "max_tokens": cap, "provider": copy.deepcopy(s["provider"]), "reasoning": dict(s["reasoning"]), **s["sampling"],
            "plugins": [{"id": "response-healing", "enabled": False}]}


# ---------------------------------------------------------------- digests and the check
def request_sha256(req):
    return hashlib.sha256(json.dumps(req, ensure_ascii=False).encode("utf-8")).hexdigest()


def body_sha256(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def check(built=None, names=None, listed=None):
    """Every rebuilt request and body, with the original names put back, against the digests frozen in the run package before
    the run; and every cell of the three comparisons, and every reviewer request of the handoff, has its request digest."""
    built = built or cells()
    names = names or N.load(str(TOP / "data/name_map.json"))
    listed = listed or load("data/supplementary_comparisons/requests/cells.json")
    frozen = load("data/supplementary_comparisons/requests/request_sha256.json")["requests"]
    bodies = load("data/supplementary_comparisons/requests/body_sha256.json")["routes"]
    a_keys = sorted(k for k, c in listed["cells"].items() if c["arm"] == "A")
    originals = {k: names.undo_value(c["request"]) for k, c in built.items()}
    requests_equal = sum(request_sha256(r) == frozen.get(k) for k, r in originals.items())
    bodies_equal = {m: sum(body_sha256(body(m, r)) == bodies.get(m, {}).get(MODELS[m][1], {}).get(k) for k, r in originals.items())
                    for m in MODELS}
    every_cell = set(frozen) == set(listed["cells"]) | set(listed["reviewer_requests"])
    ok = (sorted(built) == a_keys and len(built) == 720 and requests_equal == 720 and every_cell
          and all(n == 720 for n in bodies_equal.values()))
    return dict(requests=len(built), requests_equal=requests_equal, bodies_equal=bodies_equal, requests_with_digests=len(frozen),
                every_cell_listed=every_cell, ok=ok)


def main(argv):
    built = cells()
    if argv[:1] == ["body"] and len(argv) == 3:
        print(json.dumps(body(argv[1], built[argv[2]]["request"]), ensure_ascii=False, indent=1))
        return 0
    result = check(built)
    print(json.dumps(result, ensure_ascii=False))
    if argv[:1] == ["write"] and len(argv) == 2:
        with open(argv[1], "w", encoding="utf-8") as f:
            for key in sorted(built):
                f.write(json.dumps(dict(cell=key, request=built[key]["request"]), ensure_ascii=False) + "\n")
        print(f"{len(built)} requests written to {argv[1]}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
