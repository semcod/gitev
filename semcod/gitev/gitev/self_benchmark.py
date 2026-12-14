"""Read-only workspace benchmark using the existing structural audit."""
import argparse
import ast
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from time import perf_counter
from .self_audit import audit


def benchmark(root):
    root = Path(root).resolve()
    start = perf_counter()
    report = audit(root / 'semcod/gitev')
    groups = defaultdict(list)
    files = 0
    errors = []
    for project in ('semcod/gitev', 'semcod/uriops'):
        package = root / project / project.split('/')[1]
        if not package.is_dir():
            raise ValueError(f'missing package: {project}')
        for path in sorted(package.glob('*.py')):
            if path.is_symlink():
                continue
            files += 1
            try:
                tree = ast.parse(path.read_bytes())
            except (OSError, SyntaxError, ValueError) as exc:
                errors.append({'path': str(path.relative_to(root)), 'error': type(exc).__name__})
                continue
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    key = hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest()
                    groups[key].append({'project': project, 'path': str(path.relative_to(root)), 'symbol': node.name, 'line': node.lineno})
    duplicates = [dict(sha256=k, occurrences=v) for k,v in sorted(groups.items()) if len({x['path'] for x in v}) > 1]
    return dict(schema='gitev.self_benchmark.v1', modules=len(report['modules']), lines=sum(x['lines'] for x in report['modules']), functions=sum(len(x['functions']) for x in report['modules']), internal_edges=sum(len(x['internal_dependencies']) for x in report['modules']), files_scanned=files, duplicate_groups=duplicates, audit=report, errors=errors, duration_seconds=round(perf_counter()-start,6), llm_calls=0, execution_authorized=False, publication_authorized=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True)
    print(json.dumps(benchmark(p.parse_args().root), indent=2))

if __name__ == '__main__':
    main()
