"""cria tabela surebets

Revision ID: 49c453ed379a
Revises: 3db058a4fa32
Create Date: 2026-07-30 21:17:09.384585

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "49c453ed379a"
down_revision: Union[str, Sequence[str], None] = "3db058a4fa32"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Cria a tabela de oportunidades de surebet."""

    op.create_table(
        "surebets",
        sa.Column(
            "id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "jogo_id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "mercado",
            sa.String(),
            nullable=False,
        ),
        sa.Column(
            "lucro_percentual",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "investimento_total",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "retorno_garantido",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "ativa",
            sa.Boolean(),
            nullable=False,
        ),
        sa.Column(
            "criada_em",
            sa.DateTime(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["jogo_id"],
            ["jogos.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        op.f("ix_surebets_id"),
        "surebets",
        ["id"],
        unique=False,
    )

    op.create_index(
        op.f("ix_surebets_jogo_id"),
        "surebets",
        ["jogo_id"],
        unique=False,
    )


def downgrade() -> None:
    """Remove a tabela de oportunidades de surebet."""

    op.drop_index(
        op.f("ix_surebets_jogo_id"),
        table_name="surebets",
    )

    op.drop_index(
        op.f("ix_surebets_id"),
        table_name="surebets",
    )

    op.drop_table("surebets")