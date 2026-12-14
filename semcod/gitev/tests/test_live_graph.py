import hashlib,json,tempfile,unittest
from pathlib import Path
from gitev.live_graph import projection
from uriops.discovery import digest

class LiveGraphTests(unittest.TestCase):
    def test_publication_switch_and_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/'registry').mkdir(); path=root/'graph-state.json'
            registry={'inventory':[]}; registry['revision']=digest(registry)
            (root/'registry/current.json').write_text(json.dumps(registry))
            def publish(sid):
                graph={'schema':'grapholog.graph.v1','snapshot_id':sid,'nodes':[{'id':x,'kind':'project','label':x} for x in ('org/a','org/b')],'edges':[]}
                data=json.dumps(graph).encode(); sha=hashlib.sha256(data).hexdigest(); name='graph-'+sha+'.json'; (root/name).write_bytes(data)
                path.write_text(json.dumps({'status':'ready','snapshot_id':sid,'graph_sha256':sha,'graph_file':name,'registry_revision':registry['revision']})); return root/name
            args=(path,['org/a','org/b'],[])
            publish('one'); self.assertEqual(projection(*args)['snapshot_id'],'one')
            f=publish('two'); self.assertEqual(projection(*args)['snapshot_id'],'two')
            f.write_text('{}'); self.assertEqual(projection(*args)['status'],'unavailable')
            publish('three'); path.write_text('{"status":"refreshing"}'); self.assertEqual(projection(*args)['status'],'refreshing')
            publish('four'); (root/'registry/current.json').write_text('{}'); self.assertEqual(projection(*args)['status'],'unavailable')
