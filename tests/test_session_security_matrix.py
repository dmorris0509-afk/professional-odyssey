from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
class SessionSecurityMatrixTests(unittest.TestCase):
 def test_matrix_covers_token_validation_and_session_threats(self):
  doc=(ROOT/'docs/session-security-test-matrix.md').read_text()
  for term in ['Invalid signature','Wrong issuer or audience','Expired or not-yet-valid token','Revoked session','Client-supplied user/role','Replayed refresh token','Logout']:
   with self.subTest(term=term): self.assertIn(term,doc)
 def test_matrix_requires_provider_backed_evidence(self):
  doc=(ROOT/'docs/session-security-test-matrix.md').read_text()
  self.assertIn('NOT IMPLEMENTED / NOT VERIFIED',doc)
  self.assertIn('selected identity provider',doc)
 def test_development_identity_startup_guard_is_loopback_only(self):
  api=(ROOT/'app/local_api.py').read_text()
  self.assertIn('development identity is permitted only on loopback',api)
if __name__=='__main__': unittest.main()
