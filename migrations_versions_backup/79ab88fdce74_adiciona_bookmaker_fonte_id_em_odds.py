"""adiciona bookmaker_fonte_id em odds

Revision ID: 79ab88fdce74
Revises: 49c453ed379a
Create Date: 2026-07-30
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "79ab88fdce74"
down_revision: Union[str, Sequence[str], None] = "49c453ed379a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("odds") as batch_op:
        batch_op.add_column(
            sa.Column(
                "bookmaker_fonte_id",
                sa.Integer(),
                nullable=True,
            )
        )

        batch_op.create_foreign_key(
            "fk_odds_bookmaker_fonte_id",
            "bookmaker_fontes",
            ["bookmaker_fonte_id"],
            ["id"],
        )

        batch_op.create_index(
            "ix_odds_bookmaker_fonte_id",
            ["bookmaker_fonte_id"],
            unique=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("odds") as batch_op:
        batch_op.drop_index(
            "ix_odds_bookmaker_fonte_id",
        )

        batch_op.drop_constraint(
            "fk_odds_bookmaker_fonte_id",
            type_="foreignkey",
        )

        batch_op.drop_column(
            "bookmaker_fonte_id",
        )