"""Ponto de entrada da API de clientes e vendas.

Rode localmente com:
    uvicorn app.main:app --reload
Documentação interativa em http://127.0.0.1:8000/docs
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import models  # noqa: F401  (registra as tabelas no metadata)
from app.database import Base, engine
from app.routers import clientes, pedidos, produtos


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Para estudo, cria as tabelas na subida. Em produção, use migrações (Alembic).
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="API de Clientes e Vendas",
    description=(
        "Cadastro de clientes e produtos, pedidos com baixa de estoque, "
        "cálculo de total e cancelamento com devolução ao estoque. "
        "Todas as rotas de negócio exigem o header X-API-Key."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(clientes.router)
app.include_router(produtos.router)
app.include_router(pedidos.router)


@app.get("/", tags=["geral"])
def raiz():
    return {"nome": "API de Clientes e Vendas", "documentacao": "/docs"}


@app.get("/health", tags=["geral"])
def health():
    return {"status": "ok"}
