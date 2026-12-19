from analisador import analisar
from analisador.texto import contem_termo, normalizar, tokens

CV = """Maria Souza
Analista de Dados
maria@email.com | (41) 99999-1234

Resumo profissional
Analista de dados com experiência em SQL, Python e Power BI, criando dashboards e indicadores.

Experiência profissional
Analista de Dados - Empresa X | 01/2023 - Atual
- Criei dashboards em Power BI que reduziram em 30% o tempo de fechamento.
- Consultas SQL e automações em Python para relatórios gerenciais.

Formação acadêmica
Bacharelado em Estatística - UFPR | 2018 - 2022

Competências
SQL, Python, Power BI, Excel avançado, comunicação.
""" + " complemento" * 200

VAGA = """Analista de Dados Pleno. Requisitos: SQL, Python, Power BI e Excel avançado.
Desejável: Tableau e inglês. Criar dashboards e indicadores para as áreas de negócio."""


def test_normalizar_remove_acentos_e_caixa():
    assert normalizar("Análise  de DADOS") == "analise de dados"


def test_tokens_ignora_stopwords():
    assert "para" not in tokens("Experiência para análise de dados")


def test_contem_termo_palavra_inteira():
    assert contem_termo("sei sql e python", "sql")
    assert not contem_termo("mysql apenas", "sql")


def test_curriculo_compativel_tem_nota_alta():
    r = analisar(CV, VAGA, "Analista de Dados")
    assert r.nota >= 75
    nomes = {e["termo"] for e in r.encontradas}
    assert {"SQL", "Python", "Power BI"} <= nomes
    assert {"Tableau", "Inglês"} <= {f["termo"] for f in r.faltando}


def test_curriculo_sem_relacao_tem_nota_baixa():
    cv = "Joao\nCozinheiro com experiencia em restaurantes e eventos.\n" + "texto " * 300
    r = analisar(cv, VAGA, "Analista de Dados")
    assert r.nota < 45
    assert r.nivel == "Baixo"
    assert r.sugestoes


def test_secoes_ausentes_geram_sugestao():
    cv = "Pedro\npedro@x.com 41 99999-0000\nSQL Python Power BI 2020 2023\n" + "dados " * 300
    r = analisar(cv, VAGA)
    titulos = {c["titulo"]: c["ok"] for c in r.checagens}
    assert titulos["Experiência profissional"] is False
    assert any("Experiência profissional" in s for s in r.sugestoes)


def test_muitas_paginas_penaliza():
    r1 = analisar(CV, VAGA, paginas=1)
    r3 = analisar(CV, VAGA, paginas=4)
    assert r3.nota < r1.nota


def test_nota_entre_0_e_100_e_vaga_vazia():
    r = analisar(CV, "")
    assert 0 <= r.nota <= 100
    assert r.estatisticas["termos_da_vaga"] == 0
