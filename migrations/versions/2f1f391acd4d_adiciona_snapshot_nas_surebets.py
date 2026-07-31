"""adiciona snapshot nas surebets

Revision ID: 2f1f391acd4d
Revises: 79ab88fdce74
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "2f1f391acd4d"
down_revision: str | None = "79ab88fdce74"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    """
    Adiciona os novos campos da tabela surebets.

    Também restaura o índice de odds.jogo_id caso ele tenha sido
    removido pela primeira tentativa interrompida da migração.
    """

    conexao = op.get_bind()
    inspetor = sa.inspect(conexao)

    # A primeira tentativa pode ter removido este índice antes de falhar.
    indices_odds = {
        indice["name"]
        for indice in inspetor.get_indexes("odds")
    }

    if "ix_odds_jogo_id" not in indices_odds:
        op.create_index(
            "ix_odds_jogo_id",
            "odds",
            ["jogo_id"],
            unique=False,
        )

    colunas_surebets = {
        coluna["name"]
        for coluna in inspetor.get_columns("surebets")
    }

    with op.batch_alter_table("surebets") as batch_op:
        if "soma_probabilidades" not in colunas_surebets:
            batch_op.add_column(
                sa.Column(
                    "soma_probabilidades",
                    sa.Float(),
                    nullable=False,
                    server_default=sa.text("0"),
                )
            )

        if "snapshot" not in colunas_surebets:
            batch_op.add_column(
                sa.Column(
                    "snapshot",
                    sa.JSON(),
                    nullable=False,
                    server_default=sa.text("'[]'"),
                )
            )

        if "atualizada_em" not in colunas_surebets:
            batch_op.add_column(
                sa.Column(
                    "atualizada_em",
                    sa.DateTime(),
                    nullable=False,
                    server_default=sa.text("CURRENT_TIMESTAMP"),
                )
            )

    # Recarrega o inspetor após alterar a tabela.
    inspetor = sa.inspect(conexao)

    indices_surebets = {
        indice["name"]
        for indice in inspetor.get_indexes("surebets")
    }

    if "ix_surebets_ativa" not in indices_surebets:
        op.create_index(
            "ix_surebets_ativa",
            "surebets",
            ["ativa"],
            unique=False,
        )

    if "ix_surebets_mercado" not in indices_surebets:
        op.create_index(
            "ix_surebets_mercado",
            "surebets",
            ["mercado"],
            unique=False,
        )


def downgrade() -> None:
    """
    Remove somente os elementos criados por esta migração.
    """

    conexao = op.get_bind()
    inspetor = sa.inspect(conexao)

    indices_surebets = {
        indice["name"]
        for indice in inspetor.get_indexes("surebets")
    }

    if "ix_surebets_mercado" in indices_surebets:
        op.drop_index(
            "ix_surebets_mercado",
            table_name="surebets",
        )

    if "ix_surebets_ativa" in indices_surebets:
        op.drop_index(
            "ix_surebets_ativa",
            table_name="surebets",
        )

    inspetor = sa.inspect(conexao)

    colunas_surebets = {
        coluna["name"]
        for coluna in inspetor.get_columns("surebets")
    }

    with op.batch_alter_table("surebets") as batch_op:
        if "atualizada_em" in colunas_surebets:
            batch_op.drop_column("atualizada_em")

        if "snapshot" in colunas_surebets:
            batch_op.drop_column("snapshot")

        if "soma_probabilidades" in colunas_surebets:
            batch_op.drop_column("soma_probabilidades")