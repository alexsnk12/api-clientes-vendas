"""Autenticação simples por API key no header X-API-Key.

É uma proteção básica, adequada para estudo e uso interno. Para um sistema
com usuários finais, o próximo passo seria OAuth2/JWT com senhas hasheadas.
"""

import secrets

from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

from app.config import settings

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(api_key: str | None = Security(api_key_header)) -> None:
    if api_key is None or not secrets.compare_digest(api_key, settings.api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key ausente ou inválida. Envie o header X-API-Key.",
        )
