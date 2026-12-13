"""The name map of this release.

Six invented names in the scenarios, and two part-number prefixes made from two of them, coincide with names of real
companies or products. They were replaced after the runs; name_map.json at the top of this release holds the mapping, and
this module applies it in both directions. No reading depends on the names.

Rules
  * A name matches, in any case, only where no letter, decimal digit or other numeric character comes directly before it.
    Other numeric characters are those of the Unicode categories No and Nl (a fraction, a superscript or subscript digit, a
    Roman numeral sign, a circled number); an underscore, a space or a punctuation mark directly before a name does not stop
    the match. The match is replaced only when it is one of four forms of the name (the exact form, all upper case, all lower
    case, or only the first letter in upper case) and no letter or other numeric character follows it (a decimal digit or an
    underscore may); each form becomes the same form of the new name.
  * Any other case form, or a name followed directly by more letters or other numeric characters (a plural, for example), is
    not replaced: forward() reports it. name_map.json may list such a form under "reviewed_forms", with the replacement a
    person chose for it.
  * A prefix matches, in any case, followed by its hyphen, only where no letter, decimal digit or other numeric character
    comes directly before it (an underscore, a space or a punctuation mark does not stop the match). The match is replaced
    only when it is one of three forms of the prefix (all upper case, all lower case, or only the first letter in upper case);
    each form becomes the same form of the new prefix. Any other case form is not replaced: forward() reports it.
  * undo() inverts forward() exactly on every text that forward() replaced without a problem and that held no new name or
    prefix, in any case, before.

Standard library only; Python 3.9 or later.
"""
import json
import re

BEFORE = r"(?<![^\W_])"                 # no letter, decimal digit or other numeric character (No, Nl) directly before
TAIL = r"[^\W\d_]*"                     # the letters and other numeric characters (No, Nl) directly after a name


def case_forms(name):
    """The four forms of a name: exact, all upper case, all lower case, only the first letter in upper case."""
    return {"exact": name, "upper": name.upper(), "lower": name.lower(), "first_capital": name[:1].upper() + name[1:].lower()}


def prefix_forms(prefix):
    """The three forms of a prefix: all upper case, all lower case, only the first letter in upper case."""
    return {"upper": prefix.upper(), "lower": prefix.lower(), "first_capital": prefix[:1].upper() + prefix[1:].lower()}


def alternation(strings):
    """Literal alternatives, longest first, so that a longer form is tried before a shorter one at the same place."""
    return "|".join(re.escape(s) for s in sorted(set(strings), key=lambda s: (-len(s), s)))


def one_to_one(a, b):
    """Whether the forms a (by kind) and b (the same kinds) pair one form with one form, in both directions."""
    pairs = {}
    for kind in a:
        if pairs.setdefault(a[kind], b[kind]) != b[kind]:
            return False
    return len(set(pairs.values())) == len(pairs)


def check_map(names, prefixes, reviewed):
    """Why a map cannot be inverted exactly (an empty list when it can)."""
    problems = []
    for old, new in names.items():
        if not (isinstance(new, str) and new.isascii() and new.isalpha()):
            problems.append(f"the new name for {old!r} is not one word of ASCII letters")
            continue
        a, b, pairs = case_forms(old), case_forms(new), {}
        for kind in a:
            if pairs.setdefault(a[kind], b[kind]) != b[kind]:
                problems.append(f"{old!r}: one form of the old name would become two forms of the new name")
        if len(set(pairs.values())) != len(pairs):
            problems.append(f"{old!r}: two forms of the old name would become one form of the new name {new!r}")
    olds = [o.lower() for o in names]
    news = [n.lower() for n in names.values() if isinstance(n, str)]
    for n in news:
        if any(o in n or n in o for o in olds):
            problems.append(f"the new name {n!r} contains an old name, or an old name contains it")
    for i, n in enumerate(news):
        if any(n in m or m in n for m in news[i + 1:]):
            problems.append(f"the new name {n!r} contains another new name, or is contained in one")
    for old, new in prefixes.items():
        if not (isinstance(new, str) and re.fullmatch(r"[A-Z]+-", old) and re.fullmatch(r"[A-Z]+-", new)):
            problems.append(f"the prefix {old!r} or its replacement {new!r} is not capital letters and a hyphen")
            continue
        if not one_to_one(prefix_forms(old), prefix_forms(new)):
            problems.append(f"the prefix {old!r}: its three case forms and those of {new!r} are not paired one to one")
    old_lower = [o.lower() for o in prefixes]
    new_lower = [n.lower() for n in prefixes.values() if isinstance(n, str)]
    if len(set(new_lower)) != len(new_lower) or set(new_lower) & set(old_lower):
        problems.append("two prefixes have one replacement, or a replacement is an old prefix (in any case)")
    seen_old, seen_new = set(), set()
    for r in reviewed:
        name, old, new = r.get("name"), r.get("old"), r.get("new")
        if name not in names or not isinstance(old, str) or not isinstance(new, str):
            problems.append(f"reviewed form {r!r}: needs 'name' (an old name), 'old' and 'new'")
            continue
        if not old.lower().startswith(name.lower()) or old in case_forms(name).values():
            problems.append(f"reviewed form {old!r}: not another case form of {name!r}, or of it followed by letters")
        if new.lower() != names[name].lower() + old[len(name):].lower() or new in case_forms(names[name]).values():
            problems.append(f"reviewed form {old!r}: its replacement {new!r} must be the new name with the same letters after it, "
                            "in a form that differs from the four standard forms")
        if old in seen_old or new in seen_new:
            problems.append(f"reviewed form {old!r}: listed twice, or its replacement is used twice")
        seen_old.add(old)
        seen_new.add(new)
    return problems


