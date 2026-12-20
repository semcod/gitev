import argparse, ast, collections, itertools, json, os, pathlib, subprocess, urllib.request, re, hashlib, csv, math
from . import oqllm

def git(repo,*args):
    return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.PIPE).decode('utf-8','replace')

def symbols(source):
    try: tree=ast.parse(source)
    except (SyntaxError, ValueError): return {}
    result={}
    def visit(node,prefix=''):
        for child in ast.iter_child_nodes(node):
            if isinstance(child,(ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)):
                name=prefix+child.name
                if not isinstance(child,ast.ClassDef): result[name]=ast.dump(child,include_attributes=False)
                visit(child,name+'.')
            else: visit(child,prefix)
    visit(tree); return result

def blob(repo,rev,path):
    try: return git(repo,'show',rev+':'+path)
    except subprocess.CalledProcessError: return ''

def _changed_entities(repo, sha, parent, symbol_parser):
    # Raw object IDs keep even paths containing newlines out of the batch protocol.
    from .duplication import _read_blobs

    fields = iter(git(repo, 'diff-tree', '--root', '--no-commit-id', '-r',
                      '-M', '--raw', '--no-abbrev', '-z', sha).split('\0'))
    entities = []
    changes = []
    oids = {}
    for header in fields:
        if not header:
            break
        old_mode, new_mode, old, new, status = header[1:].split()
        path = next(fields)
        if status.startswith(('R', 'C')):
            path = next(fields)
        if not path.endswith(('.py', '.ts', '.tsx', '.js', '.rs', '.go', '.php', '.java', '.c', '.cpp', '.h')):
            continue
        entities.append(path)
        if path.endswith('.py'):
            changes.append((path, old, new))
            for mode, oid in ((old_mode, old), (new_mode, new)):
                if mode not in ('000000', '160000'):
                    oids[oid] = None

    blobs = _read_blobs(repo, oids)
    for path, old, new in changes:
        before = symbol_parser(blobs.get(old, b'').decode('utf-8', 'replace')) if parent else {}
        after = symbol_parser(blobs.get(new, b'').decode('utf-8', 'replace'))
        entities.extend(path + '::' + name for name in before.keys() | after.keys()
                        if before.get(name) != after.get(name))
    return entities


def scan(repo, since=None, all_refs=False, revisions=None, symbol_parser=symbols):
    args=['log','--no-merges','--reverse','--format=%H%x09%ct%x09%P']
    if since: args.append('--since='+since)
    if revisions is not None: args.extend(['--no-walk', *revisions])
    else: args.append('--all' if all_refs else 'HEAD')
    for line in git(repo,*args).splitlines():
        sha,ts,parents=line.split('\t'); parent=parents.split()[0] if parents else None
        entities = _changed_entities(repo, sha, parent, symbol_parser)
        yield {'repo':repo.name,'sha':sha,'time':int(ts),'entities':sorted(set(entities))}

def _cochange_pairs(events):
    try:
        from refactor_kernels import count_cochanges
    except ModuleNotFoundError as error:
        if error.name != 'refactor_kernels':
            raise
    else:
        return count_cochanges(events)

    pairs = collections.Counter()
    for keys in events:
        if len(keys) <= 100:
            for a, b in itertools.combinations(sorted(keys), 2):
                if ('::' in a) == ('::' in b):
                    pairs[a, b] += 1
    return pairs


def analyze(events):
    """Analyze history, using the optional installed Sorust kernel when present."""
    counts = collections.Counter()
    months = collections.defaultdict(collections.Counter)
    sizes = collections.defaultdict(list)
    total = collections.Counter()
    evidence = collections.defaultdict(list)

    def entity_batches():
        import datetime

        for event in events:
            month = datetime.datetime.fromtimestamp(
                event['time'], datetime.timezone.utc).strftime('%Y-%m')
            repo = event['repo']
            total[repo] += 1
            keys = [repo + '/' + entity for entity in event['entities']]
            file_count = len([key for key in keys if '::' not in key])
            for key in keys:
                counts[key] += 1
                months[key][month] += 1
                sizes[key].append(file_count)
                evidence[key].append(event['sha'])
            yield keys

    pairs = _cochange_pairs(entity_batches())
    edges=[]
    for (a,b),n in pairs.items():
        if n < 3:
            continue
        j=n/(counts[a]+counts[b]-n); lift=n*total[a.split('/')[0]]/(counts[a]*counts[b])
        if j>=.5 and lift>1: edges.append(dict(a=a,b=b,support=n,jaccard=j,lift=lift))
    rows=[]
    for k,n in counts.most_common():
        s=sizes[k]; mid=len(s)//2; escalation=(sum(s[mid:])/len(s[mid:])/(sum(s[:mid])/mid)) if mid else 1
        rows.append(dict(entity=k,changes=n,active_months=len(months[k]),monthly=dict(months[k]),blast_growth=round(escalation,3),hotspot=n>=5 and len(months[k])>=2,commits=evidence[k]))
    graph=collections.defaultdict(set)
    for e in edges: graph[e['a']].add(e['b']); graph[e['b']].add(e['a'])
    groups=[]; seen=set()
    for node in sorted(graph):
        if node in seen: continue
        todo=[node]; group=set()
        while todo:
            x=todo.pop()
            if x in group: continue
            group.add(x); todo.extend(graph[x]-group)
        seen.update(group)
        groups.append({'entities':sorted(group),'recommendation':'review module boundary; verify dependencies and independent lifecycle'})
    return dict(commits=sum(total.values()),repositories=dict(total),hotspots=rows,coupling=edges,candidates=groups)

