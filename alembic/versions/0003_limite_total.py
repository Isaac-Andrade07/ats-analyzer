"""Limite fixo de análises por conta, sem planos pagos.

Revision ID: 0003
Revises: 0002
"""
import sqlalchemy as sa

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("usuarios") as tabela:
        tabela.add_column(sa.Column("analises_feitas", sa.Integer(), nullable=False, server_default="0"))
        tabela.drop_column("pro_ate")
    op.execute(
        "UPDATE usuarios SET analises_feitas = "
        "(SELECT COUNT(*) FROM analises WHERE analises.usuario_id = usuarios.id)"
    )
    op.drop_table("pagamentos")


def downgrade():
    op.create_table(
        "pagamentos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("referencia", sa.String(64), nullable=False, unique=True),
        sa.Column("mp_pagamento_id", sa.String(40), nullable=True, unique=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pendente"),
        sa.Column("valor_centavos", sa.Integer(), nullable=False),
        sa.Column("dias", sa.Integer(), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=True),
    )
    with op.batch_alter_table("usuarios") as tabela:
        tabela.add_column(sa.Column("pro_ate", sa.DateTime(timezone=True), nullable=True))
        tabela.drop_column("analises_feitas")
