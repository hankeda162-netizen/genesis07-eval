import json
from pathlib import Path
import tempfile
import unittest

import benchmark as bm
from verify import check

EXAMPLES = Path(__file__).parent/'examples'


class TestBenchmark(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.out = Path(work.name)/'generated'
        self.cases = bm.read(EXAMPLES/'cases.jsonl')

    def test_examples(self):
        self.assertEqual(check(EXAMPLES)['cases'], 12)
        self.assertEqual(bm.solve(self.cases[0]), [1, 3, 5])
        self.assertEqual(bm.solve(self.cases[6]), [0, 14])
        result = bm.score(EXAMPLES/'cases.jsonl', EXAMPLES/'fixed.jsonl')
        self.assertEqual(result['correct'], 2)

    def test_rotation_and_symmetry(self):
        for case in self.cases:
            expected = bm.solve(case)
            rotated = [s[1:]+s[:1] for s in case['history']]
            other = dict(A=case['B'], B=case['A'], history=rotated)
            self.assertEqual(bm.solve(other), sorted((i-1)%15 for i in expected))

    def test_invalid_answers(self):
        guesses = [1, True, '2', -1, 15, None, 1.0]
        bm.write(self.out, [dict(id=c['id'], index=i) for c,i in zip(self.cases, guesses)])
        score = bm.score(EXAMPLES/'cases.jsonl', self.out)
        self.assertEqual((score['correct'], score['invalid_or_missing']), (1, 11))
        for ids in (['G0001','G0001'], ['missing']):
            bm.write(self.out, [dict(id=i, index=1) for i in ids])
            with self.assertRaises(ValueError):
                bm.score(EXAMPLES/'cases.jsonl', self.out)

    def test_fresh_generation_and_tampering(self):
        with self.assertRaises(ValueError):
            bm.make(self.out, 123, 5)
        bm.make(self.out, 123, 10)
        self.assertEqual(check(self.out)['cases'], 10)
        with self.assertRaises(FileExistsError):
            bm.make(self.out, 123, 10)
        path = self.out/'answers.jsonl'
        rows = bm.read(path)
        rows[0]['valid'] = []
        bm.write(path, rows)
        with self.assertRaises(ValueError):
            check(self.out)

    def test_public_release(self):
        meta = bm.make(self.out)
        self.assertEqual(meta, json.loads((EXAMPLES/'reference.json').read_text(encoding='utf-8')))
        self.assertEqual(check(self.out)['valid_actions'], 3641)
        for key in ('cases','answers'):
            full = bm.read(self.out/(key+'.jsonl'))
            sample = bm.read(EXAMPLES/(key+'.jsonl'))
            self.assertEqual(sample, [full[int(row['id'][1:])-1] for row in sample])


if __name__ == '__main__':
    unittest.main()
