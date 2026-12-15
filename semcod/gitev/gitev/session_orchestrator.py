"""Foreground, explicitly approved local session orchestration."""
import json
import os
import time
from .session_control import identity, check_stop
import re
import uuid
import subprocess
import sys
from pathlib import Path


def run(config, args, *, executor=None, readiness=None, exporter=None):
    from .sandbox_transaction import execute_granted
    from .grant_files import load_credentials
    from .container_runtime import probe
    from .session_export import export
    if not args.trusted_local:
        raise ValueError('explicit --trusted-local required')
    if not all((args.plan, args.suite, args.roots, args.image)):
        raise ValueError('plan, suite, roots and image required')
    root = Path(config['root']).resolve()
    paths = [Path(config[k]).resolve() for k in ('source','target')]
    projects = {p.relative_to(root).as_posix(): str(p) for p in paths}
    if len(projects)!=2 or any(not re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+', k) for k in projects):
        raise ValueError('source and target must be org/repo directories')
    if any(p.is_relative_to(q) for p,q in (paths,paths[::-1])):
        raise ValueError('overlapping projects')
    load = lambda p: json.loads(Path(p).read_text())
    plan, roots = load(args.plan), load(args.roots)
    policy = load(args.local_policy) if getattr(args, "local_policy", None) else None
    if policy is None:
        raise ValueError("local policy required")
    from .executor_policy import LocalPolicy
    LocalPolicy(policy, plan, projects)
    if args.model_repair_file:
        raise ValueError("implicit repairs denied under local policy")
    if set(roots)!=set(projects):
        raise ValueError('roots must match configured projects')
    if not re.fullmatch(r'[^\s,]+@sha256:[0-9a-f]{64}',args.image) or args.image.startswith('-'):
        raise ValueError('digest-pinned image required')
    urt = {}
    if getattr(args, "urt_state", None) or getattr(args, "urt_principal", None):
        if not (args.urt_state and args.urt_principal and args.urt_principal.strip()):
            raise ValueError("URTLog state and principal required together")
        urt = dict(urt_state=args.urt_state, urt_principal=args.urt_principal)
    if getattr(args, 'central', False):
        from .central_authority import execute_central
        if getattr(args, 'trust_file', None) or getattr(args, 'secure_state', None):
            raise ValueError('central profile forbids local credentials')
        credentials = {'envelope': load(args.grant)}
        execute_granted = execute_central
    else:
        credentials = load_credentials(getattr(args,"grant",None), getattr(args,"trust_file",None), getattr(args,"secure_state",None))
    if not (readiness or probe)(config['engine'])['ready']:
        raise ValueError('container engine unavailable')
    session = Path(config['state'])/'sessions'/uuid.uuid4().hex
    ledger = session.parent.parent / 'session-status'
    ledger.mkdir(parents=True, exist_ok=True)
    record = ledger / (session.name + '.json')
    def save(status):
        temp = record.with_suffix('.tmp')
        temp.write_text(json.dumps({'session':str(session),'status':status,'owner':identity(os.getpid()),'updated_at':time.time(),'publication_authorized':False}))
        temp.replace(record)
    save('running')
    observer = None
    try:
        if getattr(args, 'tui', False):
            if not sys.stdin.isatty() or not sys.stderr.isatty():
                raise ValueError('TUI requires an interactive terminal')
            observer = subprocess.Popen([sys.executable, '-c', 'from gitev.live_refactor import main; main()', '--session', str(session)], stdout=sys.stderr)
        result = (executor or execute_granted)(plan,projects,session,args.image,args.suite,roots,engine=config['engine'],record_replay=True,model_repair_file=args.model_repair_file,model_port=args.model_port,policy=policy,**urt,**credentials,cancel_check=lambda: check_stop(ledger / (session.name + '.stop')))
        save(result['status'])
    except BaseException:
        save('interrupted_or_failed')
        raise
    finally:
        if observer is not None and observer.poll() is None:
            observer.terminate()
            try:
                observer.wait(timeout=5)
            except subprocess.TimeoutExpired:
                observer.kill(); observer.wait()
    report = {'session':str(session),'status':result['status'],'publication_authorized':False}
    if args.export:
        try:
            (exporter or export)(session,session/'export',gif=args.gif)
            report['export']='completed'
        except Exception as exc:
            report['export']='failed'; report['export_error']=str(exc)
    return report
