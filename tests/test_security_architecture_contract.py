from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
DOC = (ROOT / "docs" / "security-architecture-threat-model.md").read_text(encoding="utf-8")

class SecurityArchitectureContractTests(unittest.TestCase):
    def test_document_is_proposal_not_approval(self):
        self.assertIn("DESIGN PROPOSAL — NOT APPROVED, NOT IMPLEMENTED", DOC)
        self.assertIn("NOT A SECURITY CERTIFICATION", DOC)

    def test_development_identity_is_not_production_auth(self):
        self.assertIn("Never accept the development identity header in production", DOC)
        self.assertIn("Replace development identity header with verified OIDC/JWT session", DOC)

    def test_reviewer_assignment_and_separation_of_duties(self):
        self.assertIn("explicitly assigned to them", DOC)
        self.assertIn("same person on a given case", DOC)
        self.assertIn("conflict-of-interest", DOC)

    def test_privacy_and_retention_gate(self):
        self.assertIn("retention schedule", DOC)
        self.assertIn("deletion requests", DOC)
        self.assertIn("Default to private", DOC)

    def test_independent_security_verification_required(self):
        self.assertIn("penetration test", DOC)
        self.assertIn("qualified independent reviewer", DOC)
        self.assertIn("Passing tests alone is not approval", DOC)

    def test_canonical_scope_and_status_preserved(self):
        self.assertIn("Mission 001 and Mission 002 only", DOC)
        self.assertIn("PO-MVP-0.1.1 — CONTRACT PROPOSED; IMPLEMENTATION NOT VERIFIED", DOC)

if __name__ == "__main__":
    unittest.main()
