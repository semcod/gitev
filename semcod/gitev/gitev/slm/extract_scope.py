"""Scope and control-flow safeguards for deterministic statement extraction."""

import ast
from types import CodeType

from .slices import FUNCTIONS, first_line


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
        elif isinstance(child, (*FUNCTIONS, ast.ClassDef, ast.ExceptHandler, ast.MatchAs, ast.MatchStar)):
            if child.name:
                names.add(child.name)
        elif isinstance(child, ast.MatchMapping) and child.rest:
            names.add(child.rest)
    return names


def _loads(nodes):
    """Names read from the enclosing scope; lambda, comprehension and function locals are skipped."""
    found = set()

    def params_of(args):
        names = {a.arg for a in args.posonlyargs + args.args + args.kwonlyargs}
        if args.vararg:
            names.add(args.vararg.arg)
        if args.kwarg:
            names.add(args.kwarg.arg)
        return names

    def visit(node, bound):
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Load, ast.Del)):
            if node.id not in bound:
                found.add(node.id)
            return
        if isinstance(node, ast.Lambda):
            for default in (*node.args.defaults, *node.args.kw_defaults):
                if default is not None:
                    visit(default, bound)
            visit(node.body, bound | params_of(node.args))
            return
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
            local = set(bound)
            for index, generator in enumerate(node.generators):
                visit(generator.iter, bound if index == 0 else local)
                local |= _bound_names(generator.target)
                for condition in generator.ifs:
                    visit(condition, local)
            if isinstance(node, ast.DictComp):
                visit(node.key, local)
                visit(node.value, local)
            else:
                visit(node.elt, local)
            return
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = node.args
            params = [*args.posonlyargs, *args.args, *args.kwonlyargs, args.vararg, args.kwarg]
            annotations = [arg.annotation for arg in params if arg]
            for value in (*node.decorator_list, *args.defaults, *args.kw_defaults, *annotations, node.returns):
                if value is not None:
                    visit(value, bound)
            local = set(bound) | params_of(node.args)
            for stmt in node.body:
                local |= _bound_names(stmt)
            for stmt in node.body:
                visit(stmt, local)
            return
        if isinstance(node, ast.ClassDef):
            for value in (*node.decorator_list, *node.bases, *(k.value for k in node.keywords)):
                visit(value, bound)
            # A class namespace does not enclose its methods. Conservatively
            # retain outer reads even if a class attribute has the same name.
            for stmt in node.body:
                visit(stmt, bound)
            return
        for child in ast.iter_child_nodes(node):
            visit(child, bound)

    for node in nodes:
        visit(node, set())
    return found


def _writes(nodes):
    """A later deletion can empty a captured cell just like a reassignment."""
    names = set().union(*(_bound_names(stmt) for stmt in nodes))
    # Assignment expressions in comprehensions bind in the enclosing
    # function. A nested occurrence is grounds for conservative refusal.
    names.update(n.target.id for stmt in nodes for n in ast.walk(stmt) if isinstance(n, ast.NamedExpr))
    return names | {n.id for n in _walk_scope(nodes) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Del)}


def _children(code):
    return (obj for obj in code.co_consts if isinstance(obj, CodeType))


def check_closure_cells(fn, block, after, stores):
    """A fresh helper frame must not split a shared binding across two cells.

    Use the compiler's lexical scopes, never execute target code. A default
    argument capturing today's value differs from a read of a cell at call time.
    """
    if not any(isinstance(n, (*FUNCTIONS, ast.Lambda, ast.ClassDef, ast.GeneratorExp))
               for stmt in fn.body for n in ast.walk(stmt)):
        return
    module = ast.Module(body=[fn], type_ignores=[])
    code = compile(module, "<extract scope>", "exec", dont_inherit=True, optimize=0)
    owner = next((child for child in _children(code) if child.co_name == fn.name), None)
    if owner is None:
        raise ValueError("cannot establish closure scope for the selected function")
    lo, hi = first_line(block[0]), block[-1].end_lineno
    before, moved, later = set(), set(), set()
    for child in _children(owner):
        captured = set(owner.co_cellvars).intersection(child.co_freevars)
        if child.co_name in {"<listcomp>", "<dictcomp>", "<setcomp>"}:
            # Eager comprehensions complete here. Closures created in them can escape.
            captured &= set().union(*(obj.co_freevars for obj in _children(child)))
        if child.co_firstlineno < lo:
            before |= captured
        elif child.co_firstlineno <= hi:
            moved |= captured
        else:
            later |= captured
    conflict = (before & stores) | (moved & _writes(after))
    # A sibling callback can rebind a cell even when the immediate enclosing
    # statements have no Store node for that name.
    nonlocals = {name for n in ast.walk(fn) if isinstance(n, ast.Nonlocal) for name in n.names}
    if nonlocals:
        conflict |= nonlocals & (before | later) & (stores | _loads(block))
        conflict |= nonlocals & moved & (before | later | _loads(after))
    if conflict:
        raise ValueError("extraction could split a closure cell: " + ", ".join(sorted(conflict)))


