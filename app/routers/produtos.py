"""CRUD de produtos."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.security import require_api_key

router = APIRouter(
    prefix="/produtos",
    tags=["produtos"],
    dependencies=[Depends(require_api_key)],
)


def _buscar_ou_404(db: Session, produto_id: int) -> models.Produto:
    produto = db.get(models.Produto, produto_id)
    if produto is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Produto {produto_id} não encontrado.")
    return produto


@router.post("", response_model=schemas.ProdutoOut, status_code=status.HTTP_201_CREATED)
def criar_produto(dados: schemas.ProdutoCreate, db: Session = Depends(get_db)):
    produto = models.Produto(**dados.model_dump())
    db.add(produto)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Já existe um produto com este SKU.")
    db.refresh(produto)
    return produto


@router.get("", response_model=list[schemas.ProdutoOut])
def listar_produtos(
    busca: str | None = Query(default=None, description="Filtra por nome ou SKU"),
    apenas_com_estoque: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(models.Produto).order_by(models.Produto.id)
    if busca:
        termo = f"%{busca}%"
        stmt = stmt.where(
            or_(models.Produto.nome.ilike(termo), models.Produto.sku.ilike(termo))
        )
    if apenas_com_estoque:
        stmt = stmt.where(models.Produto.estoque > 0)
    return db.scalars(stmt.limit(limit).offset(offset)).all()


@router.get("/{produto_id}", response_model=schemas.ProdutoOut)
def detalhar_produto(produto_id: int, db: Session = Depends(get_db)):
    return _buscar_ou_404(db, produto_id)


@router.patch("/{produto_id}", response_model=schemas.ProdutoOut)
def atualizar_produto(
    produto_id: int, dados: schemas.ProdutoUpdate, db: Session = Depends(get_db)
):
    produto = _buscar_ou_404(db, produto_id)
    for campo, valor in dados.model_dump(exclude_unset=True).items():
        setattr(produto, campo, valor)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Já existe um produto com este SKU.")
    db.refresh(produto)
    return produto


@router.delete("/{produto_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_produto(produto_id: int, db: Session = Depends(get_db)):
    produto = _buscar_ou_404(db, produto_id)
    ja_vendido = db.scalar(
        select(models.ItemPedido.id)
        .where(models.ItemPedido.produto_id == produto_id)
        .limit(1)
    )
    if ja_vendido:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Produto já foi vendido e não pode ser excluído, "
            "para preservar o histórico de pedidos.",
        )
    db.delete(produto)
    db.commit()
