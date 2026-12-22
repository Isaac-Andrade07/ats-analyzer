import hashlib
import hmac
from datetime import UTC, datetime, timedelta

import pytest

from tests.conftest import Pessoa

SEGREDO = "segredo-de-teste"


@pytest.fixture
def mp(cliente, monkeypatch):
    """Mercado Pago falso: guarda as preferências criadas e devolve pagamentos configuráveis."""
    from app import mercadopago
    from app.config import settings

    monkeypatch.setattr(settings, "mp_access_token", "TEST-token")
    monkeypatch.setattr(settings, "mp_webhook_secret", SEGREDO)
    estado = {"referencias": [], "pagamentos": {}}

    def criar_preferencia(referencia, email):
        estado["referencias"].append(referencia)
        return "https://mercadopago.test/checkout"

    monkeypatch.setattr(mercadopago, "criar_preferencia", criar_preferencia)
    monkeypatch.setattr(mercadopago, "buscar_pagamento", lambda pid: estado["pagamentos"][pid])
    return estado


def assinar(data_id, request_id="req-1", ts="1700000000"):
    manifesto = f"id:{data_id};request-id:{request_id};ts:{ts};"
    v1 = hmac.new(SEGREDO.encode(), manifesto.encode(), hashlib.sha256).hexdigest()
    return {"x-signature": f"ts={ts},v1={v1}", "x-request-id": request_id}


def notificar(cliente, data_id, cabecalhos=None):
    return cliente.post(f"/api/pagamentos/webhook?data.id={data_id}&type=payment",
                        headers=cabecalhos if cabecalhos is not None else assinar(data_id))


def comprar(pessoa, mp, pid="123", status="approved", valor=14.90):
    assert pessoa.c.post("/api/pagamentos/checkout", headers=pessoa.h).json()["url"]
    mp["pagamentos"][pid] = {"id": int(pid), "status": status, "currency_id": "BRL",
                             "transaction_amount": valor, "external_reference": mp["referencias"][-1]}
    return notificar(pessoa.c, pid)


def plano(pessoa):
    return pessoa.c.get("/api/conta", headers=pessoa.h).json()


def test_checkout_indisponivel_sem_token(pessoa):
    assert pessoa.c.post("/api/pagamentos/checkout", headers=pessoa.h).status_code == 503
    assert pessoa.c.get("/api/pagamentos/planos").json()["pagamentos_ativos"] is False


def test_pagamento_aprovado_libera_pro_por_30_dias(pessoa, mp):
    assert comprar(pessoa, mp).status_code == 200
    conta = plano(pessoa)
    assert conta["plano"] == "pro" and conta["limite_mes"] == 100
    validade = datetime.fromisoformat(conta["pro_ate"])
    assert timedelta(days=29) < validade - datetime.now(UTC) <= timedelta(days=30)


def test_notificacao_repetida_nao_soma_dias(pessoa, mp):
    comprar(pessoa, mp)
    primeira = plano(pessoa)["pro_ate"]
    assert notificar(pessoa.c, "123").status_code == 200
    assert plano(pessoa)["pro_ate"] == primeira


def test_assinatura_invalida_e_recusada(pessoa, mp):
    pessoa.c.post("/api/pagamentos/checkout", headers=pessoa.h)
    mp["pagamentos"]["9"] = {"id": 9, "status": "approved", "currency_id": "BRL",
                             "transaction_amount": 14.90, "external_reference": mp["referencias"][-1]}
    falsa = {"x-signature": "ts=1,v1=" + "0" * 64, "x-request-id": "x"}
    assert notificar(pessoa.c, "9", falsa).status_code == 401
    assert notificar(pessoa.c, "9", {}).status_code == 401
    assert plano(pessoa)["plano"] == "gratis"


def test_valor_menor_ou_recusado_nao_libera(cliente, mp):
    a = Pessoa(cliente, "a@exemplo.com")
    comprar(a, mp, pid="1", valor=1.00)
    assert plano(a)["plano"] == "gratis"
    b = Pessoa(cliente, "b@exemplo.com")
    comprar(b, mp, pid="2", status="rejected")
    assert plano(b)["plano"] == "gratis"


def test_estorno_retira_o_pro(pessoa, mp):
    comprar(pessoa, mp)
    mp["pagamentos"]["123"]["status"] = "refunded"
    notificar(pessoa.c, "123")
    assert plano(pessoa)["plano"] == "gratis"


def test_pagamento_de_outra_pessoa_nao_libera_quem_nao_pagou(cliente, mp):
    a = Pessoa(cliente, "a@exemplo.com")
    b = Pessoa(cliente, "b@exemplo.com")
    comprar(a, mp)
    assert plano(a)["plano"] == "pro" and plano(b)["plano"] == "gratis"


def test_webhook_ignora_outros_tipos_e_ids_estranhos(cliente, mp):
    assert cliente.post("/api/pagamentos/webhook?data.id=1&type=merchant_order").status_code == 200
    assert cliente.post("/api/pagamentos/webhook?data.id=abc&type=payment").status_code == 200


def test_ip_do_cliente_atras_do_proxy(monkeypatch):
    from starlette.requests import Request

    from app.config import settings
    from app.security import ip_cliente

    def pedido(cabecalhos):
        escopo = {"type": "http", "headers": [(k.encode(), v.encode()) for k, v in cabecalhos.items()],
                  "client": ("10.0.0.1", 1)}
        return Request(escopo)

    monkeypatch.setattr(settings, "confiar_cabecalhos_proxy", True)
    assert ip_cliente(pedido({"true-client-ip": "200.1.1.1", "x-forwarded-for": "1.2.3.4"})) == "200.1.1.1"
    assert ip_cliente(pedido({"x-forwarded-for": "1.2.3.4"})) == "10.0.0.1"
    monkeypatch.setattr(settings, "confiar_cabecalhos_proxy", False)
    assert ip_cliente(pedido({"true-client-ip": "200.1.1.1"})) == "10.0.0.1"
