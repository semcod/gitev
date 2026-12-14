"""Replay a learned import recipe in detached worktrees; review only."""
import argparse
import json
from pathlib import Path
from .experience_qualification import qualify
from .urt_learning import digest
from .repair_loop import rewrite
from .worktrees import prepare, git


def promote(rows, problem, environment, recipe_sha, project, root, source, expected_sha, out):
    report = qualify(rows, problem, environment)
    matches = [c for c in report['candidates'] if c['recipe_sha256'] == recipe_sha and c['qualification'] == 'static_replay_only']
    if len(matches) != 1:
        raise ValueError('recipe not eligible')
    recipe = matches[0]['recipe']
    if recipe['operation'] != 'refactor.rewrite_import':
        raise ValueError('unsupported operation')
    rel = Path(source)
    if rel.is_absolute() or '..' in rel.parts or rel.suffix != '.py' or '.git' in rel.parts:
        raise ValueError('invalid source')
    root = Path(root).resolve(strict=True)
    if git(root, 'ls-files', '--', source) != source:
        raise ValueError('tracked source required')
    import hashlib
    def sha(data): return hashlib.sha256(data).hexdigest()
    if sha((root / rel).read_bytes()) != expected_sha:
        raise ValueError('source fingerprint mismatch')
    manifest = prepare({project: str(root)}, out)
    base = Path(out) / 'baseline' / project / rel
    target = Path(out) / 'candidate' / project / rel
    before = base.read_bytes()
    if sha(before) != expected_sha or target.read_bytes() != before:
        raise ValueError('snapshot mismatch')
    after, count = rewrite(before.decode('utf-8'), recipe['arguments']['old_module'], recipe['arguments']['new_module'])
    if not count or after.encode() == before:
        raise ValueError('no applicable rewrite')
    import ast
    ast.parse(after)
    target.write_bytes(after.encode())
    body = dict(schema='gitev.recipe-promotion.v1', status='worktree_review_only', recipe_sha256=recipe_sha, qualification_sha256=report['report_sha256'], project=project, source=source, commit=manifest['projects'][project]['commit'], before_sha256=sha(before), after_sha256=sha(target.read_bytes()), changes=count, dynamic_verified=False, evidence_authenticated=False, registry_qualified=False, execution_authorized=False, publication_authorized=False)
    result = dict(body, report_sha256=digest(body))
    (Path(out)/'recipe-promotion.json').write_text(json.dumps(result, indent=2))
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('export','problem','environment','recipe-sha','project','root','source','expected-sha','out'):
        p.add_argument('--'+key, required=True)
    p.add_argument('--trusted-local', action='store_true', required=True)
    a=p.parse_args()
    print(json.dumps(promote(json.loads(Path(a.export).read_text()),a.problem,a.environment,a.recipe_sha,a.project,a.root,a.source,a.expected_sha,a.out),indent=2))

if __name__ == '__main__': main()
