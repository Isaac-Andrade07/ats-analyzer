"""Compara um currículo com uma vaga e calcula a compatibilidade com ATS."""

import re
from collections import Counter
from dataclasses import asdict, dataclass, field

from .estudos import plano_de_melhoria
from .texto import contem_termo, normalizar, sem_acento, tokens
from .vocabulario import PESO_CATEGORIA, TERMOS

SECOES = {
    "resumo": ["resumo", "perfil profissional", "sobre mim", "objetivo", "summary"],
    "experiencia": ["experiencia", "historico profissional", "experience"],
    "formacao": ["formacao", "educacao", "escolaridade", "education"],
    "competencias": ["competencias", "habilidades", "conhecimentos", "qualificacoes", "skills"],
}
RE_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
RE_TELEFONE = re.compile(r"(\(?\d{2}\)?\s?)?9?\s?\d{4,5}[-\s]?\d{4}")
RE_DATA = re.compile(r"\b(0?[1-9]|1[0-2])/(19|20)\d{2}\b|\b(19|20)\d{2}\b")
RE_NUMERO_RESULTADO = re.compile(r"\d+\s?%|r\$\s?\d|\b\d{2,}\b")

RE_VERBO = re.compile(r"(ar|er|ir)$")
GENERICAS = {"formato", "forma", "tipo", "nivel", "parte", "meio", "acordo", "informacoes", "dados"}

PESOS = {"palavras_chave": 50, "cargo": 10, "secoes": 20, "formato": 20}


@dataclass
class Checagem:
    ok: bool
    titulo: str
    detalhe: str


@dataclass
class Resultado:
    nota: int
    nivel: str
    componentes: dict
    encontradas: list
    faltando: list
    checagens: list = field(default_factory=list)
    sugestoes: list = field(default_factory=list)
    estatisticas: dict = field(default_factory=dict)
    plano: list = field(default_factory=list)

    def para_dict(self) -> dict:
        return asdict(self)


def termos_da_vaga(vaga_norm: str) -> list[dict]:
    """Termos do vocabulário citados na vaga, mais palavras que se repetem nela."""
    achados = []
    for nome, (categoria, variacoes) in TERMOS.items():
        if any(contem_termo(vaga_norm, v) for v in variacoes):
            achados.append({"termo": nome, "categoria": categoria, "variacoes": variacoes,
                            "peso": PESO_CATEGORIA[categoria]})
    ja_cobertas = {p for a in achados for v in a["variacoes"] for p in v.split()}
    frequentes = Counter(t for t in tokens(vaga_norm) if t not in ja_cobertas and not t.isnumeric())
    for palavra, vezes in frequentes.most_common(8):
        if vezes >= 2 and len(palavra) >= 4 and not RE_VERBO.search(palavra) and palavra not in GENERICAS:
            achados.append({"termo": palavra, "categoria": "termo da vaga", "variacoes": [palavra],
                            "peso": 0.5})
    return achados


def nivel_da_nota(nota: int) -> str:
    if nota >= 80:
        return "Excelente"
    if nota >= 65:
        return "Bom"
    if nota >= 45:
        return "Regular"
    return "Baixo"


