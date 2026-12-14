"""Refresh Grapholog and registry as a paired, advisory CI projection."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from uriops.epoch import validate_epoch
from uriops.refresh import refresh


def publish(path, data):
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)


def refresh_graph(root, out, executable='grapholog', runner=subprocess.run):
    root, out = Path(root).resolve(), Path(out).resolve()
    if out.is_relative_to(root): raise ValueError('output must be outside workspace')
    out.mkdir(parents=True, exist_ok=True)
    with (out/'.graph.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        status = out/'graph-state.json'
        publish(status, b'{"status":"refreshing","execution_authorized":false}')
        try:
            result = refresh(root, out/'registry')
            snapshot = json.loads((out/'registry/current.json').read_text())
            validate_epoch(snapshot, result['revision'], root)
            with tempfile.TemporaryDirectory(dir=out) as tmp:
                tmp = Path(tmp)
                manifest = tmp/'projects.json'
                manifest.write_text(json.dumps({'schema':'grapholog.workspace-config.v1','projects':[{'id':r['project'],'path':str(root/r['project'])} for r in snapshot['inventory']]}))
                db = out/'grapholog.sqlite'
                export = tmp/'graph.json'
                runner([executable,'workspace','index','--manifest',str(manifest),'--db',str(db),'--cache-dir',str(out/'cache')],check=True,timeout=600)
                runner([executable,'workspace','export','--db',str(db),'--format','json','-o',str(export)],check=True,timeout=600)
                data = export.read_bytes(); graph = json.loads(data)
                if graph.get('schema') != 'grapholog.graph.v1' or not graph.get('snapshot_id'): raise ValueError('invalid graph export')
                labels = [n['label'] for n in graph['nodes'] if n['kind']=='project']
                if sorted(labels)!=sorted(r['project'] for r in snapshot['inventory']): raise ValueError('graph inventory mismatch')
                validate_epoch(snapshot,result['revision'],root)
                if json.loads((out/'registry/current.json').read_text())['revision']!=result['revision']: raise ValueError('registry changed')
                sha=hashlib.sha256(data).hexdigest()
                publish(out/('graph-'+sha+'.json'),data)
                state={'status':'ready','registry_revision':result['revision'],'snapshot_id':graph['snapshot_id'],'graph_sha256':sha,'graph_file':'graph-'+sha+'.json','execution_authorized':False}
                publish(status,json.dumps(state,sort_keys=True).encode())
                return state
        except BaseException:
            publish(status,b'{"status":"failed","execution_authorized":false}')
            raise


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--root',required=True); p.add_argument('--out',required=True); p.add_argument('--grapholog',default='grapholog'); a=p.parse_args()
    print(json.dumps(refresh_graph(a.root,a.out,a.grapholog)))

if __name__=='__main__': main()
