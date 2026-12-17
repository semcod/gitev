"""Deterministic extract-function refactoring of complete top-level statement ranges.

No model is involved. A range of statements directly in a function body becomes a new
module-level private helper placed before the enclosing top-level definition. Inputs are
the function's local names the block reads, which must be definitely bound before it.
Outputs are names the block binds that the function still reads afterwards. Every ``return`` in
the block becomes ``return True, value`` and the call site returns when the flag is set.
Anything this analysis cannot prove equivalent is refused. The result is self-checked:
the helper body must equal the block after the mechanical return rewrite.
"""
import ast
import copy
import hashlib
import json
from pathlib import Path

from .plan import encoded, inputs, write
from .slices import FUNCTIONS, first_line, functions, target_parts

SCOPES = (*FUNCTIONS, ast.Lambda, ast.ClassDef, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
FORBIDDEN_CALLS = {"locals", "vars", "eval", "exec", "super", "globals", "dir"}


def _walk_scope(nodes):
    """Yield nodes of the function scope only: nested scopes are not entered, except for
    parts evaluated in the enclosing scope (decorators, defaults, first iterator)."""
    pending = list(nodes)
    while pending:
        node = pending.pop()
        yield node
        if isinstance(node, (*FUNCTIONS, ast.Lambda)):
            pending.extend(node.args.defaults + [d for d in node.args.kw_defaults if d])
            pending.extend(getattr(node, "decorator_list", []))
            continue
        if isinstance(node, ast.ClassDef):
            pending.extend(node.decorator_list + node.bases + [k.value for k in node.keywords])
            continue
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            pending.append(node.generators[0].iter)
            continue
        pending.extend(ast.iter_child_nodes(node))


def _bound_names(node):
    """Names a statement or target binds in the current scope."""
    names = set()
    for child in _walk_scope([node]):
        if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
            names.add(child.id)
        elif isinstance(child, (ast.Import, ast.ImportFrom)):
            names.update((a.asname or a.name).partition(".")[0] for a in child.names)
        elif isinstance(child, (*FUNCTIONS, ast.ClassDef)) and child is not node:
            names.add(child.name)
        elif isinstance(child, ast.ExceptHandler) and child.name:
            names.add(child.name)
    if isinstance(node, (*FUNCTIONS, ast.ClassDef)):
        names.add(node.name)
    return names


def _terminates(body):
    """True when a statement list never completes normally."""
    if not body:
        return False
    last = body[-1]
    if isinstance(last, (ast.Return, ast.Raise)):
        return True
    return isinstance(last, ast.If) and _terminates(last.body) and _terminates(last.orelse)


def _sequence(body):
    names = set()
    for stmt in body:
        names |= _definite(stmt)
    return names


def _definite(stmt):
    """Names a top-level statement binds on every normal completion."""
    if isinstance(stmt, ast.If):
        # Branches that return or raise never reach the next statement.
        branches = [b for b in (stmt.body, stmt.orelse) if not _terminates(b)]
        return set.intersection(*(_sequence(b) for b in branches)) if branches else set()
    if isinstance(stmt, (ast.Assign, ast.AugAssign, ast.Import, ast.ImportFrom, *FUNCTIONS, ast.ClassDef)):
        return _bound_names(stmt)
    if isinstance(stmt, ast.AnnAssign) and stmt.value is not None:
        return _bound_names(stmt.target)
    if isinstance(stmt, (ast.With, ast.AsyncWith)):
        return set().union(*(_bound_names(i.optional_vars) for i in stmt.items if i.optional_vars))
    return set()


def _loads(nodes):
    """Every loaded name, nested scopes included (closures read the enclosing scope)."""
    return {n.id for node in nodes for n in ast.walk(node)
            if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Load, ast.Del))}


def _names(nodes):
    return {n.id for node in nodes for n in ast.walk(node) if isinstance(n, ast.Name)}


def _used_after(body):
    """Names loaded by the body before an unconditional rebind can replace the value."""
    used, rebound = set(), set()
    for stmt in body:
        used |= _loads([stmt]) - rebound
        rebound |= _definite(stmt)
    return used


