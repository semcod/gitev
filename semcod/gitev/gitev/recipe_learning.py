"""Mine inert import-rewrite recipe candidates from independently supplied examples."""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from .repair_loop import rewrite


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def mine(rows):
    groups = defaultdict(list)
    seen = {}
    conflicts = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'id','old_module','new_module','before','after','split'}:
            raise ValueError('invalid example fields')
        if any(not isinstance(v,str) or not v for v in row.values()) or row['split'] not in ('train','holdout'):
            raise ValueError('invalid example values')
        key = row['id']
        if key in seen and seen[key] != row:
            conflicts.add(key)
        seen[key] = row
    if conflicts:
        raise ValueError('conflicting example IDs')
    for row in seen.values():
        groups[row['old_module'],row['new_module']].append(row)
    result=[]
    for (old,new), examples in sorted(groups.items()):
        train=set(); holdout=set(); failures=[]
        for row in examples:
            fingerprint=digest(row['before'])
            try:
                output,count=rewrite(row['before'],old,new)
                passed=count>0 and output==row['after']
            except (ValueError,SyntaxError):
                passed=False
            if not passed:
                failures.append(row['id'])
            (train if row['split']=='train' else holdout).add(fingerprint)
        independent=holdout-train
        recipe={'operation':'refactor.rewrite_import','arguments':{'old_module':old,'new_module':new},'required_runtime_arguments':['source']}
        result.append({'recipe':recipe,'recipe_sha256':digest(json.dumps(recipe,sort_keys=True)), 'train_cases':len(train),'independent_holdout_cases':len(independent),'failed_examples':sorted(failures),'status':'replay_candidate' if len(train)>=2 and independent and not failures else 'insufficient_or_failed_replay','execution_authorized':False,'registry_qualified':False})
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--examples',required=True)
    args=p.parse_args(); print(json.dumps(mine(json.loads(Path(args.examples).read_text())),indent=2))

if __name__=='__main__': main()
