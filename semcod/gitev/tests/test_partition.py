import unittest
from gitev.partition import partition

class PartitionTest(unittest.TestCase):
    def fixture(self):
        graph={'schema':'grapholog.graph.v1','snapshot_id':'fixture','nodes':[{'id':'p','kind':'project','label':'semcod/a'}]+[{'id':x,'kind':'symbol','project_id':'p','path':'core.py','symbol':{'qualname':x}} for x in 'abc'],'edges':[{'source':'a','target':'b','kind':'calls'},{'source':'b','target':'c','kind':'calls'}]}
        history={'hotspots':[{'entity':'semcod/a/core.py::'+x,'commits':cs,'changes':len(cs),'review_candidate':True} for x,cs in [('a',['1','2']),('b',['1','2']),('c',['3'])]]}
        return graph,history
    def test_partition(self):
        g,h=self.fixture(); r=partition(g,h)
        self.assertEqual(len(r['candidates']),1)
        self.assertEqual(r['candidates'][0]['outgoing_edges'],1)
        self.assertEqual(r['candidates'][0]['observed_edge_retention'],.5)
        self.assertFalse(r['execution_authorized'])
    def test_no_history(self):
        g,h=self.fixture(); self.assertEqual(partition(g,{'hotspots':[]})['candidates'],[])
    def test_dangling(self):
        g,h=self.fixture(); g['edges'][0]['target']='missing'
        with self.assertRaises(ValueError): partition(g,h)
