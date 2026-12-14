"""Schemas Pydantic: o que entra e o que sai da API, com validações."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, PlainSerializer

# Dinheiro trafega como número no JSON, mas é Decimal por dentro.
Money = Annotated[
    Decimal,
    PlainSerializer(lambda v: float(v), return_type=float, when_used="json"),
]


class ClienteCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr
    telefone: str | None = Field(default=None, max_length=30)


class ClienteUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=2, max_length=120)
    email: EmailStr | None = None
    telefone: str | None = Field(default=None, max_length=30)


class ClienteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    email: EmailStr
    telefone: str | None
    criado_em: datetime


class ProdutoCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    sku: str | None = Field(default=None, max_length=60)
    preco: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    estoque: int = Field(default=0, ge=0)


class ProdutoUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=2, max_length=120)
    sku: str | None = Field(default=None, max_length=60)
    preco: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    estoque: int | None = Field(default=None, ge=0)


class ProdutoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    sku: str | None
    preco: Money
    estoque: int
    criado_em: datetime


class ItemPedidoCreate(BaseModel):
    produto_id: int
    quantidade: int = Field(gt=0)


class PedidoCreate(BaseModel):
    cliente_id: int
    itens: list[ItemPedidoCreate] = Field(min_length=1)


class ItemPedidoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    produto_id: int
    quantidade: int
    preco_unitario: Money


class PedidoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cliente_id: int
    status: Literal["confirmado", "cancelado"]
    itens: list[ItemPedidoOut]
    total: Money
    criado_em: datetime
