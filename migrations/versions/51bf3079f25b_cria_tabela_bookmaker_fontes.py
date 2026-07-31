"""cria tabela bookmaker_fontes

Revision ID: 51bf3079f25b
Revises: e29db5ff6e8d
Create Date: 2026-07-30 19:35:43.137785

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "51bf3079f25b"
down_revision: Union[str, Sequence[str], None] = "e29db5ff6e8d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Cria a tabela de fontes das bookmakers."""

    op.create_table(
        "bookmaker_fontes",
        sa.Column(
            "id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "bookmaker_id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "api_nome",
            sa.String(),
            nullable=False,
        ),
        sa.Column(
            "nome_exibicao",
            sa.String(),
            nullable=True,
        ),
        sa.Column(
            "regiao",
            sa.String(),
            nullable=True,
        ),
        sa.Column(
            "ativa",
            sa.Boolean(),
            nullable=False,
        ),
        sa.Column(
            "aceita_comparacao_br",
            sa.Boolean(),
            nullable=False,
        ),
        sa.Column(
            "criado_em",
            sa.DateTime(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["bookmaker_id"],
            ["bookmakers.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        op.f("ix_bookmaker_fontes_api_nome"),
        "bookmaker_fontes",
        ["api_nome"],
        unique=True,
    )

    op.create_index(
        op.f("ix_bookmaker_fontes_bookmaker_id"),
        "bookmaker_fontes",
        ["bookmaker_id"],
        unique=False,
    )

    op.create_index(
        op.f("ix_bookmaker_fontes_id"),
        "bookmaker_fontes",
        ["id"],
        unique=False,
    )


def downgrade() -> None:
    """Remove a tabela de fontes das bookmakers."""

    op.drop_index(
        op.f("ix_bookmaker_fontes_id"),
        table_name="bookmaker_fontes",
    )

    op.drop_index(
        op.f("ix_bookmaker_fontes_bookmaker_id"),
        table_name="bookmaker_fontes",
    )

    op.drop_index(
        op.f("ix_bookmaker_fontes_api_nome"),
        table_name="bookmaker_fontes",
    )

    op.drop_table("bookmaker_fontes")