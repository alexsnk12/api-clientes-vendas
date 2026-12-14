"""Testes do fluxo principal, validações, estoque e autenticação."""


def test_health_nao_exige_autenticacao(client):
    resposta = client.get("/health")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}


def test_rota_de_negocio_sem_api_key_retorna_401(client):
    assert client.get("/clientes").status_code == 401


def test_rota_de_negocio_com_api_key_errada_retorna_401(client):
    resposta = client.get("/clientes", headers={"X-API-Key": "errada"})
    assert resposta.status_code == 401


def test_criar_e_buscar_cliente(client, auth):
    resposta = client.post(
        "/clientes",
        json={"nome": "João Souza", "email": "joao@exemplo.com", "telefone": "11999990000"},
        headers=auth,
    )
    assert resposta.status_code == 201
    cliente = resposta.json()
    assert cliente["nome"] == "João Souza"

    busca = client.get("/clientes", params={"busca": "joao@"}, headers=auth)
    assert busca.status_code == 200
    assert [c["id"] for c in busca.json()] == [cliente["id"]]


def test_email_duplicado_retorna_409(client, auth, cliente_id):
    resposta = client.post(
        "/clientes",
        json={"nome": "Outra Maria", "email": "maria@exemplo.com"},
        headers=auth,
    )
    assert resposta.status_code == 409


def test_email_invalido_retorna_422(client, auth):
    resposta = client.post(
        "/clientes",
        json={"nome": "Sem Email", "email": "nao-e-email"},
        headers=auth,
    )
    assert resposta.status_code == 422


def test_atualizar_e_excluir_cliente_sem_pedidos(client, auth, cliente_id):
    resposta = client.patch(
        f"/clientes/{cliente_id}", json={"telefone": "11888887777"}, headers=auth
    )
    assert resposta.status_code == 200
    assert resposta.json()["telefone"] == "11888887777"

    assert client.delete(f"/clientes/{cliente_id}", headers=auth).status_code == 204
    assert client.get(f"/clientes/{cliente_id}", headers=auth).status_code == 404


def test_produto_preco_invalido_retorna_422(client, auth):
    resposta = client.post(
        "/produtos",
        json={"nome": "Grátis", "preco": 0, "estoque": 1},
        headers=auth,
    )
    assert resposta.status_code == 422


def test_listar_produtos_apenas_com_estoque(client, auth, produto_id):
    client.post(
        "/produtos",
        json={"nome": "Mouse", "preco": 59.90, "estoque": 0},
        headers=auth,
    )
    resposta = client.get(
        "/produtos", params={"apenas_com_estoque": True}, headers=auth
    )
    assert resposta.status_code == 200
    assert [p["id"] for p in resposta.json()] == [produto_id]


def test_fluxo_de_pedido_calcula_total_e_baixa_estoque(
    client, auth, cliente_id, produto_id
):
    resposta = client.post(
        "/pedidos",
        json={
            "cliente_id": cliente_id,
            "itens": [{"produto_id": produto_id, "quantidade": 3}],
        },
        headers=auth,
    )
    assert resposta.status_code == 201
    pedido = resposta.json()
    assert pedido["status"] == "confirmado"
    assert pedido["total"] == 599.70
    assert pedido["itens"][0]["preco_unitario"] == 199.90

    produto = client.get(f"/produtos/{produto_id}", headers=auth).json()
    assert produto["estoque"] == 7

    detalhe = client.get(f"/pedidos/{pedido['id']}", headers=auth)
    assert detalhe.status_code == 200
    assert detalhe.json()["total"] == 599.70


def test_pedido_com_estoque_insuficiente_retorna_409_e_nao_baixa(
    client, auth, cliente_id, produto_id
):
    resposta = client.post(
        "/pedidos",
        json={
            "cliente_id": cliente_id,
            "itens": [{"produto_id": produto_id, "quantidade": 11}],
        },
        headers=auth,
    )
    assert resposta.status_code == 409
    assert "Estoque insuficiente" in resposta.json()["detail"]

    produto = client.get(f"/produtos/{produto_id}", headers=auth).json()
    assert produto["estoque"] == 10


def test_pedido_cliente_inexistente_retorna_404(client, auth, produto_id):
    resposta = client.post(
        "/pedidos",
        json={"cliente_id": 9999, "itens": [{"produto_id": produto_id, "quantidade": 1}]},
        headers=auth,
    )
    assert resposta.status_code == 404


def test_pedido_sem_itens_retorna_422(client, auth, cliente_id):
    resposta = client.post(
        "/pedidos", json={"cliente_id": cliente_id, "itens": []}, headers=auth
    )
    assert resposta.status_code == 422


def test_cancelar_pedido_devolve_estoque_e_nao_cancela_duas_vezes(
    client, auth, cliente_id, produto_id
):
    pedido = client.post(
        "/pedidos",
        json={
            "cliente_id": cliente_id,
            "itens": [{"produto_id": produto_id, "quantidade": 4}],
        },
        headers=auth,
    ).json()
    assert client.get(f"/produtos/{produto_id}", headers=auth).json()["estoque"] == 6

    cancelado = client.post(f"/pedidos/{pedido['id']}/cancelar", headers=auth)
    assert cancelado.status_code == 200
    assert cancelado.json()["status"] == "cancelado"
    assert client.get(f"/produtos/{produto_id}", headers=auth).json()["estoque"] == 10

    de_novo = client.post(f"/pedidos/{pedido['id']}/cancelar", headers=auth)
    assert de_novo.status_code == 409


def test_cliente_com_pedido_nao_pode_ser_excluido(
    client, auth, cliente_id, produto_id
):
    client.post(
        "/pedidos",
        json={
            "cliente_id": cliente_id,
            "itens": [{"produto_id": produto_id, "quantidade": 1}],
        },
        headers=auth,
    )
    resposta = client.delete(f"/clientes/{cliente_id}", headers=auth)
    assert resposta.status_code == 409


def test_listar_pedidos_com_filtro_de_status(client, auth, cliente_id, produto_id):
    pedido = client.post(
        "/pedidos",
        json={
            "cliente_id": cliente_id,
            "itens": [{"produto_id": produto_id, "quantidade": 1}],
        },
        headers=auth,
    ).json()
    client.post(f"/pedidos/{pedido['id']}/cancelar", headers=auth)

    cancelados = client.get("/pedidos", params={"status": "cancelado"}, headers=auth)
    assert [p["id"] for p in cancelados.json()] == [pedido["id"]]

    confirmados = client.get(
        "/pedidos", params={"status": "confirmado"}, headers=auth
    )
    assert confirmados.json() == []
