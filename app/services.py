"""Regras de negócio de pedidos: estoque, total e cancelamento.

Ficam fora das rotas para poderem ser testadas e explicadas isoladamente.
"""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app import models, schemas


def criar_pedido(db: Session, dados: schemas.PedidoCreate) -> models.Pedido:
    cliente = db.get(models.Cliente, dados.cliente_id)
    if cliente is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            f"Cliente {dados.cliente_id} não encontrado.",
        )

    # Se o mesmo produto vier repetido, soma as quantidades antes de validar.
    quantidades: dict[int, int] = {}
    for item in dados.itens:
        quantidades[item.produto_id] = quantidades.get(item.produto_id, 0) + item.quantidade

    produtos: dict[int, models.Produto] = {}
    for produto_id, quantidade in quantidades.items():
        produto = db.get(models.Produto, produto_id)
        if produto is None:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                f"Produto {produto_id} não encontrado.",
            )
        if produto.estoque < quantidade:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                f"Estoque insuficiente para '{produto.nome}': "
                f"disponível {produto.estoque}, solicitado {quantidade}.",
            )
        produtos[produto_id] = produto

    # Só baixa o estoque depois de validar todos os itens: ou o pedido
    # inteiro é criado, ou nada muda (transação).
    pedido = models.Pedido(cliente_id=cliente.id)
    for produto_id, quantidade in quantidades.items():
        produto = produtos[produto_id]
        produto.estoque -= quantidade
        pedido.itens.append(
            models.ItemPedido(
                produto_id=produto_id,
                quantidade=quantidade,
                preco_unitario=produto.preco,
            )
        )

    db.add(pedido)
    db.commit()
    db.refresh(pedido)
    return pedido


def cancelar_pedido(db: Session, pedido: models.Pedido) -> models.Pedido:
    if pedido.status == "cancelado":
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Pedido {pedido.id} já está cancelado.",
        )

    # Devolve os itens ao estoque.
    for item in pedido.itens:
        produto = db.get(models.Produto, item.produto_id)
        if produto is not None:
            produto.estoque += item.quantidade

    pedido.status = "cancelado"
    db.commit()
    db.refresh(pedido)
    return pedido
