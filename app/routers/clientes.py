"""CRUD de clientes."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.security import require_api_key

router = APIRouter(
    prefix="/clientes",
    tags=["clientes"],
    dependencies=[Depends(require_api_key)],
)


def _buscar_ou_404(db: Session, cliente_id: int) -> models.Cliente:
    cliente = db.get(models.Cliente, cliente_id)
    if cliente is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Cliente {cliente_id} não encontrado.")
    return cliente


@router.post("", response_model=schemas.ClienteOut, status_code=status.HTTP_201_CREATED)
def criar_cliente(dados: schemas.ClienteCreate, db: Session = Depends(get_db)):
    cliente = models.Cliente(**dados.model_dump())
    db.add(cliente)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Já existe um cliente com este e-mail.")
    db.refresh(cliente)
    return cliente


@router.get("", response_model=list[schemas.ClienteOut])
def listar_clientes(
    busca: str | None = Query(default=None, description="Filtra por nome ou e-mail"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(models.Cliente).order_by(models.Cliente.id)
    if busca:
        termo = f"%{busca}%"
        stmt = stmt.where(
            or_(models.Cliente.nome.ilike(termo), models.Cliente.email.ilike(termo))
        )
    return db.scalars(stmt.limit(limit).offset(offset)).all()


@router.get("/{cliente_id}", response_model=schemas.ClienteOut)
def detalhar_cliente(cliente_id: int, db: Session = Depends(get_db)):
    return _buscar_ou_404(db, cliente_id)


@router.patch("/{cliente_id}", response_model=schemas.ClienteOut)
def atualizar_cliente(
    cliente_id: int, dados: schemas.ClienteUpdate, db: Session = Depends(get_db)
):
    cliente = _buscar_ou_404(db, cliente_id)
    for campo, valor in dados.model_dump(exclude_unset=True).items():
        setattr(cliente, campo, valor)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Já existe um cliente com este e-mail.")
    db.refresh(cliente)
    return cliente


@router.delete("/{cliente_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_cliente(cliente_id: int, db: Session = Depends(get_db)):
    cliente = _buscar_ou_404(db, cliente_id)
    if cliente.pedidos:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Cliente possui pedidos e não pode ser excluído. "
            "Mantenha o cadastro para preservar o histórico de vendas.",
        )
    db.delete(cliente)
    db.commit()
