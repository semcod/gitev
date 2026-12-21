import unittest,tempfile,pathlib,subprocess
from gitev import scan,analyze,symbols
class Test(unittest.TestCase):
 def test_history(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)
   def g(*a): subprocess.run(['git','-C',d,*a],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
   g('init'); g('config','user.email','test@example.org'); g('config','user.name','Test')
   for i in range(6):
    for name in ('a','b'): (p/(name+'.py')).write_text(f'def run():\n    return {i}\n')
    g('add','.'); g('commit','-m',str(i))
   (p/'other.py').write_text('x=1'); g('add','.'); g('commit','-m','unrelated')
   r=analyze(list(scan(p))); self.assertEqual(r['commits'],7); self.assertTrue(r['coupling']); self.assertTrue(any(x['entity'].endswith('a.py::run') and x['changes']==6 for x in r['hotspots']))
 def test_ast(self): self.assertEqual(symbols('def a():\n return 1'),symbols('def a():\n # comment\n return 1'))


class TestCochangeBackend(unittest.TestCase):
    def events(self):
        for i in range(10):
            entities = ['a.py', 'a.py::run', 'b.py', 'b.py::run'] if i < 6 else ['other.py']
            if i >= 8:
                entities += ['a.py', 'a.py::run']
                entities += ['large{}.py'.format(j) for j in range(101)]
            yield {'repo': 'example', 'sha': str(i), 'time': 1704067200 + i * 864000,
                   'entities': entities}

    def test_missing_optional_distribution_and_one_pass_input(self):
        from unittest.mock import patch

        with patch.dict('sys.modules', {'refactor_kernels': None}):
            result = analyze(self.events())
        self.assertEqual(result['commits'], 10)
        self.assertEqual(result['repositories'], {'example': 10})
        self.assertEqual([(edge['a'], edge['b'], edge['support']) for edge in result['coupling']],
                         [('example/a.py', 'example/b.py', 6),
                          ('example/a.py::run', 'example/b.py::run', 6)])
        row = next(row for row in result['hotspots'] if row['entity'] == 'example/a.py')
        self.assertEqual(row['changes'], 8)
        self.assertEqual(row['commits'], [str(i) for i in (*range(6), 8, 9)])

    def test_installed_backend_preserves_order_and_full_report(self):
        import importlib.util
        import json
        from unittest.mock import patch

        if importlib.util.find_spec('refactor_kernels') is None:
            self.skipTest('refactor-kernels wheel is not installed')
        from refactor_kernels import count_cochanges

        with patch('refactor_kernels.count_cochanges', wraps=count_cochanges) as kernel:
            native = analyze(self.events())
        kernel.assert_called_once()
        with patch.dict('sys.modules', {'refactor_kernels': None}):
            fallback = analyze(self.events())
        self.assertEqual(json.dumps(native), json.dumps(fallback))

    def test_installed_backend_failure_is_surfaced(self):
        from types import SimpleNamespace
        from unittest.mock import patch

        def fail(events):
            raise RuntimeError('invalid native artifact')

        with patch.dict('sys.modules', {'refactor_kernels': SimpleNamespace(count_cochanges=fail)}):
            with self.assertRaisesRegex(RuntimeError, 'invalid native artifact'):
                analyze(self.events())
