"""Cliente mínimo da API do Mercado Pago (Checkout Pro), só com a biblioteca padrão."""

import hashlib
import hmac
import json
import urllib.error
import urllib.request

from .config import settings

BASE = "https://api.mercadopago.com"
TEMPO_LIMITE = 10


class ErroMercadoPago(RuntimeError):
    """Falha ao falar com o Mercado Pago."""


def _pedir(metodo: str, caminho: str, corpo: dict | None = None, chave_idempotencia: str = "") -> dict:
    cabecalhos = {
        "Authorization": f"Bearer {settings.mp_access_token}",
        "Content-Type": "application/json",
    }
    if chave_idempotencia:
        cabecalhos["X-Idempotency-Key"] = chave_idempotencia
    dados = json.dumps(corpo).encode() if corpo is not None else None
    pedido = urllib.request.Request(BASE + caminho, data=dados, headers=cabecalhos, method=metodo)
    try:
        with urllib.request.urlopen(pedido, timeout=TEMPO_LIMITE) as resposta:  # noqa: S310 (URL fixa)
            return json.loads(resposta.read().decode())
    except (urllib.error.URLError, TimeoutError, ValueError) as erro:
        raise ErroMercadoPago("Falha na comunicação com o Mercado Pago.") from erro


def criar_preferencia(referencia: str, email: str) -> str:
    """Cria o checkout do passe Pro e devolve o link de pagamento."""
    site = settings.site_url.rstrip("/")
    corpo = {
        "items": [{
            "id": "passe-pro",
            "title": f"passa. Pro ({settings.dias_pro} dias)",
            "quantity": 1,
            "currency_id": "BRL",
            "unit_price": round(settings.preco_pro, 2),
        }],
        "payer": {"email": email},
        "external_reference": referencia,
        "back_urls": {
            "success": f"{site}/#/conta",
            "pending": f"{site}/#/conta",
            "failure": f"{site}/#/planos",
        },
        "auto_return": "approved",
        "notification_url": f"{settings.api_publica.rstrip('/')}/api/pagamentos/webhook?source_news=webhooks",
        "statement_descriptor": "PASSA",
    }
    resposta = _pedir("POST", "/checkout/preferences", corpo, chave_idempotencia=referencia)
    link = resposta.get("init_point")
    if not link:
        raise ErroMercadoPago("O Mercado Pago não devolveu o link de pagamento.")
    return link


def buscar_pagamento(pagamento_id: str) -> dict:
    return _pedir("GET", f"/v1/payments/{pagamento_id}")


def assinatura_valida(x_signature: str, x_request_id: str, data_id: str, segredo: str) -> bool:
    """Confere a assinatura x-signature que o Mercado Pago manda em cada notificação."""
    partes = {}
    for parte in (x_signature or "").split(","):
        chave, _, valor = parte.strip().partition("=")
        partes[chave] = valor
    ts, v1 = partes.get("ts"), partes.get("v1")
    if not (ts and v1 and segredo):
        return False
    if data_id.isalnum():
        data_id = data_id.lower()
    manifesto = f"id:{data_id};request-id:{x_request_id};ts:{ts};"
    esperado = hmac.new(segredo.encode(), manifesto.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperado, v1)
