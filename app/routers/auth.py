from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..models import Usuario
from ..schemas import LoginIn, RegistroIn, TokenOut
from ..security import (
    HASH_FALSO,
    conferir_senha,
    criar_token,
    exigir_dentro_do_limite,
    gerar_hash,
    ip_cliente,
    limitador,
)

router = APIRouter(prefix="/api/auth", tags=["autenticação"])
JANELA_LOGIN_MIN = 15


def resposta_token(usuario: Usuario) -> TokenOut:
    return TokenOut(access_token=criar_token(usuario.id, usuario.token_versao))


@router.post("/registro", response_model=TokenOut, status_code=201)
def registrar(dados: RegistroIn, request: Request, db: Session = Depends(get_db)):
    chave_ip = f"registro-ip:{ip_cliente(request)}"
    exigir_dentro_do_limite(chave_ip, settings.cadastros_por_ip_hora, 60,
                            "Muitos cadastros a partir desta rede. Tente mais tarde.")
    email = dados.email.lower()
    if db.scalar(select(Usuario).where(Usuario.email == email)):
        raise HTTPException(409, "Já existe uma conta com este e-mail.")
    usuario = Usuario(nome=dados.nome, email=email, senha_hash=gerar_hash(dados.senha))
    db.add(usuario)
    db.commit()
    limitador.registrar(chave_ip)
    return resposta_token(usuario)


@router.post("/login", response_model=TokenOut)
def login(dados: LoginIn, request: Request, db: Session = Depends(get_db)):
    email = dados.email.lower()
    chave_email = f"login-email:{email}"
    chave_ip = f"login-ip:{ip_cliente(request)}"
    maximo = settings.tentativas_login
    exigir_dentro_do_limite(chave_email, maximo, JANELA_LOGIN_MIN)
    exigir_dentro_do_limite(chave_ip, maximo * 4, JANELA_LOGIN_MIN)

    usuario = db.scalar(select(Usuario).where(Usuario.email == email))
    if not usuario:
        conferir_senha(dados.senha, HASH_FALSO)
    if not usuario or not conferir_senha(dados.senha, usuario.senha_hash):
        limitador.registrar(chave_email)
        limitador.registrar(chave_ip)
        raise HTTPException(401, "E-mail ou senha incorretos.")
    limitador.limpar(chave_email)
    return resposta_token(usuario)
