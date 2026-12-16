"""Build advisory pytest node IDs from explicit test inputs, never shell commands."""
import ast
import re
from collections import defaultdict

from .slices import FUNCTIONS


def _cases(path, tree):
    for parent in [tree] + [n for n in tree.body if isinstance(n, ast.ClassDef)]:
        group = f"::{parent.name}" if isinstance(parent, ast.ClassDef) else ""
        for case in parent.body:
            if isinstance(case, FUNCTIONS) and case.name.startswith("test"):
                yield f"{path}{group}::{case.name}", case


def _example(ref):
    """Only direct literal calls and literal expected values. Omit assert messages."""
    test = ref.test
    if (not isinstance(test, ast.Compare) or len(test.ops) != 1
            or not isinstance(test.ops[0], (ast.Eq, ast.Is))
            or not isinstance(test.left, ast.Call) or test.left.keywords
            or not isinstance(test.left.func, ast.Name)):
        return None
    try:
        for value in [*test.left.args, *test.comparators]:
            ast.literal_eval(value)
    except (ValueError, TypeError):
        return None
    text = ast.unparse(test)
    if len(text.encode()) <= 160:
        return test.left.func.id, text


def index_tests(tests, examples=False):
    names = defaultdict(set)
    known = set()
    samples = defaultdict(list)
    for path, data in sorted(tests.items()):
        tree = ast.parse(data.decode("utf-8"))
        aliases = {a.asname: a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)
                   for a in n.names if a.asname}
        imported = defaultdict(set)
        for node in tree.body:
            if isinstance(node, ast.ImportFrom) and node.module and not node.level:
                for alias in node.names:
                    if not alias.asname:
                        imported[alias.name].add(node.module)
        for node_id, case in _cases(path, tree):
            local = defaultdict(set)
            for node in case.body:
                if isinstance(node, ast.ImportFrom) and node.module and not node.level:
                    for alias in node.names:
                        if not alias.asname:
                            local[alias.name].add(node.module)
            known.add(node_id)
            for ref in ast.walk(case):
                if examples and isinstance(ref, ast.Assert):
                    item = _example(ref)
                    if item:
                        modules = local[item[0]] or imported[item[0]]
                        if len(modules) == 1:
                            key = (next(iter(modules)), item[0])
                            if len(samples[key]) < 3:
                                samples[key].append(item[1])
                if isinstance(ref, ast.Name):
                    names[aliases.get(ref.id, ref.id)].add(node_id)
                elif isinstance(ref, ast.Attribute):
                    names[ref.attr].add(node_id)
    return (known, names), samples


def examples_for(path, targets, samples):
    result = {}
    for (module, name), cases in samples.items():
        suffix = "/" + module.replace(".", "/") + ".py"
        matches = [p for p in targets if ("/" + p).endswith(suffix)]
        if matches == [path]:
            result[name] = cases
    return result


def _covered(job, coverage, known):
    # coverage.py --show-contexts and serialized testless CoverageMap.
    if not isinstance(coverage, dict) or not isinstance(coverage.get("files"), dict):
        if not coverage:
            return
        raise ValueError("coverage requires a files mapping")
    file = coverage["files"].get(job["path"], {})
    if not isinstance(file, dict):
        raise ValueError("invalid file coverage")
    table = file.get("contexts", file.get("line_to_tests", {}))
    if not isinstance(table, dict):
        raise ValueError("expected line-to-test mapping")
    for line in range(job["first"], job["last"] + 1):
        contexts = table.get(str(line), table.get(line, []))
        if not isinstance(contexts, list) or not all(isinstance(raw, str) for raw in contexts):
            raise ValueError("invalid coverage contexts")
        for raw in contexts:
            case = raw.split("|")[0].split("[")[0]
            if case in known:
                yield case


def _references(fn):
    """Names a function body mentions, including self.x / cls.x attributes."""
    found = set()
    for node in ast.walk(fn):
        if isinstance(node, ast.Name):
            found.add(node.id)
        elif isinstance(node, ast.Attribute):
            found.add(node.attr)
    return found


def callers(module, name, depth=3):
    """Same-module functions that reach a private name within depth calls.

    Name-based like the rest of the index: shadowing, dynamic dispatch and
    calls from other modules are not resolved.
    """
    tree = ast.parse(module.decode("utf-8")) if isinstance(module, bytes) else module
    refs = {}
    for node in ast.walk(tree):
        if isinstance(node, FUNCTIONS):
            refs.setdefault(node.name, set()).update(_references(node))
    reached, frontier = set(), {name}
    for _ in range(depth):
        frontier = {fn for fn, used in refs.items() if used & frontier and fn != name} - reached
        if not frontier:
            break
        reached |= frontier
    return reached


def focus(job, index, coverage, module=None):
    """Direct name hits first; a private target without them falls back to its callers."""
    known, names = index
    hits = set(_covered(job, coverage, known))
    name = job["symbol"].split(".")[-1]
    nodes = hits | names.get(name, set())
    via = []
    if not nodes and module is not None and name.startswith("_") and not name.startswith("__"):
        for caller in sorted(callers(module, name)):
            if names.get(caller) and not caller.startswith("_"):
                via.append(caller)
                nodes |= names[caller]
    result = {"unit": [], "e2e": [], "coverage_hits": sorted(hits)}
    if via:
        result["via"] = via
    for node in sorted(nodes):
        kind = "e2e" if re.search(r"(^|[/_.:])e2e([/_.:]|$)", node.lower()) else "unit"
        result[kind].append(node)
    return result


def commands(jobs):
    checks = {}
    for kind in ("unit", "e2e"):
        nodes = sorted({n for job in jobs for n in job["tests"][kind]})
        checks[kind] = ["python", "-m", "pytest", "-q", "--", *nodes] if nodes else None
    result = {"focused_argv": checks, "missing": [k for k, v in checks.items() if not v],
              "full_suite_required": True, "publication_authorized": False}
    optional = sorted({m for job in jobs for m in job.get("optional", ())})
    nodes = sorted({n for job in jobs for kind in ("unit", "e2e") for n in job["tests"][kind]})
    if optional:
        # One run per optional package, blocked as if absent: fallbacks need their own evidence.
        result["dependency_matrix"] = [
            {"blocked": [module], "env": {"GITEV_BLOCK_MODULES": module},
             "argv": ["python", "-m", "pytest", "-q", "-p", "gitev.slm.block", "--", *nodes] if nodes else None}
            for module in optional]
    return result
