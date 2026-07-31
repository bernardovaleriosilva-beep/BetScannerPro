from app.providers.the_odds_api import obter_dados_api


def listar_bookmakers_api() -> None:
    jogos = obter_dados_api()

    if not jogos:
        print("Nenhum jogo encontrado.")
        return

    bookmakers_encontradas: dict[str, str] = {}

    for jogo in jogos:
        for bookmaker in jogo.get("bookmakers", []):
            api_nome = bookmaker.get("key")
            nome_exibicao = bookmaker.get("title")

            if not api_nome:
                continue

            bookmakers_encontradas[api_nome] = (
                nome_exibicao or "Nome não informado"
            )

    if not bookmakers_encontradas:
        print("Nenhuma bookmaker encontrada na resposta da API.")
        return

    print(
        f"Foram encontradas "
        f"{len(bookmakers_encontradas)} bookmakers diferentes.\n"
    )

    for api_nome, nome_exibicao in sorted(
        bookmakers_encontradas.items()
    ):
        print(
            f"API: {api_nome:<25} | "
            f"Nome: {nome_exibicao}"
        )


if __name__ == "__main__":
    listar_bookmakers_api()