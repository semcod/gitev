"""Select an advisory technique from explicitly supplied Python references.

Only a closed vocabulary of operation names reaches a prompt. Neither a reference
body nor text from an experience export is a source of model instructions.
"""
import ast
import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from urllib.parse import parse_qs, urlsplit

from ..experience import rank
from ..fingerprints import digest_bytes, digest_json_strict
from .slices import address, first_line, functions

# These describe syntax found in the reference, not the desired implementation.
_ITERATOR_LOOP = "one iter() before a while loop, taking slices until empty"
_APIS = {
    "re.fullmatch", "re.escape", "re.sub", "shlex.split", "shlex.join",
    "json.loads", "json.dumps", "csv.reader", "csv.DictReader",
    "itertools.islice", "itertools.groupby", "itertools.batched", "itertools.chain",
    "collections.Counter", "collections.defaultdict", "collections.deque",
    "pathlib.Path", "urllib.parse.urlsplit", "urllib.parse.parse_qs", "urllib.parse.quote",
    "datetime.datetime.fromisoformat", "unicodedata.normalize", "functools.lru_cache",
    "math.ceil", "math.isclose", "decimal.Decimal", "ast.literal_eval", "bisect.bisect_left",
}
_METHODS = {"bit_length", "casefold", "partition", "splitlines", "isascii",
            "isdecimal", "removeprefix", "removesuffix", "startswith", "endswith"}
_STOP = {"self", "cls", "new", "old", "get", "set", "return", "value", "data",
         "item", "text", "input", "make", "load", "parse", "read", "write", "from", "with", "and", "for", "the"}


@dataclass(frozen=True)
class Reference:
    uri: str
    terms: frozenset
    steps: tuple
    query_chain: bool


def _terms(text):
    words = re.sub(r"([a-z])([A-Z])", r"\1 \2", text).lower()
    return frozenset(re.findall(r"[a-z0-9]{3,}", words)) - _STOP


def _imports(statements):
    aliases = {}
    for node in statements:
        if isinstance(node, ast.Import):
            for name in node.names:
                key = name.asname or name.name.split(".")[0]
                aliases[key] = name.name if name.asname else key
        if isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for name in node.names:
                aliases[name.asname or name.name] = node.module + "." + name.name
    return aliases


def _call(node, imports):
    parts = []
    func = node.func
    while isinstance(func, ast.Attribute):
        parts.append(func.attr)
        func = func.value
    if isinstance(func, ast.Name):
        api = ".".join([imports.get(func.id, ""), *reversed(parts)])
        if api == "re.fullmatch" and node.args and isinstance(node.args[0], ast.Constant):
            pattern = node.args[0].value
            if isinstance(pattern, str) and "[0-9]" in pattern:
                return "re.fullmatch with ASCII digits [0-9]"
        if api in _APIS:
            return api
        if func.id in {"min", "max", "sorted", "enumerate", "zip", "divmod"} and not parts:
            return func.id
        if func.id == "dict" and parts == ["fromkeys"]:
            return "dict.fromkeys"
    if parts and parts[0] in _METHODS:
        return "." + parts[0]
    if (parts and parts[0] in {"split", "rsplit"} and len(node.args) == 2
            and isinstance(node.args[1], ast.Constant) and node.args[1].value == 1):
        return f".{parts[0]}(separator, 1)"
    return None


def _iterator_loop(fn, imports):
    """Recognize reuse of the same iterator in an islice loop condition."""
    cursors = set()
    for stmt in fn.body:
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            key = stmt.targets[0].id
            cursors.discard(key)
            call = stmt.value
            if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "iter":
                cursors.add(key)
        if isinstance(stmt, ast.While) and isinstance(stmt.test, ast.NamedExpr):
            for call in ast.walk(stmt.test.value):
                if (isinstance(call, ast.Call) and _call(call, imports) == "itertools.islice"
                        and call.args and isinstance(call.args[0], ast.Name) and call.args[0].id in cursors):
                    return True
    return False


def _query_argument(call, imports):
    """Recognize parse_qs(urlsplit(...).query), including import aliases."""
    arg = call.args[0] if call.args else None
    return (isinstance(arg, ast.Attribute) and arg.attr == "query"
            and isinstance(arg.value, ast.Call)
            and _call(arg.value, imports) == "urllib.parse.urlsplit")


