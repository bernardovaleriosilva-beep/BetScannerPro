import logging

from sqlalchemy.orm import Session

from app.models.bookmaker import Bookmaker
from app.models.bookmaker_fonte import BookmakerFonte

logger = logging.getLogger(__name__)


def listar_fontes(
    banco: Session,
    somente_pendentes: bool = False,
    somente_ativas: bool = False,
) -> list[BookmakerFonte]:
    """
    Lista as fontes cadastradas.

    Args:
        banco: sessão do banco de dados.
        somente_pendentes: retorna fontes ainda não vinculadas.
        somente_ativas: retorna apenas fontes ativas.

    Returns:
        Lista de fontes ordenada por nome da API.
    """

    consulta = banco.query(BookmakerFonte)

    if somente_pendentes:
        consulta = consulta.filter(
            BookmakerFonte.bookmaker_id.is_(None)
        )

    if somente_ativas:
        consulta = consulta.filter(
            BookmakerFonte.ativa.is_(True)
        )

    return consulta.order_by(
        BookmakerFonte.api_nome.asc()
    ).all()


def buscar_fonte_por_id(
    banco: Session,
    fonte_id: int,
) -> BookmakerFonte | None:
    """
    Busca uma fonte pelo ID.
    """

    return (
        banco.query(BookmakerFonte)
        .filter(BookmakerFonte.id == fonte_id)
        .first()
    )


def vincular_fonte_a_bookmaker(
    banco: Session,
    fonte_id: int,
    bookmaker_id: int,
) -> BookmakerFonte:
    """
    Vincula uma fonte da API a uma bookmaker cadastrada.

    A vinculação não aprova automaticamente a fonte.
    """

    fonte = buscar_fonte_por_id(
        banco=banco,
        fonte_id=fonte_id,
    )

    if fonte is None:
        raise ValueError(
            f"Fonte com ID {fonte_id} não encontrada."
        )

    bookmaker = (
        banco.query(Bookmaker)
        .filter(Bookmaker.id == bookmaker_id)
        .first()
    )

    if bookmaker is None:
        raise ValueError(
            f"Bookmaker com ID {bookmaker_id} não encontrada."
        )

    fonte.bookmaker_id = bookmaker.id

    try:
        banco.commit()
        banco.refresh(fonte)
    except Exception:
        banco.rollback()
        logger.exception(
            "Erro ao vincular fonte %s à bookmaker %s.",
            fonte_id,
            bookmaker_id,
        )
        raise

    logger.info(
        "Fonte vinculada | Fonte: %s | Bookmaker: %s",
        fonte.api_nome,
        bookmaker.nome,
    )

    return fonte


def aprovar_fonte(
    banco: Session,
    fonte_id: int,
) -> BookmakerFonte:
    """
    Aprova uma fonte para utilização no scanner.

    A fonte precisa estar vinculada a uma bookmaker ativa.
    """

    fonte = buscar_fonte_por_id(
        banco=banco,
        fonte_id=fonte_id,
    )

    if fonte is None:
        raise ValueError(
            f"Fonte com ID {fonte_id} não encontrada."
        )

    if fonte.bookmaker_id is None:
        raise ValueError(
            "A fonte precisa ser vinculada a uma bookmaker "
            "antes da aprovação."
        )

    bookmaker = (
        banco.query(Bookmaker)
        .filter(Bookmaker.id == fonte.bookmaker_id)
        .first()
    )

    if bookmaker is None:
        raise ValueError(
            "A bookmaker vinculada à fonte não foi encontrada."
        )

    if not bookmaker.ativa:
        raise ValueError(
            "A bookmaker vinculada está desativada."
        )

    if not bookmaker.regulada_br:
        raise ValueError(
            "A bookmaker vinculada não está marcada como "
            "regulamentada no Brasil."
        )

    fonte.ativa = True
    fonte.aceita_comparacao_br = True

    try:
        banco.commit()
        banco.refresh(fonte)
    except Exception:
        banco.rollback()
        logger.exception(
            "Erro ao aprovar fonte %s.",
            fonte_id,
        )
        raise

    logger.info(
        "Fonte aprovada | Fonte: %s | Bookmaker: %s",
        fonte.api_nome,
        bookmaker.nome,
    )

    return fonte


def reprovar_fonte(
    banco: Session,
    fonte_id: int,
) -> BookmakerFonte:
    """
    Desativa uma fonte e remove sua autorização para comparação.
    """

    fonte = buscar_fonte_por_id(
        banco=banco,
        fonte_id=fonte_id,
    )

    if fonte is None:
        raise ValueError(
            f"Fonte com ID {fonte_id} não encontrada."
        )

    fonte.ativa = False
    fonte.aceita_comparacao_br = False

    try:
        banco.commit()
        banco.refresh(fonte)
    except Exception:
        banco.rollback()
        logger.exception(
            "Erro ao reprovar fonte %s.",
            fonte_id,
        )
        raise

    logger.info(
        "Fonte desativada: %s",
        fonte.api_nome,
    )

    return fonte


def desvincular_fonte(
    banco: Session,
    fonte_id: int,
) -> BookmakerFonte:
    """
    Remove o vínculo entre uma fonte e uma bookmaker.

    A fonte também é desativada automaticamente.
    """

    fonte = buscar_fonte_por_id(
        banco=banco,
        fonte_id=fonte_id,
    )

    if fonte is None:
        raise ValueError(
            f"Fonte com ID {fonte_id} não encontrada."
        )

    fonte.bookmaker_id = None
    fonte.ativa = False
    fonte.aceita_comparacao_br = False

    try:
        banco.commit()
        banco.refresh(fonte)
    except Exception:
        banco.rollback()
        logger.exception(
            "Erro ao desvincular fonte %s.",
            fonte_id,
        )
        raise

    logger.info(
        "Fonte desvinculada: %s",
        fonte.api_nome,
    )

    return fonte