"""Local Linux worker observations; advisory, not authenticated."""
import argparse
import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from .mesh_analysis import plan


def probe(args):
    try:
        return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL, timeout=5).strip()
    except (OSError, subprocess.SubprocessError):
        return None


def memory():
    try:
        for line in Path('/proc/meminfo').read_text().splitlines():
            if line.startswith('MemAvailable:'):
                return int(line.split()[1]) // 1024
    except (OSError, ValueError):
        pass
    return None


def observe(root, orgs, worker_id, epoch, slots, busy):
    if not worker_id or not epoch or not 0 <= busy <= slots:
        raise ValueError('invalid worker configuration')
    repos, errors = {}, []
    for org in sorted(set(orgs)):
        try:
            repos.update({j['project']: j['commit'] for j in plan(root, org)})
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            errors.append(org)
    ram = memory()
    gpu = probe(['nvidia-smi','--query-gpu=index,name,memory.total,memory.free','--format=csv,noheader,nounits'])
    models = probe(['ollama','list'])
    loaded = probe(['ollama','ps'])
    try:
        cpu = len(os.sched_getaffinity(0))
    except AttributeError:
        cpu = os.cpu_count()
    return dict(id=worker_id, epoch=epoch, observed_at=int(time.time()), slots=slots,
                busy=busy, ram_mb=ram if ram is not None else 0,
                operations=['proc://gitev/history/analyze/v1'] if repos else [],
                repositories=repos, discovery_errors=errors, cpu_count=cpu,
                load_average=list(os.getloadavg()) if hasattr(os,'getloadavg') else None,
                memory_observed=ram is not None, gpu_observation=gpu,
                ollama_observation=models, ollama_loaded_observation=loaded, docker_cli=bool(shutil.which('docker')),
                podman_cli=bool(shutil.which('podman')), authenticated=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('root','id','epoch'): p.add_argument('--'+k,required=True)
    p.add_argument('--org',action='append',required=True)
    p.add_argument('--slots',type=int,required=True)
    p.add_argument('--busy',type=int,required=True)
    a=p.parse_args()
    print(json.dumps([observe(a.root,a.org,a.id,a.epoch,a.slots,a.busy)],indent=2))

if __name__=='__main__': main()
