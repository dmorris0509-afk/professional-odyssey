import base64,json,threading,time,unittest
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from app.auth.contracts import AuthenticationRejected
from app.auth.oidc_jwks import OIDCConfig,OIDCJWKSVerifier
ISS='https://local-issuer.example.test'; AUD='po-local-test'
def enc(n): return base64.urlsafe_b64encode(n.to_bytes((n.bit_length()+7)//8,'big')).rstrip(b'=').decode()
def jwk(k,kid):
 n=k.public_key().public_numbers(); return {'kty':'RSA','use':'sig','alg':'RS256','kid':kid,'n':enc(n.n),'e':enc(n.e)}
class H(BaseHTTPRequestHandler):
 keys=[]; requests=0
 def do_GET(self):
  type(self).requests+=1; b=json.dumps({'keys':type(self).keys}).encode(); self.send_response(200); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
 def log_message(self,*a): pass
class HTTPJWKS(unittest.TestCase):
 @classmethod
 def setUpClass(c):
  c.a=rsa.generate_private_key(public_exponent=65537,key_size=2048); c.b=rsa.generate_private_key(public_exponent=65537,key_size=2048); H.keys=[jwk(c.a,'a')]; c.s=ThreadingHTTPServer(('127.0.0.1',0),H); c.t=threading.Thread(target=c.s.serve_forever,daemon=True); c.t.start(); c.url=f'http://127.0.0.1:{c.s.server_port}/jwks.json'
 @classmethod
 def tearDownClass(c): c.s.shutdown(); c.s.server_close(); c.t.join()
 def setUp(self): H.keys=[jwk(self.a,'a')]; H.requests=0; self.v=OIDCJWKSVerifier(OIDCConfig(ISS,AUD,self.url)); self.v.jwks.cooldown_duration=0
 def token(self,key,kid,**extra):
  now=int(time.time()); p={'iss':ISS,'aud':AUD,'sub':'local-player','iat':now,'exp':now+180}; p.update(extra); return jwt.encode(p,key,algorithm='RS256',headers={'kid':kid})
 def test_http_fetch_and_signature(self):
  self.assertEqual(self.v.verify(self.token(self.a,'a')).subject,'local-player'); self.assertGreater(H.requests,0)
 def test_jwks_is_cached(self):
  t=self.token(self.a,'a'); self.v.verify(t); n=H.requests; self.v.verify(t); self.assertEqual(H.requests,n)
 def test_unknown_key_then_rotation_refresh(self):
  t=self.token(self.b,'b')
  with self.assertRaises(AuthenticationRejected): self.v.verify(t)
  H.keys=[jwk(self.a,'a'),jwk(self.b,'b')]; self.assertEqual(self.v.verify(t).subject,'local-player')
 def test_wrong_issuer_rejected(self):
  with self.assertRaises(AuthenticationRejected): self.v.verify(self.token(self.a,'a',iss='https://evil.test'))
if __name__=='__main__': unittest.main()
