"""Fixtures: banco SQLite temporário e cliente HTTP de teste.

A API key de teste é definida antes de importar a aplicação, porque as
configurações são lidas na importação.
"""

import os

os.environ["API_KEY"] = "chave-de-teste"
os.environ["DATABASE_URL"] = "sqlite:///./teste-nao-usado.db"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def auth():
    return {"X-API-Key": "chave-de-teste"}


@pytest.fixture()
def cliente_id(client, auth):
    resposta = client.post(
        "/clientes",
        json={"nome": "Maria Silva", "email": "maria@exemplo.com"},
        headers=auth,
    )
    assert resposta.status_code == 201
    return resposta.json()["id"]


@pytest.fixture()
def produto_id(client, auth):
    resposta = client.post(
        "/produtos",
        json={"nome": "Teclado mecânico", "sku": "TEC-001", "preco": 199.90, "estoque": 10},
        headers=auth,
    )
    assert resposta.status_code == 201
    return resposta.json()["id"]
