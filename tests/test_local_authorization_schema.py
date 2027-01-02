from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
MIGRATION = (ROOT / "supabase/migrations/20270101000400_identity_authorization_foundation.sql").read_text()
VERIFY = (ROOT / "scripts/local/verify-iam.sql").read_text()

class LocalAuthorizationSchemaTests(unittest.TestCase):
    def test_required_private_authorization_tables_exist(self):
        for table in ("role_grants", "case_assignments", "conflict_declarations", "authorization_events"):
            self.assertIn(f"private.{table}", MIGRATION)

    def test_role_and_assignment_lifecycle_fields_exist(self):
        for field in ("valid_from", "valid_until", "revoked_at", "revoked_by", "assignment_reason"):
            self.assertIn(field, MIGRATION)

    def test_client_cannot_write_privileged_tables(self):
        self.assertIn("revoke all on all tables in schema private", MIGRATION)
        self.assertIn("No direct client writes", MIGRATION)

    def test_rls_visibility_is_scoped(self):
        self.assertIn("using (user_id = auth.uid())", MIGRATION)
        self.assertIn("using (assignee_user_id = auth.uid())", MIGRATION)
        self.assertIn("revoke select on private.authorization_events from authenticated", MIGRATION)

    def test_adversarial_sql_checks(self):
        for phrase in ("player created role grant", "player created assignment",
                       "cross-user assignment visibility", "reviewer read restricted authorization events"):
            self.assertIn(phrase, VERIFY)

if __name__ == "__main__":
    unittest.main()
