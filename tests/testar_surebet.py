from app.services.surebet_service import calcular_surebet


def testar_surebet_valida() -> None:
    odds = [2.20, 3.60, 3.80]
    banca_total = 1000.0

    resultado = calcular_surebet(
        odds=odds,
        banca_total=banca_total,
    )

    assert resultado.existe is True
    assert resultado.soma_probabilidades < 1
    assert resultado.lucro_percentual > 0
    assert resultado.retorno_garantido > banca_total
    assert abs(sum(resultado.stakes) - banca_total) <= 0.01

    retornos = [
        stake * odd
        for stake, odd in zip(resultado.stakes, odds)
    ]

    assert max(retornos) - min(retornos) <= 0.05

    print("\nSurebet válida:")
    print("Soma:", round(resultado.soma_probabilidades, 4))
    print("Lucro %:", resultado.lucro_percentual)
    print("Retorno:", resultado.retorno_garantido)
    print("Stakes:", resultado.stakes)
    print("Retornos por resultado:", retornos)


def testar_sem_surebet() -> None:
    resultado = calcular_surebet(
        odds=[2.00, 3.20, 3.20],
        banca_total=1000.0,
    )

    assert resultado.existe is False
    assert resultado.soma_probabilidades >= 1
    assert resultado.lucro_percentual == 0
    assert resultado.retorno_garantido == 0
    assert resultado.stakes == []

    print("\nCenário sem surebet validado.")


def executar_testes() -> None:
    testar_surebet_valida()
    testar_sem_surebet()

    print("\nTodos os testes passaram.")


if __name__ == "__main__":
    executar_testes()