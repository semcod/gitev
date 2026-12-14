"""Conservative structural similarity candidates, not semantic equivalence."""
import argparse
import ast
import collections
import json
from pathlib import Path
from .duplication import digest, run_git
from .mesh_analysis import plan, repository


def fingerprints(raw):
    tree = ast.parse(raw)
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        # Restrict normalization to positional-only parameters in simple bodies.
        # Preserve globals, attributes, literals, keyword names and all operators.
        args = node.args
        forbidden = (ast.Call, ast.Lambda, ast.FunctionDef, ast.AsyncFunctionDef,
                     ast.ClassDef, ast.Global, ast.Nonlocal, ast.comprehension,
                     ast.NamedExpr, ast.Import, ast.ImportFrom, ast.Match,
                     ast.ExceptHandler)
        if node.decorator_list or node.returns or args.args or args.kwonlyargs or args.vararg or args.kwarg or args.defaults or any(a.annotation for a in args.posonlyargs):
            continue
        if any(isinstance(n, forbidden) for stmt in node.body for n in ast.walk(stmt)):
            continue
        if any(isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)) for stmt in node.body for n in ast.walk(stmt)):
            continue
        mapping = {a.arg: str(i) for i, a in enumerate(args.posonlyargs)}
        # Use a tagged representation rather than names that might collide with globals.
        def encode(n):
            if isinstance(n, ast.Name) and n.id in mapping:
                return ['parameter', mapping[n.id], type(n.ctx).__name__]
            if isinstance(n, ast.arg):
                return ['argument', mapping[n.arg]]
            if isinstance(n, ast.AST):
                return [type(n).__name__, [[k, encode(v)] for k,v in ast.iter_fields(n) if k != 'name' or n is not node]]
            if isinstance(n, list):
                return [encode(v) for v in n]
            return repr(n)
        yield node.name, node.lineno, digest(json.dumps(encode(node), ensure_ascii=True).encode())


def analyze(root, orgs):
    groups = collections.defaultdict(list)
    cache = {}
    errors = []
    jobs = [j for org in sorted(set(orgs)) for j in plan(root, org)]
    for job in jobs:
        repo = repository(root, job['project'])
        for entry in run_git(repo, 'ls-tree', '-r', '-z', job['commit']).split(b'\0'):
            if not entry:
                continue
            meta, path = entry.split(b'\t', 1)
            mode, kind, oid = meta.split()
            if kind != b'blob' or mode not in (b'100644', b'100755') or not path.endswith(b'.py'):
                continue
            raw = run_git(repo, 'cat-file', 'blob', oid.decode('ascii'))
            key = digest(raw)
            loc = dict(project=job['project'], commit=job['commit'], path=path.decode('utf-8','surrogateescape'))
            if key not in cache:
                try:
                    cache[key] = list(fingerprints(raw))
                except (SyntaxError, ValueError, UnicodeError):
                    cache[key] = None
            if cache[key] is None:
                errors.append(loc)
                continue
            for name, line, fp in cache[key]:
                groups[fp].append(dict(loc, symbol=name, line=line))
    return dict(schema='gitev.structural_similarity.v1', repositories=len(jobs), unique_contents=len(cache), parse_errors=errors,
                candidates=[dict(sha256=k, occurrences=v) for k,v in sorted(groups.items()) if len({x['project'] for x in v})>1],
                behavioral_verified=False, execution_authorized=False, publication_authorized=False)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--org', action='append', required=True)
    a = p.parse_args(argv)
    print(json.dumps(analyze(a.root,a.org), indent=2, sort_keys=True))

if __name__ == '__main__':
    main()
