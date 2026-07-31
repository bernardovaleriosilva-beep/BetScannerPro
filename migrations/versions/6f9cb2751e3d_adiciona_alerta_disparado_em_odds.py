"""adiciona alerta disparado em odds

Revision ID: 6f9cb2751e3d
Revises: 879657acd802
Create Date: 2026-07-29 13:38:16.577263

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6f9cb2751e3d'
down_revision: Union[str, Sequence[str], None] = '879657acd802'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "odds",
        sa.Column(
            "alerta_disparado",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )


def downgrade() -> None:
    op.drop_column(
        "odds",
        "alerta_disparado",
    )