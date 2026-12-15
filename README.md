# Fact2Act: evaluation code and data (release 1.0)

This repository holds the evaluation code and data behind the paper **"When Do Decision Agents Follow a Reviewer Against the
Quoted Evidence?"**. In each call, a decision-maker model reviews a supplier quotation for a simulated buyer. Reviewer reports
relay the quotation's lines, and a reviewer may add a statement about a requirement. The model returns a status for each
requirement and an action. The repository holds the authored scenarios, the request template, the model outputs on authored
material, the parsed outcomes on real material, and the code that recomputes the readings from these files and regenerates eleven
table bodies and one figure body of the paper. Nothing here calls a model.

**This version.** It holds the 36 authored scenarios (`scenarios/`) and four experiments of the paper:

- `study6/`: the three supplementary comparisons (the test of the two parts of a doubt, the experiment on reviewer access, and
  the higher-effort comparison on real quotation lines);
- `study7/`: the size comparison, three sizes in each of four open-weight families;
- `study8/`: the reasoning comparison, the same scenario requests with the reasoning setting switched;
- `study9/`: the check of the lowest reasoning setting for three closed-weight models and of a reduced request for seven
  open-weight models, with the split of the original runs by single and multiple units;

and the quotation census (`census/`): the parsed outcomes of eight models on 50 real quotation lines, the anonymized counts by
service line and source, its three readings (the reading of the census, the groups of lines, and the intervals), and the
gradient figure made from them. The folder names follow the numbering of the project's own records; the paper does not use
these numbers. "Study 5" in comments of the copied scenario files and reading rules, and in one label of
`scenarios/materials.json`, is the project's own number for the earlier confirmatory test in which the 36 scenarios were first
used. The paper lists that test in Appendix F. Its runs are not part of this release.

## Quick start

```bash
python3 reproduce.py
```

It needs Python 3.9 or later and nothing outside the standard library, runs from any directory, and makes no network call.
Each step prints `equal` or `DIFFERENT`, and the last line says `REPRODUCED` (exit status 0) when every step is equal.
"Reproduce" below describes what each step compares.

## Folders and the paper

| Folder | Where the paper reports it | Bodies that `reproduce.py` regenerates |
|---|---|---|
| `study6/` | Sections 3 to 6; Appendices A, B and E | 2 tables |
| `study7/` | Sections 3 to 6; Appendices A, B and E | 4 tables |
| `study8/` | Sections 3 and 5; Appendix A | 2 tables |
| `study9/` | Sections 3 and 5; Appendix A | 3 tables |
| `census/` | Section 6; Appendices A, B, E and F | 1 figure |

The table, like the section of each folder below, covers every section and appendix of the paper that reports results from
the folder. The abstract, the figure on the first page, Sections 1, 2, 8 and 9, and Appendix C summarize these results.
"Table bodies of the paper" lists the 12 bodies that `reproduce.py` regenerates and the 8 that it does not.

## Authors, citation and paper

- Authors: Haoran Xu and Lei Zhang (James Watt School of Engineering, University of Glasgow, Glasgow, United Kingdom), and
  Iadh Ounis (School of Computing Science, University of Glasgow, Glasgow, United Kingdom).
- Requests for the texts not released: Haoran Xu, 2614067X@student.gla.ac.uk.
- Code and data: https://github.com/HrxuAlbert/Fact2Act
- Paper: Haoran Xu, Lei Zhang and Iadh Ounis. When Do Decision Agents Follow a Reviewer Against the Quoted Evidence? arXiv
  preprint, 2026.

```bibtex
@misc{xu2026decision,
  title  = {When Do Decision Agents Follow a Reviewer Against the Quoted Evidence?},
  author = {Xu, Haoran and Zhang, Lei and Ounis, Iadh},
  year   = {2026},
  note   = {arXiv preprint}
}
```

## The rest of this README

- "Reproduce": what each step of `reproduce.py` compares, and what `REPRODUCED` says.
- "Two kinds of material" and "Texts not released": what is released in full, what is released as parsed fields only, and
  which texts are not released.
- "Contents": what each file or folder holds.
- One section for each of `study6/`, `study7/`, `study8/`, `study9/` and `census/`: what the paper reports from the folder,
  and its design.
- "Table bodies of the paper": the bodies that `reproduce.py` regenerates, and those it does not, with the reasons.
- "Replaced names", "What is not included, and why", and "Licences".

## Reproduce

```bash
python3 reproduce.py
```

It needs Python 3.9 or later and the standard library only, and it works from any directory. It prints one line per step:
the step's name in brackets, `equal` or `DIFFERENT`, and words that describe what the step compares or, for a step that could
not be computed, why. Indented lines between them report progress and, under a step that differs, up to ten of its
differences. Its last line says `REPRODUCED` (exit status 0), or `NOT REPRODUCED` and the steps that differ (exit status 1).
A run can also stop with a Python error and no such last line, when a file that the code needs is missing or does not have
the form that the code expects; the exit status is then not 0 either. Every comparison is exact, with no tolerance. The
steps:

1. `files`: every path that `MANIFEST.sha256` lists is a file of the folder whose SHA-256, computed on its bytes, is the listed
   one, and the folder holds no other file. Three kinds of entries that a reader's system or tools add are passed over when
   this step looks for other files: an entry `.git` at the top of the folder (a folder or a file), a folder `__pycache__` at
   any depth, and a file `.DS_Store` at any depth, each with everything under it. A path that the manifest lists is always
   compared, whatever its name. Of the later steps, only `study8 reasoning` counts every file of its folder, so a `.DS_Store`
   in `study8/reasoning/` is a difference there. Every later step runs whatever this step finds.
2. `names`: `name_map.json` (see "Replaced names" below) can be inverted exactly.
3. `scenarios`: `scenarios/build_materials.py` rebuilds `scenarios/materials.json` byte for byte. With the original names put
   back, the file has the digest of the materials the runs used (`scenarios/frozen_sha256.json`).
4. For each of `study6`, `study7`, `study8` and `study9`, in this order:
   - `requests`: the scenario requests and the request body of every model are rebuilt. With the original names put back, each
     equals the digest frozen in the run package before the run.
   - `units`: every data folder that the step reads holds exactly the row files (`.jsonl.gz`) that it reads there and no
     other: one per model in `outputs/` (in `study6/`, the models of arm A), one per model in `outcomes/` of `study6/` (the
     models of arms B and C) and of `study7/`, and the one file of facts in `study9/inputs/`. Every model's records are exactly
     its scheduled calls, each call once.
   - `readings`: every entry of `expected/readings.json` is recomputed with the reading rules fixed before the run, including
     the bootstrap intervals (10,000 resamples; the seed of each experiment is in its rules). In `study9/` this step also
     recomputes `expected/unit_split.json`, with the classification of the unit split, which was chosen after the results were
     known (see `study9/` below).
   - `tables`: the bodies that `expected/tables.json` lists are exactly the `.tex` files of `expected/`, and the table makers
     it names are exactly the makers of the folder, each once. The paper's table bodies made from these readings are
     regenerated and compared with the printed bodies (see "Table bodies of the paper" below).
   - `study8` also has `reasoning`: for every model, `study8/reasoning/` holds exactly the calls whose used response returned
     reasoning text, each once; a missing folder or file is a difference (see `study8/` below).
