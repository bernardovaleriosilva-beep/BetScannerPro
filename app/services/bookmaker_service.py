from app.models.bookmaker_fonte import BookmakerFonte


def buscar_fonte_api(
    banco,
    api_nome: str,
) -> BookmakerFonte | None:
    return (
        banco.query(BookmakerFonte)
        .filter(BookmakerFonte.api_nome == api_nome)
        .first()
    )


def bookmaker_permitida(
    banco,
    api_nome: str,
) -> bool:
    fonte = buscar_fonte_api(
        banco,
        api_nome,
    )

    if fonte is None:
        return False

    if not fonte.ativa:
        return False

    if not fonte.aceita_comparacao_br:
        return False

    return True