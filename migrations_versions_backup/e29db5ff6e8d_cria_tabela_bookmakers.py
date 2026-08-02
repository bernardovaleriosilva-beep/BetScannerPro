"""cria tabela bookmakers

Revision ID: e29db5ff6e8d
Revises: 6885bc38039f
Create Date: 2026-07-29 14:46:05.449839

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e29db5ff6e8d'
down_revision: Union[str, Sequence[str], None] = '6885bc38039f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Cria a tabela de bookmakers."""

    op.create_table(
        "bookmakers",
        sa.Column(
            "id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "nome",
            sa.String(),
            nullable=False,
        ),
        sa.Column(
            "api_nome",
            sa.String(),
            nullable=False,
        ),
        sa.Column(
            "pais",
            sa.String(),
            nullable=True,
        ),
        sa.Column(
            "regulada_br",
            sa.Boolean(),
            nullable=False,
        ),
        sa.Column(
            "ativa",
            sa.Boolean(),
            nullable=False,
        ),
        sa.Column(
            "site",
            sa.String(),
            nullable=True,
        ),
        sa.Column(
            "criado_em",
            sa.DateTime(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        op.f("ix_bookmakers_api_nome"),
        "bookmakers",
        ["api_nome"],
        unique=True,
    )

    op.create_index(
        op.f("ix_bookmakers_id"),
        "bookmakers",
        ["id"],
        unique=False,
    )


def downgrade() -> None:
    """Remove a tabela de bookmakers."""

    op.drop_index(
        op.f("ix_bookmakers_id"),
        table_name="bookmakers",
    )

    op.drop_index(
        op.f("ix_bookmakers_api_nome"),
        table_name="bookmakers",
    )

    op.drop_table("bookmakers")
