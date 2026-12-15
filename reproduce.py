"""Reproduce the readings of this release from its files alone.

    python3 reproduce.py            (from any directory; Python 3.9 or later, standard library only)

Steps, each reported on one line that starts with its name in brackets:
  files        every path that MANIFEST.sha256 lists is a file of this folder with the listed SHA-256 (of its bytes), and the
               folder holds no other file (analysis/common.manifest_problems). Passed over when the step looks for other files:
               an entry .git at the top, a folder __pycache__ at any depth and a file .DS_Store at any depth, with everything
               under them; a path that the manifest lists is always compared. Python may load a compiled file of a __pycache__
               folder in place of a module's source: remove these folders when in doubt
  names        data/name_map.json is a map that can be inverted exactly
  scenarios    rebuild data/scenarios/materials.json with data/scenarios/build_materials.py and compare the two byte for byte; with the
               original names put back, the materials have the digest of the materials the runs used
  then, for each part of this release in order, the steps of analysis/<part>_reproduce.py (study6: requests,
  units, readings, tables; study7: the same; study8: the same and reasoning; study9: requests, units, readings, tables;
  census: units, counts, readings, line groups, intervals, gradient figure). A later folder reads what an earlier one
  recomputed: the tables of data/size_comparison/ read the recomputed readings of data/supplementary_comparisons/, and the readings of data/reasoning_comparison/ and data/setting_instruction_check/ read the
  records of data/size_comparison/ and data/supplementary_comparisons/. Each step units also checks that every data folder it reads holds the row files of its
  models and no other; each step tables, and the gradient figure, that the bodies listed are exactly the .tex files of the
  folder and that the makers named are exactly the folder's own; census counts, that the entries of data/size_comparison/inputs/ are exactly
  the line versions of part 2 of data/size_comparison/requests/cells.json, each once. The step reasoning checks that data/reasoning_comparison/reasoning/
  holds, for every model, exactly the calls whose used response returned reasoning text.
The other steps run whatever the step files finds. The last line says REPRODUCED, with exit status 0, when every step is
equal; otherwise NOT REPRODUCED and the steps that differ, with exit status 1. Between the lines of the steps, indented lines
report progress and, under a step that differs, up to ten of its differences; the words after equal or DIFFERENT describe
what the step compares or, for a step that could not be computed, why. A name map that is missing, is not JSON, lacks one of
its two entries or cannot be inverted exactly ends the run early: the last line then names the steps that differ up to there.
A run can also stop with a Python error and no such last line, when a file that the code needs is missing or does not have
the form that the code expects (a name map that is not a JSON object, for one); the exit status is then not 0 either. The
step files compares the bytes of every file, and the other comparisons called byte for byte read their files as bytes, so
another line end is a difference. The run writes no file (no __pycache__ either). Every module of analysis/ adds numbers with
analysis/common.exact_sum, so that the result is the same on every Python version from 3.9 on; four scripts that rebuild
materials and requests (data/scenarios/build_materials.py and the build_requests.py of data/supplementary_comparisons/, data/size_comparison/ and data/reasoning_comparison/) also call the
built-in sum, on whole numbers and truth values only.
"""
import hashlib
import importlib
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
TOP = Path(__file__).resolve().parent
sys.path[:0] = [str(TOP / "analysis")]

import common as C                  # noqa: E402
import names as N                   # noqa: E402

# The parts of this release and their data folders: study6 data/supplementary_comparisons/, study7 data/size_comparison/,
# study8 data/reasoning_comparison/, study9 data/setting_instruction_check/, census data/quotation_census/.
STUDIES = ("study6", "study7", "study8", "study9", "census")   # each part has its steps in analysis/<part>_reproduce.py


def scenarios_step(names):
    done = subprocess.run([sys.executable, "-I", "-B", str(TOP / "data/scenarios/build_materials.py")], capture_output=True, text=True,
                          cwd=str(TOP / "data/scenarios"))
    printed = [x for x in done.stdout.splitlines() if x.startswith("materials.json sha256:")]
    digest = printed[-1].split(":", 1)[1].strip() if printed else None
    rebuilt = done.returncode == 0 and digest == C.file_sha256("data/scenarios/materials.json")
    original = names.undo(C.text_bytes("data/scenarios/materials.json"))      # its bytes: another line end is a difference
    frozen = hashlib.sha256(original.encode("utf-8")).hexdigest() == C.load("data/scenarios/frozen_sha256.json")["materials.json"]
    return rebuilt and frozen, (f"materials.json rebuilt, checks {'PASS' if done.returncode == 0 else 'FAIL'}, "
                                f"{'equal' if rebuilt else 'DIFFERENT'} byte for byte; with the original names, "
                                f"{'equal' if frozen else 'DIFFERENT'} to the digest of the materials the runs used")


def main():
    if sys.version_info < (3, 9):
        raise SystemExit("Python 3.9 or later is needed")
    start, failed = time.time(), []

    def clock():
        return f"{time.time() - start:.0f}"

    def report(step, ok, text, problems=()):
        print(f"[{step}] {'equal' if ok else 'DIFFERENT'}: {text}", flush=True)
        if not ok:
            failed.append(step)
            for p in list(problems)[:10]:
                print(f"      {p}")

    listed, problems = C.manifest_problems(TOP)          # first; the other steps run whatever it finds
    report("files", not problems, f"{listed:,} files of MANIFEST.sha256, each with its SHA-256, and no other file" if not problems
           else f"{listed:,} paths that MANIFEST.sha256 lists, against the files of this folder: {len(problems):,} problems", problems)
    try:
        names = N.load(str(TOP / "data/name_map.json"))
        report("names", True, f"{len(names.names)} names and {len(names.prefixes)} prefixes; the map can be inverted exactly")
    except (ValueError, KeyError, OSError) as exc:
        report("names", False, str(exc))
        print(f"NOT REPRODUCED: {', '.join(failed)} ({clock()} s)")         # names, after files when that differed too
        return 1
    ok, text = scenarios_step(names)
    report("scenarios", ok, text)
    results = {}                    # what a study folder recomputed, for the folders after it
    for study in STUDIES:
        importlib.import_module(f"{study}_reproduce").run(report, names, clock, results)
    print(f"{'REPRODUCED' if not failed else 'NOT REPRODUCED: ' + ', '.join(failed)} ({clock()} s)")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
