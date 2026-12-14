"""Export review-only patches bound to the dynamic qualification snapshot."""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path
from .candidate_selection import select
from .four_state import inventory
from .worktrees import inspect


from .fingerprints import digest_bytes as digest


def export(session, destination):
    session = Path(session).resolve(strict=True)
    destination = Path(destination).resolve()
    if destination.is_relative_to(session) or session.is_relative_to(destination):
        raise ValueError('separate export directory required')
    raw = (session/'strategy-report.json').read_bytes()
    dynamic_raw = (session/'dynamic-qualification.json').read_bytes()
    report, dynamic = json.loads(raw), json.loads(dynamic_raw)
    ranking = select(report)['ranking']
    variants = ['baseline'] + [r['strategy'] for r in ranking]
    winner = dynamic['winner']
    if winner not in variants[1:]: raise ValueError('no eligible winner')
    baseline = dynamic['results']['baseline']; candidate = dynamic['results'][winner]
    if baseline['status'] != 'pass' or candidate['status'] != 'pass' or not baseline['tests'] or baseline['tests'] != candidate['tests']:
        raise ValueError('test evidence mismatch')
    projects = sorted(report['worktrees']['baseline'])
    import re
    if any(not re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_-][A-Za-z0-9_.-]*', k) for k in projects): raise ValueError('invalid project')
    def capture():
        if inspect(session) != report['worktrees']: raise ValueError('worktree drift')
        state = {v:{k:inventory(session/v/k) for k in projects} for v in variants}
        if digest(json.dumps(state,sort_keys=True).encode()) != dynamic['snapshot_sha256']: raise ValueError('snapshot drift')
        return state
    initial = capture(); patches = {}
    for key in projects:
        root = session/winner/key
        # Only tracked modifications; additions require a later explicit staging protocol.
        status = report['worktrees'][winner][key]['changes']
        if any(line.startswith('??') for line in status.splitlines()): raise ValueError('untracked changes unsupported')
        env = {k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
        patch = subprocess.run(['git','-C',str(root),'diff','--binary','--no-ext-diff','--no-textconv','HEAD','--'],env=env,check=True,capture_output=True,timeout=60).stdout
        if patch: patches[key] = patch
    if not patches: raise ValueError('empty promotion')
    if capture()!=initial or (session/'strategy-report.json').read_bytes()!=raw or (session/'dynamic-qualification.json').read_bytes()!=dynamic_raw: raise ValueError('session drift')
    destination.mkdir(mode=0o700,parents=True,exist_ok=False)
    entries = []
    for key, patch in patches.items():
        path = destination/key/'candidate.patch'; path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(patch)
        entries.append({'project':key,'commit':report['worktrees']['baseline'][key]['head'],'patch':str(path.relative_to(destination)),'sha256':digest(patch)})
    result = {'schema':'gitev.promotion.v1','status':'review_only','winner':winner,'strategy_sha256':digest(raw),'qualification_sha256':digest(dynamic_raw),'snapshot_sha256':dynamic['snapshot_sha256'],'patches':entries,'execution_authorized':False,'publication_authorized':False,'blockers':['authenticated_dynamic_evidence','contract_evidence','registry_epoch','policy_authority']}
    (destination/'promotion.json').write_text(json.dumps(result,indent=2)); return result


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--out',required=True); p.add_argument('--export',required=True); a=p.parse_args(); print(json.dumps(export(a.out,a.export),indent=2))

if __name__=='__main__': main()
