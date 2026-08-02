"""cria tabela alertas

Revision ID: 6885bc38039f
Revises: 6f9cb2751e3d
Create Date: 2026-07-29 13:58:53.877481

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "6885bc38039f"
down_revision: Union[str, Sequence[str], None] = "6f9cb2751e3d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Cria a tabela de alertas."""

    op.create_table(
        "alertas",
        sa.Column(
            "id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "odd_id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "variacao",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "mensagem",
            sa.String(),
            nullable=False,
        ),
        sa.Column(
            "criado_em",
            sa.DateTime(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["odd_id"],
            ["odds.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        op.f("ix_alertas_id"),
        "alertas",
        ["id"],
        unique=False,
    )


def downgrade() -> None:
    """Remove a tabela de alertas."""

    op.drop_index(
        op.f("ix_alertas_id"),
        table_name="alertas",
    )

    op.drop_table("alertas")