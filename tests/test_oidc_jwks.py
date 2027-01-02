import time, unittest
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm
from app.auth.oidc_jwks import OIDCConfig, OIDCJWKSVerifier
from app.auth.contracts import AuthenticationRejected
ISS='https://issuer.example.test'; AUD='po-test'; NOW=int(time.time())
class Key:
 def __init__(self,key): self.key=key
class Client:
 def __init__(self,key): self.key=key
 def get_signing_key_from_jwt(self,token): return Key(self.key)
class OIDCTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.private=rsa.generate_private_key(public_exponent=65537,key_size=2048)
  cls.public=cls.private.public_key()
  cls.verifier=OIDCJWKSVerifier(OIDCConfig(ISS,AUD,'https://issuer.example.test/.well-known/jwks.json'),Client(cls.public))
 def token(self,**changes):
  c={'iss':ISS,'aud':AUD,'sub':'user-123','iat':NOW,'exp':NOW+300}; c.update(changes)
  return jwt.encode(c,self.private,algorithm='RS256',headers={'kid':'fixture-key'})
 def test_valid_signed_token_returns_principal(self):
  p=self.verifier.verify(self.token()); self.assertEqual(p.subject,'user-123')
 def test_wrong_issuer_rejected(self):
  with self.assertRaises(AuthenticationRejected): self.verifier.verify(self.token(iss='https://evil.test'))
 def test_wrong_audience_rejected(self):
  with self.assertRaises(AuthenticationRejected): self.verifier.verify(self.token(aud='other'))
 def test_expired_token_rejected(self):
  with self.assertRaises(AuthenticationRejected): self.verifier.verify(self.token(exp=NOW-100))
 def test_tampered_signature_rejected(self):
  t=self.token()[:-2]+'aa'
  with self.assertRaises(AuthenticationRejected): self.verifier.verify(t)
 def test_missing_required_subject_rejected(self):
  with self.assertRaises(AuthenticationRejected): self.verifier.verify(self.token(sub=None))
 def test_hmac_algorithm_not_allowed(self):
  t=jwt.encode({'iss':ISS,'aud':AUD,'sub':'x','iat':NOW,'exp':NOW+60},'secret',algorithm='HS256')
  with self.assertRaises(AuthenticationRejected): self.verifier.verify(t)
 def test_untrusted_algorithm_configuration_rejected(self):
  with self.assertRaises(ValueError): OIDCJWKSVerifier(OIDCConfig(ISS,AUD,'https://x',('none',)),Client(self.public))
  with self.assertRaises(ValueError): OIDCJWKSVerifier(OIDCConfig(ISS,AUD,'https://x',('HS256',)),Client(self.public))
 def test_wrong_key_rejected(self):
  other=rsa.generate_private_key(public_exponent=65537,key_size=2048).public_key()
  with self.assertRaises(AuthenticationRejected): OIDCJWKSVerifier(OIDCConfig(ISS,AUD,'https://x'),Client(other)).verify(self.token())
 def test_remote_http_jwks_url_rejected(self):
  with self.assertRaises(ValueError): OIDCJWKSVerifier(OIDCConfig(ISS,AUD,'http://issuer.example.test/jwks.json'))
 def test_non_http_jwks_url_rejected(self):
  with self.assertRaises(ValueError): OIDCJWKSVerifier(OIDCConfig(ISS,AUD,'file:///tmp/jwks.json'))
 def test_loopback_http_allowed_for_local_tests(self):
  OIDCJWKSVerifier(OIDCConfig(ISS,AUD,'http://127.0.0.1:8765/jwks.json'))
 def test_jwks_url_credentials_query_and_fragment_rejected(self):
  for url in ('https://user:pass@issuer.example.test/jwks','https://issuer.example.test/jwks?x=1','https://issuer.example.test/jwks#frag'):
   with self.subTest(url=url), self.assertRaises(ValueError): OIDCJWKSVerifier(OIDCConfig(ISS,AUD,url))
if __name__=='__main__': unittest.main()