def _refuse(block, fn, in_class):
    for node in block:
        for child in ast.walk(node):
            if isinstance(child, (ast.Yield, ast.YieldFrom, ast.Await, ast.AsyncFor, ast.AsyncWith)):
                raise ValueError("generators and await cannot be extracted")
            if isinstance(child, (ast.Global, ast.Nonlocal, ast.NamedExpr, ast.Delete)):
                raise ValueError(f"{type(child).__name__} in the block cannot be extracted")
            if (isinstance(child, ast.Call) and isinstance(child.func, ast.Name)
                    and child.func.id in FORBIDDEN_CALLS):
                raise ValueError(f"{child.func.id}() depends on the enclosing frame")
            name = child.id if isinstance(child, ast.Name) else getattr(child, "attr", None)
            if name == "__class__" or (in_class and isinstance(name, str) and name.startswith("__")
                                       and not name.endswith("__")):
                raise ValueError("class-private names cannot leave the class")
    for child in ast.walk(fn):
        if isinstance(child, (ast.Global, ast.Nonlocal)):
            raise ValueError("functions with global or nonlocal declarations are not supported")
        if isinstance(child, (ast.Yield, ast.YieldFrom)) and not any(
                child in ast.walk(n) for n in ast.walk(fn) if n is not fn and isinstance(n, SCOPES)):
            raise ValueError("generator functions are not supported")


def _returns(block):
    return [n for n in _walk_scope(block) if isinstance(n, ast.Return)]


class _Flag(ast.NodeTransformer):
    """The mechanical rewrite applied to the reference AST for the self-check."""

    def visit_Return(self, node):
        value = node.value or ast.Constant(None)
        return ast.Return(ast.Tuple([ast.Constant(True), value], ast.Load()))

    def generic_visit(self, node):
        if isinstance(node, SCOPES):
            return node
        return super().generic_visit(node)


def _offsets(text):
    starts, total = [0], 0
    for line in text.splitlines(keepends=True):
        total += len(line)
        starts.append(total)
    return starts


def _analyse(tree, lines, lo, hi, name):
    owners = [(qual, fn) for qual, fn in functions(tree) if first_line(fn) <= lo and fn.end_lineno >= hi]
    if not owners:
        raise ValueError("range must lie inside a top-level function or method")
    qual, fn = owners[-1]
    block = [s for s in fn.body if first_line(s) >= lo and s.end_lineno <= hi]
    if not block or first_line(block[0]) != lo or block[-1].end_lineno != hi:
        raise ValueError("select complete statements directly in the function body")
    if any(first_line(s) <= fn.lineno for s in block) or block[0] is fn.body[0] and isinstance(
            block[0], ast.Expr) and isinstance(getattr(block[0], "value", None), ast.Constant):
        raise ValueError("the docstring and signature stay in place")
    in_class = "." in qual
    _refuse(block, fn, in_class)
    index = fn.body.index(block[0])
    before, after = fn.body[:index], fn.body[index + len(block):]
    if (before and before[-1].end_lineno >= lo) or (after and first_line(after[0]) <= hi):
        raise ValueError("the block shares a line with another statement")
    args = fn.args
    params = [a.arg for a in args.posonlyargs + args.args + args.kwonlyargs]
    params += [a.arg for a in (args.vararg, args.kwarg) if a]
    source = "\n".join(lines)

    def annotation(node, wrap="{}"):
        text = ast.get_source_segment(source, node) or ast.unparse(node)
        return wrap.format(text)
    # A parameter's declared type is the argument's type; *args and **kwargs are containers.
    types = {a.arg: annotation(a.annotation)
             for a in args.posonlyargs + args.args + args.kwonlyargs if a.annotation}
    if args.vararg and args.vararg.annotation:
        types[args.vararg.arg] = annotation(args.vararg.annotation, "tuple[{}, ...]")
    if args.kwarg and args.kwarg.annotation:
        types[args.kwarg.arg] = annotation(args.kwarg.annotation, "dict[str, {}]")
    local = set(params).union(*(_bound_names(s) for s in fn.body))
    definite = set(params).union(*(_definite(s) for s in before))
    stores = set().union(*(_bound_names(s) for s in block))
    earlier = set(params).union(*(_bound_names(s) for s in before))
    needed, known = [], set()
    for stmt in block:
        for var in sorted(_loads([stmt]) & local - known):
            if var in definite:
                if var not in needed:
                    needed.append(var)
            elif var in earlier:
                raise ValueError(f"{var} may be unbound before the block")
            elif var not in stores:
                raise ValueError(f"{var} is read before any binding")
            # Otherwise bound only inside the block: it stays a local of the helper.
        known |= _definite(stmt)
    outputs = sorted(stores & _used_after(after))
    in_block = set().union(*(_definite(s) for s in block))
    for var in outputs:
        if var not in in_block and var not in definite:
            raise ValueError(f"{var} is bound only on some paths through the block")
        if var not in in_block and var not in needed:
            needed.append(var)
    taken = _names([tree]) | {n.name for n in ast.walk(tree) if isinstance(n, (*FUNCTIONS, ast.ClassDef))}
    if not (name.isidentifier() and name.startswith("_") and not name.startswith("__")):
        raise ValueError("helper names are private identifiers")
    if name in taken:
        raise ValueError(f"{name} is already used in the module")
    outer = next(node for node in tree.body if first_line(node) <= fn.lineno <= node.end_lineno)
    flags = _returns(block)
    return {"qual": qual, "fn": fn, "block": block, "inputs": needed, "outputs": outputs, "types": types,
            "returns": bool(flags), "flags": flags, "outer": outer, "taken": taken}


