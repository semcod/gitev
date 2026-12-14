"""Read-only timeline of local event projections; not a verified URTLog chain."""
import argparse
import json
import math
from collections import deque
from pathlib import Path
import time


def clean(value):
    return ''.join(c if c.isprintable() else '?' for c in str(value))[:1800]


def read_timeline(path, trace, limit=1000):
    if not 1 <= limit <= 100000:
        raise ValueError('invalid limit')
    rows = deque(maxlen=limit)
    with Path(path).open('rb') as stream:
        while raw := stream.readline(65537):
            if not raw.endswith(b'\n'):
                while raw and not raw.endswith(b'\n'):
                    raw = stream.readline(65537)
                continue
            try:
                event = json.loads(raw)
            except (ValueError, UnicodeError):
                continue
            if not isinstance(event, dict) or event.get('trace_id') != trace:
                continue
            ts = event.get('timestamp')
            if not isinstance(ts, (float, int)) or isinstance(ts, bool) or not math.isfinite(ts):
                continue
            panel = event.get('panel')
            if panel not in ('architecture', 'logs', 'models', 'policy'):
                continue
            row = dict(timestamp=ts, panel=panel, message=clean(event.get('message', '')), status='observed_unverified')
            for key in ('kind', 'plan_event_id', 'log_event_id', 'process_uri'):
                if isinstance(event.get(key), str):
                    row[key] = clean(event[key])
            rows.append(row)
    return list(rows)


def render(rows):
    start = rows[0]['timestamp'] if rows else 0
    lines = ['LOCAL TIMELINE | evidence not independently verified']
    for row in rows:
        lines.append(f"{row['timestamp']-start:+10.3f}s {row['panel']:12} {row['message']}")
        if row.get('plan_event_id') or row.get('log_event_id'):
            lines.append('  PLAN '+row.get('plan_event_id','?')+' LOG '+row.get('log_event_id','?'))
    return '\n'.join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--events', required=True)
    p.add_argument('--trace', required=True)
    p.add_argument('--limit', type=int, default=1000)
    p.add_argument('--follow', action='store_true')
    p.add_argument('--json', action='store_true')
    a = p.parse_args()
    previous = None
    try:
        while True:
            rows = read_timeline(a.events, a.trace, a.limit) if Path(a.events).exists() else []
            if rows != previous:
                print(json.dumps(rows, ensure_ascii=True) if a.json else render(rows), flush=True)
                previous = rows
            if not a.follow:
                break
            time.sleep(.5)
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
