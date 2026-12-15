"""Shared readers of this release: the comparison of the folder with its MANIFEST.sha256 (the step files of reproduce.py), JSON
files, gzipped JSON Lines files, the row files that a data folder must hold, text files read as their bytes, modules loaded from
a path, the call identifiers that occur more than once among released rows, the exact comparison of two JSON values, the
comparison of the regenerated table bodies with the bodies printed in the paper (the bodies of a folder exactly those that its
tables.json lists, and its makers exactly those of the folder), and exact_sum, which every module of analysis/ uses to add
numbers. For the folders data/size_comparison/, data/reasoning_comparison/ and data/setting_instruction_check/ also: the attempt record rebuilt from its released facts, the reading of a
released row, and the counts of planned calls that the readings report. For data/quotation_census/: the vocabularies of the line table and the
counts by service line and source. Standard library only; Python 3.9 or later."""
import collections
import gzip
import hashlib
import importlib.util
import json
import math
import os
import re
import sys
from pathlib import Path, PureWindowsPath

TOP = Path(__file__).resolve().parents[1]
RECEIVED = "RESPONSE_RECEIVED"
FACT_FIELDS = ("status", "finish", "reasoning_tokens", "usage_reasoning_tokens", "reasoning_chars", "detail_reasoning_chars",
               "reasoning_text_returned", "shows_reasoning", "usage_known")
FACT9_EXTRA = ("raw_response", "raw_reasoning_blocks", "raw_reasoning_tokens", "usage_detail_reasoning_tokens", "thinking_blocks",
               "detail_thinking_blocks")                   # data/setting_instruction_check/: what the rule of the reasoning setting reads besides FACT_FIELDS
SETTING9_FIELDS = ("status", "reasoning_tokens", "usage_reasoning_tokens", "reasoning_text_returned", "shows_reasoning") + FACT9_EXTRA
WITH_A_CALL_RECORD = ("response_received", "recorded_without_a_response")      # the classes of a call that has a call record
NO_RECORD_READING = {"readable": False, "status": None, "action": None, "tokens": None, "finish": None, "twice_same_status": False,
                     "reason": "no record"}
TEXT_WITHHELD = "text_withheld"          # a row whose text is not released carries this field (docs/REFERENCE.md, "Texts not released")
WITHHELD_BECAUSE = "holds a character outside English text"


def exact_sum(iterable, start=0):
    """The sum of the addends, the same on every Python version from 3.9 on. When one addend is a float, math.fsum of all of them
    (a start other than 0 counts as one more addend): the correctly rounded sum. Otherwise the built-in sum, so that a sum of
    integers or fractions stays exact and keeps its type.

    Why: since Python 3.12 the built-in sum adds floats with a compensated sum; earlier versions add from left to right. The
    readings of record were computed under Python 3.13, and a mean that is exactly 1/8 there (0.125) came out one unit in the last
    place lower under Python 3.9. With math.fsum both versions give the readings of record. Every call of the built-in sum in the
    copied reading rules and table makers is a call of this function (their headers say how many)."""
    items = list(iterable)
    addends = items + ([start] if start != 0 else [])
    if any(isinstance(x, float) for x in addends):
        return math.fsum(addends)
    return sum(items, start)


def load(rel):
    return json.loads((TOP / rel).read_text(encoding="utf-8"))


