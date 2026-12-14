import unittest
from gitev.grapholog_bridge import project_graph

class GraphTest(unittest.TestCase):
    def test_exact_identity(self):
        g={'schema':'grapholog.graph.v1','snapshot_id':'abc','nodes':[{'id':'p','kind':'project','label':'org/a'},{'id':'q','kind':'project','label':'org/b'},{'id':'s','kind':'symbol','project_id':'p','path':'a.py','symbol':{'qualname':'parse'}},{'id':'t','kind':'symbol','project_id':'q','path':'b.py','symbol':{'qualname':'caller'}}],'edges':[{'id':'e','kind':'calls','source':'t','target':'s'}]}
        r=project_graph(g,['org/a','org/b'],['a.py::parse'])
        self.assertEqual(r['reference_hints'][1],{'b.py':['calls']})
        self.assertFalse(r['execution_authorized'])
        self.assertEqual(project_graph(g,['org/a','org/b'],['other.py::parse'])['selected_count'],0)
        with self.assertRaises(ValueError): project_graph(g,['org/a','org/c'],[])
