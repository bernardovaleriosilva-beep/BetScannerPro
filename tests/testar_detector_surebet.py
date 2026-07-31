from database.database import SessionLocal

from app.models.bookmaker_fonte import BookmakerFonte
from app.models.jogo import Jogo
from app.models.odd import Odd
from app.services.surebet_detector_service import detectar_surebet


def executar_teste() -> None:
    banco = SessionLocal()

    try:
        jogo = (
            banco.query(Jogo)
            .filter(Jogo.evento_id == "mock-flamengo-palmeiras-001")
            .first()
        )

        assert jogo is not None, (
            "O jogo simulado não foi encontrado no banco."
        )

        odds_aprovadas = (
            banco.query(Odd)
            .join(
                BookmakerFonte,
                Odd.bookmaker_fonte_id == BookmakerFonte.id,
            )
            .filter(
                Odd.jogo_id == jogo.id,
                Odd.mercado == "h2h",
                BookmakerFonte.ativa.is_(True),
                BookmakerFonte.aceita_comparacao_br.is_(True),
            )
            .all()
        )

        assert len(odds_aprovadas) == 6, (
            "Esperadas 6 odds aprovadas, mas foram encontradas "
            f"{len(odds_aprovadas)}."
        )

        fontes_encontradas = {
            odd.bookmaker_fonte_id
            for odd in odds_aprovadas
            if odd.bookmaker_fonte_id is not None
        }

        assert fontes_encontradas == {43, 44}, (
            "Fontes inesperadas encontradas: "
            f"{fontes_encontradas}"
        )

        oportunidade = detectar_surebet(
            banco=banco,
            jogo_id=jogo.id,
            mercado="h2h",
            banca_total=1000.0,
        )

        assert oportunidade is not None, (
            "Era esperada uma surebet usando as duas fontes simuladas."
        )

        assert oportunidade.jogo_id == jogo.id
        assert oportunidade.mercado == "h2h"
        assert oportunidade.soma_probabilidades < 1
        assert oportunidade.lucro_percentual > 0
        assert oportunidade.retorno_garantido > 1000.0

        resultados = {
            item.resultado: item
            for item in oportunidade.melhores_odds
        }

        assert set(resultados.keys()) == {
            "Flamengo",
            "Draw",
            "Palmeiras",
        }

        assert resultados["Flamengo"].odd == 2.55
        assert resultados["Flamengo"].casa == "Casa Mock A"
        assert resultados["Flamengo"].bookmaker_fonte_id == 43

        assert resultados["Draw"].odd == 3.80
        assert resultados["Draw"].casa == "Casa Mock B"
        assert resultados["Draw"].bookmaker_fonte_id == 44

        assert resultados["Palmeiras"].odd == 3.90
        assert resultados["Palmeiras"].casa == "Casa Mock B"
        assert resultados["Palmeiras"].bookmaker_fonte_id == 44

        assert len(oportunidade.stakes) == 3

        total_apostado = sum(oportunidade.stakes)

        assert abs(total_apostado - 1000.0) < 0.05, (
            "A soma das stakes deveria ser aproximadamente R$ 1.000,00, "
            f"mas foi R$ {total_apostado:.2f}."
        )

        retornos = [
            stake * melhor_odd.odd
            for stake, melhor_odd in zip(
                oportunidade.stakes,
                oportunidade.melhores_odds,
            )
        ]

        diferenca_retornos = max(retornos) - min(retornos)

        assert diferenca_retornos < 0.10, (
            "Os retornos não estão suficientemente equilibrados. "
            f"Retornos encontrados: {retornos}"
        )

        assert abs(oportunidade.soma_probabilidades - 0.911725) < 0.00001
        assert abs(oportunidade.lucro_percentual - 9.68) < 0.01
        assert abs(oportunidade.retorno_garantido - 1096.82) < 0.05

        print()
        print("=" * 70)
        print("SUREBET ENCONTRADA COM SUCESSO")
        print("=" * 70)

        print(f"Jogo ID: {oportunidade.jogo_id}")
        print(f"Mercado: {oportunidade.mercado}")
        print(
            "Soma das probabilidades: "
            f"{oportunidade.soma_probabilidades:.6f}"
        )
        print(
            "Lucro percentual: "
            f"{oportunidade.lucro_percentual:.2f}%"
        )
        print(
            "Retorno garantido: "
            f"R$ {oportunidade.retorno_garantido:.2f}"
        )
        print()

        for melhor_odd, stake in zip(
            oportunidade.melhores_odds,
            oportunidade.stakes,
        ):
            retorno = stake * melhor_odd.odd

            print(
                f"Resultado: {melhor_odd.resultado} | "
                f"Casa: {melhor_odd.casa} | "
                f"Odd: {melhor_odd.odd:.2f} | "
                f"Fonte ID: {melhor_odd.bookmaker_fonte_id} | "
                f"Aposta: R$ {stake:.2f} | "
                f"Retorno: R$ {retorno:.2f}"
            )

        print()
        print(f"Total apostado: R$ {total_apostado:.2f}")
        print(
            "Detector de surebet validado com múltiplas fontes."
        )

    finally:
        banco.close()


if __name__ == "__main__":
    executar_teste()