"""Configurações lidas de variáveis de ambiente.

Os valores padrão servem apenas para desenvolvimento local. Em produção,
defina DATABASE_URL e API_KEY reais no ambiente (veja .env.example).
"""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./vendas.db")
    # Valor de desenvolvimento, propositalmente óbvio. Nunca use em produção.
    api_key: str = os.getenv("API_KEY", "dev-api-key-troque-em-producao")


settings = Settings()
