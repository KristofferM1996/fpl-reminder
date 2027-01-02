"""Runs a flow on this PC, so the logic can be tested without waiting for Power Automate.

It knows only the actions and functions these flows use, and stops if it meets anything else. It is strict where I am
not sure what Power Automate does: `if` calculates both answers, so an error in the one that is not used still counts.
"""

import json
import re
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

TOKEN = re.compile(r"\s*(?:('(?:[^']|'')*')|(-?\d+)|([A-Za-z_]\w*)|(\?\[|[\[\](),]))")
ZONES = {"UTC": UTC, "W. Europe Standard Time": ZoneInfo("Europe/Oslo")}
FORMATS = {"dddd": "%A", "ddd": "%a", "MMMM": "%B", "HH": "%H", "mm": "%M"}


class StepError(Exception):
    """A step that would fail in Power Automate."""


def when(text):
    return datetime.fromisoformat(text)


def convert_time_zone(text, source, target, pattern):
    if not isinstance(text, str) or not text.endswith("Z"):
        raise StepError(f"expected UTC, got {text}")
    time = when(text).replace(tzinfo=ZONES[source]).astimezone(ZONES[target])
    return re.sub(r"dddd|ddd|MMMM|HH|mm|d", lambda m: str(time.day) if m[0] == "d" else time.strftime(FORMATS[m[0]]),
                  pattern)


def as_text(value):
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def join_text(*values):
    return "".join("" if value is None else as_text(value) for value in values)


def count(items):
    if items is None:
        raise StepError("length needs a list")
    return len(items)


def replace(text, old, new):
    if not isinstance(text, str):
        raise StepError("replace needs a text")
    return text.replace(old, new)


def look(box, key, safe):
    if box is None and safe:
        return None
    if not isinstance(box, dict):
        raise StepError(f"cannot find {key} in {type(box).__name__}")
    if key not in box and not safe:
        raise StepError(f"{key} is missing")
    return box.get(key)


FUNCTIONS = {
    "equals": lambda a, b: a == b, "less": lambda a, b: a < b,
    "greater": lambda a, b: a > b, "lessOrEquals": lambda a, b: a <= b,
    "and": lambda *values: all(values), "or": lambda *values: any(values), "not": lambda value: not value,
    "empty": lambda value: value is None or value in ("", [], {}), "length": count, "max": max,
    "if": lambda test, yes, no: yes if test else no,
    "contains": lambda items, value: value in items, "first": lambda items: items[0] if items else None,
    "coalesce": lambda *values: next((value for value in values if value is not None), None),
    "concat": join_text,
    "join": lambda items, between: between.join(items), "json": json.loads, "string": as_text,
    "replace": replace,
    "sort": lambda items, key: sorted(items, key=lambda i: i[key]),
    "add": lambda a, b: a + b, "sub": lambda a, b: a - b, "ticks": lambda text: when(text).timestamp(),
    "addHours": lambda text, hours: (when(text) + timedelta(hours=hours)).isoformat(),
    "convertTimeZone": convert_time_zone,
}


