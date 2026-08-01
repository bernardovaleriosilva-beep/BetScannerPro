from typing import TypedDict


class Classificacao(TypedDict):
    titulo: str
    estrelas: int
    cor: str
    descricao: str


def classificar_score(score: int) -> Classificacao:
    if score >= 90:
        return {
            "titulo": "Excelente",
            "estrelas": 5,
            "cor": "success",
            "descricao": (
                "Oportunidade com excelente relação risco/retorno."
            ),
        }

    if score >= 75:
        return {
            "titulo": "Muito Boa",
            "estrelas": 4,
            "cor": "primary",
            "descricao": (
                "Oportunidade muito interessante para arbitragem."
            ),
        }

    if score >= 60:
        return {
            "titulo": "Boa",
            "estrelas": 3,
            "cor": "info",
            "descricao": (
                "Boa oportunidade, mas exige acompanhamento."
            ),
        }

    if score >= 40:
        return {
            "titulo": "Regular",
            "estrelas": 2,
            "cor": "warning",
            "descricao": (
                "Lucro limitado ou maior risco de desaparecer."
            ),
        }

    return {
        "titulo": "Baixa",
        "estrelas": 1,
        "cor": "danger",
        "descricao": (
            "Oportunidade pouco atrativa."
        ),
    }