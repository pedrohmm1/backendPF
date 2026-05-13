import os
import json
from functools import wraps
from urllib.request import urlopen

import jwt
from flask import request, jsonify, g


class AuthError(Exception):
    def __init__(self, error, status_code):
        self.error = error
        self.status_code = status_code


_jwks_cache = None


def _get_jwks():
    """Busca as chaves públicas do Auth0 (cacheada)."""
    global _jwks_cache
    if _jwks_cache is None:
        domain = os.getenv("AUTH0_DOMAIN")
        url = f"https://{domain}/.well-known/jwks.json"
        with urlopen(url) as response:
            _jwks_cache = json.loads(response.read())
    return _jwks_cache


def _get_token_from_header():
    auth = request.headers.get("Authorization", None)
    if not auth:
        raise AuthError(
            {
                "code": "authorization_header_missing",
                "description": "Authorization header is expected",
            },
            401,
        )

    parts = auth.split()
    if parts[0].lower() != "bearer":
        raise AuthError(
            {
                "code": "invalid_header",
                "description": "Authorization header must start with Bearer",
            },
            401,
        )

    if len(parts) != 2:
        raise AuthError(
            {
                "code": "invalid_header",
                "description": "Token not found",
            },
            401,
        )

    return parts[1]


def _decode_token(token):
    domain = os.getenv("AUTH0_DOMAIN")
    audience = os.getenv("AUTH0_AUDIENCE")
    issuer = f"https://{domain}/"

    try:
        unverified_header = jwt.get_unverified_header(token)
    except jwt.DecodeError:
        raise AuthError(
            {
                "code": "invalid_header",
                "description": "Invalid header. Use an RS256 signed JWT",
            },
            401,
        )

    jwks = _get_jwks()
    rsa_key = None

    for key in jwks["keys"]:
        if key["kid"] == unverified_header.get("kid"):
            rsa_key = jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(key))
            break

    if rsa_key is None:
        raise AuthError(
            {
                "code": "invalid_header",
                "description": "Unable to find appropriate key",
            },
            401,
        )

    try:
        payload = jwt.decode(
            token,
            rsa_key,
            algorithms=["RS256"],
            audience=audience,
            issuer=issuer,
        )
        return payload

    except jwt.ExpiredSignatureError:
        raise AuthError(
            {"code": "token_expired", "description": "Token expired"}, 401
        )

    except jwt.InvalidAudienceError:
        raise AuthError(
            {"code": "invalid_claims", "description": "Incorrect audience"}, 401
        )

    except Exception:
        raise AuthError(
            {
                "code": "invalid_header",
                "description": "Unable to parse authentication token",
            },
            401,
        )


# 🔥 CORREÇÃO PRINCIPAL AQUI
def requires_auth(f):
    """Garante que a request tem um JWT válido do Auth0."""
    @wraps(f)
    def decorated(*args, **kwargs):
        # ✅ LIBERA PREFLIGHT (ESSENCIAL PRO CORS FUNCIONAR)
        if request.method == "OPTIONS":
            return "", 200

        token = _get_token_from_header()
        payload = _decode_token(token)
        g.current_user = payload

        return f(*args, **kwargs)

    return decorated


def _get_user_roles(payload):
    namespace = os.getenv("AUTH0_NAMESPACE", "https://imoveis-api/")
    return payload.get(f"{namespace}roles", []) or []


def _get_user_permissions(payload):
    perms = payload.get("permissions", []) or []
    return [p.strip() for p in perms]


def requires_role(*allowed_roles):
    """Permite a rota apenas para usuários com pelo menos um dos papéis informados."""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            roles = _get_user_roles(g.current_user)
            if not any(r in roles for r in allowed_roles):
                return jsonify({"message": "Forbidden: role required"}), 403
            return f(*args, **kwargs)

        return decorated

    return decorator


def requires_permission(permission):
    """Permite a rota apenas se o token tiver a permission especificada."""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            perms = _get_user_permissions(g.current_user)
            if permission not in perms:
                return jsonify(
                    {"message": f"Forbidden: missing {permission}"}
                ), 403
            return f(*args, **kwargs)

        return decorated

    return decorator


def get_user_email():
    """Email do usuário autenticado, vindo do token."""
    payload = g.current_user
    namespace = os.getenv("AUTH0_NAMESPACE", "https://imoveis-api/")

    return (
        payload.get("email")
        or payload.get(f"{namespace}email")
        or payload.get("sub")
    )