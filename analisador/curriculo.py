"""Monta um currículo em DOCX, em uma coluna e com títulos que o ATS reconhece, ajustado a uma vaga.

Só entra no arquivo o que já estava no currículo ou o que a pessoa confirmou que domina.
"""

import io
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor

from .texto import contem_termo, normalizar

# Seção canônica -> títulos aceitos (normalizados) e título exibido, na ordem do arquivo final.
SECOES = [
    ("resumo", "Resumo profissional", ["resumo", "resumo profissional", "perfil", "perfil profissional",
                                       "sobre mim", "objetivo", "objetivo profissional", "summary"]),
    ("competencias", "Competências", ["competencias", "habilidades", "conhecimentos", "qualificacoes",
                                      "skills", "competencias tecnicas", "conhecimentos tecnicos",
                                      "habilidades tecnicas", "ferramentas"]),
    ("experiencia", "Experiência profissional", ["experiencia", "experiencias", "experiencia profissional",
                                                 "experiencias profissionais", "historico profissional",
                                                 "experience"]),
    ("formacao", "Formação acadêmica", ["formacao", "formacao academica", "educacao", "escolaridade",
                                        "education"]),
    ("cursos", "Cursos e certificações", ["cursos", "certificacoes", "cursos e certificacoes",
                                          "cursos complementares", "certificados", "formacao complementar"]),
    ("idiomas", "Idiomas", ["idiomas", "idioma", "languages"]),
    ("projetos", "Projetos", ["projetos", "portfolio", "projetos pessoais"]),
    ("outros", "Informações adicionais", ["informacoes adicionais", "outras informacoes", "adicionais"]),
]
TITULOS = {nome: (chave, exibido) for chave, exibido, nomes in SECOES for nome in nomes}
# Inclui os caracteres que o pypdf devolve no lugar de marcadores de fontes de símbolo.
MARCADOR = re.compile(r"^\s*[•\-–—*▪●◦·\x7f\uf0b7\uf0a7\uf076\uf0d8]\s*")
RE_CONTATO = re.compile(r"@|\d{4,5}[-\s]?\d{4}|linkedin|github|https?://|www\.", re.I)
FIM_DE_FRASE = re.compile(r"[.:;!?)]$")


def secao_da_linha(linha: str) -> tuple[str, str] | None:
    norm = normalizar(linha).strip(" :-")
    if len(norm) > 40:
        return None
    return TITULOS.get(norm)


def separar_secoes(texto: str) -> tuple[list[str], dict[str, list[str]]]:
    """Divide o texto em cabeçalho (nome e contato) e seções."""
    cabecalho: list[str] = []
    secoes: dict[str, list[str]] = {}
    atual = None
    for bruta in texto.splitlines():
        linha = bruta.strip()
        if not linha:
            continue
        achada = secao_da_linha(linha)
        if achada:
            atual = achada[0]
            secoes.setdefault(atual, [])
            continue
        if atual is None:
            cabecalho.append(linha)
        else:
            secoes[atual].append(linha)
    return cabecalho, secoes


def padronizar_marcador(linha: str) -> str:
    return "• " + MARCADOR.sub("", linha) if MARCADOR.match(linha) else linha


def juntar_quebras(linhas: list[str]) -> list[str]:
    """Junta linhas que o PDF quebrou no meio da frase."""
    saida: list[str] = []
    for linha in linhas:
        linha = padronizar_marcador(linha)
        anterior = saida[-1] if saida else ""
        continua = (
            anterior and not linha.startswith("• ") and not FIM_DE_FRASE.search(anterior)
            and (linha[:1].islower() or len(anterior) >= 70)
        )
        if continua:
            saida[-1] = f"{anterior} {linha}"
        else:
            saida.append(linha)
    return saida


def sem_repetir(itens: list[str]) -> list[str]:
    vistos, saida = set(), []
    for item in itens:
        chave = normalizar(item)
        if chave and chave not in vistos:
            vistos.add(chave)
            saida.append(item)
    return saida


