from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
API=(ROOT/'app/local_api.py').read_text()
LAUNCHER=(ROOT/'scripts/local/run-api.sh').read_text()
class DevelopmentIdentityGateTests(unittest.TestCase):
 def test_identity_header_requires_explicit_opt_in(self): self.assertIn('if os.environ.get("PO_ENABLE_DEV_IDENTITY") != "1":',API)
 def test_local_launcher_explicitly_opts_in(self): self.assertIn('PO_AUTH_MODE=local_dev PO_ENABLE_DEV_IDENTITY=1 exec python3 -m app.local_api',LAUNCHER)
 def test_production_gate_documents_unimplemented_oidc(self):
  doc=(ROOT/'docs/production-identity-gate.md').read_text()
  self.assertIn('PRODUCTION STARTUP STILL BLOCKED',doc)
  self.assertIn('OIDC signed-token validation connected to the API request identity boundary',doc)
if __name__=='__main__': unittest.main()