def _unique(base, taken):
    name, n = base, 2
    while name in taken:
        name, n = f"{base}_{n}", n + 1
    taken.add(name)
    return name


def _wrap(head, args, tail, indent, width):
    """One line when it fits, otherwise one argument per line with a trailing comma."""
    line = f"{head}({', '.join(args)}){tail}"
    if len(indent) + len(line) <= width or not args:
        return [line]
    return [f"{head}(", *(f"    {arg}," for arg in args), f"){tail}"]


def _render(text, lines, info, name, width=99):
    """Helper definition text and call-site text, built from the original source text."""
    starts = _offsets(text)
    first, last = first_line(info["block"][0]), info["block"][-1].end_lineno
    segment_start, segment_end = starts[first - 1], starts[last]
    body = text[segment_start:segment_end]
    # Rewrite returns from the end so earlier offsets stay valid.
    for node in sorted(info["flags"], key=lambda n: (n.lineno, n.col_offset), reverse=True):
        start = starts[node.lineno - 1] + node.col_offset - segment_start
        end = starts[node.end_lineno - 1] + node.end_col_offset - segment_start
        if node.value is None:
            new = "return True, None"
        else:
            value_start = starts[node.value.lineno - 1] + node.value.col_offset - segment_start
            value_text = body[value_start:end]
            if isinstance(node.value, (ast.Tuple, ast.NamedExpr, ast.Yield, ast.Starred)):
                value_text = "(" + value_text + ")"
            new = "return True, " + value_text
        body = body[:start] + new + body[end:]
    indent = lines[first - 1][:len(lines[first - 1]) - len(lines[first - 1].lstrip())]
    out_lines = []
    for line in body.rstrip("\n").split("\n"):
        if line.strip() and not line.startswith(indent):
            raise ValueError("block lines must share the statement indentation")
        out_lines.append("    " + line[len(indent):] if line.strip() else "")
    outputs = info["outputs"]
    result = ", ".join(outputs) + ("," if len(outputs) == 1 and info["returns"] else "")
    if info["returns"]:
        out_lines.append(f"    return False, ({result})" if outputs else "    return False, None")
    elif outputs:
        out_lines.append(f"    return {result}")
    typed = [f"{var}: {info['types'][var]}" if var in info["types"] else var for var in info["inputs"]]
    # Without returns or outputs the helper provably returns None; other results need a human.
    result = " -> None:" if not info["returns"] and not outputs else ":"
    definition = "\n".join(_wrap(f"def {name}", typed, result, "", width) + out_lines) + "\n"
    if info["returns"]:
        found = _unique("found", info["taken"])
        value = _unique("value", info["taken"])
        site = [*_wrap(f"{found}, {value} = {name}", info["inputs"], "", indent, width),
                f"if {found}:", f"    return {value}"]
        if outputs:
            site.append(f"{', '.join(outputs)}{',' if len(outputs) == 1 else ''} = {value}")
    elif outputs:
        site = _wrap(f"{', '.join(outputs)} = {name}", info["inputs"], "", indent, width)
    else:
        site = _wrap(name, info["inputs"], "", indent, width)
    return definition, [indent + line for line in site]


