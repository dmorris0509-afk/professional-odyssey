import unittest
from app.auth.contracts import VerifiedPrincipal, AuthenticationUnavailable, AuthenticationRejected, authenticate
class FakeVerifier:
 def __init__(self, principal=None, error=None): self.principal=principal; self.error=error
 def verify(self, token):
  if self.error: raise self.error
  return self.principal
class AuthContractTests(unittest.TestCase):
 def test_unconfigured_provider_fails_closed(self):
  with self.assertRaises(AuthenticationUnavailable): authenticate('Bearer sample',None)
 def test_missing_or_wrong_scheme_rejected(self):
  for value in (None,'Basic abc','Bearer '):
   with self.subTest(value=value), self.assertRaises(AuthenticationRejected): authenticate(value,FakeVerifier())
 def test_provider_rejection_is_generic(self):
  with self.assertRaises(AuthenticationRejected): authenticate('Bearer sample',FakeVerifier(error=ValueError('private')))
 def test_verified_principal_accepted(self):
  p=VerifiedPrincipal('subject-1','issuer-1','audience-1',9999999999,frozenset({'player'}))
  self.assertEqual(authenticate('Bearer sample',FakeVerifier(p)),p)
 def test_arbitrary_provider_return_rejected(self):
  with self.assertRaises(AuthenticationRejected): authenticate('Bearer sample',FakeVerifier({'sub':'admin'}))
 def test_token_size_and_whitespace_rejected(self):
  for token in ('Bearer a b','Bearer '+'x'*16385):
   with self.subTest(length=len(token)), self.assertRaises(AuthenticationRejected): authenticate(token,FakeVerifier())
if __name__=='__main__': unittest.main()
