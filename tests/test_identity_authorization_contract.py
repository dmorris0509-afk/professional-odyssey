from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
DOC = (ROOT / "docs" / "identity-authorization-design.md").read_text(encoding="utf-8")

class IdentityAuthorizationContractTests(unittest.TestCase):
    def test_proposal_status_and_no_cloud_approval(self):
        self.assertIn("DESIGN PROPOSAL — NOT APPROVED, NOT IMPLEMENTED", DOC)
        self.assertIn("does not authorize cloud provisioning or deployment", DOC)

    def test_local_identity_header_not_production_auth(self):
        self.assertIn("Never promote the current local development identity header to production", DOC)

    def test_server_derived_identity(self):
        self.assertIn("derives the actor subject from the validated token", DOC)
        self.assertIn("does not accept user ID, email, role, player ID, or reviewer ID from request payload", DOC)

    def test_case_scoped_reviewer_and_adjudicator(self):
        self.assertIn("active assignment for exact submission", DOC)
        self.assertIn("active assignment for exact assessment/submission", DOC)
        self.assertIn("Reviewer and adjudicator must be different principals", DOC)

    def test_privileged_mfa_and_revocation(self):
        self.assertIn("MFA mandatory for reviewer, adjudicator, and administrator", DOC)
        self.assertIn("Session revocation and privileged-role revocation", DOC)

    def test_authorization_data_model(self):
        for name in ("private.role_grants", "private.case_assignments",
                     "private.conflict_declarations", "private.authorization_events"):
            self.assertIn(name, DOC)

    def test_acceptance_coverage(self):
        for test_id in ("IAM-01", "IAM-05", "IAM-10", "IAM-15", "IAM-17", "IAM-20"):
            self.assertIn(test_id, DOC)

    def test_canonical_scope_and_status(self):
        self.assertIn("Mission 001 and Mission 002 only", DOC)
        self.assertIn("PO-MVP-0.1.1 — CONTRACT PROPOSED; IMPLEMENTATION NOT VERIFIED", DOC)

if __name__ == "__main__":
    unittest.main()
