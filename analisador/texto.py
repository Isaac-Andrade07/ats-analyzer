"""Normalização e tokenização de textos em português."""

import re
import unicodedata

STOPWORDS = set("""
a à ao aos as às até com como da das de dela dele deles do dos e é ela elas ele eles em entre era essa esse
esta este eu foi for há isso isto já la lhe mais mas me mesmo meu minha muito na nas nem no nos nossa
nosso num numa o os ou para pela pelas pelo pelos por qual quando que se sem ser seu seus sua suas são
também te tem ter teu tua um uma umas uns você vocês será serão sobre após cada todo toda todos todas
onde bem bom boa outros outras outro outra assim ainda pois porque seja sejam estar está estão vai vamos
nosso nossa nossos nossas nós sua seus dia dias ano anos área áreas forma etc via conforme através
buscamos procuramos procura busca vaga vagas oportunidade empresa pessoa profissional candidato candidata
requisitos requisito desejável desejáveis diferencial diferenciais atividades atividade responsabilidades
principais principal conhecimento conhecimentos experiência experiências local horário segunda sexta
benefícios salário contratação regime clt pj presencial híbrido remoto modelo trabalho time equipe
""".split())


def sem_acento(texto: str) -> str:
    """Remove acentos mantendo as letras base."""
    nfkd = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def normalizar(texto: str) -> str:
    """Minúsculas, sem acentos e com espaços simples."""
    texto = sem_acento(texto.lower())
    texto = re.sub(r"[^\w#+./\- ]+", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


STOP_NORM = {sem_acento(p) for p in STOPWORDS}


def tokens(texto: str) -> list[str]:
    """Palavras relevantes do texto, já normalizadas."""
    saida = []
    for palavra in normalizar(texto).split():
        palavra = palavra.strip(".-/")
        if len(palavra) < 3 or palavra in STOP_NORM or palavra.isdigit():
            continue
        saida.append(palavra)
    return saida


def contem_termo(texto_norm: str, termo_norm: str) -> bool:
    """Verifica se o termo aparece como palavra inteira no texto normalizado."""
    padrao = r"(?<![\w])" + re.escape(termo_norm) + r"(?![\w])"
    return re.search(padrao, texto_norm) is not None
