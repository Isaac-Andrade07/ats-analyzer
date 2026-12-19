from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import usuario_atual
from ..models import Usuario
from ..schemas import ConfirmacaoIn, PlanoIn, SenhaIn, TokenOut, UsuarioOut
from ..security import conferir_senha, criar_token, exigir_dentro_do_limite, gerar_hash, limitador
from .analises import analises_no_mes, limite_do_plano

router = APIRouter(prefix="/api/conta", tags=["conta"])


def exigir_senha(usuario: Usuario, senha: str):
    chave = f"senha-usuario:{usuario.id}"
    exigir_dentro_do_limite(chave, 5, 15)
    if not conferir_senha(senha, usuario.senha_hash):
        limitador.registrar(chave)
        raise HTTPException(403, "Senha incorreta.")
    limitador.limpar(chave)


@router.get("", response_model=UsuarioOut)
def minha_conta(usuario: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    return UsuarioOut(
        id=usuario.id, nome=usuario.nome, email=usuario.email, plano=usuario.plano,
        criado_em=usuario.criado_em, analises_no_mes=analises_no_mes(db, usuario),
        limite_mes=limite_do_plano(usuario),
    )


@router.put("/plano", response_model=UsuarioOut)
def trocar_plano(dados: PlanoIn, usuario: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    """Troca de plano em modo demonstração: nenhum pagamento é processado."""
    usuario.plano = dados.plano
    db.commit()
    return minha_conta(usuario, db)


@router.put("/senha", response_model=TokenOut)
def trocar_senha(dados: SenhaIn, usuario: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    exigir_senha(usuario, dados.senha_atual)
    if dados.senha_atual == dados.nova_senha:
        raise HTTPException(422, "A nova senha precisa ser diferente da atual.")
    usuario.senha_hash = gerar_hash(dados.nova_senha)
    usuario.token_versao += 1
    db.commit()
    return TokenOut(access_token=criar_token(usuario.id, usuario.token_versao))


@router.post("/sair-de-todos", status_code=204)
def sair_de_todos(usuario: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    usuario.token_versao += 1
    db.commit()
    return Response(status_code=204)


@router.post("/excluir", status_code=204)
def excluir_conta(dados: ConfirmacaoIn, usuario: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    exigir_senha(usuario, dados.senha)
    db.delete(usuario)
    db.commit()
    return Response(status_code=204)
