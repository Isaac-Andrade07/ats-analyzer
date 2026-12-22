import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import mercadopago as mp
from ..config import settings
from ..db import get_db
from ..deps import usuario_atual
from ..models import Pagamento, Usuario, agora, com_fuso
from ..security import exigir_dentro_do_limite, ip_cliente, limitador

router = APIRouter(prefix="/api/pagamentos", tags=["pagamentos"])

STATUS_ESTORNO = {"refunded", "charged_back", "cancelled"}


def centavos(valor: float) -> int:
    return round(float(valor) * 100)


@router.get("/planos")
def planos():
    return {
        "pagamentos_ativos": settings.pagamentos_ativos,
        "pro": {"preco": round(settings.preco_pro, 2), "dias": settings.dias_pro,
                "analises_mes": settings.limite_pro_mes, "curriculos_mes": settings.curriculos_pro_mes},
        "gratis": {"analises_mes": settings.limite_gratis_mes, "curriculos_mes": settings.curriculos_gratis_mes},
    }


@router.post("/checkout")
def checkout(usuario: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    if not settings.pagamentos_ativos:
        raise HTTPException(503, "Pagamentos indisponíveis no momento.")
    chave = f"checkout-usuario:{usuario.id}"
    exigir_dentro_do_limite(chave, 5, 10, "Espere alguns minutos antes de tentar de novo.")
    limitador.registrar(chave)
    pagamento = Pagamento(
        usuario_id=usuario.id, referencia=secrets.token_urlsafe(24),
        valor_centavos=centavos(settings.preco_pro), dias=settings.dias_pro,
    )
    db.add(pagamento)
    db.commit()
    try:
        link = mp.criar_preferencia(pagamento.referencia, usuario.email)
    except mp.ErroMercadoPago as erro:
        raise HTTPException(502, "Não foi possível abrir o pagamento. Tente novamente.") from erro
    return {"url": link}


def aplicar_status(db: Session, pagamento: Pagamento, dados: dict) -> None:
    """Libera ou retira o Pro conforme o status confirmado na API do Mercado Pago."""
    status = dados.get("status")
    usuario = pagamento.usuario
    if status == "approved" and pagamento.status != "aprovado":
        valor_pago = centavos(dados.get("transaction_amount") or 0)
        if dados.get("currency_id") != "BRL" or valor_pago < pagamento.valor_centavos:
            return
        inicio = max(com_fuso(usuario.pro_ate) or agora(), agora())
        usuario.pro_ate = inicio + timedelta(days=pagamento.dias)
        pagamento.status = "aprovado"
    elif status in STATUS_ESTORNO and pagamento.status == "aprovado":
        validade = (com_fuso(usuario.pro_ate) or agora()) - timedelta(days=pagamento.dias)
        usuario.pro_ate = validade if validade > agora() else None
        pagamento.status = "estornado"
    elif status in {"rejected"} and pagamento.status == "pendente":
        pagamento.status = "recusado"
    else:
        return
    pagamento.mp_pagamento_id = str(dados.get("id"))
    pagamento.atualizado_em = agora()
    db.commit()


@router.post("/webhook")
async def webhook(request: Request, db: Session = Depends(get_db)):
    chave_ip = f"webhook-ip:{ip_cliente(request)}"
    exigir_dentro_do_limite(chave_ip, 120, 1)
    limitador.registrar(chave_ip)

    parametros = request.query_params
    tipo = parametros.get("type") or parametros.get("topic") or ""
    data_id = parametros.get("data.id") or parametros.get("id") or ""
    if not data_id:
        try:
            corpo = await request.json()
        except ValueError:
            corpo = {}
        if isinstance(corpo, dict):
            tipo = tipo or str(corpo.get("type", ""))
            data_id = str((corpo.get("data") or {}).get("id", ""))

    if tipo != "payment" or not data_id.isdigit() or len(data_id) > 30:
        return Response(status_code=200)

    if settings.mp_webhook_secret and not mp.assinatura_valida(
        request.headers.get("x-signature", ""), request.headers.get("x-request-id", ""),
        data_id, settings.mp_webhook_secret,
    ):
        raise HTTPException(401, "Assinatura inválida.")
    if not settings.pagamentos_ativos:
        return Response(status_code=200)

    # A notificação só diz qual pagamento mudou; o status vem sempre da API do Mercado Pago.
    try:
        dados = mp.buscar_pagamento(data_id)
    except mp.ErroMercadoPago as erro:
        raise HTTPException(502, "Falha ao consultar o pagamento.") from erro
    referencia = str(dados.get("external_reference") or "")
    pagamento = db.scalar(select(Pagamento).where(Pagamento.referencia == referencia)) if referencia else None
    if pagamento:
        aplicar_status(db, pagamento, dados)
    return Response(status_code=200)
