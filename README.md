# Fact2Act: evaluation code and data (release 1.0)

This repository holds the evaluation code and data behind the paper **"When Do Decision Agents Follow a Reviewer Against the
Quoted Evidence?"**. In each call, a decision-maker model reviews a supplier quotation for a simulated buyer. Reviewer reports
relay the quotation's lines, and a reviewer may add a statement about a requirement. The model returns a status for each
requirement and an action. The repository holds the authored scenarios, the request template, the model outputs on authored
material, the parsed outcomes on real material, and the code that recomputes the readings from these files and regenerates eleven
table bodies and one figure body of the paper. Nothing here calls a model.

## Quick start

```bash
python3 reproduce.py
```

It needs Python 3.9 or later and nothing outside the standard library, runs from any directory, and makes no network call.
Each step prints `equal` or `DIFFERENT`, and the last line says `REPRODUCED` (exit status 0) when every step is equal.
"Reproduce" in [`docs/REFERENCE.md`](docs/REFERENCE.md) describes what each step compares.

## What the release holds

`data/scenarios/` holds the 36 authored scenarios. The four experiments of the paper in this release and the quotation census
each have a folder of `data/`:

| Folder of `data/` | What it holds | Where the paper reports it | Bodies that `reproduce.py` regenerates |
|---|---|---|---|
| `supplementary_comparisons/` | The three supplementary comparisons: the test of the two parts of a doubt, the experiment on reviewer access, and the higher-effort comparison on real quotation lines | Sections 3 to 6; Appendices A, B and E | 2 tables |
| `size_comparison/` | The size comparison, three sizes in each of four open-weight families | Sections 3 to 6; Appendices A, B and E | 4 tables |
| `reasoning_comparison/` | The reasoning comparison, the same scenario requests with the reasoning setting switched | Sections 3 and 5; Appendix A | 2 tables |
| `setting_instruction_check/` | The check of the lowest reasoning setting for three closed-weight models and of a reduced request for seven open-weight models, with the split of the original runs by single and multiple units | Sections 3 and 5; Appendix A | 3 tables |
| `quotation_census/` | The quotation census: the parsed outcomes of eight models on 50 real quotation lines, the anonymized counts by service line and source, its three readings (the reading of the census, the groups of lines, and the intervals), and the gradient figure made from them | Section 6; Appendices A, B, E and F | 1 figure |

The table, like the section of each folder in `docs/REFERENCE.md`, covers every section and appendix of the paper that reports
results from the folder. The abstract, the figure on the first page, Sections 1, 2, 8 and 9, and Appendix C summarize these
results. "Table bodies of the paper" in `docs/REFERENCE.md` lists the 12 bodies that `reproduce.py` regenerates and the 8 that
it does not.

The rest of the repository:

| Path | What it holds |
|---|---|
| `reproduce.py` | The one command of the quick start |
| `analysis/` | The code that recomputes the readings and regenerates the bodies |
| `data/name_map.json` | The replaced names and prefixes |
| `docs/REFERENCE.md` | The reference: every step, file and folder in detail |
| `MANIFEST.sha256` | The SHA-256 of every other file |
| `LICENSE`, `LICENSE-DATA`, `CITATION.cff` | Licences and citation |
| `.gitattributes` | One line, `* -text`: Git changes no line end in any file |

**Names in the code.** The scripts of `analysis/` and the steps of `reproduce.py` call the four experiments `study6`,
`study7`, `study8` and `study9`, in the order of the table, and the census `census`. These are the numbers of the project's
own records; the paper does not use them. The same numbers appear in some keys and values of the JSON files and in the names
of four table bodies. "Study 5" in comments of the copied scenario files and reading rules, and in one label of
`data/scenarios/materials.json`, is the project's own number for the earlier confirmatory test in which the 36 scenarios were
first used. The paper lists that test in Appendix F. Its runs are not part of this release.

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

## Documentation

[`docs/REFERENCE.md`](docs/REFERENCE.md) holds:

- "Reproduce": what each step of `reproduce.py` compares, and what `REPRODUCED` says.
- "Two kinds of material" and "Texts not released": what is released in full, what is released as parsed fields only, and
  which texts are not released.
- "Contents": what each file or folder holds.
- One section for each of the five folders of the table: what the paper reports from the folder, and its design.
- "Table bodies of the paper": the bodies that `reproduce.py` regenerates, and those it does not, with the reasons.
- "Replaced names", "What is not included, and why", and "Licences".

## Licences

The code (every `.py` file except `data/scenarios/scenarios_source.py`) is under the MIT licence in `LICENSE`. The data and
the description files are under the Creative Commons Attribution 4.0 International licence; `LICENSE-DATA` names the files.