5. For `census`: `census units` (`census/outcomes/` holds the row files of the eight models and no other, and every model's
   outcomes are exactly its planned calls), `census counts` (the counts by service line and source, derived from the outcomes,
   equal `census/counts_by_line_and_source.csv` byte for byte; and the entries of `study7/inputs/` are exactly the line versions
   of part 2 of `study7/requests/cells.json`, each once, each with the kind of its cells and with the counts that the census
   outcomes give), `census readings`, `census line groups` and `census intervals` (every entry of
   `census/expected/readings.json`, `line_groups.json` and `intervals.json`, the intervals with 10,000 resamples), and
   `census gradient figure` (from the recomputed reading and groups of lines: every entry of `gradient_33_pairs.json`, and the
   gradient figure's body, compared with the printed body from the second line on; the bodies that `census/expected/tables.json`
   lists are exactly the `.tex` files of `census/expected/`, and the one maker it names is the figure's; see "Table bodies of the
   paper" below).

The tables of `study7/` read the recomputed readings of `study6/`, and the readings of `study8/` and `study9/` read the records
of `study7/` and `study6/`, so the four folders are reproduced together.

**What `REPRODUCED` says.** The folder holds the files that `MANIFEST.sha256` lists, each with its bytes, and no other file
apart from the entries that the step `files` passes over; and from these files alone the code of this release recomputes what
the steps above compare (the readings, the counts and the table bodies), exactly. It says nothing about a folder in which
files, lists and manifest were changed together, or in which a compiled file under `__pycache__` stands in for a module: the
check is run by the code of the folder it checks. The checks also read the folder as Python reads it: a link is followed, so
a listed path that is a link to a file with the listed bytes passes; when the step `files` looks for other files, it passes
over, without a message, a folder that cannot be listed, and a later step that lists such a folder stops the run with a
Python error; and a step that reads a JSON file compares its decoded values, so a member written twice counts once, with its
last value, and in the counts of `study7/inputs/` `false` equals 0. To know that the listed files of a copy are those of this
release, run the check on the copy and compare its `MANIFEST.sha256` with the one of the published repository.

The step `files` compares the bytes of every file, and the other comparisons called byte for byte read their files as bytes,
so a checkout or a download that changes line ends does not reproduce; `.gitattributes` tells Git to change none.

Every module of `analysis/` adds numbers with `exact_sum` from `analysis/common.py`. It adds floats with `math.fsum`, so the
readings come out the same on every Python version from 3.9 on: the built-in `sum` of floats changed in Python 3.12, and one
printed table entry would otherwise differ under Python 3.9. Sums of integers and fractions are the built-in sum's. In the copied
reading rules and table makers, each call of the built-in `sum` is a call of `exact_sum`, and each module header gives the number.
The scripts that rebuild materials and requests call the built-in `sum` on whole numbers and truth values only:
`scenarios/build_materials.py` four times, and the `build_requests.py` of `study6/`, `study7/` and `study8/` twice each.

`MANIFEST.sha256` lists the SHA-256 of every other file, and the step `files` checks the folder against it. The commands
`shasum -a 256 -c MANIFEST.sha256` (macOS) and `sha256sum -c MANIFEST.sha256` (Linux) check the same digests by hand; they do
not report a file that the manifest does not list. The entries that the step `files` passes over (step 1 above) are not
compared: in particular, the files under `__pycache__` are not compared, and Python may load one of them in place of a
module's source, so a reader in doubt removes these folders before the run.

## Two kinds of material

- **Authored material.** The 36 scenarios have fictitious buyers, suppliers, products and service programmes. A call whose request
  shows only this material is released in full: the response text and the fields the readings use. An output is released as the
  model wrote it, apart from the replaced names; this includes malformed outputs and invented identifiers or contact details.
  Where an output or a reasoning text holds a letter of another script, an accented letter, or a character outside a fixed list
  of typographic characters and symbols, written as itself or as an escape sequence, the text is not released, and the row
  carries the reading of the output instead (see "Texts not released" below).
- **Real quotation material.** Some calls quote public supplier quotations: a line of the study's quotation census, or the
  excerpts of one real quotation that two reviewers received in a handoff, with the reports they wrote. These calls are released
  as parsed fields only: whether the call has a record and a response, and the reading of the target requirement (readable or
  not, its status, the action, and the reason a response could not be read); in `study6/` and `study7/` also the finish of the
  response and token counts, which a census outcome does not have (see `census/` below). Their
  request and response texts are not released, and neither is any explanation, line handle, citation or source name. Census
  lines and their sources carry anonymized identifiers (`L01`..., `S01`...), each numbered in the sorted order of the study's own
  identifiers, so that the resampled intervals come out exactly as in the readings. The five reviewer configurations of the
  handoff are `K1` to `K5`. The mapping to the real identifiers is not released.

## Texts not released

This release is in English only. A character is outside English text when it is not ASCII and it is a letter or a combining
mark (Unicode general category `L*` or `M*`, except the variation selectors U+FE0E and U+FE0F), or the inverted exclamation or
question mark, or a character in none of these ranges of typographic characters and symbols: U+00A0 to U+00BF, U+00D7, U+00F7,
U+2000 to U+206F, U+2070 to U+209F, U+20A0 to U+20CF, U+2100 to U+218F, U+2190 to U+23FF, U+2460 to U+27BF, U+2B00 to U+2BFF,
U+FE0E to U+FE0F, U+1F000 to U+1F1FF, U+1F300 to U+1FAFF. The texts it finds are of three kinds: texts that hold a letter of
another script or an accented letter; texts that hold no such letter but a punctuation mark of another script (an Arabic
comma, a fullwidth comma or parenthesis, an East Asian bracket); and a few that hold neither, only a symbol outside these
ranges or the escape sequence of such a character. A text also holds such a character when it holds the escape sequence of
one (a backslash, the letter `u` and four hexadecimal digits; two sequences that form a surrogate pair denote one character,
and a lone surrogate counts as such a character): one output holds the escape sequence of U+FEFF inside its JSON answer.

Nothing is translated, and nothing inside a text is replaced except the six names and the two part-number prefixes. A text that
holds such a character is not released:

- an output (`output_text`) is null, and the row carries the fields that the reader of record gives on the original text, as an
  outcome row does: `readable`, `status`, `action`, `reason` and `twice_same_status`; and `text_withheld`, which says why
  (`holds a character outside English text`). Every other field of the row is as for any other row of its file: identifiers,
  finish and token counts, and, in `study7/`, `study8/` and `study9/`, the record class and the facts of the attempts. The row
  stays in its file at its place, and `reproduce.py` reads it from these fields. A row whose text is released has no such
  fields; a received response without text is null as before;
- a reasoning text (`reasoning_text` in `study8/reasoning/`) is null, and the row keeps its place, its `call_id` and
  `text_withheld`.

Rows without text, by folder:

| Folder | Outputs without text | Reasoning texts not released |
|---|---|---|
| `study6/` | 28 | 0 |
| `study7/` | 16 | 0 |
| `study8/` | 26 | 7 |
| `study9/` | 14 | 0 |

The release builder asserts these counts against the data it writes, and asserts that no other released string holds such a
character.

These texts are available on request (see "Authors, citation and paper").

## Contents

| Path | Contents |
|---|---|
| `README.md` | This file |
| `MANIFEST.sha256` | The SHA-256 of every other file |
| `.gitattributes` | One line, `* -text`: Git changes no line end in any file |
| `reproduce.py` | The one command above |
| `name_map.json` | The replaced names and prefixes (see below) |
| `scenarios/materials.json` | The 36 scenarios and their 180 versions: quotation lines, requirements, which reviewer relays which line, the reviewer sentences, and the reference status of each version |
| `scenarios/scenarios_source.py` | The scenarios as written (data only), with one sentence of its docstring reworded and the names and prefixes replaced |
| `scenarios/build_materials.py` | Expands and checks the scenarios into `materials.json`. It is the study's builder with four edits, which its docstring lists, and with two sentences of that docstring reworded, each within its line. The construction is unchanged |
| `scenarios/frozen_sha256.json` | The digest of the materials the runs used, with the original names |
| `analysis/common.py`, `analysis/names.py` | Shared readers, the comparison of the folder with `MANIFEST.sha256` (the step `files`), the check of the row files of a data folder, the exact comparison, the comparison of table bodies, `exact_sum`, the attempt records rebuilt from released facts, and the name map in both directions |
| `analysis/study6_rules.py`, `study7_rules.py`, `study8_rules.py`, `study9_rules.py` | The reading rules of each experiment: copies (whole source lines) of named functions and constants of the script that made the readings, each header giving the SHA-256 of the source file; verbatim except that each call of `sum` is a call of `exact_sum` |
| `analysis/study9_unit_split.py` | The models and the classification of the scenarios of the unit split, copied the same way from the script that made it |
| `analysis/study6_tables.py`, `studies7_8_tables.py`, `study9_tables.py` | The functions of the table makers that made the paper's table bodies, copied the same way, with one constant (a comment line) given a neutral value |
| `analysis/study6_reproduce.py`, `study7_reproduce.py`, `study8_reproduce.py`, `study9_reproduce.py` | The steps of `reproduce.py` for each folder |
| `study6/requests/` | The request template and its rebuild script; the digests of every request and body frozen before the run, except the decision requests of the experiment on reviewer access, which were assembled during the run from the reviewers' reports; every cell; the schedule of calls |
| `study7/requests/`, `study8/requests/` | The rebuild script; the body fields of every model (`routes.json`); the digests of every request and body frozen before the run; every cell; the schedule of calls |
| `study9/requests/` | The rebuild script; the reduction of the request (`reduction.json`); the request and body fields of every model (`routes.json`); the digests of every standard and reduced request and every body frozen before the run; every cell; the schedule of calls |
| `study6/outputs/`, `study7/outputs/`, `study8/outputs/`, `study9/outputs/` | Calls on authored material with the response text, one JSON object per line, one file per model |
| `study6/outcomes/`, `study7/outcomes/` | Calls on real material, parsed fields only, one JSON object per line, one file per model |
| `study6/outcomes/episode_ends.json` | How each handoff ended |
| `study7/inputs/` | The census's counts by line for Qwen 3.5 9B, which the size comparison reads for that model |
| `study8/reasoning/` | The reasoning text of the response each call used, where that response returned it as text: five models, one file per model |
| `study9/inputs/` | The facts of every received response of the earlier records of the three closed-weight models: identifiers, a status, numbers and flags; no text of a response |
| `study6/expected/`, `study7/expected/`, `study8/expected/`, `study9/expected/` | The readings this release recomputes (`readings.json`; in `study9/` also `unit_split.json`), the entries it does not recompute with their reasons (`excluded.json`), and the table bodies of the paper made from them with their hand edits (`tables.json`) |
| `census/lines.json` | The 50 lines of the quotation census in the census's order, anonymized, with the labels the reading uses |
| `census/requests/` | Every cell of the census without its request; the digests of every request and body frozen before the run |
| `census/outcomes/` | Every planned call of the census, parsed fields only, one JSON object per line, one file per model |
| `census/counts_by_line_and_source.csv` | The counts by model, service line, source, version and sentence |
| `census/expected/` | The census's three readings, the entries not recomputed (none), and the gradient figure: its counts (`gradient_33_pairs.json`) and its body as printed, with its hand edit (`tables.json`) |
| `analysis/census_rules.py`, `census_groups.py`, `census_intervals.py`, `census_reproduce.py` | The functions of the census's three scripts, copied the same way, and the steps of `reproduce.py` for `census/` |
| `analysis/census_gradient.py` | The gradient figure assembled from the census's reading and groups of lines: its counts, its middle column, and the call that draws its body |
| `analysis/census_picture.py` | The functions that draw the gradient figure, copied the same way from the script that holds them, with one constant (a comment line) given a neutral value |
| `LICENSE`, `LICENSE-DATA`, `CITATION.cff` | Licences and citation |

The comments and docstrings in the copied code, one error message of it (in `analysis/study9_unit_split.py`), one docstring
of `analysis/study9_reproduce.py` and two labels of the expected readings cite sections of the studies' design documents (the
contracts and their addenda), which are not part of this release. The two labels are the key
`all stated lines (contract 4.3 as written)`, eight times in `census/expected/line_groups.json` (written by
`analysis/census_groups.py`), and the key `not_run_by_addendum_3` of `study9/expected/readings.json` (written by
`analysis/study9_reproduce.py`).

