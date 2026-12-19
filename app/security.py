import threading
import time
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import HTTPException, Request

from .config import settings

ALGORITMO = "HS256"
AUDIENCIA = "ats-analyzer"
MAX_TOKEN = 2048


def gerar_hash(senha: str) -> str:
    return bcrypt.hashpw(senha.encode(), bcrypt.gensalt()).decode()


def conferir_senha(senha: str, senha_hash: str) -> bool:
    dados = senha.encode()
    if len(dados) > 72:
        return False
    try:
        return bcrypt.checkpw(dados, senha_hash.encode())
    except ValueError:
        return False


# Hash fixo para comparar quando o e-mail não existe, evitando diferença de tempo.
HASH_FALSO = gerar_hash("senha-inexistente-para-tempo-constante")


def criar_token(usuario_id: int, versao: int = 0) -> str:
    agora = datetime.now(timezone.utc)
    dados = {
        "sub": str(usuario_id),
        "ver": versao,
        "aud": AUDIENCIA,
        "iat": agora,
        "exp": agora + timedelta(hours=settings.jwt_expira_horas),
    }
    return jwt.encode(dados, settings.jwt_secret, algorithm=ALGORITMO)


def ler_token(token: str) -> dict | None:
    if not token or len(token) > MAX_TOKEN:
        return None
    try:
        return jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[ALGORITMO],
            audience=AUDIENCIA,
            options={"require": ["exp", "sub", "aud", "iat"]},
        )
    except jwt.PyJWTError:
        return None


def ip_cliente(request: Request) -> str:
    """IP real do cliente. Só confia nos cabeçalhos do proxy quando configurado."""
    if settings.confiar_cabecalhos_proxy:
        cf = request.headers.get("cf-connecting-ip")
        if cf:
            return cf.strip()[:64]
        xff = request.headers.get("x-forwarded-for")
        if xff:
            # O proxy da hospedagem acrescenta o IP real no fim da lista.
            return xff.split(",")[-1].strip()[:64]
    return request.client.host if request.client else "desconhecido"


class Limitador:
    """Contador de tentativas em memória, com janela deslizante e limite de chaves."""

    MAX_CHAVES = 50_000

    def __init__(self):
        self._eventos: dict[str, list[float]] = {}
        self._trava = threading.Lock()

    def _limpar_antigos(self, chave: str, janela: float, agora: float) -> list[float]:
        lista = [t for t in self._eventos.get(chave, []) if agora - t < janela]
        if lista:
            self._eventos[chave] = lista
        else:
            self._eventos.pop(chave, None)
        return lista

    def excedeu(self, chave: str, maximo: int, janela_seg: float) -> float:
        """Retorna os segundos de espera se o limite foi atingido, senão 0."""
        agora = time.monotonic()
        with self._trava:
            lista = self._limpar_antigos(chave, janela_seg, agora)
            if len(lista) >= maximo:
                return max(1.0, janela_seg - (agora - lista[0]))
        return 0.0

    def registrar(self, chave: str):
        with self._trava:
            if len(self._eventos) >= self.MAX_CHAVES and chave not in self._eventos:
                self._eventos.pop(next(iter(self._eventos)))
            self._eventos.setdefault(chave, []).append(time.monotonic())

    def limpar(self, chave: str):
        with self._trava:
            self._eventos.pop(chave, None)

    def resetar_tudo(self):
        with self._trava:
            self._eventos.clear()


limitador = Limitador()


def erro_429(espera: float, mensagem: str = "Muitas tentativas. Tente novamente mais tarde."):
    return HTTPException(429, mensagem, headers={"Retry-After": str(int(espera) + 1)})


def exigir_dentro_do_limite(chave: str, maximo: int, janela_min: float, mensagem: str | None = None):
    espera = limitador.excedeu(chave, maximo, janela_min * 60)
    if espera:
        raise erro_429(espera, mensagem or "Muitas tentativas. Tente novamente mais tarde.")
