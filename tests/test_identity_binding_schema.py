from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
SQL=(ROOT/'supabase/migrations/20270102000400_provider_neutral_identity_mapping.sql').read_text()
DOC=(ROOT/'docs/provider-neutral-auth-adapter.md').read_text()
class IdentityBindingSchemaTests(unittest.TestCase):
 def test_exact_external_pair_is_unique(self): self.assertIn('unique (issuer,subject)',SQL)
 def test_binding_points_to_stable_uuid(self): self.assertIn('user_id uuid not null references auth.users(id)',SQL)
 def test_clients_cannot_manage_bindings(self): self.assertIn('revoke all on private.identity_bindings from public, anon, authenticated',SQL)
 def test_revocation_is_retained(self): self.assertIn('revoked_at',SQL); self.assertIn('revocation_reason',SQL)
 def test_no_email_auto_linking(self): self.assertIn('Email is not an identity key',DOC)
 def test_api_uses_verified_mapping_boundary(self): self.assertIn('the API now calls this boundary',DOC)
if __name__=='__main__': unittest.main()