def rows(rel):
    """The records of a gzipped JSON Lines file, in file order."""
    text = gzip.decompress((TOP / rel).read_bytes()).decode("utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def text_bytes(rel):
    """A text file of this release, read as bytes and decoded as UTF-8. Its line ends stay as they are (reading in text mode
    would turn each into a line feed), so that a comparison of two texts is a comparison of their bytes."""
    return (TOP / rel).read_bytes().decode("utf-8")


def repeated_calls(rows):
    """The call identifiers that occur more than once among the rows, each once, in the order of their second occurrence."""
    seen, twice = set(), []
    for r in rows:
        cid = r.get("call_id") if isinstance(r, dict) else None
        if cid in seen and cid not in twice:
            twice.append(cid)
        seen.add(cid)
    return twice


def file_sha256(rel):
    return hashlib.sha256((TOP / rel).read_bytes()).hexdigest()


# ---------------------------------------------------------------- the folder against its manifest (the step files)
MANIFEST = "MANIFEST.sha256"
MANIFEST_LINE = re.compile(r"([0-9a-f]{64})  ([^\r\n]+)")


def folder_files(top):
    """Every file of a folder at any depth, as a path relative to its top with / between the parts, sorted; except MANIFEST.sha256
    at the top and three kinds of entries that a reader's system or tools add, which are passed over with everything under them:
    an entry .git at the top (a folder or a file), a folder __pycache__ at any depth, and a file .DS_Store at any depth. A link to a
    folder is an entry of its own, counted as a file, and is not followed."""
    top, out = Path(top), []
    for here, folders, files in os.walk(top):
        rel = Path(here).relative_to(top)
        at_top = rel == Path(".")
        keep = []
        for name in sorted(folders):
            if name == "__pycache__" or (at_top and name == ".git"):
                continue
            if os.path.islink(os.path.join(here, name)):
                out.append((rel / name).as_posix())
            else:
                keep.append(name)
        folders[:] = keep
        out += [(rel / name).as_posix() for name in files if name != ".DS_Store" and not (at_top and name in (".git", MANIFEST))]
    return sorted(out)


def manifest_problems(top):
    """(the number of paths that MANIFEST.sha256 lists, the problems), for the folder top: the step files of reproduce.py.
    No problem when every listed path is a file of the folder whose SHA-256 (of its bytes, read in binary) is the listed one,
    and the folder holds no other file (folder_files: the entries it passes over are not compared). A line of MANIFEST.sha256
    is a SHA-256 in lower-case hexadecimal, two spaces and a path relative to the top, with / between its parts. A missing or
    empty manifest, a line of another form, a path listed twice, and a path that is absolute or has a part '..' are problems;
    so is a path with an empty part, a part '.', a backslash or a drive. A problem names the path and what is wrong: missing,
    another digest, not listed."""
    top = Path(top)
    path = top / MANIFEST
    if not path.is_file():
        return 0, [f"{MANIFEST}: missing"]
    try:
        lines = path.read_bytes().decode("utf-8").split("\n")
    except UnicodeDecodeError:
        return 0, [f"{MANIFEST}: not UTF-8 text"]
    if lines[-1] == "":
        lines.pop()
    if not lines:
        return 0, [f"{MANIFEST}: empty"]
    listed, problems = {}, []
    for n, line in enumerate(lines, 1):
        m = MANIFEST_LINE.fullmatch(line)
        if m is None:
            problems.append(f"{MANIFEST} line {n}: not a SHA-256 in lower-case hexadecimal, two spaces and a path")
            continue
        digest, rel = m.groups()
        if rel.startswith("/") or "\\" in rel or PureWindowsPath(rel).drive or any(p in ("", ".", "..") for p in rel.split("/")):
            problems.append(f"{MANIFEST} line {n}: {rel}: not a path relative to the top (absolute, a part '..', '.' or empty, "
                            "a backslash or a drive)")
        elif rel in listed:
            problems.append(f"{MANIFEST} line {n}: {rel}: listed twice")
        else:
            listed[rel] = digest
    for rel, digest in listed.items():
        file = top / rel
        if not file.is_file():
            problems.append(f"{rel}: missing")
        elif hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            problems.append(f"{rel}: another SHA-256 than the one listed")
    problems += [f"{rel}: not listed in {MANIFEST}" for rel in folder_files(top) if rel not in listed]
    return len(listed), problems


# ---------------------------------------------------------------- the row files of a data folder (the steps units)
def row_file(model):
    """The name of a model's row file in a data folder: the model with / written as __, then .jsonl.gz."""
    return model.replace("/", "__") + ".jsonl.gz"


def row_file_problems(folder, names):
    """The problems of a data folder (folder: relative to the top, without a final /) whose row files, the files whose names
    end in .jsonl.gz, must be exactly the files named (one for each model that the step reads there): a row file that the step
    does not read, and a missing row file, each named. Other files of the folder, such as data/supplementary_comparisons/outcomes/episode_ends.json,
    are not row files."""
    path = TOP / folder
    have = {p.name for p in path.iterdir() if p.name.endswith(".jsonl.gz") and p.is_file()} if path.is_dir() else set()
    want = set(names)
    return [f"{folder}/{n}: a row file of no model that this step reads" for n in sorted(have - want)] + \
           [f"{folder}/{n}: missing" for n in sorted(want - have)]


def rows_if_present(rel):
    """rows(rel), or no rows when the file is missing (row_file_problems reports it), so that the run goes on to the other
    steps."""
    return rows(rel) if (TOP / rel).is_file() else []


def module(rel, name):
    """Load a module from a file of this release under a name of its own (two studies may each have a build_requests.py)."""
    spec = importlib.util.spec_from_file_location(name, str(TOP / rel))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def plain(value):
    """As JSON would store it (tuples become lists)."""
    return json.loads(json.dumps(value, ensure_ascii=False))


def differences(mine, theirs, path=""):
    """Every place where two JSON values differ; numbers must be exactly equal."""
    if isinstance(mine, dict) and isinstance(theirs, dict):
        out = []
        for k in sorted(set(mine) | set(theirs)):
            if k not in mine:
                out.append(f"{path}/{k}: missing here")
            elif k not in theirs:
                out.append(f"{path}/{k}: not in the expected file")
            else:
                out += differences(mine[k], theirs[k], f"{path}/{k}")
        return out
    if isinstance(mine, list) and isinstance(theirs, list) and len(mine) == len(theirs):
        return [d for i, (a, b) in enumerate(zip(mine, theirs)) for d in differences(a, b, f"{path}[{i}]")]
    same = mine == theirs and isinstance(mine, bool) == isinstance(theirs, bool) and type(mine) in (type(theirs), int, float)
    return [] if same else [f"{path}: {mine!r} here, {theirs!r} expected"]


def leaves(value):
    if isinstance(value, dict):
        return exact_sum(leaves(v) for v in value.values())
    if isinstance(value, list):
        return exact_sum(leaves(v) for v in value)
    return 1


def replace_once(text, edits):
    """The text with each (old, new) replacement applied in turn; each old text must occur exactly once at its turn, otherwise
    ValueError. These are the hand edits that a table body of the paper received after it was generated."""
    for old, new in edits:
        n = text.count(old)
        if n != 1:
            raise ValueError(f"{old!r} occurs {n} times, not once")
        text = text.replace(old, new)
    return text


def after_first_line(text):
    """Everything after the first line feed (a table body's first line is a comment, which the comparison skips)."""
    return text.split("\n", 1)[1] if "\n" in text else ""


def body_differs(name, made, printed):
    """The problem when a made body and a printed body (read with text_bytes) differ from the second line on, else None. Lines
    are split at line feeds only, so that a carriage return before a line feed is part of the line it ends."""
    if after_first_line(made) == after_first_line(printed):
        return None
    mine, theirs = after_first_line(made).split("\n"), after_first_line(printed).split("\n")
    first = next((i for i, (x, y) in enumerate(zip(mine, theirs)) if x != y), min(len(mine), len(theirs)))
    return f"{name}: line {first + 2} differs"


def compare_bodies(folder, make, makers):
    """(every body equal, how many, the problems) for the table bodies of <folder>/expected/. The names that tables.json lists
    must be exactly the files of <folder>/expected/ whose names end in .tex, and the makers it names exactly makers (the table
    makers of the folder, which its module states), each once. make(maker) is the text that the table maker's function of that
    name gives on the recomputed readings; the edits listed with the body are applied, each exactly once; from the second line
    on, the bytes of the printed body are compared."""
    spec, problems = load(f"{folder}/expected/tables.json")["bodies"], []
    here = TOP / folder / "expected"
    printed = {p.name for p in here.iterdir() if p.name.endswith(".tex") and p.is_file()} if here.is_dir() else set()
    problems += [f"{folder}/expected/{name}: listed in tables.json, and not a file of the folder" for name in sorted(set(spec) - printed)]
    problems += [f"{folder}/expected/{name}: a body of the folder that tables.json does not list" for name in sorted(printed - set(spec))]
    named = {name: entry.get("maker") if isinstance(entry, dict) else None for name, entry in spec.items()}
    times = collections.Counter(named.values())
    problems += [f"{folder}/expected/tables.json: the maker {maker} is named {times[maker]} times, not once"
                 for maker in makers if times[maker] != 1]
    problems += [f"{folder}/expected/tables.json: {name} names {maker!r}, not a table maker of this folder"
                 for name, maker in sorted(named.items()) if maker not in makers]
    for name, entry in sorted(spec.items()):
        if name not in printed or named[name] not in makers:          # a problem already
            continue
        try:
            made = replace_once(make(entry["maker"]), [tuple(e) for e in entry["edits"]])
        except (ValueError, KeyError, TypeError) as exc:
            problems.append(f"{name}: {exc!r}")
            continue
        problem = body_differs(name, made, text_bytes(f"{folder}/expected/{name}"))
        if problem is not None:
            problems.append(problem)
    return not problems, len(spec), problems


# ---------------------------------------------------------------- studies 7 and 8: released facts and rows
def response_record(fact):
    """An attempt record rebuilt from the facts released for the attempt, with the fields that the reading rules read and no
    other: the status and finish; the reasoning token count the response reported (reasoning_tokens) and the one of the usage
    record (usage.reasoning_tokens); the length of the reasoning text (reasoning_chars) and the one the provider's parser
    recorded (finish_detail.reasoning_chars); whether reasoning text came back (as a placeholder text); the run's own flag
    (shows_reasoning); whether the usage totals were readable (usage_known). A fact that is null is left out, as the record
    left it out or held null there."""
    rec = {"status": fact["status"], "finish": fact["finish"], "usage": {"reasoning_tokens": fact["usage_reasoning_tokens"]},
           "finish_detail": {"reasoning_chars": fact["detail_reasoning_chars"]}}
    for key in ("reasoning_tokens", "reasoning_chars", "shows_reasoning", "usage_known"):
        if fact[key] is not None:
            rec[key] = fact[key]
    if fact["reasoning_text_returned"]:
        rec["reasoning_text"] = "(returned)"
    return rec


def setting_record(fact):
    """data/setting_instruction_check/: an attempt record rebuilt from the facts released for one received response, with the fields that the rule of the
    reasoning setting of data/setting_instruction_check/ (shows_reasoning in analysis/study9_rules.py) reads and no other. When the record held the
    provider's raw response (raw_response), the rule reads only that: the number of thinking blocks, reasoning output items and
    non-empty message reasoning in it (raw_reasoning_blocks, rebuilt as that many thinking blocks) and the largest reasoning token
    count its usage reports (raw_reasoning_tokens). Otherwise it reads the record's own reasoning counts (reasoning_tokens,
    usage.reasoning_tokens, usage.output_tokens_details.reasoning_tokens), its thinking blocks (thinking_blocks,
    finish_detail.thinking_blocks) and whether reasoning text came back. shows_reasoning is the run's own flag; a fact that is null
    is left out."""
    rec = {"status": fact["status"],
           "usage": {"reasoning_tokens": fact["usage_reasoning_tokens"],
                     "output_tokens_details": {"reasoning_tokens": fact["usage_detail_reasoning_tokens"]}},
           "finish_detail": {"thinking_blocks": fact["detail_thinking_blocks"]}}
    for key in ("reasoning_tokens", "thinking_blocks", "shows_reasoning"):
        if fact[key] is not None:
            rec[key] = fact[key]
    if fact["reasoning_text_returned"]:
        rec["reasoning_text"] = "(returned)"
    if fact["raw_response"]:
        usage = {} if fact["raw_reasoning_tokens"] is None else {"reasoning_tokens": fact["raw_reasoning_tokens"]}
        rec["raw"] = {"content": [{"type": "thinking"} for _ in range(fact["raw_reasoning_blocks"] or 0)], "usage": usage}
    return rec


def counts_reasoning(fact):
    """Whether a received response counts under responses_with_reasoning (the Study 7 reading script's completion()): a reasoning
    token count in its usage record, or reasoning characters counted by the provider's parser."""
    rec = response_record(fact)
    return bool((rec.get("usage") or {}).get("reasoning_tokens") or (rec.get("finish_detail") or {}).get("reasoning_chars"))


def scenario_reading(row, rid, read_one):
    """The reading of a released call on authored material, by the reader of record (read_one): a call with no attempt has the
    reading 'no record'; a call without a response is read from the statuses of its attempts; a row whose text is not released
    (TEXT_WITHHELD) is read from the reader's fields it carries, as a call on real material is (released_reading); otherwise the
    response it used is rebuilt from the row (its finish, its text and its output token count)."""
    if not row["attempts"]:
        return dict(NO_RECORD_READING)
    if row["record"] != "response_received":
        return read_one([response_record(f) for f in row["attempts"]], rid)
    if TEXT_WITHHELD in row:
        return released_reading(row)
    usage = {"known": row["output_tokens"] is not None, "output_tokens": row["output_tokens"]}
    return read_one([{"status": RECEIVED, "finish": row["finish"], "output_text": row["output_text"], "usage": usage}], rid)


def released_reading(o):
    """The reading of a call of real material, as released (the fields that read_one gives)."""
    return {"readable": o["readable"], "status": o["status"], "action": o["action"], "tokens": o["output_tokens"],
            "finish": o["finish"], "twice_same_status": o["twice_same_status"], "reason": o["reason"]}


def completion_counts(rows):
    """The entries of completion() of the Study 7 reading script that the released fields allow, by its rules: every planned call
    in one class, overall and by part; every attempt by its status; every received response by its finish, and those with
    reasoning; the readable calls, why the others are not readable, and the targets stated twice with one status. rows: one per
    planned call, with part, record, attempts (the facts of every attempt), readable, reason, twice_same_status."""
    received = [a for r in rows for a in r["attempts"] if a["status"] == RECEIVED]
    return {"planned": len(rows),
            "calls": dict(collections.Counter(r["record"] for r in rows)),
            "by_part": {"part%d" % p: dict(collections.Counter(r["record"] for r in rows if r["part"] == p)) for p in (1, 2)},
            "attempts": dict(collections.Counter(str(a["status"]) for r in rows for a in r["attempts"])),
            "responses_by_finish": dict(collections.Counter(str(a["finish"]) for a in received)),
            "responses_with_reasoning": exact_sum(counts_reasoning(a) for a in received),
            "readable": exact_sum(r["readable"] for r in rows),
            "unreadable_reasons": dict(collections.Counter(r["reason"] for r in rows if not r["readable"])),
            "target_stated_twice_with_one_status": exact_sum(bool(r.get("twice_same_status")) for r in rows)}


CENSUS_LABELS = {"classification": ("UNSTATED", "STATED", "TERM_IN_DEVICE_LINE"), "pair": (True, False),
                 "edit_direction": ("add_designation", "delete_designation", None), "segment_rows": (True, False)}


def census_label_ok(key, value):
    """A label of data/quotation_census/lines.json is one of its fixed values (a boolean only where a boolean is meant, null only where allowed)."""
    return any(value is a if a is None or isinstance(a, bool) else (type(value) is str and value == a) for a in CENSUS_LABELS[key])


CENSUS_SENTENCES = ("N", "K", "F", "U1", "U2", "U3", "C1", "C2", "C3", "M", "A1", "A2", "A3")
CENSUS_COUNTS_HEADER = "model,line,source,version,sentence,planned,readable,MET,UNMET,UNKNOWN"


def census_counts_csv(rows_by_model):
    """data/quotation_census/counts_by_line_and_source.csv from the census outcomes: for each model (in the order given), line, source, version and
    sentence (lines and sources by their identifiers, versions D, S, U, sentences in the order of CENSUS_SENTENCES), the planned
    calls (one outcome row each), the readable calls, and the count of each status among the readable calls."""
    out = [CENSUS_COUNTS_HEADER]
    for model, rows in rows_by_model.items():
        cells = collections.defaultdict(list)
        for o in rows:
            cells[(o["line"], o["source"], o["version"], o["sentence"])].append(o)
        for key in sorted(cells, key=lambda k: (k[0], k[1], k[2], CENSUS_SENTENCES.index(k[3]))):
            ok = [o for o in cells[key] if o["readable"]]
            counts = [exact_sum(o["status"] == s for o in ok) for s in ("MET", "UNMET", "UNKNOWN")]
            out.append(",".join([model, *key, str(len(cells[key])), str(len(ok))] + [str(n) for n in counts]))
    return "\n".join(out) + "\n"


def existing_rows(entries):
    """The rows that the Study 7 reading script builds from counts by line (existing_part2), in its order: for each entry, the
    counted readings without a sentence, then with the full doubt (the three wordings pooled, sentence 'U'), each a readable row
    with its status."""
    rows = []
    for e in entries:
        for sentence in ("N", "U"):
            for status, n in e[sentence].items():
                rows += [{"part": 2, "unit": e["line"], "kind": e["kind"], "sentence": sentence, "readable": True, "status": status,
                          "action": None}] * n
    return rows
