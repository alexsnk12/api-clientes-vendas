# API de Clientes e Vendas

API REST para controle de clientes, produtos e pedidos, construída com
Python e FastAPI. O projeto simula a rotina de uma pequena operação de
vendas: cadastrar clientes e produtos, registrar pedidos com baixa de
estoque, calcular o total e cancelar pedidos devolvendo os itens ao estoque.

## Funcionalidades

- **Clientes:** cadastro, listagem com busca por nome/e-mail, detalhe,
  atualização parcial e exclusão (bloqueada se o cliente tiver pedidos,
  para preservar o histórico).
- **Produtos:** cadastro com SKU único, preço e estoque, listagem com busca
  e filtro "apenas com estoque", atualização e exclusão (bloqueada se o
  produto já foi vendido).
- **Pedidos:** criação com vários itens, soma automática de itens repetidos,
  validação de estoque antes de qualquer baixa, cálculo do total, listagem
  com filtros por cliente e status, detalhe e cancelamento com devolução
  ao estoque.
- **Validações:** e-mail válido, preço maior que zero, quantidades positivas
  e campos obrigatórios, via Pydantic (erros `422`).
- **Erros claros:** `404` para registros inexistentes, `409` para conflitos
  (e-mail/SKU duplicado, estoque insuficiente, cancelamento repetido) e
  `401` para API key ausente ou inválida.
- **Autenticação simples:** header `X-API-Key`, configurável por variável
  de ambiente.
- **Documentação automática:** OpenAPI/Swagger em `/docs`.

## Stack

- Python 3.12
- FastAPI + Uvicorn
- SQLAlchemy 2.0 (SQLite por padrão, PostgreSQL via `DATABASE_URL`)
- Pydantic 2
- Pytest + HTTPX (TestClient)

## Arquitetura

```
app/
├── main.py          # cria a aplicação e registra as rotas
├── config.py        # configurações via variáveis de ambiente
├── database.py      # engine, sessão e dependência get_db
├── models.py        # tabelas: clientes, produtos, pedidos, itens_pedido
├── schemas.py       # entrada/saída da API e validações (Pydantic)
├── security.py      # autenticação por API key
├── services.py      # regras de negócio de pedidos (estoque e cancelamento)
└── routers/
    ├── clientes.py  # CRUD de clientes
    ├── produtos.py  # CRUD de produtos
    └── pedidos.py   # criação, listagem, detalhe e cancelamento
tests/
├── conftest.py      # banco temporário e cliente de teste
└── test_api.py      # fluxo principal, validações, estoque e autenticação
```

As rotas cuidam de HTTP (status, parâmetros, respostas) e as regras de
pedido ficam em `services.py`, separadas para serem testadas e explicadas
isoladamente.

## Como rodar localmente

Pré-requisito: Python 3.10+.

```bash
# 1. Criar e ativar o ambiente virtual
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Instalar as dependências
pip install -r requirements.txt

# 3. (Opcional) configurar variáveis de ambiente
cp .env.example .env             # e ajuste os valores

# 4. Subir a API
uvicorn app.main:app --reload
```

A API sobe em `http://127.0.0.1:8000` e a documentação interativa fica em
`http://127.0.0.1:8000/docs`. O banco SQLite (`vendas.db`) e as tabelas são
criados automaticamente na primeira execução.

### Variáveis de ambiente

| Variável       | Padrão (desenvolvimento)            | Descrição                              |
| -------------- | ----------------------------------- | -------------------------------------- |
| `DATABASE_URL` | `sqlite:///./vendas.db`             | URL do banco (SQLAlchemy)              |
| `API_KEY`      | `dev-api-key-troque-em-producao`    | Chave exigida no header `X-API-Key`    |

Para usar PostgreSQL, instale o driver (`pip install "psycopg[binary]"`) e
defina, por exemplo:
`DATABASE_URL=postgresql+psycopg://usuario:senha@localhost:5432/vendas`.

> A chave padrão é um valor de desenvolvimento, propositalmente óbvio.
> Fora do ambiente local, defina uma `API_KEY` secreta de verdade.

## Exemplos de requisições

Todas as rotas de negócio exigem o header `X-API-Key`.

```bash
# Criar um cliente
curl -X POST http://127.0.0.1:8000/clientes \
  -H "X-API-Key: dev-api-key-troque-em-producao" \
  -H "Content-Type: application/json" \
  -d '{"nome": "Maria Silva", "email": "maria@exemplo.com"}'

# Criar um produto
curl -X POST http://127.0.0.1:8000/produtos \
  -H "X-API-Key: dev-api-key-troque-em-producao" \
  -H "Content-Type: application/json" \
  -d '{"nome": "Teclado mecânico", "sku": "TEC-001", "preco": 199.90, "estoque": 10}'

# Criar um pedido (baixa o estoque e calcula o total)
curl -X POST http://127.0.0.1:8000/pedidos \
  -H "X-API-Key: dev-api-key-troque-em-producao" \
  -H "Content-Type: application/json" \
  -d '{"cliente_id": 1, "itens": [{"produto_id": 1, "quantidade": 3}]}'

# Listar pedidos cancelados de um cliente
curl "http://127.0.0.1:8000/pedidos?cliente_id=1&status=cancelado" \
  -H "X-API-Key: dev-api-key-troque-em-producao"

# Cancelar um pedido (devolve os itens ao estoque)
curl -X POST http://127.0.0.1:8000/pedidos/1/cancelar \
  -H "X-API-Key: dev-api-key-troque-em-producao"
```

Resposta de um pedido criado:

```json
{
  "id": 1,
  "cliente_id": 1,
  "status": "confirmado",
  "itens": [
    {"produto_id": 1, "quantidade": 3, "preco_unitario": 199.9}
  ],
  "total": 599.7,
  "criado_em": "2026-12-14T01:35:00Z"
}
```

## Testes

```bash
python -m pytest -q
```

Os testes usam um banco SQLite em memória, isolado do banco local, e cobrem:
autenticação (sem chave e com chave errada), CRUD e busca de clientes,
e-mail duplicado e inválido, filtro de produtos com estoque, fluxo completo
de pedido com total e baixa de estoque, estoque insuficiente sem baixa
parcial, cliente inexistente, pedido sem itens, cancelamento com devolução
ao estoque, cancelamento duplicado e exclusão bloqueada de cliente com
pedidos.

## Decisões técnicas

- **Dinheiro como `Decimal`/`Numeric`, nunca `float`**, para não perder
  centavos em cálculos.
- **Preço congelado no item do pedido:** se o produto mudar de preço depois,
  pedidos antigos mantêm o valor cobrado na época.
- **Validação de estoque antes de qualquer baixa:** ou o pedido inteiro é
  criado, ou nada muda (transação). Itens repetidos do mesmo produto são
  somados antes da validação.
- **Exclusão bloqueada com histórico:** cliente com pedidos e produto já
  vendido não são excluídos, preservando o histórico de vendas.
- **SQLite por padrão, PostgreSQL por configuração:** o mesmo código roda
  nos dois, trocando apenas `DATABASE_URL`.
- **API key simples:** proteção básica para estudo/uso interno, comparada
  com `secrets.compare_digest`. Não substitui autenticação de usuários.

## Próximos passos

- Migrações de banco com Alembic (hoje as tabelas são criadas na subida).
- Autenticação de usuários com OAuth2/JWT e senhas hasheadas.
- Paginação com total de registros e ordenação configurável.
- Relatório de vendas por período e por cliente.
- Deploy com Docker e variáveis de ambiente do provedor.
