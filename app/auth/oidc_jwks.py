"""OIDC JWT verifier using trusted configured JWKS. Not wired to the local API."""
from dataclasses import dataclass
from urllib.parse import urlparse
import ipaddress
import jwt
from jwt import PyJWKClient
from .contracts import VerifiedPrincipal, AuthenticationRejected
@dataclass(frozen=True)
class OIDCConfig:
 issuer: str
 audience: str
 jwks_url: str
 algorithms: tuple[str,...] = ('RS256','ES256')
 leeway_seconds: int = 30
class OIDCJWKSVerifier:
 def __init__(self, config: OIDCConfig, jwks_client=None):
  if not config.issuer or not config.audience or not config.jwks_url: raise ValueError('issuer, audience and trusted JWKS URL are required')
  parsed=urlparse(config.jwks_url)
  if parsed.username or parsed.password or parsed.query or parsed.fragment or not parsed.hostname: raise ValueError('JWKS URL must not contain credentials, query, or fragment')
  if parsed.scheme != 'https':
   try: loopback=ipaddress.ip_address(parsed.hostname).is_loopback
   except ValueError: loopback=parsed.hostname.lower() == 'localhost'
   if parsed.scheme != 'http' or not loopback: raise ValueError('JWKS URL must use HTTPS except for loopback-only tests')
  if not config.algorithms or any(a not in {'RS256','ES256'} for a in config.algorithms): raise ValueError('only explicitly allowed asymmetric algorithms are supported')
  self.config=config
  self.jwks=jwks_client or PyJWKClient(config.jwks_url,cache_jwk_set=True,lifespan=300,timeout=5)
 def verify(self, token: str) -> VerifiedPrincipal:
  try:
   key=self.jwks.get_signing_key_from_jwt(token).key
   claims=jwt.decode(token,key,algorithms=list(self.config.algorithms),issuer=self.config.issuer,audience=self.config.audience,leeway=self.config.leeway_seconds,options={'require':['exp','iat','iss','aud','sub']})
   if not isinstance(claims.get('sub'),str) or not claims['sub'].strip(): raise AuthenticationRejected('credential rejected')
   return VerifiedPrincipal(claims['sub'],claims['iss'],self.config.audience,int(claims['exp']))
  except AuthenticationRejected: raise
  except Exception as exc: raise AuthenticationRejected('credential rejected') from exc
