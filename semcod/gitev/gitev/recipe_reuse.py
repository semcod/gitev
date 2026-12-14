"""Read-only matching of learned import recipes against a scoped regression."""
import argparse
import hashlib
import json
from pathlib import Path
from .registry_evolution import digest, project
from .repair_loop import rewrite


def propose(registry, revision, text, diagnostics, old_module, new_module):
    project(registry, revision)  # integrity and epoch check
    if registry.get('schema') != 'gitev.recipe-registry-preview/v1':
        raise ValueError('unsupported registry')
    result = {'status':'blocked_evidence', 'revision':revision,
              'source_sha256':hashlib.sha256(text.encode()).hexdigest(),
              'candidates':[], 'execution_authorized':False, 'publication_authorized':False}
    changes = diagnostics.get('diff', {}).get('changes', [])
    if not changes or any(c.get('before') != 'pass' or c.get('after') not in ('pass','fail') for c in changes) or not any(c.get('after') == 'fail' and c.get('classification') == 'regression' for c in changes):
        return result
    result['status'] = 'no_match'
    for row in registry['entries']:
        recipe = row['recipe']
        if row.get('uri') != 'urn:gitev:recipe:'+digest(recipe):
            raise ValueError('recipe identity mismatch')
        if row.get('status') != 'static_candidate' or row.get('execution_authorized') is not False or row.get('registry_qualified') is not False:
            continue
        if recipe.get('operation') != 'refactor.rewrite_import' or recipe.get('arguments') != {'old_module':old_module,'new_module':new_module}:
            continue
        try:
            updated, count = rewrite(text, old_module, new_module)
        except (ValueError, SyntaxError):
            continue
        if count:
            result['candidates'].append({'uri':row['uri'], 'rewrites':count,'expected_sha256':hashlib.sha256(updated.encode()).hexdigest(), 'qualification':'static_only'})
    result['candidates'].sort(key=lambda x:x['uri'])
    if result['candidates']:
        result['status']='advisory_match'
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('registry','revision','file','diagnostics','old-module','new-module'):
        p.add_argument('--'+key,required=True)
    a=p.parse_args()
    print(json.dumps(propose(json.loads(Path(a.registry).read_text()),a.revision,Path(a.file).read_text(),json.loads(Path(a.diagnostics).read_text()),a.old_module,a.new_module),indent=2))

if __name__=='__main__': main()