class NameMap:
    def __init__(self, names, prefixes, reviewed_forms=()):
        self.names, self.prefixes = dict(names), dict(prefixes)
        self.reviewed = [dict(r) for r in reviewed_forms]
        problems = check_map(self.names, self.prefixes, self.reviewed)
        if problems:
            raise ValueError("the name map cannot be applied: " + "; ".join(problems))
        self.forms = {}                                        # each old form of a name -> its new form
        for old, new in self.names.items():
            a, b = case_forms(old), case_forms(new)
            for kind in a:
                self.forms[a[kind]] = b[kind]
        for r in self.reviewed:
            self.forms[r["old"]] = r["new"]
        self.prefix_forms = {}                                 # each form of an old prefix -> the same form of the new one
        for old, new in self.prefixes.items():
            a, b = prefix_forms(old), prefix_forms(new)
            for kind in a:
                self.prefix_forms[a[kind]] = b[kind]
        self.back = {new: old for old, new in self.forms.items()}
        self.back.update({new: old for old, new in self.prefix_forms.items()})
        self._forward = re.compile(BEFORE + "(?:(?P<name>(?i:" + alternation(self.names) + "))(?P<tail>" + TAIL + ")|(?P<prefix>(?i:"
                                   + alternation(self.prefixes) + ")))")
        self._back = re.compile(BEFORE + "(?:" + alternation(self.back) + ")")
        self._old_any = re.compile("(?i:" + alternation(self.names) + ")|" + BEFORE + "(?i:" + alternation(self.prefixes) + ")")
        self._new_any = re.compile("(?i:" + alternation(self.names.values()) + ")|(?i:" + alternation(self.prefixes.values()) + ")")

    def forward(self, text, tally=None):
        """(the text with every name and prefix replaced, the problems): a problem is a match in another case form, or a name
        followed by letters that name_map.json does not list; it is left unchanged."""
        problems = []

        def swap(m):
            token = m.group("prefix") if m.group("prefix") is not None else m.group("name") + m.group("tail")
            table = self.prefix_forms if m.group("prefix") is not None else self.forms
            if token in table:
                if tally is not None:
                    tally[token] += 1
                return table[token]
            problems.append({"offset": m.start(), "form": token, "context": text[max(0, m.start() - 50):m.end() + 50]})
            return token
        return self._forward.sub(swap, text), problems

    def undo(self, text):
        """The text with every new name and prefix put back."""
        return self._back.sub(lambda m: self.back[m.group(0)], text)

    def undo_value(self, value):
        """undo() on every string of a JSON value (keys unchanged)."""
        if isinstance(value, str):
            return self.undo(value)
        if isinstance(value, list):
            return [self.undo_value(v) for v in value]
        if isinstance(value, dict):
            return {k: self.undo_value(v) for k, v in value.items()}
        return value

    def new_occurrences(self, text):
        """Every new name and every new prefix, in any case, that occurs anywhere in the text."""
        return [m.group(0) for m in self._new_any.finditer(text)]

    def old_occurrences(self, text):
        """Every old name, in any case, anywhere in the text; and every old prefix, in any case, where no letter, decimal digit or
        other numeric character comes directly before it (BEFORE)."""
        return [m.group(0) for m in self._old_any.finditer(text)]


def load(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return NameMap(data["names"], data["prefixes"], data.get("reviewed_forms") or ())