class Flow:
    def __init__(self, definition, get, now, settings=None, mailbox=()):
        """`mailbox` is the subjects sent before. None means that Outlook does not answer."""
        self.definition, self.get, self.now, self.settings, self.mailbox = definition, get, now, settings, mailbox
        self.results, self.status, self.item, self.sent = {}, {}, None, []
        self.succeeded, self.errors = None, {}

    def run(self):
        self.succeeded = self._actions(self.definition["actions"])
        return self.sent

    def _actions(self, actions):
        """Runs the steps. Returns False if one failed and no later step was made to handle it."""
        waiting = dict(actions)
        while waiting:
            name = next(name for name, action in waiting.items() if set(action["runAfter"]) <= set(self.status))
            action = waiting.pop(name)
            if all(self.status[before] in allowed for before, allowed in action["runAfter"].items()):
                self.status[name] = "Succeeded"
                try:
                    self.results[name] = getattr(self, "_" + action["type"].lower())(name, action)
                except StepError as error:
                    self.status[name] = "Failed"
                    self.errors[name] = str(error)
            else:
                self.status[name] = "Skipped"
        handled, later = set(), [name for name in actions if self.status[name] != "Skipped"]
        while later:  # a step that was skipped passes the error on to the next one
            for before in set(actions[later.pop()]["runAfter"]) - handled:
                handled.add(before)
                later += [before] if self.status[before] == "Skipped" else []
        return all(self.status[name] != "Failed" or name in handled for name in actions)

    def _compose(self, name, action):
        return self.settings if name == "Settings" and self.settings else self.value(action["inputs"])

    def _http(self, name, action):
        inputs = self.value(action["inputs"])
        ok, body = self.get(inputs["uri"], inputs.get("queries", {}))
        if not ok:
            self.status[name] = "Failed"
        return body

    def _each(self, action, expression):
        for item in self.value(action["inputs"]["from"]):
            self.item = item
            yield item, self.value(expression)

    def _query(self, _, action):
        return [item for item, keep in self._each(action, action["inputs"]["where"]) if keep]

    def _select(self, _, action):
        return [value for _, value in self._each(action, action["inputs"]["select"])]

    def _if(self, _, action):
        tests = [FUNCTIONS[name](*self.value(values)) for test in action["expression"]["and"]
                 for name, values in test.items()]
        if not self._actions(action["actions"] if all(tests) else action["else"]["actions"]):
            raise StepError("a step inside failed")

    def _openapiconnection(self, _, action):
        inputs = self.value(action["inputs"]["parameters"])
        if action["inputs"]["host"]["operationId"] == "SendEmailV2":
            self.sent.append(inputs)
            return None
        if self.mailbox is None:
            raise StepError("Outlook did not answer")
        return {"value": [{"subject": subject} for subject in self.mailbox if inputs["subjectFilter"] in subject]}

    def _response(self, _, action):
        self.sent.append(self.value(action["inputs"]["body"]))

    def value(self, raw):
        if isinstance(raw, dict):
            return {key: self.value(value) for key, value in raw.items() if key != "authentication"}
        if isinstance(raw, list):
            return [self.value(value) for value in raw]
        if not isinstance(raw, str):
            return raw
        if raw.startswith("@") and not raw.startswith("@{"):
            return self.expression(raw[1:])
        return re.sub(r"@\{(.*?)\}", lambda match: as_text(self.expression(match[1])), raw)

    def expression(self, text):
        self.tokens, position = [], 0
        text = text.strip()
        while position < len(text):
            match = TOKEN.match(text, position)
            if not match:
                raise ValueError(f"cannot read: {text[position:]}")
            self.tokens.append(match.group().strip())
            position = match.end()
        tree = self._parse()
        if self.tokens:
            raise ValueError(f"something is left: {self.tokens}")
        return self._calculate(tree)

    def _take(self, expected):
        if (token := self.tokens.pop(0)) != expected:
            raise ValueError(f"expected {expected}, got {token}")

    def _parse(self):
        token = self.tokens.pop(0)
        if token[0] == "'":
            tree = ("value", token[1:-1].replace("''", "'"))
        elif token.lstrip("-").isdigit():
            tree = ("value", int(token))
        elif token in ("true", "false", "null"):
            tree = ("value", {"true": True, "false": False, "null": None}[token])
        else:
            arguments = []
            self._take("(")
            while self.tokens[0] != ")":
                arguments.append(self._parse())
                if self.tokens[0] == ",":
                    self.tokens.pop(0)
            self._take(")")
            tree = ("call", token, arguments)
        while self.tokens and self.tokens[0] in ("[", "?["):
            safe = self.tokens.pop(0) == "?["
            tree = ("look", tree, self._parse(), safe)
            self._take("]")
        return tree

    def _calculate(self, tree):
        if tree[0] == "value":
            return tree[1]
        if tree[0] == "look":
            return look(self._calculate(tree[1]), self._calculate(tree[2]), tree[3])
        name, arguments = tree[1], tree[2]
        values = [self._calculate(argument) for argument in arguments]
        if name in ("body", "outputs"):
            return self.results.get(values[0])  # a step that did not run has no result
        if name == "item":
            return self.item
        if name == "utcNow":
            return self.now
        return FUNCTIONS[name](*values)
