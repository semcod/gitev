"""Read-only phase routing and four-state tree projection."""
from pathlib import Path
from .animation import snapshot, frame, tree_rows
from .four_state import inventory
import json

ROUTES = {'SNAPSHOT_CREATED':'four-state', 'REGRESSION_DETECTED':'dashboard',
          'EVIDENCE_REQUIRED':'dashboard', 'BASELINE_FAILED':'dashboard',
          'NO_REGRESSION_DETECTED':'four-state', 'EXTRACTION_STARTED':'migration',
          'SYMBOL_EXTRACTED':'migration', 'SYMBOL_IMPORTED':'migration',
          'VALIDATION_PASSED':'four-state', 'ROLLBACK_COMPLETED':'migration',
          'PLAN_CREATED':'dsl'}

def route(event):
    kind=event.get('kind')
    return ROUTES.get(kind) if isinstance(kind,str) else None

def comparison(root):
    root=Path(root)
    manifest=json.loads((root/'manifest.json').read_text())
    result=[]
    for side in ('source','target'):
        baseline=root/'baseline'/side
        candidate=root/'candidate'/side
        if inventory(baseline)!=manifest[side]['files']:
            raise ValueError('baseline drift: '+side)
        a,b=snapshot(baseline),snapshot(candidate)
        rows=frame([a,{}],[b,{}])['rows'][0]
        result.extend([tree_rows([(' ',k) for k in sorted(a)]),tree_rows(rows)])
    return result