def discover(org):
    page=1
    while True:
        req=urllib.request.Request(f'https://api.github.com/orgs/{org}/repos?per_page=100&page={page}',headers={'Accept':'application/vnd.github+json','User-Agent':'gitev'})
        if os.getenv('GITHUB_TOKEN'): req.add_header('Authorization','Bearer '+os.environ['GITHUB_TOKEN'])
        with urllib.request.urlopen(req,timeout=60) as response: data=json.load(response)
        if not data: break
        yield from data; page+=1

def main():
    import sys
    if sys.argv[1:2] and sys.argv[1] in ('ask', 'tasks', 'request', 'api-registry'):
        from .ask import main as ask_main
        raise SystemExit(ask_main(sys.argv[1:]))
    if sys.argv[1:2] and sys.argv[1] in ('init','doctor','discover','status','start','plan','stop'):
        from .runtime_launcher import main as runtime_main
        raise SystemExit(runtime_main(sys.argv[1:]))
    if sys.argv[1:2] == ["refactor"]:
        from .refactor_cli import main as refactor_main
        raise SystemExit(refactor_main(sys.argv[2:]))
    p=argparse.ArgumentParser(); p.add_argument('--org'); p.add_argument('--repos',type=pathlib.Path,default=pathlib.Path('repos')); p.add_argument('--out',type=pathlib.Path,default=pathlib.Path('report')); p.add_argument('--since'); p.add_argument('--all-refs',action='store_true'); p.add_argument('--no-llm',action='store_true'); p.add_argument('--model',default='d1:2b'); p.add_argument('--oqllm-url','--ollama-url',dest='ollama_url',default=oqllm.ORIGIN); p.add_argument('--decision-limit',type=int,default=30); a=p.parse_args(); a.repos.mkdir(parents=True,exist_ok=True); errors=[]; events=[]
    if a.org:
        for r in discover(a.org):
            if r['fork'] or r['archived']: continue
            dest=a.repos/r['name']
            try:
                if dest.exists(): git(dest,'fetch','--all','--prune'); git(dest,'merge','--ff-only','origin/'+r['default_branch'])
                else: subprocess.run(['git','clone','--',r['clone_url'],str(dest)],check=True)
            except (subprocess.CalledProcessError,OSError) as exc: errors.append({'repo':r['name'],'error':str(exc)})
    for repo in sorted(a.repos.iterdir()):
        if not (repo/'.git').exists(): continue
        try: events.extend(scan(repo,a.since,a.all_refs))
        except (subprocess.CalledProcessError,OSError) as exc: errors.append({'repo':repo.name,'error':str(exc)})
    result=analyze(events); result['errors']=errors; a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'report.json').write_text(json.dumps(result,indent=2)); (a.out/'events.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in events))
    with (a.out/'hotspots.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['entity','changes','active_months','blast_growth','hotspot'],extrasaction='ignore'); w.writeheader(); w.writerows(result['hotspots'])
    if not a.no_llm:
        from .decision import decide
        decisions=decide(result,a.model,a.ollama_url,max(0,a.decision_limit))
        (a.out/'decisions.json').write_text(json.dumps(decisions,indent=2))
        from .registry import store
        store(a.out/'hypotheses.sqlite3', decisions)
        if any(d['status']=='unavailable' for d in decisions): print('Warning: some OQLLM decisions unavailable; see decisions.json')
    print(json.dumps({k:result[k] for k in ('commits','repositories','errors')},indent=2))
    if errors or not events: raise SystemExit(1)
