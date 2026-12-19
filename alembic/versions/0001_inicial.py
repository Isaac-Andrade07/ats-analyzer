"""Tabelas iniciais: usuários e análises.

Revision ID: 0001
Revises:
"""
import sqlalchemy as sa

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "usuarios",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nome", sa.String(80), nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("senha_hash", sa.String(100), nullable=False),
        sa.Column("plano", sa.String(10), nullable=False, server_default="gratis"),
        sa.Column("token_versao", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_usuarios_email", "usuarios", ["email"], unique=True)
    op.create_table(
        "analises",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("cargo", sa.String(120), nullable=False),
        sa.Column("empresa", sa.String(120), nullable=False),
        sa.Column("arquivo", sa.String(120), nullable=False),
        sa.Column("nota", sa.Integer(), nullable=False),
        sa.Column("nivel", sa.String(20), nullable=False),
        sa.Column("resultado", sa.JSON(), nullable=False),
        sa.Column("vaga", sa.Text(), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_analises_usuario_id", "analises", ["usuario_id"])
    op.create_index("ix_analises_criado_em", "analises", ["criado_em"])


def downgrade():
    op.drop_table("analises")
    op.drop_table("usuarios")
