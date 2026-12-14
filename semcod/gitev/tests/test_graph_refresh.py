import json
import tempfile
import unittest
from pathlib import Path
from gitev.graph_refresh import refresh_graph

class GraphRefreshTests(unittest.TestCase):
    def test_pair_and_failure(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'workspace'; repo=root/'org'/'repo'; repo.mkdir(parents=True)
            (repo/'a.py').write_text('def f(): return 1\n')
            out=Path(d)/'out'
            def runner(args, **kw):
                if 'export' in args:
                    Path(args[-1]).write_text(json.dumps({'schema':'grapholog.graph.v1','snapshot_id':'sample','nodes':[{'kind':'project','label':'org/repo'}],'edges':[]}))
            state=refresh_graph(root,out,runner=runner)
            self.assertEqual(state['status'],'ready')
            self.assertTrue((out/state['graph_file']).exists())
            def broken(*a,**kw): raise RuntimeError('failed')
            with self.assertRaises(RuntimeError): refresh_graph(root,out,runner=broken)
            self.assertEqual(json.loads((out/'graph-state.json').read_text())['status'],'failed')
    def test_change_during_scan(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'workspace'; repo=root/'org'/'repo'; repo.mkdir(parents=True)
            def runner(args, **kw):
                if 'export' in args:
                    (repo/'a.py').write_text('x=1')
                    Path(args[-1]).write_text(json.dumps({'schema':'grapholog.graph.v1','snapshot_id':'sample','nodes':[{'kind':'project','label':'org/repo'}],'edges':[]}))
            with self.assertRaisesRegex(ValueError,'WORKSPACE_CHANGED'): refresh_graph(root,Path(d)/'out',runner=runner)
