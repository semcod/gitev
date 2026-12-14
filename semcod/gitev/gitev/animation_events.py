"""Read-only projection of correlated URIBus receipts into animation frames."""
import json
from pathlib import Path


def project(path, trace):
    if not Path(path).exists():
        return []
    result = []
    with Path(path).open('rb') as stream:
        for raw in stream:
            if not raw.endswith(b'\n') or len(raw)>65536:
                continue
            try:
                item=json.loads(raw)
            except (ValueError, UnicodeError):
                continue
            if not isinstance(item,dict) or item.get('trace_id')!=trace:
                continue
            if item.get('kind')!='BUS_PLAN_RECEIPT':
                continue
            if not all(isinstance(item.get(k),str) and item[k] for k in ('plan_event_id','log_event_id','process_uri')):
                continue
            result.append({k:item[k] for k in ('plan_event_id','log_event_id','process_uri')})
            result=result[-20:]
    return result
