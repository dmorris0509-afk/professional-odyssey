"""Provider-neutral authentication contracts. No token validation is implemented here."""
from dataclasses import dataclass
from typing import Protocol, FrozenSet

@dataclass(frozen=True)
class VerifiedPrincipal:
    subject: str
    issuer: str
    audience: str
    expires_at: int
    roles: FrozenSet[str] = frozenset()

class TokenVerifier(Protocol):
    def verify(self, token: str) -> VerifiedPrincipal:
        """Validate signature, issuer, audience, time claims and revocation; raise on failure."""
        ...

class AuthenticationUnavailable(RuntimeError):
    pass

class AuthenticationRejected(RuntimeError):
    pass

def authenticate(authorization: str | None, verifier: TokenVerifier | None) -> VerifiedPrincipal:
    """Fail closed. Only a configured provider adapter may return a principal."""
    if verifier is None:
        raise AuthenticationUnavailable("production authentication is not configured")
    if not authorization or not authorization.startswith("Bearer "):
        raise AuthenticationRejected("bearer credential required")
    token = authorization[7:].strip()
    if not token or len(token) > 16384 or any(ch.isspace() for ch in token):
        raise AuthenticationRejected("malformed bearer credential")
    try:
        principal = verifier.verify(token)
    except Exception as exc:
        raise AuthenticationRejected("credential rejected") from exc
    if not isinstance(principal, VerifiedPrincipal) or not principal.subject or not principal.issuer or not principal.audience:
        raise AuthenticationRejected("provider returned invalid principal")
    return principal
