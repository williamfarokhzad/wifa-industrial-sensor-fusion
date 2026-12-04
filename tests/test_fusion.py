from collections import Counter
import tempfile
import unittest
from pathlib import Path
from fusion import camera, weight, fuse, evaluate, read_rows


class InspectionRules(unittest.TestCase):
    def test_inclusive_camera_bounds(self):
        self.assertEqual([camera(n) for n in (.2, .21, .79, .8)], ['reject','uncertain','uncertain','accept'])

    def test_guard_band(self):
        self.assertEqual([weight(n) for n in (94.99,95,97.99,98,102,102.1,105,105.01)],
                         ['reject','uncertain','uncertain','accept','accept','uncertain','uncertain','reject'])

    def test_missing_before_uncertainty(self):
        self.assertEqual(fuse(camera(None), weight(103)), ('review','missing'))

    def test_uncertainty_does_not_override_to_reject(self):
        self.assertEqual(fuse(camera(.4), weight(90)), ('review','uncertain'))

    def test_disagreement_symmetric(self):
        for c, w in [('accept','reject'), ('reject','accept')]:
            self.assertEqual(fuse(c,w), ('review','disagreement'))

    def test_agreement_can_still_be_wrong(self):
        m, t = evaluate([('known-bad', .95, 100, 'bad')])
        self.assertEqual((m['fused']['false_accept'], t[0]['reason']), (1,'agreement'))

    def test_bad_values_are_not_missing(self):
        for getter,invalid in ((camera,1.1),(camera,float('nan')),(weight,0),(weight,float('inf'))):
            with self.assertRaises(ValueError):
                getter(invalid)

    def test_duplicate_ids_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'fixture.csv'
            f.write_text('id,confidence,grams,truth\na,1,100,good\na,1,100,bad\n')
            with self.assertRaises(ValueError):
                list(read_rows(f))

    def test_fixture_hand_counted_baselines(self):
        path = Path(__file__).resolve().parents[1]/'examples'/'parts.csv'
        totals, trace = evaluate(read_rows(path))
        fields = ('correct_accept', 'correct_reject', 'false_accept', 'false_reject', 'review', 'cost')
        expected = {'camera':(3,4,2,1,2,25), 'weight':(5,3,2,0,2,22), 'fused':(2,2,1,0,7,17)}
        for rule, values in expected.items():
            self.assertEqual(tuple(totals[rule][k] for k in fields), values)
        self.assertEqual(Counter(r['reason'] for r in trace), {'agreement':5,'disagreement':3,'uncertain':2,'missing':2})