def _check(original, candidate, info, name):
    """The helper must hold exactly the block with returns flagged; nothing else may move."""
    tree = ast.parse(candidate)
    helper = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    expected = [_Flag().visit(copy.deepcopy(s)) for s in info["block"]]
    tail = len(helper.body) - len(expected)
    if tail not in (0, 1) or [ast.dump(s) for s in helper.body[:len(expected)]] != [ast.dump(s) for s in expected]:
        raise ValueError(f"{name}: self-check failed, helper body differs from the block")
    if [a.arg for a in helper.args.args] != info["inputs"]:
        raise ValueError(f"{name}: self-check failed, arguments differ")


def extract(root, out, targets, width=99):
    """targets: (file#Lx-Ly, helper_name) pairs. Writes baseline/, candidate/, extract.json.
    Signatures and call sites longer than width are wrapped one argument per line."""
    grouped = {}
    for target, name in targets:
        path, lo, hi, digest = target_parts(target)
        if lo is None:
            raise ValueError("extraction needs an explicit line range")
        grouped.setdefault(path, []).append((lo, hi, name, digest))
    source = inputs(root, grouped)
    results, helpers = {}, []
    for path, wanted in sorted(grouped.items()):
        data = source[path]
        sha = hashlib.sha256(data).hexdigest()
        text = data.decode("utf-8")
        if "\r" in text:
            raise ValueError("only LF line endings are supported")
        tree = ast.parse(text)
        lines = text.split("\n")
        edits, names = [], set()
        for lo, hi, name, digest in sorted(wanted):
            if digest and digest != sha:
                raise ValueError("stale source URI")
            if name in names:
                raise ValueError("helper names must differ")
            names.add(name)
            info = _analyse(tree, lines, lo, hi, name)
            info["taken"] |= names
            definition, site = _render(text, lines, info, name, width)
            edits.append((first_line(info["block"][0]), info["block"][-1].end_lineno, len(edits), site))
            edits.append((first_line(info["outer"]), first_line(info["outer"]) - 1, len(edits),
                          definition.split("\n") + [""]))
            helpers.append({"path": path, "name": name, "function": info["qual"], "lines": [lo, hi],
                            "inputs": info["inputs"], "outputs": info["outputs"], "returns": info["returns"],
                            "untyped": [v for v in info["inputs"] if v not in info["types"]]
                            + (["return"] if info["returns"] or info["outputs"] else []),
                            "_info": info})
        # Apply bottom-up; inserts before a definition come after edits inside it at equal lines.
        # Later helpers inserted at the same line go first, so helpers keep block order.
        for start, end, _, new in sorted(edits, key=lambda e: (e[0], e[1] >= e[0], e[2]), reverse=True):
            lines[start - 1:end] = new
        candidate = "\n".join(lines)
        compile(candidate, path, "exec")
        for helper in helpers:
            if helper["path"] == path:
                _check(text, candidate, helper.pop("_info"), helper["name"])
        results[path] = (data, candidate.encode())
    out = Path(out)
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    for path, (old, new) in results.items():
        write(out, f"baseline/{path}", old)
        write(out, f"candidate/{path}", new)
    receipt = {"schema": "gitev.slm.extract/v1", "model": None,
               "inputs": {p: hashlib.sha256(d).hexdigest() for p, (d, _) in results.items()},
               "changed": sorted(results), "helpers": helpers, "publication_authorized": False}
    write(out, "extract.json", encoded(receipt))
    return receipt
