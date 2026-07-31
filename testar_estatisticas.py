from database.database import SessionLocal

from app.models.odd import Odd
from app.services.estatisticas_service import (
    obter_maior_odd,
    obter_menor_odd,
    obter_quantidade_mudancas,
    obter_variacao_percentual,
    obter_tempo_desde_ultima_atualizacao,
)


banco = SessionLocal()

try:
    odd = banco.query(Odd).first()

    if odd is None:
        print("Nenhuma odd encontrada no banco.")
    else:
        odd_id = odd.id

        print("Odd ID:", odd_id)
        print("Valor atual:", odd.odd)
        print("Maior odd:", obter_maior_odd(banco, odd_id))
        print("Menor odd:", obter_menor_odd(banco, odd_id))
        print(
            "Quantidade de mudanças:",
            obter_quantidade_mudancas(banco, odd_id),
        )
        print(
            "Variação percentual:",
            obter_variacao_percentual(banco, odd_id),
        )
        print(
            "Segundos desde a última atualização:",
            obter_tempo_desde_ultima_atualizacao(banco, odd_id),
        )

finally:
    banco.close()