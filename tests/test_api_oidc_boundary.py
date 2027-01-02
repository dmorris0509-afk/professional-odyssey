import os,unittest
from types import SimpleNamespace
from unittest.mock import patch
from app.local_api import Handler
from app.auth.contracts import VerifiedPrincipal
class V:
 def verify(self,t):
  if t!='good': raise ValueError()
  return VerifiedPrincipal('sub','https://issuer.test','aud',9999999999)
class T(unittest.TestCase):
 def setUp(self):
  self.h=object.__new__(Handler); self.h.headers={'Authorization':'Bearer good','X-Dev-Player-ID':'00000000-0000-0000-0000-000000000005'}; self.h.auth_startup=SimpleNamespace(mode='oidc_production',verifier=V())
  self.p=patch.dict(os.environ,{'PO_OIDC_ISSUER':'https://issuer.test','PO_OIDC_AUDIENCE':'aud','PO_ENABLE_DEV_IDENTITY':'1'}); self.p.start()
 def tearDown(self): self.p.stop()
 def test_mapping(self):
  with patch.object(Handler,'lookup_identity_binding',return_value='00000000-0000-0000-0000-000000000001'): self.assertEqual(self.h.identity(),'00000000-0000-0000-0000-000000000001')
 def test_header_ignored(self):
  self.h.headers={'X-Dev-Player-ID':'00000000-0000-0000-0000-000000000005'}; self.assertIsNone(self.h.identity())
 def test_unbound(self):
  with patch.object(Handler,'lookup_identity_binding',return_value=None): self.assertIsNone(self.h.identity())
 def test_forged(self):
  self.h.headers={'Authorization':'Bearer forged'}; self.assertIsNone(self.h.identity())
if __name__=='__main__': unittest.main()
