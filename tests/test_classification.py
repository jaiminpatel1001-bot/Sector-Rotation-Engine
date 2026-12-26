import csv
import tempfile
import unittest
from pathlib import Path

from classify import (EVIDENCE_FIELDS, REVIEW_FIELDS, build_mapping, contains, load_rules,
                      local_output, read_csv, suggest, validate_evidence)
from rotation import ROOT, load_groups


class ClassificationTests(unittest.TestCase):
    def setUp(self):
        self.groups=load_groups()
        self.rules=load_rules(self.groups)
        self.evidence=validate_evidence(ROOT/"examples/fictional_evidence.csv")
        self.reviews=read_csv(ROOT/"examples/fictional_reviews.csv",REVIEW_FIELDS)

    def test_all_81_groups_have_rules(self):
        self.assertEqual(set(self.rules),{g.id for g in self.groups})
        self.assertEqual(len(self.rules),81)

    def test_word_boundary_and_case(self):
        self.assertTrue(contains("Private-sector banking; PRIVATE SECTOR BANK","private sector bank"))
        self.assertFalse(contains("banking","bank"))

    def test_suggestions_and_withheld_records(self):
        r={v["symbol"]:v for v in suggest(self.evidence,self.groups,self.rules)}
        self.assertEqual(r["DEMO_BANK"]["suggested_primary"],"01")
        self.assertEqual(r["DEMO_PUMP"]["suggested_primary"],"46")
        self.assertEqual(r["DEMO_PUMP"]["suggested_themes"],"55")
        self.assertEqual(r["DEMO_UNKNOWN"]["status"],"REVIEW_INCOMPLETE_REVENUE")
        self.assertEqual(r["DEMO_DIVERSE"]["status"],"REVIEW_DIVERSIFIED_OR_UNMATCHED")
        self.assertEqual(r["DEMO_DIVERSE"]["suggested_primary"],"")

    def test_approved_only_and_audit(self):
        mapping,audit,excluded=build_mapping(self.evidence,self.reviews,self.groups)
        self.assertEqual({r["symbol"] for r in mapping},{"DEMO_BANK","DEMO_PUMP"})
        self.assertEqual(len(audit),2)
        self.assertEqual(len(excluded),2)
        self.assertIn("source_ref",audit[0]["evidence"][0])
        self.assertIn("rights_basis",audit[0]["evidence"][0])

    def test_pending_never_published(self):
        mapping,audit,excluded=build_mapping(self.evidence,[],self.groups)
        self.assertEqual(mapping,[])
        self.assertEqual(audit,[])
        self.assertEqual(len(excluded),4)

    def test_invalid_primary_theme_or_review_date(self):
        for change in ({"primary_group":"55"},{"themes":"01"},{"reviewed_on":"2020-01-01"},{"reason":""}):
            r=dict(self.reviews[0],**change)
            with self.assertRaises(ValueError):
                build_mapping(self.evidence,[r],self.groups)

    def test_invalid_source_and_rights(self):
        base=dict(self.evidence["DEMO_BANK"][0])
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"data.csv"
            for change in ({"rights_basis":"unlicensed"},{"source_type":"copied_list"},{"source_ref":""},
                           {"verified_on":"2000-01-01"},{"revenue_pct":101},{"symbol":"NIFTY50"}):
                with path.open("w",newline="") as f:
                    w=csv.DictWriter(f,fieldnames=EVIDENCE_FIELDS);w.writeheader();w.writerow(dict(base,**change))
                with self.assertRaises(ValueError):
                    validate_evidence(path)

    def test_private_output_containment(self):
        with self.assertRaises(ValueError):local_output(ROOT/"data/company-list")
        with self.assertRaises(ValueError):local_output(ROOT/"output/company-list")

    def test_missing_provenance_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"data.csv"
            path.write_text("symbol,activity_summary\nDEMO_BANK,private sector bank\n")
            with self.assertRaises(ValueError):validate_evidence(path)


if __name__=="__main__":
    unittest.main()
