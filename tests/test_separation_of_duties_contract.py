from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
SQL=(ROOT/'supabase/migrations/20270102000300_enforce_separation_of_duties.sql').read_text()
class SeparationOfDutiesContractTests(unittest.TestCase):
 def test_one_assessment_per_submission_is_database_enforced(self):
  self.assertIn('review_assessments_one_per_submission',SQL)
  self.assertIn('on public.review_assessments(submission_id)',SQL)
 def test_adjudicator_must_differ_from_reviewer(self):
  self.assertIn('po_reviewer_is_distinct_from_adjudicator',SQL)
  self.assertIn('a.reviewer_id<>p_actor',SQL)
 def test_appeal_reviewer_must_differ_from_original_adjudicator(self):
  self.assertIn('po_appeal_adjudicator_is_independent',SQL)
  self.assertIn('d.decided_by<>p_actor',SQL)
 def test_assignment_creation_enforces_independence(self):
  self.assertIn('po_enforce_assignment_independence',SQL)
  self.assertIn('before insert on private.case_assignments',SQL)
 def test_award_policy_checks_independent_reviewer(self):
  self.assertIn('private.po_reviewer_is_distinct_from_adjudicator(assessment_id,auth.uid())',SQL)
if __name__=='__main__': unittest.main()