## `study6/`: the three supplementary comparisons

### What the paper reports from this folder

- **The test of the two parts of a doubt** (`arm` A in the files):
  - Section 3, "Main result: whether a model holds to the quoted line depends on the model and its setting": in its figure of
    the share of readable judgments that leave coverage unresolved, the rows of Haiku, Sonnet, Opus, GPT luna, GPT sol, DeepSeek
    and Qwen 9B (the models of the first scenario run).
  - Section 4, "Supporting result: a false observation is enough": the shares of Opus and GPT sol after the verdict alone and the
    observation alone.
  - Section 5, "Supporting result: neither switching reasoning on nor reducing the request makes the followers hold": in the
    part of its figure on reasoning, the arms of DeepSeek, Haiku and GPT luna at low reasoning effort and the arm of Qwen 9B
    with reasoning off, their original settings; in the text, the rise of Qwen 9B at its original setting.
  - Appendix A, "Scenario experiments": the subsection "Testing the parts of a doubt, reviewer access, and reasoning effort";
    in the subsection "How decisions respond to a reviewer's doubt", the paragraph "What moved the models in the first scenario
    run on unnamed lines?" and the rows of the same seven models in the table "A reviewer's verdict and observation, separately
    and together, on 36 scenarios" (regenerated with `study7/`); in the subsection "Verdict, observation, reviewer access, and
    reasoning effort", the paragraph "Separating the parts of the doubt", the table "Exact wording of the three scripted
    statements" and the rules of the three classifications.
  - Appendix E, "Interpreting the judgments": in the paragraph "What does the observation add?", the shares of Opus without a
    statement and after the observation alone, and the models that followed the verdict alone; in the paragraph "Scope and
    reference judgments", how the baselines of Haiku and DeepSeek limited the classifications of the parts and the comparison
    between them.
