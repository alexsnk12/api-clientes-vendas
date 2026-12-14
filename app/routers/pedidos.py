"""Pedidos: criação, listagem, detalhe e cancelamento."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app import models, schemas, services
from app.database import get_db
from app.security import require_api_key

router = APIRouter(
    prefix="/pedidos",
    tags=["pedidos"],
    dependencies=[Depends(require_api_key)],
)


def _buscar_ou_404(db: Session, pedido_id: int) -> models.Pedido:
    pedido = db.scalar(
        select(models.Pedido)
        .where(models.Pedido.id == pedido_id)
        .options(selectinload(models.Pedido.itens))
    )
    if pedido is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Pedido {pedido_id} não encontrado.")
    return pedido


@router.post("", response_model=schemas.PedidoOut, status_code=status.HTTP_201_CREATED)
def criar_pedido(dados: schemas.PedidoCreate, db: Session = Depends(get_db)):
    return services.criar_pedido(db, dados)


@router.get("", response_model=list[schemas.PedidoOut])
def listar_pedidos(
    cliente_id: int | None = None,
    status_pedido: Literal["confirmado", "cancelado"] | None = Query(
        default=None, alias="status"
    ),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = (
        select(models.Pedido)
        .options(selectinload(models.Pedido.itens))
        .order_by(models.Pedido.id.desc())
    )
    if cliente_id is not None:
        stmt = stmt.where(models.Pedido.cliente_id == cliente_id)
    if status_pedido is not None:
        stmt = stmt.where(models.Pedido.status == status_pedido)
    return db.scalars(stmt.limit(limit).offset(offset)).all()


@router.get("/{pedido_id}", response_model=schemas.PedidoOut)
def detalhar_pedido(pedido_id: int, db: Session = Depends(get_db)):
    return _buscar_ou_404(db, pedido_id)


@router.post("/{pedido_id}/cancelar", response_model=schemas.PedidoOut)
def cancelar_pedido(pedido_id: int, db: Session = Depends(get_db)):
    pedido = _buscar_ou_404(db, pedido_id)
    return services.cancelar_pedido(db, pedido)
