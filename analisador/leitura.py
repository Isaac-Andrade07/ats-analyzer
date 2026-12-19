"""Extração de texto de currículos em PDF, DOCX ou texto simples."""

import io

from docx import Document
from pypdf import PdfReader

TAMANHO_MAXIMO = 2 * 1024 * 1024  # 2 MB
MAX_PAGINAS = 6


class ArquivoInvalido(ValueError):
    """Arquivo que não pode ser lido como currículo."""


def detectar_tipo(conteudo: bytes, nome: str = "") -> str:
    """Identifica o tipo pelo conteúdo (assinatura do arquivo), não só pela extensão."""
    if conteudo.startswith(b"%PDF"):
        return "pdf"
    if conteudo.startswith(b"PK\x03\x04") and nome.lower().endswith(".docx"):
        return "docx"
    if nome.lower().endswith(".txt"):
        return "txt"
    raise ArquivoInvalido("Envie o currículo em PDF, DOCX ou TXT.")


def ler_pdf(conteudo: bytes) -> tuple[str, int]:
    try:
        leitor = PdfReader(io.BytesIO(conteudo))
        if leitor.is_encrypted:
            raise ArquivoInvalido("O PDF está protegido por senha.")
        paginas = len(leitor.pages)
        if paginas > MAX_PAGINAS:
            raise ArquivoInvalido(f"O currículo tem {paginas} páginas; o limite é {MAX_PAGINAS}.")
        texto = "\n".join((p.extract_text() or "") for p in leitor.pages)
    except ArquivoInvalido:
        raise
    except Exception as erro:  # pypdf levanta vários tipos para arquivos corrompidos
        raise ArquivoInvalido("Não foi possível ler o PDF.") from erro
    return texto, paginas


def ler_docx(conteudo: bytes) -> tuple[str, int]:
    try:
        doc = Document(io.BytesIO(conteudo))
    except Exception as erro:
        raise ArquivoInvalido("Não foi possível ler o arquivo DOCX.") from erro
    partes = [p.text for p in doc.paragraphs]
    for tabela in doc.tables:
        for linha in tabela.rows:
            partes.append(" | ".join(c.text for c in linha.cells))
    texto = "\n".join(partes)
    paginas = max(1, round(len(texto.split()) / 450))
    return texto, paginas


def extrair_texto(conteudo: bytes, nome: str = "") -> dict:
    """Devolve o texto, o tipo e uma estimativa de páginas."""
    if not conteudo:
        raise ArquivoInvalido("O arquivo está vazio.")
    if len(conteudo) > TAMANHO_MAXIMO:
        raise ArquivoInvalido("O arquivo passa de 2 MB.")
    tipo = detectar_tipo(conteudo, nome)
    if tipo == "pdf":
        texto, paginas = ler_pdf(conteudo)
    elif tipo == "docx":
        texto, paginas = ler_docx(conteudo)
    else:
        try:
            texto = conteudo.decode("utf-8")
        except UnicodeDecodeError:
            texto = conteudo.decode("latin-1")
        paginas = max(1, round(len(texto.split()) / 450))
    if len(texto.strip()) < 80:
        raise ArquivoInvalido(
            "Quase nenhum texto foi encontrado. Se o PDF é uma imagem escaneada, "
            "um ATS também não conseguirá lê-lo."
        )
    return {"texto": texto, "tipo": tipo, "paginas": paginas}
