import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import Mock, patch

from gitev.orchestrate import main, run

class Orchestration(unittest.TestCase):
    def test_paths(self):
        for mode,expected in [('dry','explicit_apply_required'),('det','probes_passed'),('stop','decision_blocked'),('escalate','probes_passed'),('budget','budget_or_strategies_exhausted')]:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as d:
                healthy=False; calls=[]
                def probe(*a):
                    return {s:{'diff':{'changes':[{'before':'pass','after':'pass' if healthy or s=='target' else 'fail'}]}} for s in ('source','target')}
                def det(*a):
                    nonlocal healthy
                    healthy=True; return {'status':'probes_passed'}
                def decide(*a,**kw):
                    calls.append('d1'); return {'status':'blocked'} if mode=='stop' else {'status':'advisory','strategy':a[-1][0]}
                def patch(*a,**kw):
                    nonlocal healthy
                    calls.append(kw['model']); healthy=kw['model']=='qwen3:8b'; return {'status':'probes_passed' if healthy else 'repair_reverted'}
                r=run(d,'source','a.py','image','registry','root',apply=mode!='dry',old='a' if mode=='det' else None,new='b' if mode=='det' else None,budget=2 if mode=='budget' else 4,probe=probe,deterministic=det,decide=decide,patch=patch)
                self.assertEqual(r['status'],expected); self.assertFalse(r['publication_authorized'])
                if mode=='escalate': self.assertEqual(calls,['d1','qwen3:4b','d1','qwen3:8b'])
                if mode in ('dry','det'): self.assertEqual(calls,[])


class ExplicitGenerator(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.args = (directory.name, 'source', 'a.py', 'image', 'registry', 'root')
        self.decide = Mock(return_value={'status': 'advisory', 'strategy': 'qwen3.5:4b'})
        self.patch = Mock(return_value={'status': 'repair_reverted'})
        self.regression = {
            side: {'diff': {'changes': [{'before': 'pass', 'after': status}]}}
            for side, status in (('source', 'fail'), ('target', 'pass'))
        }

    def repair(self, *, budget=4, apply=True):
        return run(*self.args, model='qwen3.5:4b', apply=apply, budget=budget,
                   probe=lambda *_: self.regression, decide=self.decide, patch=self.patch)

    def test_explicit_generator_never_falls_back_after_revert(self):
        result = self.repair()
        self.decide.assert_called_once()
        self.assertEqual(self.decide.call_args.args[-1], ['qwen3.5:4b'])
        self.patch.assert_called_once()
        self.assertEqual(self.patch.call_args.kwargs['model'], 'qwen3.5:4b')
        self.assertEqual(result['status'], 'budget_or_strategies_exhausted')
        self.assertFalse(result['publication_authorized'])

    def test_decider_cannot_switch_generator_or_override_stop(self):
        for choice in ({'status': 'advisory', 'strategy': 'qwen3:4b'},
                       {'status': 'blocked', 'reason': 'MODEL_ABSTAINED'}):
            with self.subTest(choice=choice):
                self.decide.return_value = choice
                self.assertEqual(self.repair()['status'], 'decision_blocked')
                self.patch.assert_not_called()

    def test_explicit_generator_still_requires_opt_in_and_two_calls(self):
        self.assertEqual(self.repair(apply=False)['status'], 'explicit_apply_required')
        self.assertEqual(self.repair(budget=1)['status'], 'budget_or_strategies_exhausted')
        self.decide.assert_not_called()
        self.patch.assert_not_called()

    def test_unsupported_model_rejected_before_probes(self):
        probe = Mock()
        with self.assertRaises(ValueError):
            run(*self.args, model='unknown', apply=True, probe=probe)
        probe.assert_not_called()

    def test_cli_selects_only_supported_generators(self):
        args = ['--out', self.args[0], '--side', 'source', '--file', 'a.py',
                '--image', 'image', '--registry', 'registry', '--root', 'root']
        with patch('gitev.orchestrate.run', return_value={'status': 'probes_passed'}) as invoke:
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main([*args, '--model', 'qwen3.5:4b']), 0)
            self.assertEqual(invoke.call_args.kwargs['model'], 'qwen3.5:4b')
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                main([*args, '--model', 'unknown'])
            self.assertEqual(error.exception.code, 2)
            invoke.assert_called_once()
