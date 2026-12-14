"""Read-only projection of typed DSL plans against observed disk snapshots."""
import json
from pathlib import Path
from .animation import snapshot

class PlanView:
    def __init__(self, plan, roots, projects):
        if plan.get('schema') != 'wellmanifest.refactoring/plan/v1' or plan.get('version') != 2:
            raise ValueError('typed plan required')
        if len(projects)!=2 or len(set(projects))!=2: raise ValueError('two distinct project IDs required')
        self.plan, self.projects = plan, projects
        self.baseline = [snapshot(p) for p in roots]
        seen=set()
        for step in plan['steps']:
            if step['id'] in seen or not set(step['after']) <= seen: raise ValueError('invalid DAG')
            seen.add(step['id'])
    def key(self, path, symbol):
        for i,p in enumerate(self.projects):
            if path.startswith(p+'/'):
                rel=path[len(p)+1:]
                if any(x in ('','.','..') for x in rel.split('/')): raise ValueError('invalid path')
                return i,rel+('::'+symbol if symbol else '')
        raise ValueError('outside observed projects')
    def rows(self, current):
        rows=[]
        for step in self.plan['steps']:
            status='PLANNED'; detail=''
            args=step.get('arguments',{})
            if step['operation'] in ('refactor.extract_function','refactor.move_symbol','refactor.move_file'):
                try:
                    i,a=self.key(args['source'],args.get('symbol')); j,b=self.key(args['target'],args.get('symbol'))
                    detail=f'{a} -> {b}'
                    old=self.baseline[i].get(a)
                    if old is not None and old!='error' and b not in self.baseline[j] and a not in current[i] and current[j].get(b)==old:
                        status='OBSERVED_MATCH'
                    elif old is not None and current[j].get(b)==old and a in current[i]: status='COPY_CANDIDATE'
                    elif a not in current[i] or b in current[j]: status='CHANGED_UNCONFIRMED'
                except (KeyError,ValueError,TypeError): status='OUTSIDE_VIEW'
            rows.append({'step':step['id'],'operation':step['operation'],'status':status,'detail':detail,'verified':False,'execution_authorized':False})
        return rows
