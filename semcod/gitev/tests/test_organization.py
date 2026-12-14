import json
import tempfile
import unittest
from pathlib import Path
from gitev.organization import load, compare, lines
from uriops.discovery import digest

class OrganizationTest(unittest.TestCase):
    def test_evolution(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'current.json'
            def write(names, edges):
                data={'inventory':[dict(project=n,files=1,tree_digest=n) for n in names], 'symbols':[dict(project=n) for n in names], 'dependency_graph':{'edges':edges}}
                p.write_text(json.dumps(dict(data,revision=digest(data))))
                return load(p)
            a=write(['org/a','org/old'],[['org/a','org/old']])
            b=write(['org/a','org/new'],[['org/a','org/new']])
            v=compare(a,b,{'projects':['org/a','org/new','org/future']})
            self.assertEqual({r['project']:r['mark'] for r in v['rows']},{'org/a':' ','org/new':'+','org/old':'-','org/future':' '})
            self.assertEqual(v['edges_added'],[('org/a','org/new')])
            self.assertFalse(v['execution_authorized'])
            self.assertTrue(list(lines(v)))
            data=json.loads(p.read_text()); data['symbols']=[]; p.write_text(json.dumps(data))
            with self.assertRaises(ValueError): load(p)