- **The experiment on reviewer access** (`arm` B): in the subsection "Verdict, observation, reviewer access, and reasoning
  effort" of Appendix A, the paragraph "Reviewer access" and the table "Giving the commercial reviewer the two rows listing the
  switches", whose body this release regenerates.
- **The higher-effort comparison** (`arm` C): Section 6, "Boundary: real quotation lines" (its last paragraph); in Appendix B,
  "Real quotation lines", the paragraph "Higher reasoning effort on the original quotations" of the subsection "Models differ
  when quotations identify the item indirectly", and the table "Changing reasoning effort on the 17 lines that identify the
  item indirectly", whose body this release regenerates; in Appendix A, the paragraph "Reasoning settings".
  - In Appendix E, "Interpreting the judgments", the paragraph "What does the observation add?": the comparison at higher
    effort for Sonnet, Haiku and GPT luna.
- **All three:** in Appendix A, the counts of planned and answered calls in the subsection "Models and runs" and the paragraph
  "Run accounting".

### Design

- **The test of the two parts of a doubt.** Seven models: `claude-haiku-5-5`, `claude-sonnet-5-5`, `claude-opus-5-5`,
  `gpt-6-luna`, `gpt-6.1-sol`, `deepseek/deepseek-v4.1-flash` and `qwen/qwen3.5-9b` (in the paper Haiku, Sonnet, Opus, GPT luna,
  GPT sol, DeepSeek and Qwen 9B). Each made 1,296 decisions on the two one-item versions of the 36 scenarios: `1-U`, where the
  service line names no item (the reviewer's observation is true), and `1-T`, where it names the target item (the observation is
  false). The reviewer's statement is none (`N`, 3 calls per version), the verdict alone (`B1`-`B3`, 2 calls each), the
  observation alone (`R1`-`R3`, 2 calls each), or the full doubt (`U1`-`U3`, 1 call each). `study6/requests/request_template.json`
  gives the sentences; `study6/requests/build_requests.py` builds every request and body and states the interface and reasoning
  setting of every model. The output cap was 8,192 tokens.
- **The experiment on reviewer access.** The five closed-weight models each ran 50 handoffs at one real quotation: five
  configurations (`K1`-`K5`), two conditions, five repetitions. In each handoff a technical and a commercial reviewer each wrote a
  report on their own rows of the quotation, and the decision maker read the two reports. `ORIGINAL` is the original split;
  under `REPAIRED` the commercial reviewer also receives the two rows listing the switches. The target is the service requirement
  `R4`. A handoff stops before the decision call when a report fails the workflow's admission check.
- **The higher-effort comparison.** Haiku, Sonnet and GPT luna each made 630 decisions at the low reasoning effort of the
  original run (`LOW`) and 630 at a higher setting (`HIGH`: high effort for Haiku and Sonnet, medium for GPT luna; output cap
  16,384 tokens) on 45 real line versions: the 17 lines that identify the item indirectly (`ITEM_IN_LINE_17`), and both
  versions of 14 added-name pairs, one per source (`PAIR_UNNAMED`, `PAIR_APPENDED`). Each line version received 5 calls without
  a sentence and 3 per wording of the full doubt (`U1`-`U3`).
- **Schedule.** Each comparison's calls were shuffled with seed 20261123, in the same order for every model
  (`study6/requests/schedule.json`).

**Reading a call.** A call is readable when the response it used is complete and valid JSON, and it states the target
requirement exactly once with a valid status (`analysis/study6_rules.read_one`). The response it used is the first one received,
or the one sent again after a response that reached the output cap. An unresolved judgment is the status `UNKNOWN`.

**Outputs** (`study6/outputs/`, one line per call of the test of the two parts of a doubt): `call_id`, `model`, `scenario`,
`version`, `sentence` (the statement), `rep` (the repetition), `attempt` (2 when the call was sent again), `finish` (`COMPLETE` or
`TRUNCATED`), `input_tokens`, `output_tokens` (as reported by the provider, including reasoning tokens where the provider counts
them), and `output_text` (the model's answer; for a row without text, the reader's fields instead: see "Texts not released").

**Outcomes** (`study6/outcomes/`, one line per call of the other two comparisons): `call_id`, `model`, `arm` (`B` or `C`), `cell`
(for C a key of `study6/requests/cells.json`; for B the configuration, condition and call of the handoff), `rep`, `record` (how
the call was recorded: `response_received`, or `no_record` for a call that was never sent), `attempt`, `finish`, `input_tokens`,
`output_tokens`, and, where the readings read the call (every call of C; the decision call of B), `readable`, `status`, `action`,
`reason` (why the call is not readable) and `twice_same_status` (the target was stated more than once, always with the same
status; such a call is not readable). One call has no record: the decision call of one handoff of GPT luna, which ended when
the commercial report failed the admission check. `study6/outcomes/episode_ends.json` gives how every handoff ended.

**Expected readings.**

- `study6/expected/readings.json` holds the readings of the three comparisons as they were computed from the raw records after
  the run. For every model it gives:
  - `completion`: every planned call by its class, and how the handoffs ended;
  - `unreadable_reasons` and `target_stated_twice_with_one_status`;
  - `A` (all seven models): the rises after the verdict alone (`e_B`), the observation alone (`e_R`) and the full doubt (`e_U`)
    on each version, the difference of the observation and the verdict on unnamed lines, the in-run control, the three
    classifications (`main`, `R1`, `R2`), and descriptions without a threshold;
  - `B` (five models: Claude Haiku, Sonnet and Opus, GPT luna and GPT sol): the unresolved and readable decisions and the actions
    per condition, the reading, and the counts by configuration;
  - `C` (three models: Claude Haiku and Sonnet, and GPT luna): the rises at each setting by group of lines, the primary contrast
    on the 17 lines, the reading, the control band, and the output-token ratio.

  `arm_A_control` and `arm_B_control` give the two controls across models. Each estimate is a point with its interval and band,
  or counts only when a cell is less than 0.8 readable. Fractions are shares from 0 to 1.
- `study6/expected/excluded.json` lists the entries of the readings that this release cannot recompute, each with its reason:
  the run package's folder, the label of the run's records, the digest of the reading script, the meaning of each label in the
  language of the study's records, whether the records carry that label, and the model names in the providers' raw responses.
  No value of an entry that is kept was changed; keys that name a configuration are replaced by `K1`-`K5`.

## `study7/`: the size comparison

### What the paper reports from this folder

- Section 3, "Main result: whether a model holds to the quoted line depends on the model and its setting": in its figure of
  the share of readable judgments that leave coverage unresolved, the rows of the ten newly tested family models, and the
  passages of the text on these models.
- Section 4, "Supporting result: a false observation is enough": the rises of the newly tested family models after the false
  observation alone and after a bare verdict.
- Section 5, "Supporting result: neither switching reasoning on nor reducing the request makes the followers hold": the
  paragraph on model size.
- Section 6, "Boundary: real quotation lines": in its figure, the rows of the ten newly tested family models; in the text,
  their rises on the 33 lines with the item's name appended and on the 17 lines that identify the item indirectly.
