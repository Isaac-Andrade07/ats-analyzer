import re
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, model_validator

SENHAS_COMUNS = {
    "12345678", "123456789", "1234567890", "senha123", "senha1234", "password1", "qwerty123",
    "abc12345", "admin123", "11111111", "brasil123", "mudar123", "a1b2c3d4", "iloveyou1",
}


def validar_senha(senha: str) -> str:
    if len(senha.encode()) > 72:
        raise ValueError("A senha pode ter no máximo 72 bytes.")
    if not re.search(r"[A-Za-z]", senha) or not re.search(r"\d", senha):
        raise ValueError("A senha precisa ter letras e números.")
    if senha.lower() in SENHAS_COMUNS or len(set(senha)) < 4:
        raise ValueError("Essa senha é muito fácil de adivinhar.")
    return senha


def sem_controle(texto: str) -> str:
    texto = texto.strip()
    if any(ord(c) < 32 for c in texto) or "<" in texto or ">" in texto:
        raise ValueError("Use apenas letras, números e pontuação comum.")
    return texto


Nome = Annotated[str, Field(min_length=2, max_length=80), AfterValidator(sem_controle)]
SenhaNova = Annotated[str, Field(min_length=8, max_length=200), AfterValidator(validar_senha)]


class RegistroIn(BaseModel):
    nome: Nome
    email: EmailStr
    senha: SenhaNova

    @model_validator(mode="after")
    def senha_diferente_do_email(self):
        local = self.email.split("@")[0].lower()
        if self.senha.lower() in {self.email.lower(), local}:
            raise ValueError("A senha não pode ser igual ao e-mail.")
        return self


class LoginIn(BaseModel):
    email: EmailStr
    senha: str = Field(min_length=1, max_length=200)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    email: str
    plano: str
    pro_ate: datetime | None = None
    criado_em: datetime
    analises_no_mes: int = 0
    limite_mes: int = 0
    curriculos_no_mes: int = 0
    limite_curriculos: int = 0


class SenhaIn(BaseModel):
    senha_atual: str = Field(min_length=1, max_length=200)
    nova_senha: SenhaNova


class ConfirmacaoIn(BaseModel):
    senha: str = Field(min_length=1, max_length=200)


class AnaliseResumo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cargo: str
    empresa: str
    arquivo: str
    nota: int
    nivel: str
    criado_em: datetime


class AnaliseCompleta(AnaliseResumo):
    resultado: dict
    vaga: str
