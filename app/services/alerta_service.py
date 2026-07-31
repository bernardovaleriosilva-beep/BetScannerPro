from app.services.registro_alerta_service import registrar_alerta


def verificar_alerta(
    banco,
    odd,
    variacao_percentual: float,
):
    if variacao_percentual is None:
        return None

    if abs(variacao_percentual) >= 10:

        if odd.alerta_disparado:
            return None

        odd.alerta_disparado = True
        banco.commit()

        mensagem = (
            f"🚨 Alerta! "
            f"Variação de {variacao_percentual:.2f}%."
        )

        registrar_alerta(
            banco=banco,
            odd=odd,
            variacao=variacao_percentual,
            mensagem=mensagem,
        )

        return mensagem

    if odd.alerta_disparado:
        odd.alerta_disparado = False
        banco.commit()

    return None