def _name_unshadowed(tree, target, *, allowed_import_nodes=()):
    """True when nothing in *tree* binds, imports over, or deletes *target*."""
    allowed = set(allowed_import_nodes)
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id == target and not isinstance(node.ctx, ast.Load):
            return False
        if isinstance(node, ast.arg) and node.arg == target:
            return False
        if isinstance(node, ast.alias):
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if node not in allowed and any(
                (a.asname or a.name.partition(".")[0]) in {"*", target} for a in node.names
            ):
                return False
            continue
        if getattr(node, "name", None) == target or (
            isinstance(node, ast.MatchMapping) and node.rest == target
        ):
            return False
    return True


def _is_unshadowed_open(tree, call):
    return isinstance(call.func, ast.Name) and call.func.id == "open" and _name_unshadowed(tree, "open")


def _is_unshadowed_contextlib_nullcontext(tree, call):
    func = call.func
    if not (
        isinstance(func, ast.Attribute)
        and isinstance(func.value, ast.Name)
        and func.value.id == "contextlib"
        and func.attr == "nullcontext"
    ):
        return False
    imports = [
        node for node in tree.body
        if isinstance(node, ast.Import)
        and any(a.name == "contextlib" and a.asname is None for a in node.names)
    ]
    if not imports or not _name_unshadowed(tree, "contextlib", allowed_import_nodes=imports):
        return False
    return not any(
        isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id == "contextlib"
        and not isinstance(node.ctx, ast.Load)
        for node in ast.walk(tree)
    )


def _is_unshadowed_direct_nullcontext(tree, call):
    if not (isinstance(call.func, ast.Name) and call.func.id == "nullcontext"):
        return False
    imports = [
        node for node in tree.body
        if isinstance(node, ast.ImportFrom)
        and node.module == "contextlib"
        and node.level == 0
        and any(a.name == "nullcontext" and a.asname is None for a in node.names)
    ]
    return bool(imports) and _name_unshadowed(tree, "nullcontext", allowed_import_nodes=imports)


def is_non_suppressing_with(tree, container):
    """Recognize documented context managers guaranteed not to suppress body exceptions."""
    if not isinstance(container, ast.With):
        return False
    return all(
        isinstance(item.context_expr, ast.Call)
        and (
            _is_unshadowed_open(tree, item.context_expr)
            or _is_unshadowed_contextlib_nullcontext(tree, item.context_expr)
            or _is_unshadowed_direct_nullcontext(tree, item.context_expr)
        )
        for item in container.items
    )


def _only_final_write(stmt):
    """A plain assignment computes its RHS before publishing local names."""
    if isinstance(stmt, ast.Assign):
        return all(isinstance(t, ast.Name) for t in stmt.targets)
    return isinstance(stmt, (ast.AugAssign, ast.AnnAssign)) and isinstance(stmt.target, ast.Name)


def visible_on_suppression(tree, container, block, observed):
    """Defend the path where __exit__ resumes the caller after a partial block.

    A helper cannot return a value it assigned before raising. With an unknown
    context manager, only publish an observable local in the last operation.
    """
    if not observed or is_non_suppressing_with(tree, container):
        return set()
    risky = block[:-1] if _only_final_write(block[-1]) else block
    conflict = observed & _writes(risky)
    if conflict:
        raise ValueError("a suppressed exception could lose partial writes: " + ", ".join(sorted(conflict)))
    return observed