def _steps(fn, imports):
    """List source operations, visiting comprehension inputs before their results."""
    if len(fn.body) > 80:
        return (), False
    imports = imports | _imports(fn.body)
    pending = list(reversed(fn.body))
    steps = []
    query_chain = False
    if _iterator_loop(fn, imports):
        steps.append(_ITERATOR_LOOP)
    while pending and len(steps) < 6:
        node = pending.pop()
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            continue
        step = None
        if isinstance(node, ast.Call):
            step = _call(node, imports)
            if step == "urllib.parse.parse_qs" and _query_argument(node, imports):
                query_chain = True
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.LShift):
            step = "left shift (<<)"
        elif isinstance(node, ast.Yield):
            step = "yield"
        elif isinstance(node, ast.If) and isinstance(node.test, ast.Compare):
            test = node.test
            if (len(test.ops) == 1 and isinstance(test.ops[0], ast.NotIn)
                    and isinstance(test.comparators[0], ast.Name) and isinstance(test.left, ast.Name)):
                for stmt in node.body:
                    call = stmt.value if isinstance(stmt, ast.Expr) else None
                    if (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                            and call.func.attr == "append" and isinstance(call.func.value, ast.Name)
                            and call.func.value.id == test.comparators[0].id and len(call.args) == 1
                            and isinstance(call.args[0], ast.Name) and call.args[0].id == test.left.id):
                        step = "append only when the item is absent from the result"
        if step and step not in steps:
            steps.append(step)
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp)):
            children = [*node.generators, node.elt]
        elif isinstance(node, ast.DictComp):
            children = [*node.generators, node.key, node.value]
        else:
            children = list(ast.iter_child_nodes(node))
        pending.extend(reversed(children))
    return tuple(steps), query_chain


def _string_cases(tests):
    values = {}
    for test in tests:
        args = test.left.args
        if len(args) == 1 and isinstance(args[0], ast.Constant) and isinstance(args[0].value, str):
            values[args[0].value] = ast.literal_eval(test.comparators[0])
    return values


def _ascii_digit_pair(values):
    """Match a rejected Unicode decimal variant to an accepted ASCII spelling."""
    for text, result in values.items():
        if result is not None and result is not False:
            continue
        counterpart = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text)
        if (counterpart != text and counterpart in values
                and values[counterpart] is not None and values[counterpart] is not False):
            return True
    return False


def _integer_extraction(values, goal):
    """The example template returns the single decimal field or None."""
    if not re.search(r"\bone or more ASCII digits\b", goal, re.IGNORECASE):
        return False
    if not re.search(r"\bint(?:eger)?\b", goal, re.IGNORECASE):
        return False
    for text, value in values.items():
        if value is not None:
            digits = re.findall("[0-9]+", text)
            if type(value) is not int or len(digits) != 1 or int(digits[0]) != value:
                return False
    return True


def _contrasts(values):
    """Recognize transformations that collapse distinct literal test outcomes."""
    rules = ((str.strip, "Use the original string unchanged. Never call .strip() here."),
             (str.casefold, "Preserve case. Avoid .lower() and .casefold()."),
             (lambda s: unicodedata.normalize("NFKC", s), "Preserve Unicode distinctions."))
    return [label for transform, label in rules if any(
        transform(x) == transform(y) and values[x] != values[y] for x in values for y in values
    )]


def _matches_url_query(tests, keep_blanks):
    """Require a nonempty result and agreement on every visible example."""
    found = False
    for test in tests:
        args = test.left.args
        if len(args) != 1 or not isinstance(args[0], ast.Constant) or not isinstance(args[0].value, str):
            return False
        try:
            url = urlsplit(args[0].value)
        except ValueError:
            return False
        if not url.scheme or not url.netloc:
            return False
        expected = ast.literal_eval(test.comparators[0])
        decoded = parse_qs(url.query, keep_blank_values=keep_blanks)
        if decoded != expected or list(decoded) != list(expected):
            return False
        found = found or bool(decoded)
    return found


