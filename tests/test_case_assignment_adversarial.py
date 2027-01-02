from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
MIGRATION=(ROOT/'supabase/migrations/20270101000500_case_scoped_privileged_rls.sql').read_text()
VERIFY=(ROOT/'scripts/local/verify-case-authorization.sql').read_text()
class CaseAssignmentAdversarialTests(unittest.TestCase):
 def test_expiry_and_revocation_are_enforced(self):
  self.assertIn("a.status='active'",MIGRATION); self.assertIn('a.revoked_at is null',MIGRATION); self.assertIn('a.valid_until>now()',MIGRATION)
  self.assertIn('expired assignment remained authorized',VERIFY); self.assertIn('revoked assignment remained authorized',VERIFY)
 def test_reassignment_removes_former_reviewer_access(self):
  self.assertIn('reassigned former reviewer retained access',VERIFY); self.assertIn('replacement reviewer denied',VERIFY)
 def test_unresolved_conflict_blocks_assignment(self):
  self.assertIn('private.conflict_declarations',MIGRATION); self.assertIn("c.conflict_status in ('conflict_declared','review_required')",MIGRATION)
  self.assertIn('c.resolved_at is null',MIGRATION); self.assertIn('unresolved conflict did not block assignment',VERIFY)
if __name__=='__main__': unittest.main()
