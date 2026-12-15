import tempfile
import unittest
from pathlib import Path
from datasentry.profile import profile_csv
from datasentry.store import Store
from datasentry.drift import compare


class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def profile(self, content):
        path = self.root / 'input.csv'
        path.write_text(content)
        return profile_csv(path)

    def test_statistics(self):
        p = self.profile('x,y\n1,true\n3,false\n')
        self.assertEqual(p['column_profiles']['x']['numeric']['mean'], 2)
        self.assertEqual(p['column_profiles']['x']['numeric']['stddev'], 1)
        self.assertEqual(p['column_profiles']['y']['type'], 'boolean')

    def test_mixed_and_missing(self):
        p = self.profile('x,y\n1,\nabc,\n')
        self.assertEqual(p['column_profiles']['x']['type'], 'mixed')
        self.assertEqual(p['column_profiles']['y']['type'], 'unknown')

    def test_drift(self):
        a = self.profile('x,y,z\n1,a,2\n2,b,3\n')
        b = self.profile('x,y,w\n10,,a\n20,3,b\n30,4,c\n')
        self.assertEqual({f['kind'] for f in compare(a,b)}, {'column_added','column_removed','row_count_changed','type_changed','null_rate_changed','mean_changed'})

    def test_history(self):
        store = Store(self.root / 'history.db')
        a = self.profile('x\n1\n')
        b = self.profile('x\n5\n')
        first = store.record('orders', a)
        self.assertIsNone(first['baseline_id'])
        second = store.record('orders', b)
        self.assertEqual(second['baseline_id'], first['snapshot_id'])
        self.assertEqual(second['findings'][0]['kind'], 'mean_changed')
        self.assertEqual(len(store.history('orders')), 2)
        self.assertEqual(store.history('other'), [])

    def test_identical(self):
        a = self.profile('x\n1\n')
        self.assertEqual(compare(a,a), [])

    def test_empty_baseline(self):
        self.assertEqual(compare(self.profile('x\n'), self.profile('x\n1\n'))[0]['kind'], 'row_count_changed')

    def test_distinct_cap(self):
        p = self.profile('x\n' + '\n'.join(map(str, range(10001))))
        self.assertEqual(p['column_profiles']['x']['distinct_count'], 10000)
        self.assertTrue(p['column_profiles']['x']['distinct_truncated'])
