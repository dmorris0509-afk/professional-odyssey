import unittest
from app.auth.contracts import VerifiedPrincipal
from app.auth.identity_mapping import resolve_internal_user, IdentityNotBound, IdentityMappingUnavailable

class IdentityMappingTests(unittest.TestCase):
 def setUp(self): self.p=VerifiedPrincipal('provider-sub-7','https://issuer.example','po-app',9999999999)
 def test_exact_issuer_subject_maps_to_stable_uuid(self):
  seen=[]; uid='00000000-0000-0000-0000-000000000001'
  self.assertEqual(resolve_internal_user(self.p,lambda i,s:seen.append((i,s)) or uid),uid)
  self.assertEqual(seen,[('https://issuer.example','provider-sub-7')])
 def test_unbound_fails_closed(self):
  with self.assertRaises(IdentityNotBound): resolve_internal_user(self.p,lambda *_:None)
 def test_missing_repository_fails_closed(self):
  with self.assertRaises(IdentityMappingUnavailable): resolve_internal_user(self.p,None)
 def test_invalid_principal_fails_closed(self):
  with self.assertRaises(IdentityMappingUnavailable): resolve_internal_user(object(),lambda *_:'uuid')
 def test_lookup_error_fails_closed(self):
  def broken(*_): raise RuntimeError('db detail')
  with self.assertRaises(IdentityMappingUnavailable): resolve_internal_user(self.p,broken)
if __name__=='__main__': unittest.main()
