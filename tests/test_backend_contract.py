from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
DOC=(ROOT/"docs"/"mvp-0.2-backend-contract.md").read_text(encoding="utf-8")
class BackendContractTests(unittest.TestCase):
 def test_proposal_status(self):
  self.assertIn("DESIGN PROPOSAL — NOT APPROVED, NOT DEPLOYED, NOT VERIFIED",DOC)
 def test_separate_record_types(self):
  for name in ("mission_submissions","review_assessments","achievement_decisions"): self.assertIn(name,DOC)
 def test_mission_scope(self):
  self.assertIn("constrained to 001 or 002",DOC);self.assertIn("Missions 003–005",DOC)
 def test_trusted_roles(self):
  self.assertIn("Never trust raw_user_meta_data",DOC)
 def test_appeal_preserves_original(self):
  self.assertIn("does not silently rewrite the original receipt",DOC)
 def test_cost_gate(self):
  self.assertIn("Owner selection and cost boundary",DOC)
if __name__=="__main__":unittest.main()
