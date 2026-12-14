"""Conservative static reference hints for animation; never proof of dependency."""
import ast
import tokenize
from pathlib import Path


def references(root, names):
    result = {}
    for path in sorted(Path(root).rglob('*.py')):
        rel = path.relative_to(root)
        if any(p.startswith('.') or p in {'__pycache__','node_modules','build','dist'} for p in rel.parts):
            continue
        if path.is_symlink() or any(p.is_symlink() for p in path.parents if p != Path(root).parent):
            continue
        try:
            with tokenize.open(path) as stream:
                tree = ast.parse(stream.read())
        except (OSError, SyntaxError, UnicodeError):
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name = getattr(node.func, 'id', getattr(node.func, 'attr', None))
                if name in names:
                    result.setdefault(rel.as_posix(), set()).add(name)
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    if alias.name in names:
                        result.setdefault(rel.as_posix(), set()).add(alias.name)
    return {k: sorted(v) for k,v in sorted(result.items())}


def enrich(frame, roots, planned=()):
    names = {key.split('::')[-1].split('.')[-1] for key in planned if '::' in key}
    names.update(a.split('::')[-1].split('.')[-1] for a,b in frame['move_candidates'] if '::' in a)
    frame['reference_hints'] = [references(root,names) if names else {} for root in roots]
    frame['planned_symbols'] = list(planned)
    return frame
