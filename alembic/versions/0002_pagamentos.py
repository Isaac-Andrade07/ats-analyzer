"""Passe Pro pago, pagamentos e registro do currículo gerado.

Revision ID: 0002
Revises: 0001
"""
import sqlalchemy as sa

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("usuarios") as tabela:
        tabela.add_column(sa.Column("pro_ate", sa.DateTime(timezone=True), nullable=True))
    # Planos trocados no modo demonstração deixam de valer: só o pagamento libera o Pro.
    op.execute("UPDATE usuarios SET plano = 'gratis'")
    with op.batch_alter_table("analises") as tabela:
        tabela.add_column(sa.Column("curriculo_em", sa.DateTime(timezone=True), nullable=True))
    op.create_table(
        "pagamentos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("referencia", sa.String(64), nullable=False),
        sa.Column("mp_pagamento_id", sa.String(40), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pendente"),
        sa.Column("valor_centavos", sa.Integer(), nullable=False),
        sa.Column("dias", sa.Integer(), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_pagamentos_usuario_id", "pagamentos", ["usuario_id"])
    op.create_index("ix_pagamentos_referencia", "pagamentos", ["referencia"], unique=True)
    op.create_index("ix_pagamentos_mp_pagamento_id", "pagamentos", ["mp_pagamento_id"], unique=True)


def downgrade():
    op.drop_table("pagamentos")
    with op.batch_alter_table("analises") as tabela:
        tabela.drop_column("curriculo_em")
    with op.batch_alter_table("usuarios") as tabela:
        tabela.drop_column("pro_ate")
