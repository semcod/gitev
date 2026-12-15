"""Read-only host preflight and disposable native Podman smoke test."""
import argparse
import json
import re
import subprocess
from pathlib import Path
from gitev.container_runtime import probe, execute

PAYLOAD = '''import json, os
try:
    open('/gitev-write-probe', 'w').close()
    readonly = False
except OSError as e:
    readonly = e.errno == 30
with open('/proc/self/status') as f:
    status = dict(line.split(':', 1) for line in f if ':' in line)
print(json.dumps(dict(readonly=readonly, nonroot=os.getuid()!=0,
    loopback_only=set(os.listdir('/sys/class/net')) == {'lo'},
    no_caps=int(status['CapEff'].strip(),16)==0,
    no_new_privs=status['NoNewPrivs'].strip()=='1')))
'''

def qualify(image):
    if not isinstance(image, str) or image.startswith('-') or not re.fullmatch(r'[a-zA-Z0-9./:_-]+@sha256:[a-f0-9]{64}', image):
        raise ValueError('digest-pinned image required')
    report = dict(schema='gitev.podman-qualification.v1', image=image, checks={}, production_ready=False, publication_authorized=False)
    checks = report['checks']
    checks['engine'] = probe('podman')['ready']
    if not checks['engine']:
        report['status']='blocked'; return report
    try:
        def run(args):
            return subprocess.run(['podman', *args], capture_output=True, text=True, timeout=20, check=True).stdout
        checks['rootless'] = run(['info','--format','{{.Host.Security.Rootless}}']).strip() == 'true'
        if not checks['rootless']:
            report['status']='blocked'; return report
        checks['local_image'] = False
        run(['image','inspect','--',image]); checks['local_image']=True
        cmd=['docker','run','--rm','--pull=never','--network=none','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges','--user=65534:65534','--cpus=1','--memory=512m','--pids-limit=128','--entrypoint','python',image,'-c',PAYLOAD]
        result=execute(cmd,engine='podman',capture_output=True,text=True,timeout=30,check=True)
        observed=json.loads(result.stdout)
        for key in ('readonly','nonroot','loopback_only','no_caps','no_new_privs'):
            checks[key]=observed.get(key) is True
    except (OSError, subprocess.SubprocessError, ValueError, RuntimeError) as exc:
        report['error']=type(exc).__name__
        report['status']='blocked'; return report
    report['status']='smoke_pass' if all(checks.values()) else 'blocked'
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--image',required=True); p.add_argument('--out',required=True,type=Path); a=p.parse_args()
    r=qualify(a.image)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open('x') as f: json.dump(r,f,indent=2)
    print(json.dumps(r,indent=2)); return 0 if r['status']=='smoke_pass' else 1

if __name__=='__main__': raise SystemExit(main())
