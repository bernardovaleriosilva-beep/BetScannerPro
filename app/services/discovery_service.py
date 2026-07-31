import logging

from sqlalchemy.orm import Session

from app.models.bookmaker_fonte import BookmakerFonte

logger = logging.getLogger(__name__)


def registrar_fonte_desconhecida(
    banco: Session,
    api_nome: str,
    nome_exibicao: str | None = None,
    regiao: str | None = None,
) -> tuple[BookmakerFonte, bool]:
    """
    Busca uma fonte pelo identificador usado pela API.

    Retorna:
        tuple[BookmakerFonte, bool]:
        - A fonte encontrada ou criada.
        - True quando a fonte foi criada nesta execução.
        - False quando ela já existia.
    """

    api_nome = api_nome.strip()

    fonte_existente = (
        banco.query(BookmakerFonte)
        .filter(BookmakerFonte.api_nome == api_nome)
        .first()
    )

    if fonte_existente:
        return fonte_existente, False

    nova_fonte = BookmakerFonte(
        bookmaker_id=None,
        api_nome=api_nome,
        nome_exibicao=nome_exibicao,
        regiao=regiao,
        ativa=False,
        aceita_comparacao_br=False,
    )

    banco.add(nova_fonte)

    try:
        banco.commit()
        banco.refresh(nova_fonte)
    except Exception:
        banco.rollback()

        logger.exception(
            "Erro ao registrar a fonte desconhecida: %s",
            api_nome,
        )

        raise

    logger.warning(
        "Nova fonte descoberta: %s (%s)",
        api_nome,
        nome_exibicao or "sem nome de exibição",
    )

    return nova_fonte, True