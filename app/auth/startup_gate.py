"""Fail-closed startup policy for local and future production authentication."""
import os
from dataclasses import dataclass
from .oidc_jwks import OIDCConfig, OIDCJWKSVerifier

@dataclass(frozen=True)
class StartupAuth:
    mode: str
    verifier: object | None = None

class StartupGateError(RuntimeError):
    pass

def configure_startup(env=None, *, production_adapter_wired=False):
    env = os.environ if env is None else env
    mode = env.get('PO_AUTH_MODE', 'local_dev').strip().lower()
    if mode == 'local_dev':
        if env.get('PO_ENABLE_DEV_IDENTITY') != '1':
            raise StartupGateError('local_dev mode requires explicit PO_ENABLE_DEV_IDENTITY=1')
        return StartupAuth('local_dev')
    if mode != 'oidc_production':
        raise StartupGateError('unsupported authentication mode')
    issuer = env.get('PO_OIDC_ISSUER', '').strip()
    audience = env.get('PO_OIDC_AUDIENCE', '').strip()
    jwks_url = env.get('PO_OIDC_JWKS_URL', '').strip()
    if not issuer or not audience or not jwks_url:
        raise StartupGateError('production OIDC issuer, audience, and JWKS URL are required')
    try:
        verifier = OIDCJWKSVerifier(OIDCConfig(issuer, audience, jwks_url))
    except ValueError as exc:
        raise StartupGateError('production OIDC configuration is invalid') from exc
    if env.get('PO_ENABLE_DEV_IDENTITY') == '1':
        raise StartupGateError('development identity cannot be enabled in production mode')
    if not production_adapter_wired:
        raise StartupGateError('production token verification is not integrated into request authentication')
    return StartupAuth('oidc_production', verifier)
