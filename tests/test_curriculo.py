import io

from docx import Document

from analisador.curriculo import montar_conteudo
from tests.conftest import CV_TEXTO

CV = """Maria Souza
Analista de Dados
maria@email.com | (41) 99999-1234
Resumo profissional
Analista com SQL e Python, atuando com
indicadores de vendas.
Experiência profissional
Analista de Dados | 01/2023 - Atual
• Dashboards e indicadores.
Formação acadêmica
Estatística - UFPR | 2018 - 2022
Competências
SQL, Python, Excel.
"""


def test_reorganiza_secoes_e_junta_quebras():
    c = montar_conteudo(CV, "Analista de BI", ["SQL"], ["Tableau"])
    assert c["nome"] == "Maria Souza" and c["cargo"] == "Analista de BI"
    titulos = [s["titulo"] for s in c["secoes"]]
    assert titulos == ["Resumo profissional", "Competências", "Experiência profissional", "Formação acadêmica"]
    resumo = c["secoes"][0]["linhas"]
    assert resumo[0].endswith("indicadores de vendas.")
    assert c["secoes"][1]["linhas"] == ["SQL, Python, Excel.", "Outras: Tableau."]
    assert resumo[-1] == "Conhecimentos em Tableau."
    assert "• Dashboards e indicadores." in c["secoes"][2]["linhas"]


def test_sem_cargo_mantem_titulo_original():
    assert montar_conteudo(CV, "", [], [])["cargo"] == "Analista de Dados"


def baixar(pessoa, analise_id, confirmados='["Tableau", "texto livre <b>"]'):
    return pessoa.c.post(
        f"/api/analises/{analise_id}/curriculo", headers=pessoa.h, data={"confirmados": confirmados},
        files={"arquivo": ("cv.txt", io.BytesIO(CV_TEXTO.encode()), "text/plain")},
    )


def test_gera_docx_so_com_termos_da_analise(pessoa):
    analise = pessoa.analisar().json()
    r = baixar(pessoa, analise["id"])
    assert r.status_code == 200, r.text
    assert "attachment" in r.headers["content-disposition"]
    texto = "\n".join(p.text for p in Document(io.BytesIO(r.content)).paragraphs)
    assert "Tableau" in texto and "texto livre" not in texto
    assert "COMPETÊNCIAS" in texto


def test_limite_de_curriculos_no_plano_gratis(pessoa):
    a = pessoa.analisar().json()["id"]
    b = pessoa.analisar().json()["id"]
    assert baixar(pessoa, a).status_code == 200
    assert baixar(pessoa, a).status_code == 200  # regerar a mesma análise não conta de novo
    assert baixar(pessoa, b).status_code == 402


def test_curriculo_de_analise_de_outra_pessoa(cliente, pessoa):
    from tests.conftest import Pessoa

    a = pessoa.analisar().json()["id"]
    outra = Pessoa(cliente, "outra@exemplo.com")
    assert baixar(outra, a).status_code == 404


def test_lista_invalida(pessoa):
    a = pessoa.analisar().json()["id"]
    assert baixar(pessoa, a, confirmados="nao-e-json").status_code == 422
