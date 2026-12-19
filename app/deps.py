from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .db import get_db
from .models import Usuario
from .security import ler_token


def usuario_atual(request: Request, db: Session = Depends(get_db)) -> Usuario:
    cabecalho = request.headers.get("authorization", "")
    tipo, _, token = cabecalho.partition(" ")
    dados = ler_token(token) if tipo.lower() == "bearer" else None
    if not dados:
        raise HTTPException(401, "Sessão inválida ou expirada.", headers={"WWW-Authenticate": "Bearer"})
    try:
        usuario = db.get(Usuario, int(dados["sub"]))
    except (TypeError, ValueError):
        usuario = None
    if not usuario or dados.get("ver", 0) != usuario.token_versao:
        raise HTTPException(401, "Sessão inválida ou expirada.", headers={"WWW-Authenticate": "Bearer"})
    return usuario
