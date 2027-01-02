import unittest
from app.auth.startup_gate import configure_startup, StartupGateError
BASE={'PO_AUTH_MODE':'oidc_production','PO_OIDC_ISSUER':'https://issuer.example.test','PO_OIDC_AUDIENCE':'professional-odyssey','PO_OIDC_JWKS_URL':'https://issuer.example.test/.well-known/jwks.json'}
class StartupAuthGateTests(unittest.TestCase):
 def test_local_mode_requires_explicit_dev_opt_in(self):
  with self.assertRaises(StartupGateError): configure_startup({'PO_AUTH_MODE':'local_dev'})
  self.assertEqual(configure_startup({'PO_AUTH_MODE':'local_dev','PO_ENABLE_DEV_IDENTITY':'1'}).mode,'local_dev')
 def test_unknown_mode_fails_closed(self):
  with self.assertRaises(StartupGateError): configure_startup({'PO_AUTH_MODE':'magic'})
 def test_production_requires_all_trust_configuration(self):
  for missing in ('PO_OIDC_ISSUER','PO_OIDC_AUDIENCE','PO_OIDC_JWKS_URL'):
   env=dict(BASE); env.pop(missing)
   with self.subTest(missing=missing), self.assertRaises(StartupGateError): configure_startup(env)
 def test_production_rejects_dev_identity(self):
  with self.assertRaises(StartupGateError): configure_startup(dict(BASE,PO_ENABLE_DEV_IDENTITY='1'),production_adapter_wired=True)
 def test_production_requires_request_auth_integration(self):
  with self.assertRaises(StartupGateError): configure_startup(BASE)
 def test_production_stays_closed_until_integrated(self):
  with self.assertRaises(StartupGateError): configure_startup(BASE,production_adapter_wired=False)
 def test_production_config_builds_verifier_when_integration_declared(self):
  result=configure_startup(BASE,production_adapter_wired=True)
  self.assertEqual(result.mode,'oidc_production'); self.assertIsNotNone(result.verifier)
 def test_remote_http_jwks_is_rejected(self):
  with self.assertRaises(StartupGateError): configure_startup(dict(BASE,PO_OIDC_JWKS_URL='http://issuer.example.test/jwks.json'),production_adapter_wired=True)
if __name__=='__main__': unittest.main()
