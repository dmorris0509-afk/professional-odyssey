import unittest
from app.auth.contracts import VerifiedPrincipal, AuthenticationUnavailable, AuthenticationRejected, authenticate
ISS='https://identity.example.test'; AUD='professional-odyssey-test'
class FakeVerifier:
 def __init__(self, principal=None, error=None): self.principal=principal; self.error=error
 def verify(self, token):
  if self.error: raise self.error
  return self.principal
class AuthContractTests(unittest.TestCase):
 def call(self, credential='Bearer sample', verifier=None):
  v=verifier or FakeVerifier(VerifiedPrincipal('subject-1',ISS,AUD,2000))
  return authenticate(credential,v,expected_issuer=ISS,expected_audience=AUD,now=1000)
 def test_unconfigured_provider_fails_closed(self):
  with self.assertRaises(AuthenticationUnavailable): authenticate('Bearer sample',None,expected_issuer=ISS,expected_audience=AUD)
 def test_missing_trust_configuration_fails_closed(self):
  with self.assertRaises(AuthenticationUnavailable): authenticate('Bearer sample',FakeVerifier())
 def test_missing_or_wrong_scheme_rejected(self):
  for value in (None,'Basic abc','Bearer '):
   with self.subTest(value=value), self.assertRaises(AuthenticationRejected): self.call(value)
 def test_provider_rejection_is_generic(self):
  with self.assertRaises(AuthenticationRejected): self.call(verifier=FakeVerifier(error=ValueError('private')))
 def test_verified_principal_accepted(self):
  p=VerifiedPrincipal('subject-1',ISS,AUD,2000,frozenset({'player'}))
  self.assertEqual(self.call(verifier=FakeVerifier(p)),p)
 def test_arbitrary_provider_return_rejected(self):
  with self.assertRaises(AuthenticationRejected): self.call(verifier=FakeVerifier({'sub':'admin'}))
 def test_wrong_issuer_rejected(self):
  p=VerifiedPrincipal('s','https://evil.test',AUD,2000)
  with self.assertRaises(AuthenticationRejected): self.call(verifier=FakeVerifier(p))
 def test_wrong_audience_rejected(self):
  p=VerifiedPrincipal('s',ISS,'other-app',2000)
  with self.assertRaises(AuthenticationRejected): self.call(verifier=FakeVerifier(p))
 def test_expired_token_rejected(self):
  p=VerifiedPrincipal('s',ISS,AUD,999)
  with self.assertRaises(AuthenticationRejected): self.call(verifier=FakeVerifier(p))
 def test_token_size_and_whitespace_rejected(self):
  for token in ('Bearer a b','Bearer '+'x'*16385):
   with self.subTest(length=len(token)), self.assertRaises(AuthenticationRejected): self.call(token)
if __name__=='__main__': unittest.main()
