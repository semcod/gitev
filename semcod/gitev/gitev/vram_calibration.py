"""Advisory calibration from externally collected peak VRAM observations."""
import argparse
import json
import sqlite3
from pathlib import Path
from contextlib import closing
from .vram_estimation import prepare, positive


def key(row):
    fields = ('model', 'model_digest', 'device', 'runtime')
    values = [row[k] for k in fields]
    if any(not isinstance(v, str) or not v.strip() for v in values):
        raise ValueError('missing measurement identity')
    return json.dumps(values + [positive(row['context_tokens']), positive(row.get('parallel', 1))])


def calibrate(db, jobs, profiles, observations=()):
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute('CREATE TABLE IF NOT EXISTS vram_samples (id TEXT PRIMARY KEY, identity TEXT NOT NULL, peak INTEGER NOT NULL)')
        for row in observations:
            identity = key(row)
            peak = positive(row['peak_mib'])
            sample = row['id']
            if not isinstance(sample, str) or not sample.strip():
                raise ValueError('invalid sample id')
            old = conn.execute('SELECT identity, peak FROM vram_samples WHERE id=?', (sample,)).fetchone()
            if old is not None and old != (identity, peak):
                raise ValueError('conflicting sample')
            conn.execute('INSERT OR IGNORE INTO vram_samples VALUES (?,?,?)', (sample, identity, peak))
        result = prepare(jobs, profiles)
        for job in result:
            identity = key(job)
            count, peak = conn.execute('SELECT COUNT(*), MAX(peak) FROM vram_samples WHERE identity=?', (identity,)).fetchone()
            floor = positive(job['required_mib'])
            job['required_mib'] = max(floor, (peak * 120 + 99)//100 if peak else floor)
            job['calibration'] = dict(samples=count, observed_peak_mib=peak, baseline_mib=floor, authenticated=False)
        return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('db', 'jobs', 'profiles'):
        p.add_argument('--'+name, required=True)
    p.add_argument('--observations')
    a = p.parse_args()
    read = lambda path: json.loads(Path(path).read_text())
    print(json.dumps(calibrate(a.db, read(a.jobs), read(a.profiles), read(a.observations) if a.observations else []), indent=2))

if __name__ == '__main__': main()