def _adapt(steps, goal, tests, *, sort_requested, keep_blanks, url_query):
    """Use only the declared task and visible examples to narrow reference advice."""
    steps = list(steps)
    values = _string_cases(tests)
    rules = _contrasts(values)
    outputs = [ast.literal_eval(t.comparators[0]) for t in tests]
    ascii_digits = ("re.fullmatch with ASCII digits [0-9]" in steps
                    and _ascii_digit_pair(values)
                    and bool(re.search(r"(?<!non-)(?<!non )\bASCII digits\b", goal, re.IGNORECASE)))
    if ascii_digits:
        integer = any(type(out) is int for out in outputs)
        if integer and _integer_extraction(values, goal):
            steps[steps.index("re.fullmatch with ASCII digits [0-9]")] = "re.fullmatch"
            rules.append("Adapt this example for a different format. "
                         "m = re.fullmatch(r'X([0-9]+)Y', s, flags=re.ASCII) "
                         "then return int(m.group(1)) if m else None. "
                         "Replace X and Y with the required prefix and suffix, and s with the input. "
                         "Keep the parentheses around [0-9]+.")
        else:
            rules.append("Use the literal [0-9] class for digits. Call re.fullmatch(pattern, text, flags=re.ASCII) "
                         "with the actual input parameter. Keep the ASCII flag in the call.")
            if integer:
                rules.append("Capture the digits in parentheses before converting group(1) to an integer.")
    if ("itertools.islice" in steps and "yield" in steps and outputs
            and all(isinstance(out, list) for out in outputs)
            and any(out for out in outputs)
            and all(isinstance(part, list) for out in outputs for part in out)):
        steps.remove("yield")
        if _ITERATOR_LOOP in steps:
            rules.append("First put import itertools inside the function. "
                         "Create one iterator before the loop. In a while True loop take "
                         "batch = list(itertools.islice(iterator, size)). Break only if batch is empty. "
                         "Append each nonempty batch, including a short one. After the loop return the collected lists.")
        else:
            rules.append("In each iteration take a list of up to the requested size with itertools.islice. "
                         "Append each nonempty list and return the collected lists.")
    if ("urllib.parse.parse_qs" in steps and outputs
            and all(isinstance(out, dict) for out in outputs)
            and any(out for out in outputs)
            and all(isinstance(v, list) for out in outputs for v in out.values())):
        if not sort_requested:
            steps = [step for step in steps if step != "sorted"]
        if url_query:
            option = ", keep_blank_values=True" if keep_blanks else ""
            rules.append("Return urllib.parse.parse_qs(urllib.parse.urlsplit(url).query" + option
                         + ") using the actual parameter name. It decodes plus signs as spaces.")
        elif keep_blanks:
            rules.append("Use urllib.parse.parse_qs with keep_blank_values=True for a dict of lists.")
    return steps, rules, ascii_digits


class Guidance:
    """A per-plan inverted index. Previous success can rank related examples only."""

    def __init__(self, sources, records=(), environment=None):
        self.by_term = defaultdict(set)
        self.records = tuple(records)
        self.environment = environment
        if self.records and not environment:
            raise ValueError("experience requires an explicit environment")
        for path, data in sorted(sources.items()):
            tree = ast.parse(data.decode("utf-8"))
            imports = _imports(tree.body)
            digest = digest_bytes(data)
            for _, fn in functions(tree):
                steps, query_chain = _steps(fn, imports)
                if not steps:
                    continue
                uri = address(path, digest, first_line(fn), fn.end_lineno)
                ref = Reference(uri, _terms(fn.name), steps, query_chain)
                for term in ref.terms:
                    self.by_term[term].add(ref)

    def match(self, path, name, goal, samples):
        symbol = _terms(name.split(".")[-1])
        task = _terms(goal)
        candidates = set().union(*(self.by_term[w] for w in symbol | task if w in self.by_term))
        problem = "urn:gitev:problem:" + digest_json_strict([path, name, goal.strip()])
        history = {row["strategy"]: row for row in rank(self.records, problem, self.environment)}
        ranked = []
        for ref in candidates:
            same = len(symbol & ref.terms)
            common = len(task & ref.terms)
            if not same and common < 2:
                continue
            row = history.get(ref.uri)
            if row and row["successes"] <= row["failures"]:
                continue
            score = (bool(row), same, common, -len(ref.terms - symbol - task))
            ranked.append((score, ref))
        if not ranked:
            return None
        top = max(score for score, _ in ranked)
        winners = [ref for score, ref in ranked if score == top]
        tests = [ast.parse(x, mode="eval").body for x in samples]
        sort_requested = bool(re.search(r"\b(?:sort|sorted|sorting)\b", goal, re.IGNORECASE))
        keep_blanks = bool(re.search(
            r"(?:^|[.,]\s*|\band\s+)(?:keep|preserve|retain) blank values\b", goal, re.IGNORECASE))
        # Never promote a lower ranked or historically unsuccessful reference.
        chains = [ref for ref in winners if ref.query_chain]
        url_query = (bool(chains) and not sort_requested and {"url", "query"} <= task
                     and _matches_url_query(tests, keep_blanks))
        if url_query:
            winners = chains
        if len({ref.steps for ref in winners}) > 1:
            return None
        best = min(winners, key=lambda ref: ref.uri)
        steps, constraints, ascii_digits = _adapt(
            best.steps, goal, tests, sort_requested=sort_requested,
            keep_blanks=keep_blanks, url_query=url_query,
        )
        modules = sorted({"urllib.parse" if step.startswith("urllib.parse.") else step.split(".")[0]
                          for step in steps if step.split(" ")[0] in _APIS})
        return {"uri": best.uri, "problem": problem, "steps": steps,
                "modules": modules, "constraints": constraints,
                **({"ascii_digits": True} if ascii_digits else {}),
                "history_match": best.uri in history}