def analisar(curriculo: str, vaga: str, cargo: str = "", paginas: int = 1) -> Resultado:
    cv_norm = normalizar(curriculo)
    vaga_norm = normalizar(vaga)
    checagens: list[Checagem] = []
    sugestoes: list[str] = []

    # 1. Palavras-chave
    termos = termos_da_vaga(vaga_norm)
    encontradas, faltando = [], []
    peso_total = peso_ok = 0.0
    for t in termos:
        peso_total += t["peso"]
        item = {"termo": t["termo"], "categoria": t["categoria"]}
        if any(contem_termo(cv_norm, v) for v in t["variacoes"]):
            peso_ok += t["peso"]
            encontradas.append(item)
        else:
            faltando.append(item | {"peso": t["peso"]})
    faltando.sort(key=lambda i: -i.pop("peso"))
    taxa = peso_ok / peso_total if peso_total else 0.0
    pts_palavras = PESOS["palavras_chave"] * taxa
    if faltando:
        principais = ", ".join(i["termo"] for i in faltando[:4])
        sugestoes.append(f"Se você tem experiência com {principais}, cite esses termos do jeito que a vaga escreve.")

    # 2. Cargo
    cargo_tokens = tokens(cargo) if cargo.strip() else []
    if cargo_tokens:
        presentes = sum(1 for p in cargo_tokens if contem_termo(cv_norm, p))
        taxa_cargo = presentes / len(cargo_tokens)
        ok = taxa_cargo >= 0.5
        checagens.append(Checagem(ok, "Cargo da vaga", "O título da vaga aparece no currículo." if ok
                                  else "O título da vaga não aparece no currículo."))
        if not ok:
            sugestoes.append(f"Coloque o cargo \"{cargo.strip()}\" no título ou no resumo do currículo.")
    else:
        taxa_cargo = taxa  # sem cargo informado, acompanha as palavras-chave
    pts_cargo = PESOS["cargo"] * taxa_cargo

    # 3. Seções e contato
    linhas_norm = [normalizar(linha) for linha in curriculo.splitlines() if linha.strip()]
    pontos_secao = 0
    for secao, nomes in SECOES.items():
        achou = any(len(linha) <= 40 and any(linha.startswith(n) or linha == n for n in nomes)
                    for linha in linhas_norm)
        pontos_secao += achou
        rotulo = {"resumo": "Resumo profissional", "experiencia": "Experiência profissional",
                  "formacao": "Formação acadêmica", "competencias": "Competências"}[secao]
        checagens.append(Checagem(achou, rotulo, "Seção encontrada." if achou
                                  else "Seção não encontrada com um título que o ATS reconheça."))
        if not achou:
            sugestoes.append(f"Crie uma seção com o título \"{rotulo}\".")
    tem_email = bool(RE_EMAIL.search(curriculo))
    tem_telefone = bool(RE_TELEFONE.search(curriculo))
    pontos_secao += (tem_email + tem_telefone) / 2
    checagens.append(Checagem(tem_email and tem_telefone, "Contato",
                              "E-mail e telefone encontrados." if tem_email and tem_telefone
                              else "Faltou e-mail ou telefone no texto do currículo."))
    pts_secoes = PESOS["secoes"] * pontos_secao / 5

    # 4. Formato e legibilidade
    palavras = len(curriculo.split())
    pontos_formato = 0.0
    ok_paginas = paginas <= 2
    pontos_formato += ok_paginas
    checagens.append(Checagem(ok_paginas, "Tamanho", f"{paginas} página(s)." if ok_paginas
                              else f"{paginas} páginas: o ideal é no máximo 2."))
    ok_palavras = 250 <= palavras <= 1000
    pontos_formato += ok_palavras
    checagens.append(Checagem(ok_palavras, "Quantidade de texto", f"{palavras} palavras."
                              + ("" if ok_palavras else " O ideal fica entre 250 e 1.000.")))
    estranhos = sum(1 for c in curriculo if not (c.isalnum() or c.isspace() or c in ".,;:()-/@+|%$•–—'\"!?&#*"))
    ok_legivel = estranhos / max(1, len(curriculo)) < 0.02
    pontos_formato += ok_legivel
    checagens.append(Checagem(ok_legivel, "Legibilidade", "O texto foi extraído sem caracteres estranhos."
                              if ok_legivel else "Há muitos símbolos ou ícones: o ATS pode ler o texto errado."))
    ok_datas = len(RE_DATA.findall(curriculo)) >= 2
    pontos_formato += ok_datas
    checagens.append(Checagem(ok_datas, "Datas", "Períodos das experiências encontrados." if ok_datas
                              else "Não encontrei datas: informe mês e ano de início e fim."))
    pts_formato = PESOS["formato"] * pontos_formato / 4
    if not RE_NUMERO_RESULTADO.search(sem_acento(curriculo.lower())):
        sugestoes.append("Inclua resultados com números, como metas atingidas ou percentuais.")
    if not ok_paginas:
        sugestoes.append("Reduza o currículo para no máximo 2 páginas.")
    if not ok_legivel:
        sugestoes.append("Troque ícones e colunas por texto simples em uma coluna.")

    nota = round(pts_palavras + pts_cargo + pts_secoes + pts_formato)
    nota = max(0, min(100, nota))
    componentes = {
        "palavras_chave": {"pontos": round(pts_palavras, 1), "maximo": PESOS["palavras_chave"]},
        "cargo": {"pontos": round(pts_cargo, 1), "maximo": PESOS["cargo"]},
        "secoes": {"pontos": round(pts_secoes, 1), "maximo": PESOS["secoes"]},
        "formato": {"pontos": round(pts_formato, 1), "maximo": PESOS["formato"]},
    }
    return Resultado(
        nota=nota,
        nivel=nivel_da_nota(nota),
        componentes=componentes,
        encontradas=encontradas,
        faltando=faltando,
        checagens=[asdict(c) for c in checagens],
        sugestoes=sugestoes[:6],
        estatisticas={"palavras": palavras, "paginas": paginas, "termos_da_vaga": len(termos)},
        plano=plano_de_melhoria(faltando),
    )
