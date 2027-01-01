from pathlib import Path
import unittest
HTML=(Path(__file__).resolve().parents[1]/"index.html").read_text(encoding="utf-8")
class MvpSmokeTests(unittest.TestCase):
 def test_two_missions(self):
  self.assertIn("The $100,000 Decision",HTML);self.assertIn("Test One Assumption",HTML)
 def test_no_auto_award(self):
  self.assertIn("awaiting_scoped_human_review",HTML);self.assertIn("No review or achievement has been issued.",HTML)
 def test_local_disclosure(self):
  self.assertIn("localStorage",HTML);self.assertIn("They are not uploaded to a server",HTML)
 def test_claim_limits(self):
  self.assertIn("does not certify investment skill",HTML);self.assertIn("does not establish market demand",HTML)
 def test_export(self):
  self.assertIn("professional-odyssey-records.json",HTML)
if __name__=="__main__":unittest.main()