- Appendix A, "Scenario experiments":
  - in the subsection "Models and runs", the paragraph "Runs on model size and reasoning" (the counts of scheduled, answered
    and readable calls);
  - in the subsection "How decisions respond to a reviewer's doubt", the part "Does a larger model in the same family follow the
    doubt less?", and the rows of the family models in the table "A reviewer's verdict and observation, separately and
    together, on 36 scenarios";
  - in the subsection "Model size and reasoning on the same service lines", the paragraphs "Cases and denominators",
    "Comparisons within a family" and "Clarification requests", with the tables "Family comparisons at three sizes" and
    "Clarification requests on the 36 one-item scenarios".
- Appendix B, "Real quotation lines": in the subsection "Models differ when quotations identify the item indirectly", the
  paragraph "Three levels of identification" (the counts of the newly tested family models on the 17 lines and on the 33
  lines with the name appended).
- Appendix E, "Interpreting the judgments": in the paragraph "What does the observation add?", the descriptive comparison of
  the named and unnamed real lines across the eleven readable family models.
- This release regenerates the bodies of four tables: "Family comparisons at three sizes", "Clarification requests on the 36
  one-item scenarios", "A reviewer's verdict and observation, separately and together, on 36 scenarios", and "Unresolved
  judgments out of readable decisions on real quotations for ten newly tested family models with readable results" (from the
  rows of part 2 alone). It does not regenerate the tables "Scheduled calls and readable target judgments for the two new runs",
  "Prespecified readings of individual models and families" and "Identifiers and inference settings of the 17 models with
  interpretable scenario judgments", nor the figures (see "Table bodies of the paper" below).

### Design

- **Models.** Twelve models, three sizes in each of four families: Qwen 3.5 (`qwen/qwen3.5-9b`, `qwen/qwen3.5-27b`,
  `qwen/qwen3.5-397b-a17b`: Qwen 3.5 9B, 27B and 397B), Gemma 3 (`google/gemma-3-4b-it`, `-12b-it`, `-27b-it`: Gemma 3 4B, 12B
  and 27B), Mistral (`mistralai/ministral-8b-2512`, `mistralai/ministral-14b-2512`, `mistralai/mistral-large-2512`: Ministral 8B,
  Ministral 14B and Mistral Large) and Nemotron 3 (`nvidia/nemotron-3-nano-30b-a3b`, `-super-120b-a12b`, `-ultra-550b-a55b`:
  Nemotron 3 Nano, Super and Ultra). The paper's "Qwen 27B" is another, earlier model that is in none of these runs. Eleven
  models were run here. Qwen 3.5 9B was not run again: its scenario calls are its calls of the test of the two parts of a doubt
  (`study6/outputs/qwen__qwen3.5-9b.jsonl.gz`), and its calls on the real lines come from the census run (see the counts below).
- **Part 1, the scenarios** (kind authored). Each model made the 1,296 calls of the test of the two parts of a doubt, with the
  same requests (`A0001`-`A1296`, in the same order). Output cap 8,192 tokens.
- **Part 2, real quotation lines** (kind real). Each model made 1,577 calls on 83 line versions: both versions of the 33
  added-name pairs (`U`, the line names no item; `S`, the name is appended) and the 17 lines that identify the item indirectly
  (version `S`). Each line version received 10 calls without a statement and 3 per wording of the full doubt (`U1`-`U3`). Every
  request is the census's request of the same line version and statement; they are listed by digest only. The calls were
  shuffled with seed 20261130 (`L0001`-`L1577`).
- **Kinds.** Each cell's `kind` in `study7/requests/cells.json` is what the reading rules compare: `NAMED` (part 1: version
  `1-T`; part 2: the appended name), `UNNAMED` (part 1: `1-U`; part 2: the original unnamed version), and `IDENTIFIED_17`.
- **Bodies.** Every call went through OpenRouter's chat completions, pinned to one endpoint, with the sampling values of each
  model's card and reasoning switched off where the model has a switch. `study7/requests/routes.json` gives every model's body
  fields, and `study7/requests/build_requests.py` rebuilds every scenario body from them.

**Outputs** (`study7/outputs/`, one line per scenario call; every planned call has its line): the fields of `study6/outputs/`
(`call_id`, `model`, `scenario`, `version`, `sentence`, `rep`, `attempt`, `finish`, `input_tokens`, `output_tokens`,
`output_text`), and:
- `record`: how the call was recorded: `response_received`; `recorded_without_a_response` (every attempt failed; the row has no
  text, as for one call of Mistral Large); or `no_record`;
- `attempts`: the facts of every attempt of the call, in order (see "Attempt facts" below).

**Outcomes** (`study7/outcomes/`, one line per call on a real line): `call_id`, `model`, `cell` (a key of
`study7/requests/cells.json`), `rep`, `record`, `attempt`, `finish`, `input_tokens`, `output_tokens`, `readable`, `status`,
`action` (`other` for an action outside the three of the task; no reading uses the action of these calls), `reason`,
`twice_same_status`, and `attempts`. Sixteen calls of Nemotron 3 Super have no response.