def montar_conteudo(texto: str, cargo: str, encontradas: list[str], confirmados: list[str]) -> dict:
    """Estrutura do currículo final, sem formatação. Separado para facilitar os testes."""
    cabecalho, secoes = separar_secoes(texto)
    nome = cabecalho[0] if cabecalho else ""
    contato = [linha for linha in cabecalho[1:] if RE_CONTATO.search(linha)]
    titulo_original = next((linha for linha in cabecalho[1:] if not RE_CONTATO.search(linha)), "")
    cargo = cargo.strip() or titulo_original
    # Competências: mantém as linhas originais e acrescenta, em uma linha, o que ainda não aparece nelas.
    originais = juntar_quebras(secoes.get("competencias", []))
    texto_competencias = normalizar(" ".join(originais))
    novas = [t for t in sem_repetir(confirmados + encontradas)
             if not contem_termo(texto_competencias, normalizar(t))]
    competencias = originais + ([("Outras: " if originais else "") + ", ".join(novas) + "."] if novas else [])

    resumo = juntar_quebras(secoes.get("resumo", []))
    if confirmados:
        nomes = sem_repetir(confirmados)
        frase = "Conhecimentos em " + (", ".join(nomes[:-1]) + " e " + nomes[-1] if len(nomes) > 1 else nomes[0]) + "."
        resumo.append(frase)

    corpo = []
    for chave, exibido, _ in SECOES:
        if chave == "resumo":
            linhas = resumo
        elif chave == "competencias":
            linhas = competencias
        else:
            linhas = juntar_quebras(secoes.get(chave, []))
        if linhas:
            corpo.append({"titulo": exibido, "linhas": linhas})
    return {"nome": nome, "cargo": cargo, "contato": contato, "secoes": corpo}


def gerar_docx(conteudo: dict) -> bytes:
    doc = Document()
    for secao in doc.sections:
        secao.top_margin = secao.bottom_margin = Cm(1.6)
        secao.left_margin = secao.right_margin = Cm(1.9)
    estilo = doc.styles["Normal"]
    estilo.font.name = "Calibri"
    estilo.font.size = Pt(11)
    estilo.paragraph_format.space_after = Pt(1)
    estilo.paragraph_format.line_spacing = 1.05

    def paragrafo(texto, tamanho=11, negrito=False, cor=None, depois=1, centro=False):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(depois)
        if centro:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(texto)
        run.font.size = Pt(tamanho)
        run.bold = negrito
        if cor:
            run.font.color.rgb = cor
        return p

    if conteudo["nome"]:
        paragrafo(conteudo["nome"], 18, True, depois=0)
    if conteudo["cargo"]:
        paragrafo(conteudo["cargo"], 12, cor=RGBColor(0x1F, 0x7A, 0x55), depois=2)
    if conteudo["contato"]:
        paragrafo(" | ".join(conteudo["contato"]), 10, depois=8)

    for secao in conteudo["secoes"]:
        titulo = paragrafo(secao["titulo"].upper(), 11.5, True, cor=RGBColor(0x1F, 0x7A, 0x55), depois=4)
        titulo.paragraph_format.space_before = Pt(8)
        experiencia = secao["titulo"] == "Experiência profissional"
        for i, linha in enumerate(secao["linhas"]):
            if linha.startswith("• "):
                p = doc.add_paragraph(linha[2:], style="List Bullet")
                p.paragraph_format.space_after = Pt(1)
            else:
                # Na experiência, cargo e empresa ficam em negrito para separar cada emprego.
                p = paragrafo(linha, negrito=experiencia)
                if experiencia and i > 0 and secao["linhas"][i - 1].startswith("• "):
                    p.paragraph_format.space_before = Pt(6)

    saida = io.BytesIO()
    doc.save(saida)
    return saida.getvalue()


def gerar_curriculo(texto: str, cargo: str, encontradas: list[str], confirmados: list[str]) -> bytes:
    return gerar_docx(montar_conteudo(texto, cargo, encontradas, confirmados))
