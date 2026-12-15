"""Local preview launcher; no automatic publication or model execution."""
import argparse
import json
import os
import shutil
from pathlib import Path


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    init = sub.add_parser('init')
    for key in ('root','source','target','state'):
        init.add_argument('--'+key, required=True)
    init.add_argument('--engine', choices=['docker','podman'], default='podman')
    for name in ('doctor','discover','status','start','plan','stop'):
        s = sub.add_parser(name); s.add_argument('--config', required=True)
    sub.choices['doctor'].add_argument('--lease-endpoint')
    lease = sub.add_parser('lease')
    lease.add_argument('--endpoint')
    lease.add_argument('--db')
    lease.add_argument('action', choices=['health', 'get'])
    lease.add_argument('--repo')
    lease.add_argument('--ticket')
    for key in ('target-file','compiler','out'):
        sub.choices['plan'].add_argument('--'+key, required=True)
    sub.choices['stop'].add_argument('--session-id', required=True)
    start = sub.choices["start"]
    for key in ("plan","suite","roots","image","model-repair-file","local-policy","grant","trust-file","secure-state","urt-state","urt-principal"):
        start.add_argument("--"+key)
    start.add_argument("--model-port",type=int,default=11434)
    for key in ("trusted-local","export","gif","tui","central"):
        start.add_argument("--"+key,action="store_true")
    a = p.parse_args(argv)
    try:
        if a.command == 'init':
            root, source, target, state = [Path(getattr(a,k)).expanduser().resolve() for k in ('root','source','target','state')]
            if not root.is_dir() or not source.is_dir() or not target.is_dir() or source == target or not source.is_relative_to(root) or not target.is_relative_to(root) or state.is_relative_to(root) or root.is_relative_to(state):
                raise ValueError('distinct existing projects inside root and separate state required')
            state.mkdir(parents=True, exist_ok=True)
            config = dict(schema='gitev.runtime.v1',root=str(root),source=str(source),target=str(target),state=str(state),engine=a.engine,publication_authorized=False)
            with (state/'runtime.json').open('x') as f: json.dump(config,f,indent=2)
            result=config
        elif a.command == 'lease':
            from .lease_mesh import TellMeshLeaseClient
            client = TellMeshLeaseClient(endpoint=a.endpoint, db_path=a.db)
            if a.action == 'health':
                result = client.health()
            else:
                if not a.repo or not a.ticket:
                    raise ValueError('lease get requires --repo and --ticket')
                result = client.get(a.repo, a.ticket)
            print(json.dumps(result, indent=2)); return 0 if result.get('ok') else 1
        else:
            config=json.loads(Path(a.config).read_text()); root,source,target,state=[Path(config[k]).resolve() for k in ('root','source','target','state')]
            if config.get('schema')!='gitev.runtime.v1' or config.get('publication_authorized') is not False or config.get('engine') not in ('docker','podman') or state.is_relative_to(root) or root.is_relative_to(state) or source==target or not all(x.is_dir() and x.is_relative_to(root) for x in (source,target)):
                raise ValueError('invalid runtime configuration')
            if a.command=='plan':
                from .automatic_plan import propose
                result=propose(config,a.target_file,a.compiler,a.out)
            elif a.command=='doctor':
                from .container_runtime import probe
                from .lease_mesh import TellMeshLeaseClient
                lease_ep = (a.lease_endpoint or os.environ.get('TELLMESH_LEASE_ENDPOINT', '')).strip()
                if not lease_ep:
                    tellmesh_lease = {'configured': False, 'ready': False}
                else:
                    try:
                        probe_res = TellMeshLeaseClient(endpoint=lease_ep).health()
                        tellmesh_lease = {
                            'configured': True,
                            'ready': bool(probe_res.get('ok')),
                            'endpoint': lease_ep,
                            'health': probe_res,
                        }
                    except (ValueError, RuntimeError, OSError) as exc:
                        tellmesh_lease = {
                            'configured': True,
                            'ready': False,
                            'endpoint': lease_ep,
                            'error': str(exc),
                        }
                result=dict(container=probe(config['engine']),git=bool(shutil.which('git')),ollama_cli=bool(shutil.which('ollama')),gpu_cli=bool(shutil.which('nvidia-smi')),tellmesh_lease=tellmesh_lease,production_ready=False)
            elif a.command=='discover':
                from uriops.refresh import refresh
                result=refresh(root,state/'registry')
            elif a.command=='start' and (a.plan or a.trusted_local or a.suite or a.roots or a.image or a.export or a.gif or a.model_repair_file or a.tui or a.local_policy or a.grant or a.trust_file or a.secure_state or a.urt_state or a.urt_principal or a.central):
                from .session_orchestrator import run
                result=run(config,a)
                print(json.dumps(result,indent=2)); return 0 if result['status']=='sandbox_candidate' else 1
            elif a.command=='stop':
                from .session_control import request_stop
                result=request_stop(state,a.session_id)
            elif a.command=='status':
                from .session_control import inspect
                records = state/'session-status'
                result=dict(status='preview', sessions=[inspect(json.loads(p.read_text())) for p in sorted(records.glob('*.json'))], publication_authorized=False)
            else:
                result=dict(config=config,registry_exists=(state/'registry/current.json').is_file(),status='preview',execution_authorized=False)
        print(json.dumps(result,indent=2)); return 0
    except (ValueError,OSError,KeyError,RuntimeError) as exc:
        print(json.dumps({'status':'blocked','error':str(exc)})); return 2


if __name__ == '__main__':
    raise SystemExit(main())
