import csv
import math
import tempfile
import unittest
from datetime import date,timedelta
from pathlib import Path

from rotation import (Bar, Group, Membership, MARKET, PERIODS, analyze, basket,
                      daily_rotation, export_csv, load_bars, load_groups, load_memberships,
                      phase, relative, ret, synthetic, volume_ratio)
from rotation_report import render


class RotationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups=load_groups()
        cls.memberships,cls.prices=synthetic(cls.groups)
        cls.rows,cls.overview,cls.history,cls.days=analyze(cls.groups,cls.memberships,cls.prices)

    def test_catalog_and_coverage(self):
        self.assertEqual([g.id for g in self.groups],[f"{i:02}" for i in range(1,82)])
        self.assertEqual(sum(g.kind=="primary" for g in self.groups),77)
        self.assertEqual(sum(g.kind=="theme" for g in self.groups),4)
        self.assertEqual(len({g.category for g in self.groups}),9)
        self.assertEqual(len(self.rows),81)
        self.assertTrue(all(r["status"]=="Ready" for r in self.rows))
        self.assertEqual(len(self.days),253)

    def test_six_market_indices(self):
        self.assertEqual({o["symbol"] for o in self.overview},set(MARKET))
        self.assertTrue(all(o["returns"]["1Y"] is not None for o in self.overview))

    def test_rank_separately(self):
        for kind, count in (("primary",77),("theme",4)):
            ranks=[r for r in self.rows if r["kind"]==kind]
            self.assertEqual([r["rank"] for r in ranks],list(range(1,count+1)))
            self.assertEqual([r["score"] for r in ranks],sorted((r["score"] for r in ranks),reverse=True))
        self.assertEqual(sum(r["mapped"] for r in self.rows if r["kind"]=="primary"),len(self.memberships))

    def test_relative_basket_and_periods(self):
        levels=basket([[100,110,121],[100,90,81]])
        self.assertEqual(levels,[100,100,100])
        self.assertAlmostEqual(relative([100,120],[100,110],1),100*(1.2/1.1-1))
        self.assertIsNone(ret([100,110],5))
        self.assertEqual(list(self.rows[0]["returns"]),list(PERIODS))
        self.assertTrue(all(v is not None for v in self.rows[0]["returns"].values()))

    def test_phase_and_history(self):
        self.assertEqual(phase(1,1),"Leading")
        self.assertEqual(phase(1,-1),"Weakening")
        self.assertEqual(phase(-1,1),"Improving")
        self.assertEqual(phase(-1,-1),"Lagging")
        self.assertEqual(phase(None,1),"Insufficient history")
        self.assertEqual(len(self.history),81*(253-26))
        self.assertTrue(all(len(r["trail"])==227 for r in self.rows))

    def test_breadth_volume_leadership(self):
        row=self.rows[0]
        self.assertTrue(all(0<=v<=100 for v in row["breadth"].values()))
        self.assertGreater(row["volume_ratio"],0)
        self.assertEqual(len(row["leaders"]),5)
        self.assertEqual(len(row["ratio"]),253)
        self.assertAlmostEqual(row["ratio"][0],100)
        self.assertEqual(row["leaders"],sorted(row["leaders"],key=lambda l:(-l["rs_3M"],l["symbol"])))
        self.assertEqual(volume_ratio([Bar(10,100)]*20+[Bar(11,150)]),1.5)
        self.assertIsNone(volume_ratio([Bar(10)]*21))

    def test_incomplete_members_excluded(self):
        groups=[Group("01","Test","Demo","primary")]
        days=[date(2025,1,1)+timedelta(days=i) for i in range(70)]
        prices={s:{d:Bar(100+i,1000) for i,d in enumerate(days)} for s in ("B","A","C")}
        del prices["C"][days[0]]
        memberships={"A":Membership("01"),"C":Membership("01")}
        rows,*_=analyze(groups,memberships,prices,"B")
        self.assertEqual(rows[0]["eligible"],1)
        self.assertEqual(rows[0]["excluded"],["C"])
        self.assertEqual(rows[0]["status"],"Insufficient coverage")
        self.assertIsNone(rows[0]["score"])
        rows,*_=analyze(groups,memberships,prices,"B",min_members=1,min_coverage=.5)
        self.assertEqual(rows[0]["status"],"Ready")
        self.assertAlmostEqual(rows[0]["relative"]["3M"],0)

    def test_missing_volume_and_short_history(self):
        groups=[Group("01","Test","Demo","primary")]
        days=[date(2025,1,1)+timedelta(days=i) for i in range(30)]
        prices={s:{d:Bar(100+i) for i,d in enumerate(days)} for s in ("B","C")}
        rows,*_=analyze(groups,{"C":Membership("01")},prices,"B",1)
        self.assertIsNone(rows[0]["volume_ratio"])
        self.assertIsNone(rows[0]["breadth"]["50"])
        self.assertIsNone(rows[0]["rank"])
        self.assertIsNone(rows[0]["returns"]["1Y"])

    def test_csv_validation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"prices.csv"
            p.write_text("date,symbol,close,volume\n2026-01-01,A,1,\n")
            self.assertEqual(load_bars(p)["A"][date(2026,1,1)],Bar(1,None))
            p.write_text("date,symbol,close\n2026-01-01,A,nan\n")
            with self.assertRaises(ValueError):load_bars(p)
            p.write_text("date,symbol,close\n2026-01-01,A,1\n2026-01-01,A,2\n")
            with self.assertRaises(ValueError):load_bars(p)
            p.write_text("symbol,primary_group,themes\nDEMO_A,01,16|25\n")
            self.assertEqual(load_memberships(p,self.groups)["DEMO_A"],Membership("01",("16","25")))
            p.write_text("symbol,primary_group,themes\nDEMO_A,16,01\n")
            with self.assertRaises(ValueError):load_memberships(p,self.groups)

    def test_exports_and_dashboard(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)
            export_csv(self.rows,self.history,self.overview,out)
            with (out/"rankings.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))),81)
            render(self.rows,self.overview,self.days,"NIFTY500","SYNTHETIC DEMO",out/"dashboard.html")
            html=(out/"dashboard.html").read_text()
            self.assertIn("Rotation radar",html)
            self.assertEqual(html.count('class="radar-dot"'),81)
            self.assertEqual(html.count('data-detail='),81)
            self.assertIn("not measured cash flow",html)
            self.assertIn("Nifty Microcap 250",html)


if __name__=="__main__":
    unittest.main()
