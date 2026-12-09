import uuid

import jwt


class EntraVerifier:
    def __init__(self, tenant, audience, allowed_agents):
        # UUID validation prevents configuration being used as an arbitrary JWKS URL.
        self.tenant = str(uuid.UUID(tenant))
        self.audience = audience
        self.agents = set(allowed_agents)
        self.keys = jwt.PyJWKClient(
            f"https://login.microsoftonline.com/{self.tenant}/discovery/v2.0/keys", timeout=5
        )

    def __call__(self, token):
        key = self.keys.get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            key.key,
            algorithms=["RS256"],
            audience=self.audience,
            issuer=f"https://login.microsoftonline.com/{self.tenant}/v2.0",
            options={"require": ["exp", "iat", "nbf", "oid", "tid", "aud", "iss"]},
        )
        if claims["tid"] != self.tenant or claims["oid"] not in self.agents:
            raise jwt.InvalidTokenError("Agent not allowed")
        # Delegated access tokens only, not client credentials or an ID token.
        if "access_as_agent" not in claims.get("scp", "").split():
            raise jwt.InvalidTokenError("Agent scope required")
        return claims["oid"]
