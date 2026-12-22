import json
import re
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from analisador import ArquivoInvalido, analisar, extrair_texto
from analisador.curriculo import gerar_curriculo
from analisador.leitura import TAMANHO_MAXIMO
from analisador.texto import sem_acento

from ..config import settings
from ..db import get_db
from ..deps import usuario_atual
from ..models import Analise, Usuario, com_fuso
from ..schemas import AnaliseCompleta, AnaliseResumo
from ..security import exigir_dentro_do_limite, limitador

router = APIRouter(prefix="/api/analises", tags=["análises"])


def inicio_do_mes() -> datetime:
    agora = datetime.now(UTC)
    return agora.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def limite_do_plano(usuario: Usuario) -> int:
    return settings.limite_pro_mes if usuario.plano_atual == "pro" else settings.limite_gratis_mes


def limite_curriculos(usuario: Usuario) -> int:
    return settings.curriculos_pro_mes if usuario.plano_atual == "pro" else settings.curriculos_gratis_mes


def curriculos_no_mes(db: Session, usuario: Usuario) -> int:
    return db.scalar(
        select(func.count(Analise.id)).where(
            Analise.usuario_id == usuario.id, Analise.curriculo_em >= inicio_do_mes()
        )
    ) or 0


def analises_no_mes(db: Session, usuario: Usuario) -> int:
    return db.scalar(
        select(func.count(Analise.id)).where(
            Analise.usuario_id == usuario.id, Analise.criado_em >= inicio_do_mes()
        )
    ) or 0


def limpar_texto_curto(valor: str, maximo: int) -> str:
    valor = "".join(c for c in (valor or "") if c.isprintable()).strip()
    return valor[:maximo]


@router.post("", response_model=AnaliseCompleta, status_code=201)
async def criar_analise(
    arquivo: UploadFile = File(...),
    vaga: str = Form(..., min_length=50),
    cargo: str = Form(""),
    empresa: str = Form(""),
    usuario: Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    if len(vaga) > settings.max_vaga_caracteres:
        raise HTTPException(422, "A descrição da vaga está grande demais.")
    if analises_no_mes(db, usuario) >= limite_do_plano(usuario):
        raise HTTPException(402, "Você atingiu o limite de análises do seu plano neste mês.")
    chave = f"analise-usuario:{usuario.id}"
    exigir_dentro_do_limite(chave, 10, 1, "Calma: espere um minuto antes de analisar de novo.")

    conteudo = await arquivo.read(TAMANHO_MAXIMO + 1)
    nome_arquivo = limpar_texto_curto(arquivo.filename or "curriculo", 120)
    try:
        lido = extrair_texto(conteudo, nome_arquivo)
    except ArquivoInvalido as erro:
        raise HTTPException(422, str(erro)) from erro
    limitador.registrar(chave)

    cargo = limpar_texto_curto(cargo, 120)
    empresa = limpar_texto_curto(empresa, 120)
    resultado = analisar(lido["texto"], vaga, cargo, lido["paginas"]).para_dict()
    # O texto do currículo não é armazenado: só o resultado da análise.
    analise = Analise(
        usuario_id=usuario.id, cargo=cargo, empresa=empresa, arquivo=nome_arquivo,
        nota=resultado["nota"], nivel=resultado["nivel"], resultado=resultado, vaga=vaga,
    )
    db.add(analise)
    db.commit()
    return analise


@router.get("", response_model=list[AnaliseResumo])
def listar(usuario: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    return db.scalars(
        select(Analise).where(Analise.usuario_id == usuario.id).order_by(Analise.criado_em.desc()).limit(200)
    ).all()


def buscar(db: Session, usuario: Usuario, analise_id: int) -> Analise:
    analise = db.get(Analise, analise_id)
    if not analise or analise.usuario_id != usuario.id:
        raise HTTPException(404, "Análise não encontrada.")
    return analise


@router.get("/{analise_id}", response_model=AnaliseCompleta)
def detalhe(analise_id: int, usuario: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    return buscar(db, usuario, analise_id)


CATEGORIAS_DO_CURRICULO = {"tecnologia", "ferramenta", "metodo", "competencia", "idioma"}


def nome_do_arquivo(cargo: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", sem_acento(cargo.lower())).strip("-")[:50]
    return f"curriculo-{base or 'ajustado'}.docx"


@router.post("/{analise_id}/curriculo")
async def gerar_curriculo_para_vaga(
    analise_id: int,
    arquivo: UploadFile = File(...),
    confirmados: str = Form("[]"),
    usuario: Usuario = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    """Gera o currículo ajustado à vaga da análise. O arquivo enviado é lido e descartado."""
    analise = buscar(db, usuario, analise_id)
    ja_gerado_neste_mes = analise.curriculo_em is not None and com_fuso(analise.curriculo_em) >= inicio_do_mes()
    if not ja_gerado_neste_mes and curriculos_no_mes(db, usuario) >= limite_curriculos(usuario):
        raise HTTPException(402, "Você atingiu o limite de currículos do seu plano neste mês.")
    chave = f"curriculo-usuario:{usuario.id}"
    exigir_dentro_do_limite(chave, 10, 1, "Espere um minuto antes de gerar de novo.")

    try:
        pedidos = json.loads(confirmados)
    except ValueError as erro:
        raise HTTPException(422, "Lista de competências inválida.") from erro
    if not isinstance(pedidos, list) or len(pedidos) > 50:
        raise HTTPException(422, "Lista de competências inválida.")
    resultado = analise.resultado or {}
    faltando = {t["termo"] for t in resultado.get("faltando", []) if t.get("categoria") in CATEGORIAS_DO_CURRICULO}
    # Só aceita termos que a própria análise apontou como faltando: nada de texto livre no arquivo.
    escolhidos = [t for t in pedidos if isinstance(t, str) and t in faltando]
    encontradas = [t["termo"] for t in resultado.get("encontradas", [])
                   if t.get("categoria") in CATEGORIAS_DO_CURRICULO]

    conteudo = await arquivo.read(TAMANHO_MAXIMO + 1)
    try:
        lido = extrair_texto(conteudo, limpar_texto_curto(arquivo.filename or "curriculo", 120))
    except ArquivoInvalido as erro:
        raise HTTPException(422, str(erro)) from erro
    limitador.registrar(chave)

    docx = gerar_curriculo(lido["texto"], analise.cargo, encontradas, escolhidos)
    analise.curriculo_em = datetime.now(UTC)
    db.commit()
    return Response(
        content=docx,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{nome_do_arquivo(analise.cargo)}"'},
    )


@router.delete("/{analise_id}", status_code=204)
def excluir(analise_id: int, usuario: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    db.delete(buscar(db, usuario, analise_id))
    db.commit()
    return Response(status_code=204)
