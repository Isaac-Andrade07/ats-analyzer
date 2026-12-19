import io
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DATABASE_URL", "sqlite:///./teste_ats.db")
os.environ.setdefault("LIMITE_GRATIS_MES", "3")

SENHA = "Curriculo2026"
CV_TEXTO = (
    "Maria Souza\nAnalista de Dados\nmaria@email.com | (41) 99999-1234\n\n"
    "Resumo profissional\nAnalista com SQL, Python e Power BI.\n\n"
    "Experiência profissional\nAnalista de Dados | 01/2023 - Atual\nDashboards e indicadores.\n\n"
    "Formação acadêmica\nEstatística - UFPR | 2018 - 2022\n\nCompetências\nSQL, Python, Excel.\n"
) + "complemento " * 250
VAGA = "Analista de Dados. Requisitos: SQL, Python, Power BI, Excel avançado e Tableau. " * 2


def api_disponivel():
    try:
        import fastapi  # noqa: F401
        import sqlalchemy  # noqa: F401
    except ImportError:
        return False
    return True


@pytest.fixture
def cliente():
    if not api_disponivel():
        pytest.skip("FastAPI não instalado neste ambiente")
    from fastapi.testclient import TestClient

    from app.db import Base, engine
    from app.security import limitador

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    limitador.resetar_tudo()
    from app.main import app

    with TestClient(app) as c:
        yield c


class Pessoa:
    def __init__(self, cliente, email="maria@exemplo.com"):
        self.c = cliente
        r = cliente.post("/api/auth/registro", json={"nome": "Maria", "email": email, "senha": SENHA})
        assert r.status_code == 201, r.text
        self.token = r.json()["access_token"]

    @property
    def h(self):
        return {"Authorization": f"Bearer {self.token}"}

    def analisar(self, texto=CV_TEXTO, nome="cv.txt", vaga=VAGA, cargo="Analista de Dados"):
        return self.c.post(
            "/api/analises",
            headers=self.h,
            data={"vaga": vaga, "cargo": cargo, "empresa": "ACME"},
            files={"arquivo": (nome, io.BytesIO(texto.encode() if isinstance(texto, str) else texto),
                               "text/plain")},
        )


@pytest.fixture
def pessoa(cliente):
    return Pessoa(cliente)
