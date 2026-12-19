import io

import pytest
from docx import Document

from analisador.leitura import ArquivoInvalido, extrair_texto

TEXTO = "Experiência profissional em análise de dados com SQL e Python. " * 5


def docx_bytes(texto):
    d = Document()
    d.add_paragraph(texto)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def test_le_docx():
    r = extrair_texto(docx_bytes(TEXTO), "cv.docx")
    assert r["tipo"] == "docx" and "SQL" in r["texto"]


def test_le_txt():
    r = extrair_texto(TEXTO.encode(), "cv.txt")
    assert r["tipo"] == "txt"


def test_rejeita_extensao_falsa():
    with pytest.raises(ArquivoInvalido):
        extrair_texto(b"MZ\x90\x00 executavel", "cv.pdf")


def test_rejeita_vazio_e_grande():
    with pytest.raises(ArquivoInvalido):
        extrair_texto(b"", "cv.txt")
    with pytest.raises(ArquivoInvalido):
        extrair_texto(b"a" * (2 * 1024 * 1024 + 1), "cv.txt")


def test_rejeita_texto_curto():
    with pytest.raises(ArquivoInvalido):
        extrair_texto(b"oi", "cv.txt")


def test_rejeita_pdf_corrompido():
    with pytest.raises(ArquivoInvalido):
        extrair_texto(b"%PDF-1.4 lixo sem estrutura", "cv.pdf")
