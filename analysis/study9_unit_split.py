"""The post hoc split by unit count (folder data/setting_instruction_check/, expected/unit_split.json): the models of each group and the classification
of the scenarios by the number of units requirement R1 asks for. classification() reads the requests of the test of the two
parts of a doubt through REQUESTS6, which is not copied; analysis/study9_reproduce.py gives it the requests rebuilt by
data/supplementary_comparisons/requests/build_requests.py.

Verbatim copy (whole source lines) of these names, copied by the release builder from a file with SHA-256
4426c0034a3be760ff97d3551cc50d8204291d137f248e86c947f0031b6eb3c9; only the import lines are added:
STAY, STUDY6, classification
"""
import json
import re

import study9_rules as S9


STAY = ('claude-haiku-5-5', 'claude-sonnet-5-5', 'claude-opus-5-5', 'gpt-6.1-sol', 'gpt-6-luna', 'deepseek/deepseek-v4.1-flash',
        'nvidia/nemotron-3-ultra-550b-a55b')                                     # the seven that stay with the named line
STUDY6 = ('claude-haiku-5-5', 'claude-sonnet-5-5', 'claude-opus-5-5', 'gpt-6.1-sol', 'gpt-6-luna', 'deepseek/deepseek-v4.1-flash', 'qwen/qwen3.5-9b')


def classification():
    """{scenario: N} from requirement R1 ("At least N ...") of every arm-A cell; stops unless it gives the twelve of addendum 1."""
    seen = {}
    for key, cell in json.loads(REQUESTS6.read_text()).items():
        if cell['arm'] != 'A':
            continue
        found = re.match(r'At least (\d+) ', cell['request']['input']['requirements']['R1']['text'])
        if not found:
            raise SystemExit(f'cell {key}: R1 does not start with "At least N"')
        seen.setdefault(cell['scenario'], set()).add(int(found.group(1)))
    if len(seen) != 36 or any(len(v) != 1 for v in seen.values()):
        raise SystemExit('not 36 scenarios with one quantity each')
    units = {s: next(iter(v)) for s, v in sorted(seen.items())}
    if {s for s, n in units.items() if n == 1} != set(S9.SINGLE_UNIT):
        raise SystemExit('the scenarios with one unit are not the twelve of addendum 1')
    return units
