import unittest
from check_public_data import flagged

class PublicDataTests(unittest.TestCase):
    def test_guard(self):
        self.assertEqual(flagged(["data/industry_groups.csv","data/classification_rules.csv","examples/fictional_evidence.csv","README.md"]),[])
        p=["private_data/company.csv","output/audit.json","research/dashboard.html","data/real_stocks.csv","data/report.xlsx",".env","keys/access.pem"]
        self.assertEqual(flagged(p),p)

if __name__=="__main__":
    unittest.main()
