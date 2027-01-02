"""Provider-neutral mapping from verified OIDC identity to internal UUID."""
class IdentityMappingUnavailable(RuntimeError): pass
class IdentityNotBound(RuntimeError): pass

def resolve_internal_user(principal, lookup):
    """Resolve only a verified (issuer, subject) pair through a trusted lookup."""
    issuer = getattr(principal, 'issuer', None)
    subject = getattr(principal, 'subject', None)
    if not isinstance(issuer, str) or not issuer or not isinstance(subject, str) or not subject:
        raise IdentityMappingUnavailable('verified external identity required')
    if not callable(lookup):
        raise IdentityMappingUnavailable('trusted identity repository unavailable')
    try:
        user_id = lookup(issuer, subject)
    except Exception as exc:
        raise IdentityMappingUnavailable('identity lookup failed') from exc
    if not isinstance(user_id, str) or not user_id:
        raise IdentityNotBound('external identity is not bound to an internal account')
    return user_id
