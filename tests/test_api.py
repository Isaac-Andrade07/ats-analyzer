import jwt

from tests.conftest import SENHA, Pessoa


def test_saude_e_cabecalhos(cliente):
    r = cliente.get("/api/saude")
    assert r.status_code == 200
    assert r.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'none'" in r.headers["Content-Security-Policy"]


def test_registro_login_e_conta(cliente):
    Pessoa(cliente)
    r = cliente.post("/api/auth/login", json={"email": "MARIA@exemplo.com", "senha": SENHA})
    assert r.status_code == 200
    h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    conta = cliente.get("/api/conta", headers=h).json()
    assert conta["plano"] == "gratis" and conta["limite_mes"] == 3


def test_email_duplicado(cliente):
    Pessoa(cliente)
    r = cliente.post("/api/auth/registro", json={"nome": "X", "email": "maria@exemplo.com", "senha": SENHA})
    assert r.status_code in (409, 422)


def test_senha_fraca(cliente):
    r = cliente.post("/api/auth/registro", json={"nome": "Ana", "email": "a@exemplo.com", "senha": "12345678"})
    assert r.status_code == 422


def test_analise_completa_e_historico(pessoa):
    r = pessoa.analisar()
    assert r.status_code == 201, r.text
    corpo = r.json()
    assert 0 <= corpo["nota"] <= 100
    assert any(t["termo"] == "Tableau" for t in corpo["resultado"]["faltando"])
    lista = pessoa.c.get("/api/analises", headers=pessoa.h).json()
    assert len(lista) == 1 and "resultado" not in lista[0]
    detalhe = pessoa.c.get(f"/api/analises/{corpo['id']}", headers=pessoa.h)
    assert detalhe.status_code == 200


def test_usuario_nao_ve_analise_de_outro(cliente):
    a = Pessoa(cliente, "a@exemplo.com")
    b = Pessoa(cliente, "b@exemplo.com")
    id_a = a.analisar().json()["id"]
    assert b.c.get(f"/api/analises/{id_a}", headers=b.h).status_code == 404
    assert b.c.delete(f"/api/analises/{id_a}", headers=b.h).status_code == 404


def test_limite_do_plano_gratis_e_sem_troca_gratuita_para_pro(pessoa):
    for _ in range(3):
        assert pessoa.analisar().status_code == 201
    assert pessoa.analisar().status_code == 402
    r = pessoa.c.put("/api/conta/plano", headers=pessoa.h, json={"plano": "pro"})
    assert r.status_code in (404, 405)
    assert pessoa.c.get("/api/conta", headers=pessoa.h).json()["plano"] == "gratis"


def test_resultado_traz_plano_de_melhoria(pessoa):
    plano = pessoa.analisar().json()["resultado"]["plano"]
    tableau = next(i for i in plano if i["termo"] == "Tableau")
    assert tableau["prioridade"] == "alta" and tableau["estudar"]


def test_arquivo_invalido(pessoa):
    r = pessoa.analisar(texto=b"MZ\x90\x00binario", nome="cv.pdf")
    assert r.status_code == 422


def test_vaga_curta(pessoa):
    assert pessoa.analisar(vaga="curta").status_code == 422


def test_sem_token_e_token_forjado(cliente):
    assert cliente.get("/api/analises").status_code == 401
    falso = jwt.encode({"sub": "1", "aud": "ats-analyzer"}, "outra-chave", algorithm="HS256")
    assert cliente.get("/api/analises", headers={"Authorization": f"Bearer {falso}"}).status_code == 401


def test_bloqueio_apos_erros_de_login(cliente):
    Pessoa(cliente)
    for _ in range(5):
        cliente.post("/api/auth/login", json={"email": "maria@exemplo.com", "senha": "Errada123"})
    r = cliente.post("/api/auth/login", json={"email": "maria@exemplo.com", "senha": SENHA})
    assert r.status_code == 429 and "Retry-After" in r.headers


def test_sair_de_todos_invalida_token(pessoa):
    assert pessoa.c.post("/api/conta/sair-de-todos", headers=pessoa.h).status_code == 204
    assert pessoa.c.get("/api/conta", headers=pessoa.h).status_code == 401


def test_excluir_conta(pessoa):
    r = pessoa.c.post("/api/conta/excluir", headers=pessoa.h, json={"senha": SENHA})
    assert r.status_code == 204
    r = pessoa.c.post("/api/auth/login", json={"email": "maria@exemplo.com", "senha": SENHA})
    assert r.status_code == 401


def test_corpo_grande_demais(pessoa):
    r = pessoa.analisar(texto=b"a" * 3_100_000)
    assert r.status_code == 413