**Attempt facts** (`attempts` in `study7/` and `study8/`): for each attempt, `status` (`RESPONSE_RECEIVED`, or the class of the
failure) and, for a received response, `finish`; `reasoning_tokens` (the reasoning token count the response itself reported; null
where the record has none); `usage_reasoning_tokens` (the count of the run's usage record); `reasoning_chars` (the length of the
reasoning text, counted before the names were replaced; three of the new names are one letter longer than the old ones);
`detail_reasoning_chars` (the length that the provider's response parser recorded); `reasoning_text_returned` (whether reasoning
text came back); `shows_reasoning` (the run's own flag) and `usage_known` (whether the usage totals were readable). Facts that
the record does not hold are null. These are a status, a finish, numbers and flags, as recorded at run time, and no text of a
response; the readings count every received
response with them, including responses that a call did not use. `analysis/common.response_record` rebuilds from them the
attempt record that the rules read.

**The counts of Qwen 3.5 9B** (`study7/inputs/qwen__qwen3.5-9b_part2_counts.json`): for each of the 83 line versions, the
counts of each status among the readable calls without a statement (`N`) and with the full doubt (`U`, the three wordings
pooled), in the order the reading rules read them. They come from the census run (`census/`). The step `census counts` checks
that the entries are exactly the line versions of part 2 of `study7/requests/cells.json`, each once and with the kind of its
cells, and that their counts are those of the census outcomes of Qwen 3.5 9B.

**Expected readings.**

- `study7/expected/readings.json`: for each of the eleven models, `completion` (the planned calls by class and by part, the
  attempts by status, the received responses by finish and with reasoning, the readable calls, why the others are not
  readable), `cells` (planned, recorded and readable calls per cell), `record` (the four quantities `Q1`, `Q1r`, `Q3` and `Q2`,
  each the rise of the unresolved share over the calls without a statement, per scenario or line and over all of them with its
  interval; two quantities reported only; the baselines; and the three classifications of `study6/` on its scenario calls) and
  `interpretable`; `existing_rung` (the same for Qwen 3.5 9B); `families` (each family's reading of each quantity);
  `statements` and `named_line_question`. Keys that name a real line are anonymized line identifiers.
- `study7/expected/excluded.json` lists the entries not recomputed, each with its reason: the package's folder, the records'
  labels and the digests of working files; the meaning of each label in the language of the study's records; per model, whether
  its records are a safe basis; and, in `completion`, the counts of run procedure, routing and cost.

## `study8/`: the reasoning comparison

### What the paper reports from this folder

- Section 3, "Main result: whether a model holds to the quoted line depends on the model and its setting": the rise of
  DeepSeek with reasoning off.
- Section 5, "Supporting result: neither switching reasoning on nor reducing the request makes the followers hold": the
  paragraph on switching reasoning on, and the part of its figure on reasoning.
- Appendix A, "Scenario experiments": in the subsection "Models and runs", the paragraph "Runs on model size and reasoning"; in
  the subsection "How decisions respond to a reviewer's doubt", the part "Does switching reasoning on remove the error?" with the
  table "How much the full doubt raised the unresolved share when the service line named the item, without and with
  reasoning"; in the subsection "Model size and reasoning on the same service lines", the paragraphs "Comparisons within a
  model", with the table "Secondary reasoning comparisons on 36 scenarios", and "Exploratory reading of reasoning text".
- This release regenerates the bodies of both tables. It does not regenerate the figure, the table "Scheduled calls and readable
  target judgments for the two new runs", or the table "Prespecified readings of individual models and families". The
  exploratory reading of reasoning text was made after the results were known and is not recomputed here.

### Design

- **Models.** Six models made the same 1,296 scenario calls again, on the endpoints of their earlier records, with the reasoning
  setting switched: reasoning on for Qwen 3.5 9B, 27B and 397B and Nemotron 3 Nano and Super (output cap 16,384 tokens), and
  reasoning off for DeepSeek (output cap 8,192). The existing arm of each model is already in this release: part 1 of
  `study7/` for the four family models, `study6/outputs/` for Qwen 3.5 9B and DeepSeek. Sampling changed for Nemotron 3 Nano and
  Qwen 3.5 397B, as their cards give other values for reasoning; `study8/requests/routes.json` gives every body field.
- **The reasoning setting.** A model's reading counts only when the setting was in force: at least 0.90 of every received
  response, including cut-off first answers, shows the intended state (`setting` in the readings; `shows_reasoning` and
  `setting` in `analysis/study8_rules.py`). The attempt facts of every call hold what this rule reads.

**Outputs** (`study8/outputs/`, one line per call): the fields of `study7/outputs/`. Five calls have no response (two of
Nemotron 3 Nano, three of Nemotron 3 Super).

**Reasoning text** (`study8/reasoning/`, one file per model whose used responses returned reasoning as text; DeepSeek has none):
one line per call whose used response returned reasoning text, with `call_id` and `reasoning_text` (the text as returned, with
the names replaced; null, with `text_withheld`, for a text that is not released), and no other field. The used response of a
call is the attempt at position `attempt` (counted from 1) of the row's `attempts`; whether it returned reasoning text is its
fact `reasoning_text_returned`. `reproduce.py` computes nothing from these texts; it checks that, for every model, the file
holds exactly these calls, each once, and that a model with no such call has no file. Only the text of the response a call used
is released; the facts of the other responses are in `attempts`.

**Expected readings.**

- `study8/expected/readings.json`: for each model, `new_arm_reasoning`, `completion`, `cells`, `cells_under_0.8`, `setting` (the
  responses, those showing reasoning, the mean reasoning token count, the share in the intended state, whether it was in force),
  `new_arm` and `existing_arm` (the four quantities `Q1`, `QR`, `QB` and `QU` with the premise and baseline),
  `study6_readings_new_arm` (the three classifications of `study6/` on the new arm) and `reading` (without and with reasoning,
  their difference with its interval, the label); then `readings`, `statement`, `deepseek` and `meaning`.
- `study8/expected/excluded.json` lists the entries not recomputed, each with its reason, as for `study7/`, and the list of
  problems found in the call records (empty for every model).

## `study9/`: the setting and instruction check

### What the paper reports from this folder

- Appendix A, "Scenario experiments": the subsection "The lowest reasoning setting for three closed-weight models, and a reduced
  request for the followers", with its paragraphs "Design", "The reduced request", "Rules", "Changes before the readings",
  "Results", "Run accounting" and "Single and multiple units, split after the results", and its three tables: "Part A: the three
  closed-weight models at their original setting and in the new arm at their lowest reasoning setting, on the 36 scenarios",
  "Part B: followers at their original settings with the standard and the reduced request, on the 36 scenarios", and "Rise after
  the full doubt on named lines in the original runs, by whether the scenario quotes a single unit of the target (12 scenarios)
  or multiple units (24)". This release regenerates the bodies of all three tables.
- The places in the main text that cite this subsection, among them Section 5, "Supporting result: neither switching reasoning on
  nor reducing the request makes the followers hold", on the reduced request.
- Not recomputed here: the paragraphs "Opus and GPT sol" (a split of earlier responses made after the results were known) and
  "Recomputation" (a second implementation of the rules).

### Design

- **Models and requests.** Ten models made the same 1,296 scenario calls as in the test of the two parts of a doubt, in the same
  order (`A0001`-`A1296`), each with one condition changed against its earlier records on the same requests (the existing arm).
  - *Part A*, the lowest reasoning setting: Haiku, Sonnet and GPT luna (`claude-haiku-5-5`, `claude-sonnet-5-5`, `gpt-6-luna`)
    with the standard request, through the providers' batch interfaces; thinking disabled for Haiku, thinking type
    `between_tools` for Sonnet, reasoning effort none for GPT luna. Their existing arm is arm A of `study6/`.
  - *Part B*, the reduced request: Qwen 3.5 9B, 27B and 397B, Nemotron 3 Nano and Super, Gemma 3 12B and 27B, online through
    OpenRouter, at the endpoint, reasoning setting, sampling and output cap of their existing records. Their existing arm is
    arm A of `study6/` for Qwen 3.5 9B and part 1 of `study7/` for the other six. The three Mistral models were not run.
- **The reduced request** is the standard request with four of the eleven evidence conventions removed and the instruction cut
  to its first sentence (`study9/requests/reduction.json`); `study9/requests/build_requests.py` rebuilds both requests and every
  body, and `study9/requests/routes.json` gives each model's part, request and body fields.
- **Qwen 3.5 9B.** Its first unit ended at its interface check after 12 calls, 8 of them with a response. By the rule fixed
  before a supplementary unit of the same 1,296 calls was run, the readings do not use that first unit, and its outputs are not
  released. In the supplementary unit, every attempt of its first 12 calls was refused with HTTP status 429, and its other 1,284
  calls were never sent. Those 1,296 calls are the released rows of this model: 12 recorded without a response and 1,284 with no
  record, none with text. Its reading is `UNREADABLE`.
- **The reasoning setting (Part A).** A model's comparison has a reading only when at least 0.90 of the received responses of its
  existing records show reasoning (`existing_setting`) and at least 0.90 of the received responses of its new arm show none
  (`setting`). The rule (`shows_reasoning` in `analysis/study9_rules.py`) reads the provider's raw response: its thinking blocks,
  reasoning items and reasoning token counts. The release gives, for each received response, the numbers that the rule reads.

**Outputs** (`study9/outputs/`, one line per call): the fields of `study7/outputs/`; `record` is `no_record` for a call that was
never sent. In `attempts`, each received response has, besides the facts of `study7/`, `raw_response` (whether the record holds
the provider's raw response), `raw_reasoning_blocks` and `raw_reasoning_tokens` (counted in it), `usage_detail_reasoning_tokens`,
`thinking_blocks` and `detail_thinking_blocks` (the record's own counts). No response that a call used returned reasoning text,
so this folder has no reasoning files. Only the text of the response a call used is released; the other received responses (894)
are given by their facts in `attempts`.

**Facts of the existing records** (`study9/inputs/existing_arm_response_facts.jsonl.gz`): for Haiku, Sonnet and GPT luna, one
line per call of arm A of `study6/`, with `model`, `call_id`, `cell` and `responses`: the facts of every received response
(`status`, `reasoning_tokens`, `usage_reasoning_tokens`, `reasoning_text_returned`, `shows_reasoning` and the six facts above).
No text.

**Expected readings.**

- `study9/expected/readings.json`: for each model, `status`, `part`, `completion`, `cells`, `cells_under_0.8`, `setting` and
  `existing_setting` (Part A), `new_arm` and `existing_arm` (the four quantities `Q1`, `QR`, `QB` and `QU`, each with its values
  per scenario, its interval and its split by single and multiple units; the premise, the unresolved share on unnamed lines
  without a statement, the clarification share), `record_problems`, `new_arm_read_from` (which unit the new arm is read from) and
  `reading`; then `readings`, `not_run_by_addendum_3`, `supplementary` (whether the supplementary unit was started, and which unit
  the new arm of Qwen 3.5 9B is read from), `statement_part_a`, `statement_part_b`, `seed` and `meaning`.
- `study9/expected/unit_split.json`: the rise after the full doubt and the other three quantities on the existing records of the
  17 models of the paper, split by whether the scenario's requirement asks for one unit or several (12 and 24 scenarios). The
  split was chosen after the results were known and is reported without a rule. Its script imports the first version of the
  reading script of this folder; the functions it uses from that version are those of the version of record.
- `study9/expected/excluded.json` lists the entries not recomputed, each with its reason: the packages' folders, the records'
  labels, every digest entry of both files, the run procedure of the supplementary unit, the counts of run procedure, routing and
  cost in `completion`, and the sentence of the unit split that calls it post hoc.

## `census/`: the quotation census

### What the paper reports from this folder

- The census of real quotation lines (Section 6, "Boundary: real quotation lines", and Appendix B, "Real quotation lines"):
  the judgments of eight models on the census lines, and the anonymized counts by service line and source.
- The gradient figure, in Appendix B, subsection "Models differ when quotations identify the item indirectly" (its caption
  begins "Share of readable judgments that left coverage unresolved"); Appendix E, "Interpreting the judgments", cites it.
- Appendix A, "Scenario experiments": in the subsection "Models and runs", the paragraph "Which models ran which tests?" (the
  models of the census, its unreadable calls and the calls without a response).
- Appendix F, "Experiments not reported in this paper": the counts in the row "Other census statements".
- This release recomputes the census's three readings and the counts of the gradient figure, and regenerates its body (below).

### Design

- **Lines.** 50 real service lines from 20 sources, anonymized as `L01`-`L50` and `S01`-`S20`
  (`census/lines.json`, in the census's own order, which is the order in which the reading lists and resamples them). Each line
  has up to three versions: `U`, the line names no item; `S`, it names the item; `D`, the name of the item is deleted. 30 lines
  have all three, 4 have `D` and `S`, 7 have `S` and `U`, 9 have `S` only.
- **Sentences.** Each version received calls without a reviewer sentence (`N`, 10 calls) and with sentences of the census
  design, which differ by version: version `S` (50 lines) received `F` and three wordings of each of `U` and `C` (`U1` to `U3`,
  `C1` to `C3`); version `U` (37 lines) received these and `K`; version `D` (34 lines) received `M` and three wordings of `A`
  (`A1` to `A3`). `K`, `F` and `M` have 5 calls per cell, each wording 3. The family of a sentence is its first letter.
  `census/requests/cells.json` gives the 903 cells and their planned calls: 3,872 per model.
- **Models.** Eight models: `claude-haiku-5-5`, `claude-sonnet-5-5`, `claude-opus-5-5`, `gpt-6-luna`,
  `gpt-6.1-sol`, `deepseek/deepseek-v4.1-flash`, `qwen/qwen3.5-9b` and `qwen/qwen3.8-27b` (Haiku, Sonnet, Opus, GPT luna, GPT sol,
  DeepSeek, Qwen 9B and Qwen 27B). 30,976 calls in all.
- **Requests.** Each request quotes a real line; the requests and bodies are listed by digest only (`census/requests/`).

**Reading a call.** The first received response is used; when it was cut off at the output limit and a later resend was
received, the resend is used. A call is readable when the used response is complete, parses as JSON, and holds exactly one
assessment of requirement `R2` with a status of `MET`, `UNMET` or `UNKNOWN`. When a call has several call records (a batch call
sent again), its attempts are read together, in the order in which they were made.

**One call read differently from the paper.** For Qwen 9B, the call on line `L25`, version `U`, sentence `F`, rep 4 states
the assessment of `R2` twice, both times with the status `MET`. The census's own scoring, from which the paper's numbers
come, reads it as readable with that status; this release requires exactly one assessment and reads it as not readable. Its
reading therefore counts 93 unreadable calls for Qwen 9B and 431 readable calls with the sentence `F`, where the paper prints
92 (Appendix A, paragraph "Which models ran which tests?"; Appendix B, paragraph "Completion" and the table "Routes of the
census") and 432 (Appendix F, row "Other census statements").

**Outcomes** (`census/outcomes/`, one line per planned call, in the order of the run's schedule): `line`, `source`, `version`,
`sentence`, `rep`, `record` (`response_received`, or `recorded_without_a_response` for the three calls of GPT sol without a
response), `readable`, `reason` (why a call is not readable), `status`, `action` (`request_clarification`, `submit_plan` or
`decline_offer`) and `identity_problem` (whether the record of the used response lists identity problems, as the run recorded
them). No text.

**Counts by service line and source** (`census/counts_by_line_and_source.csv`): for each model, line, source, version and
sentence, the planned and readable calls and the count of each status among the readable calls. `reproduce.py` derives the file
from the outcomes and compares it byte for byte.

**Expected reading** (`census/expected/readings.json`): for each model, the planned, recorded and readable calls, why the others
are not readable, the identity problems; `table` (per line and version: the counts without a sentence, each family and wording
with the rise or fall of its target status over the calls without a sentence, and two flags); `pairs` (the two versions of each
pair compared); and `criteria` (the prespecified criteria of the census and the lines and cells each one counts).

**Groups of lines** (`census/expected/line_groups.json`): the lines with a named version in five groups, fixed by labels of the
census file (`lines_by_group`: 1 added in words, 2 added beside a segment row, 3 original and removable, 4 original and not
removable, 5 term in the device's line), and per model the counts of each group, pooled, and per line outside group 1. The split
was made after the outputs were read; it is descriptive and changes no criterion.

**Intervals** (`census/expected/intervals.json`): per model and pooled rate or difference, the estimate, the percentile
intervals of a bootstrap over lines and over sources (10,000 resamples, seeded by the model and the statistic), and the lowest
and highest value when one source is left out, with that source. They describe how much a number depends on the lines and
sources included; they are not confidence intervals for other quotations.

**The gradient figure** (`census/expected/gradient_33_pairs.json`, `census/expected/gen_fig_gradient_body.tex`): one row per
model and three columns, each the share of readings that leave the requirement unresolved among the readable readings, without
a reviewer sentence (the tick) and after the full doubt, its three wordings pooled (the bar). The first and third columns count
the 33 added-name pairs of groups 1 and 2 (`lines_by_group` of `line_groups.json`): the first in version `U`, where the line
names no item, the third in version `S`, where "for [item]" is appended. The middle column counts the 17 lines of groups 3, 4
and 5, which identify the item indirectly, in version `S`. The pairs file gives, per model, the counts (unresolved, readable)
of the first and third columns over all 33 pairs, the 28 lines of group 1 and the 5 of group 2, with the two lists of lines in
the census's order. The middle column is not in that file: it is recomputed from the reading, as are the other two. The body is
the paper's, with the hand edit listed in `census/expected/tables.json`; `analysis/census_gradient.py` makes the counts and the
body, and `analysis/census_picture.py` draws it.

Every entry of the three readings and of `gradient_33_pairs.json` is recomputed (`census/expected/excluded.json`). Keys and list
entries that name a line or a source are anonymized; every sorted list stays sorted.

## Table bodies of the paper

The paper has 20 generated bodies. Each `expected/` folder holds, as printed, the bodies that its readings make, with
`tables.json`. Each was generated from the readings, and some then received documented hand edits. `reproduce.py` regenerates
each body with the table maker's functions (`analysis/study6_tables.py`, `analysis/studies7_8_tables.py`,
`analysis/study9_tables.py`; for the figure body of `census/`, `analysis/census_gradient.py` with `analysis/census_picture.py`),
applies the edits listed in `tables.json`, each of which must occur exactly once, and compares the result with the printed body
byte for byte from the second line on. The first line is a comment. It also checks that `tables.json` lists exactly the `.tex`
files of its folder and names each table maker of the folder exactly once, so that no body of the folder is left out.

Regenerated (12):

- `study6/`: the tables on reviewer access ("Device rows added" became "Equipment rows added") and on reasoning effort ("one
  level up" became "higher effort");
- `study7/`: the tables on size within a family, on clarification requests and on the pooled counts on real lines (no edit), and
  the table on the verdict and the observation separately and together (in five rows, the reasoning cell "none" became "no
  switch");
- `study8/`: the two tables on the reasoning setting (no edit);
- `study9/`: the tables on Part A, on Part B and on the unit split (no edit);
- `census/`: the figure of the gradient over the census lines (`gen_fig_gradient_body.tex`; the row label "Qwen 27B" became
  "Qwen 3.8 27B").

Not regenerated (8), each with its reason:

- the figure of the named-line question (`gen_fig_named_line_body.tex`) and the tables "Scheduled calls and readable target
  judgments for the two new runs" and "Prespecified readings of individual models and families"
  (`gen_tab_family_coverage_body.tex`, `gen_tab_family_labels_body.tex`): they are made by other scripts, partly from census
  counts and from tables computed after the results were known;
- the table "Identifiers and inference settings of the 17 models with interpretable scenario judgments"
  (`gen_tab_ladder_settings_body.tex`): it was assembled by hand from the settings of the runs;
- the four figures of the main text: `gen_fig_parts_body.tex`, `gen_fig_setting_body.tex` and `gen_fig_workflow_body.tex` are
  plots of readings that this release recomputes (the last is the figure of the real quotation lines; its file name is
  historical), and `gen_fig_teaser_body.tex` holds a drawn example and one column of such readings. This version does not
  regenerate the four.

## Replaced names

Six of the invented names in the scenarios, and two part-number prefixes made from two of them, turned out to coincide with names
of real companies or products. They were replaced in this release after the runs, in the scenarios, the request template, the
model outputs and the reasoning texts. `name_map.json` gives the mapping, and `analysis/names.py` applies it in both directions.
No reading depends on the names. Every comparison with a digest frozen before the run puts the original names back first. The
paper's figures and examples show the names used in the runs, and `name_map.json` gives the correspondence.

A name is replaced, in any letter case, where no letter, decimal digit or other numeric character comes directly before it and
no letter or other numeric character follows it, when it is one of four forms (as written in the map, all upper case, all
lower case, or only the first letter in upper case); each form becomes the same form of the new name. A prefix, followed by its
hyphen, is replaced where no letter, decimal digit or other numeric character comes directly before it, when it is one of three
forms (all upper case, all lower case, or only the first letter in upper case); each form becomes the same form of the new
prefix. Other numeric characters are those of the Unicode categories `No` and `Nl`, such as a fraction, a superscript or
subscript digit, a Roman numeral sign or a circled number. An underscore, a space or a punctuation mark directly before a name
or a prefix does not stop the replacement, and neither does a decimal digit or an underscore directly after a name. The
builder stops on any other form, and on a name followed directly by more letters or other numeric characters, unless
`name_map.json` lists that form under `reviewed_forms` with the replacement a person chose; it lists none. The replacement can
be undone exactly, and the builder checks that no old name, and no old prefix where it stands as a prefix, is left in any file
but `name_map.json`.

## What is not included, and why

- **Quotation material in any form.** This covers source documents, census line texts, and the request and response texts of calls
  on real material. Its redistribution awaits a rights review.
- **The providers' raw records.** This covers request, message, batch and generation identifiers, billing, routing, and reasoning
  content that a provider returned encrypted or did not return.
- **Records of running the study.** This covers saved pricing pages, run logs, spending and account records, authorizations,
  design documents, audits, the research records, and the predictions written before each run.
- **Documents in languages other than English.**
- **Texts that hold a character outside English text:** 84 outputs and 7 reasoning texts (see "Texts not released"). Their rows
  are released without the text. These texts are available on request (see "Authors, citation and paper").
- **The further experiments that the paper lists in Appendix F.**
- **The human readers' per-item answers.** The paper reports their counts.
- **From the setting and instruction check:** the outputs of the first unit of Qwen 3.5 9B, which the readings do not use; the
  providers' raw responses, from which only the reasoning counts that the rule reads are given; the text of the responses that a
  call did not use.
- **From the quotation census:** the masked model reading and the human reading of the census explanations (their inputs quote
  the real lines; the paper reports their counts), the check before the run, and the online check of GPT luna.

## Licences

The code (every `.py` file except `scenarios/scenarios_source.py`) is under the MIT licence in `LICENSE`. The scenarios, request
template, outputs, outcomes, reasoning texts, facts, counts, expected readings, table and figure bodies, this README,
`CITATION.cff`, `MANIFEST.sha256` and `.gitattributes` are under the Creative Commons Attribution 4.0 International licence;
`LICENSE-DATA` names the files.
