"""Compose verified replacements in fresh directories. Never write into source files."""
import ast
import json
import re
import textwrap
from collections import defaultdict
from pathlib import Path

from ..fingerprints import digest_bytes, digest_json_strict
from .focus import commands
from .guidance import _call, _imports
from .plan import encoded, inputs, read, write
from .slices import FUNCTIONS, first_line, functions


def _parent(tree, fn):
    return next(node for node in ast.walk(tree) if fn in getattr(node, "body", ()))


def _bound(body):
    """Names a helper must not shadow: definitions, assignments and imports in that body."""
    names = set()
    for stmt in body:
        if isinstance(stmt, (*FUNCTIONS, ast.ClassDef)):
            names.add(stmt.name)
        elif isinstance(stmt, (ast.Import, ast.ImportFrom)):
            names.update((a.asname or a.name).partition(".")[0] for a in stmt.names)
        elif isinstance(stmt, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
            names.update(n.id for t in targets for n in ast.walk(t) if isinstance(n, ast.Name))
    return names


def _check_helpers(helpers, parent):
    """Extraction may add new private, undecorated functions and nothing else."""
    taken = _bound(parent.body)
    for node in helpers:
        if not isinstance(node, FUNCTIONS):
            raise ValueError("extraction allows only new helper functions before the target")
        if not node.name.startswith("_") or node.name.startswith("__") or node.decorator_list:
            raise ValueError(f"helper {node.name} must be private and undecorated")
        if node.name in taken:
            raise ValueError(f"helper {node.name} shadows an existing name")
        taken.add(node.name)


def _insert(tree, job, code):
    """Edit a reference AST. The reparsed source must match it exactly."""
    left, right = job["first"], job["last"]
    fn = next(node for name, node in functions(tree) if name == job["symbol"]
              and first_line(node) <= left and node.end_lineno >= right)
    if job["mode"] == "function":
        if fn.col_offset:
            wrapper = ast.parse("class Owner:\n" + code).body
            if len(wrapper) != 1:
                raise ValueError("escaped class")
            nodes = wrapper[0].body
        else:
            nodes = ast.parse(code).body
        helpers = []
        if job.get("extract") and nodes:
            *helpers, last = nodes
            nodes = [last]
        if len(nodes) != 1 or not isinstance(nodes[0], FUNCTIONS) or nodes[0].name != fn.name:
            raise ValueError("expected the target function last" if helpers else "expected one function")
        parent = _parent(tree, fn)
        _check_helpers(helpers, parent)
        old, new = fn.body, nodes[0].body
        nodes[0].body = old
        if ast.dump(nodes[0]) != ast.dump(fn):
            raise ValueError("function contract changed")
        fn.body = new
        index = parent.body.index(fn)
        parent.body[index:index] = helpers
    else:
        wrapper = ast.parse("def scope():\n" + code).body
        if len(wrapper) != 1:
            raise ValueError("escaped function")
        start = next(i for i, stmt in enumerate(fn.body) if first_line(stmt) == left)
        end = next(i for i, stmt in enumerate(fn.body) if stmt.end_lineno == right)
        fn.body[start:end + 1] = wrapper[0].body
    return fn


_FENCE_OPEN = re.compile(r"```[\w+.-]*")


def _single_line_strings(code):
    """Re-indenting is safe only if no string literal spans lines."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return False
    return all(node.lineno == node.end_lineno for node in ast.walk(tree)
               if isinstance(node, ast.JoinedStr)
               or (isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes))))


def _normalize(code, job, indent):
    """Undo two output habits of small models. The result is still fully verified."""
    notes = []
    lines = code.split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    if (len(lines) > 2 and _FENCE_OPEN.fullmatch(lines[0].strip())
            and lines[-1].strip() == "```"
            and not any(line.lstrip().startswith("```") for line in lines[1:-1])):
        lines = lines[1:-1]
        notes.append("markdown-fence-stripped")
    code = "\n".join(lines)
    if (job["mode"] == "function" and indent and code[:1] not in ("", " ", "\t")
            and _single_line_strings(code)):
        code = textwrap.indent(code, indent)
        notes.append("method-reindented")
    return code, notes


def _calls(stmt):
    pending = [stmt]
    while pending:
        node = pending.pop()
        if isinstance(node, (*FUNCTIONS, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(node, ast.Call):
            yield node
        pending.extend(ast.iter_child_nodes(node))


def _digit_warnings(fn, module_imports):
    """Check simple local bindings only. Never compile a supplied pattern."""
    imports = module_imports | _imports(fn.body)
    literals = {}
    no_groups = set()
    warnings = set()
    for stmt in fn.body:
        target = None
        if (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
                and isinstance(stmt.targets[0], ast.Name)):
            target = stmt.targets[0].id
            no_groups.discard(target)
            literals.pop(target, None)
            if isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, str):
                literals[target] = stmt.value.value
        for call in _calls(stmt):
            method = call.func
            if (isinstance(method, ast.Attribute) and method.attr == "group"
                    and isinstance(method.value, ast.Name) and method.value.id in no_groups
                    and any(isinstance(arg, ast.Constant) and arg.value == 1 for arg in call.args)):
                warnings.add("missing-capture-group")
            if len(call.args) < 2 or _call(call, imports) not in {
                "re.fullmatch", "re.fullmatch with ASCII digits [0-9]"
            }:
                continue
            arg = call.args[0]
            pattern = literals.get(arg.id) if isinstance(arg, ast.Name) else getattr(arg, "value", None)
            if not isinstance(pattern, str):
                continue
            if target and stmt.value is call and "(" not in pattern:
                no_groups.add(target)
            # Leave explicit flags and inline flag groups to behavior tests.
            if (len(call.args) == 2 and not call.keywords and not re.search(r"\(\?[aiLmsux-]", pattern)
                    and re.search(r"(?<!\\)(?:\\\\)*\\d", pattern)):
                warnings.add("unicode-digit-escape")
    return sorted(warnings)


def replace(data, edits, *, warnings=None):
    text = data.decode("utf-8")
    newline = "\r\n" if "\r\n" in text else "\n"
    if newline == "\r\n" and "\n" in text.replace("\r\n", ""):
        raise ValueError("mixed newlines")
    lines = text.split(newline)
    tree = ast.parse(text)
    for job, answer in reversed(edits):
        if answer.strip() == "KEEP":
            continue
        try:
            code = answer.replace("\r\n", "\n").rstrip("\n")
            if not code.strip() or "\r" in code:
                raise ValueError("invalid replacement")
            indent = re.match(r"[ \t]*", lines[job["first"] - 1]).group()
            code, notes = _normalize(code, job, indent)
            fn = _insert(tree, job, code)
        except (SyntaxError, ValueError) as err:
            # Name the slice: one bad reply must not leave the operator guessing.
            cls = SyntaxError if isinstance(err, SyntaxError) else ValueError
            raise cls(f"{job['urn']}: {err}") from err
        if warnings is not None:
            warnings.extend({"code": note, "urn": job["urn"]} for note in notes)
        if warnings is not None and job.get("guidance", {}).get("ascii_digits"):
            for code_id in _digit_warnings(fn, _imports(tree.body)):
                warnings.append({"code": code_id, "urn": job["urn"]})
        lines[job["first"] - 1:job["last"]] = code.split("\n")
    result = newline.join(lines).encode()
    compile(result, "<preview>", "exec")
    if ast.dump(ast.parse(result)) != ast.dump(tree):
        raise ValueError("edit crossed its AST boundary")
    return result


def _verified_inputs(root, bundle, pin, only):
    manifest = json.loads(read(bundle, "plan.json"))
    if digest_json_strict(manifest) != pin or manifest["schema"] != "gitev.slm/v1":
        raise ValueError("manifest pin mismatch")
    source = inputs(root, manifest["inputs"])
    if any(digest_bytes(data) != manifest["inputs"][path] for path, data in source.items()):
        raise ValueError("source, support or test drift")
    jobs = [job for job in manifest["jobs"] if only is None or job["urn"] == only]
    if not jobs:
        raise ValueError("unknown slice")
    return manifest, source, jobs


def _messages(bundle, job):
    key = job["id"]
    messages = json.loads(read(bundle, f"jobs/{key}/messages.json", 65536))
    if digest_json_strict([job["uri"], messages]) != key:
        raise ValueError("prompt drift")
    return messages


def verified_request(root, bundle, pin, urn):
    """Recheck the dispatcher pin, input hashes and prompt before a single dispatch."""
    if not isinstance(urn, str) or not urn:
        raise ValueError("expected one slice URN")
    _, _, (job,) = _verified_inputs(root, bundle, pin, urn)
    return job, _messages(bundle, job)


def preview(root, bundle, pin, replies, out, *, only=None):
    """Only trusted dispatcher arguments name files. A reply is replacement text."""
    manifest, source, jobs = _verified_inputs(root, bundle, pin, only)
    edits = defaultdict(list)
    paths = set(manifest["support"])
    for job in jobs:
        key = job["id"]
        _messages(bundle, job)
        reply = read(replies, key + ".txt", 8192).decode("utf-8")
        edits[job["path"]].append((job, reply))
        for kind in ("unit", "e2e"):
            paths.update(node.split("::")[0] for node in job["tests"][kind])
    warnings = []
    updates = {name: replace(source[name], changes, warnings=warnings) for name, changes in edits.items()}
    checks = commands(jobs)
    result = {"pin": pin, "slices": [job["urn"] for job in jobs],
              "changed": [name for name in updates if updates[name] != source[name]], **checks}
    if warnings:
        result["warnings"] = warnings
    out = Path(out)
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name in sorted(paths | updates.keys()):
        write(out, f"baseline/{name}", source[name])
        write(out, f"candidate/{name}", updates.get(name, source[name]))
    write(out, "checks.json", encoded(result))
    return result
