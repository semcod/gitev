"""Bind an advisory hypothesis to a scoped, compiled extraction proposal."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from .architecture_decision import project, digest
from .extraction import generate
from uriops.epoch import validate_epoch


def prepare(report, decision, registry, root, spec, compiler):
    revision = registry['revision']
    validate_epoch(registry, revision, root)
    packet = project(report, revision, decision['projection']['scopes'])
    if packet != decision['projection'] or decision['status'] != 'advisory':
        raise ValueError('stale or absent advisory decision')
    selected = next((r for r in packet['candidates'] if r['choice'] == decision['choice']), None)
    if selected is None or selected != decision['selected']:
        raise ValueError('invalid selected hypothesis')
    if set(spec) - {'target','baselines','consumers'}:
        raise ValueError('unexpected specification fields')
    proposal = generate({'snapshot_id': digest(report), 'candidates': [dict(selected, status='review_hypothesis')]}, 0, revision=revision, **spec)
    if not set(proposal['required_scopes']) <= set(packet['scopes']):
        raise ValueError('target or consumer outside decision scope')
    # Compiler is an explicitly trusted local executable source, not model output.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp)/'proposal.refactor'
        source.write_text(proposal['dsl'])
        result = subprocess.run([sys.executable, str(Path(compiler).resolve()), str(source)], capture_output=True, text=True, check=True, timeout=30)
    plan = json.loads(result.stdout)
    if plan['source_sha256'] != proposal['dsl_sha256'] or plan['registry_revision'] != revision or plan['execution_authorized'] is not False:
        raise ValueError('compiler output mismatch')
    validate_epoch(registry, revision, root)
    return dict(status='compiled_review_only', hypothesis=selected['id'], proposal=proposal, plan=plan, plan_sha256=digest(plan), execution_authorized=False, publication_authorized=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('report','decision','registry','root','spec','compiler'): p.add_argument('--'+k,required=True)
    a=p.parse_args(); load=lambda x:json.loads(Path(x).read_text())
    print(json.dumps(prepare(load(a.report),load(a.decision),load(a.registry),a.root,load(a.spec),a.compiler),indent=2))

if __name__=='__main__': main()
