from datetime import UTC, datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def agora() -> datetime:
    return datetime.now(UTC)


def com_fuso(data: datetime | None) -> datetime | None:
    """O SQLite devolve datas sem fuso; tratamos todas como UTC."""
    if data is not None and data.tzinfo is None:
        return data.replace(tzinfo=UTC)
    return data


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    senha_hash: Mapped[str] = mapped_column(String(100))
    plano: Mapped[str] = mapped_column(String(10), default="gratis", server_default="gratis")
    token_versao: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    pro_ate: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)

    analises: Mapped[list["Analise"]] = relationship(back_populates="usuario", cascade="all, delete-orphan")
    pagamentos: Mapped[list["Pagamento"]] = relationship(back_populates="usuario", cascade="all, delete-orphan")

    @property
    def plano_atual(self) -> str:
        """O plano vale só enquanto o passe Pro pago estiver dentro da validade."""
        validade = com_fuso(self.pro_ate)
        return "pro" if validade and validade > agora() else "gratis"


class Analise(Base):
    __tablename__ = "analises"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), index=True)
    cargo: Mapped[str] = mapped_column(String(120), default="")
    empresa: Mapped[str] = mapped_column(String(120), default="")
    arquivo: Mapped[str] = mapped_column(String(120), default="")
    nota: Mapped[int] = mapped_column(Integer)
    nivel: Mapped[str] = mapped_column(String(20))
    resultado: Mapped[dict] = mapped_column(JSON)
    vaga: Mapped[str] = mapped_column(Text, default="")
    curriculo_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora, index=True)

    usuario: Mapped[Usuario] = relationship(back_populates="analises")


class Pagamento(Base):
    __tablename__ = "pagamentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), index=True)
    referencia: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    mp_pagamento_id: Mapped[str | None] = mapped_column(String(40), unique=True, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pendente")
    valor_centavos: Mapped[int] = mapped_column(Integer)
    dias: Mapped[int] = mapped_column(Integer)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)
    atualizado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    usuario: Mapped[Usuario] = relationship(back_populates="pagamentos")
