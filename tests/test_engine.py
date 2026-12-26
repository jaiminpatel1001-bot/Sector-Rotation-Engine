import unittest
from datetime import date,timedelta
from engine import analyze,load_prices
from pathlib import Path

class EngineTests(unittest.TestCase):
    def setUp(self):
        self.days=[date(2025,1,1)+timedelta(days=i) for i in range(64)]
        self.series={'B':{d:100 for d in self.days},'A':{d:100+i for i,d in enumerate(self.days)},'C':{d:100-i/2 for i,d in enumerate(self.days)}}
    def test_rank_and_returns(self):
        rows,skipped,day=analyze(self.series,'B')
        self.assertEqual([r['symbol'] for r in rows],['A','C'])
        self.assertAlmostEqual(rows[0]['rs_3M'],63)
        self.assertAlmostEqual(rows[1]['return_3M'],-31.5)
        self.assertEqual(skipped,[])
        self.assertEqual(day,self.days[-1])
    def test_incomplete_sector(self):
        del self.series['A'][self.days[3]]
        rows,skipped,_=analyze(self.series,'B')
        self.assertEqual(skipped,['A'])
        self.assertEqual(len(rows),1)
    def test_missing_benchmark(self):
        with self.assertRaises(ValueError): analyze(self.series,'missing')
    def test_sample(self):
        rows,skipped,_=analyze(load_prices(Path(__file__).resolve().parents[1]/'data/demo.csv'),'NIFTY500')
        self.assertEqual(len(rows),8)
        self.assertEqual(skipped,[])
    def test_relative_ratio(self):
        self.series['B']={d:100+i*.5 for i,d in enumerate(self.days)}
        rows,_,_=analyze(self.series,'B')
        self.assertAlmostEqual(rows[0]['rs_3M'],100*(1.63/1.315-1))

if __name__=='__main__': unittest.main()
