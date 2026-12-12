import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / 'skills/skill-audit/scripts/audit.py'
SCORE = ROOT / 'skills/skill-eval/scripts/score.py'


class Tools(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.dest = self.tmp / "test install"

    def call(self, *args, status=0):
        run = subprocess.run([sys.executable, *args], capture_output=True, text=True)
        self.assertEqual(run.returncode, status, run.stderr + run.stdout)
        return run.stdout

    def test_install_and_audit(self):
        self.call(ROOT/'install.py', self.dest, '--dry-run')
        self.assertFalse(self.dest.exists())
        self.call(ROOT/'install.py', self.dest)
        result = json.loads(self.call(AUDIT, self.dest))
        self.assertEqual(len(result['packages']), 8)
        self.assertEqual(result['issues'], [])
        self.call(ROOT/'install.py', self.dest, status=2)

    def test_preflight(self):
        self.call(ROOT/'install.py', self.dest, 'skill-eval')
        self.call(ROOT/'install.py', self.dest, 'claim-check', 'skill-eval', status=2)
        self.assertFalse((self.dest/'claim-check').exists())

    def test_companion_drift(self):
        self.call(ROOT/'install.py', self.dest, 'skill-eval')
        self.assertIn('Identical copies', self.call(AUDIT, self.dest, SCORE.parents[1], status=1))
        script = self.dest / 'skill-eval/scripts/score.py'
        script.write_text('changed')
        self.assertIn('Divergent copies', self.call(AUDIT, self.dest, SCORE.parents[1], status=1))
        script.rename(script.with_suffix('.old'))
        self.assertIn('Missing link', self.call(AUDIT, self.dest, status=1))

    def test_missing(self):
        self.assertIn('Missing directory', self.call(AUDIT, self.dest, status=1))

    def evaluate(self, rows, status):
        cases = [dict(id="one", prompt="test", active=True, require=["correct"], forbid=["wrong"])]
        paths = [self.tmp / name for name in ("cases", "observations")]
        for path, data in zip(paths, (cases, rows)):
            path.write_text(json.dumps(data))
        return self.call(SCORE, *paths, status=status)

    def test_pass(self):
        self.assertEqual(json.loads(self.evaluate([dict(id='one', text='Correct', active=True)], 0))['passed'], 1)

    def test_failures(self):
        result = self.evaluate([dict(id='one', text='wrong', active=False)], 1)
        for message in ('missed trigger', 'require correct', 'forbid wrong'):
            self.assertIn(message, result)

    def test_missing_evidence(self):
        self.assertIn('missing response', self.evaluate([], 1))
        self.assertIn('activation unknown', self.evaluate([dict(id='one', text='correct')], 1))

    def test_invalid(self):
        row = dict(id='one', text='correct', active=True)
        self.evaluate([row, row], 2)
        self.evaluate([dict(row, id='unknown')], 2)
