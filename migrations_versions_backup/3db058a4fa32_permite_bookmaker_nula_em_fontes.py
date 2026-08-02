"""permite bookmaker nula em fontes

Revision ID: 3db058a4fa32
Revises: 51bf3079f25b
Create Date: 2026-07-30 20:37:32.400927

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "3db058a4fa32"
down_revision: Union[str, Sequence[str], None] = "51bf3079f25b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Permite fontes sem bookmaker vinculada."""

    with op.batch_alter_table(
        "bookmaker_fontes",
        schema=None,
    ) as batch_op:
        batch_op.alter_column(
            "bookmaker_id",
            existing_type=sa.Integer(),
            nullable=True,
        )


def downgrade() -> None:
    """Volta a exigir bookmaker vinculada."""

    with op.batch_alter_table(
        "bookmaker_fontes",
        schema=None,
    ) as batch_op:
        batch_op.alter_column(
            "bookmaker_id",
            existing_type=sa.Integer(),
            nullable=False,
        )