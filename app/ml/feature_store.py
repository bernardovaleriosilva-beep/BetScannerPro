from __future__ import annotations

import csv
import json
import os
import threading
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


FEATURE_STORE_PATH = Path(
    os.getenv(
        "ML_FEATURE_STORE_PATH",
        "data/ml/feature_store.jsonl",
    )
)

FEATURE_STORE_LOCK = threading.Lock()

FEATURE_STORE_VERSION = "1.0.0"


def _normalizar_numero(
    valor: Any,
    padrao: float = 0.0,
) -> float:
    """
    Converte um valor em float com segurança.
    """

    try:
        numero = float(valor)

        if numero != numero:
            return padrao

        return numero
    except (
        TypeError,
        ValueError,
    ):
        return padrao


def _normalizar_inteiro(
    valor: Any,
    padrao: int = 0,
) -> int:
    """
    Converte um valor em inteiro com segurança.
    """

    try:
        return int(
            float(valor),
        )
    except (
        TypeError,
        ValueError,
    ):
        return padrao


def _normalizar_texto(
    valor: Any,
    padrao: str = "SEM_DADOS",
) -> str:
    """
    Normaliza campos textuais.
    """

    texto = str(
        valor or "",
    ).strip()

    return texto or padrao


def _normalizar_booleano(
    valor: Any,
) -> bool:
    """
    Converte diferentes formatos em booleano.
    """

    if isinstance(
        valor,
        bool,
    ):
        return valor

    if isinstance(
        valor,
        str,
    ):
        return (
            valor.strip().lower()
            in {
                "1",
                "true",
                "sim",
                "yes",
                "ativo",
            }
        )

    return bool(valor)


def _normalizar_lista(
    valor: Any,
) -> list[Any]:
    """
    Retorna somente listas válidas.
    """

    return (
        valor
        if isinstance(
            valor,
            list,
        )
        else []
    )


def _normalizar_objeto(
    valor: Any,
) -> dict[str, Any]:
    """
    Retorna somente dicionários válidos.
    """

    return (
        valor
        if isinstance(
            valor,
            dict,
        )
        else {}
    )


def _agora_iso() -> str:
    """
    Retorna data e hora em UTC.
    """

    return datetime.now(
        timezone.utc,
    ).isoformat()


def _garantir_diretorio(
    caminho: Path,
) -> None:
    """
    Cria o diretório do Feature Store.
    """

    caminho.parent.mkdir(
        parents=True,
        exist_ok=True,
    )


def _extrair_casas(
    surebet: dict[str, Any],
) -> list[str]:
    """
    Extrai casas únicas da oportunidade.
    """

    casas_existentes = _normalizar_lista(
        surebet.get(
            "casas_utilizadas",
        )
    )

    casas = {
        _normalizar_texto(
            casa,
            "",
        )
        for casa in casas_existentes
        if _normalizar_texto(
            casa,
            "",
        )
    }

    snapshot = _normalizar_lista(
        surebet.get(
            "snapshot",
        )
    )

    for aposta in snapshot:
        if not isinstance(
            aposta,
            dict,
        ):
            continue

        casa = _normalizar_texto(
            aposta.get(
                "casa",
            ),
            "",
        )

        if casa:
            casas.add(casa)

    return sorted(casas)


def _contar_tendencias(
    surebet: dict[str, Any],
) -> dict[str, int]:
    """
    Conta as direções presentes no snapshot.
    """

    resultado = {
        "subindo": 0,
        "caindo": 0,
        "estavel": 0,
        "indefinida": 0,
    }

    snapshot = _normalizar_lista(
        surebet.get(
            "snapshot",
        )
    )

    for aposta in snapshot:
        if not isinstance(
            aposta,
            dict,
        ):
            continue

        trend = _normalizar_objeto(
            aposta.get(
                "trend",
            )
        )

        direcao = _normalizar_texto(
            trend.get(
                "direcao",
            ),
            "INDEFINIDA",
        ).upper()

        if direcao == "SUBINDO":
            resultado["subindo"] += 1

        elif direcao == "CAINDO":
            resultado["caindo"] += 1

        elif direcao == "ESTAVEL":
            resultado["estavel"] += 1

        else:
            resultado["indefinida"] += 1

    return resultado


def _contar_alertas_odds(
    surebet: dict[str, Any],
) -> int:
    """
    Conta odds marcadas com alerta.
    """

    total = 0

    snapshot = _normalizar_lista(
        surebet.get(
            "snapshot",
        )
    )

    for aposta in snapshot:
        if not isinstance(
            aposta,
            dict,
        ):
            continue

        intelligence = _normalizar_objeto(
            aposta.get(
                "trend_intelligence",
            )
        )

        if _normalizar_booleano(
            intelligence.get(
                "alerta",
                False,
            )
        ):
            total += 1

    return total


def _media_confianca_previsoes(
    surebet: dict[str, Any],
) -> float:
    """
    Calcula a confiança média das previsões
    individuais das odds.
    """

    confiancas: list[float] = []

    snapshot = _normalizar_lista(
        surebet.get(
            "snapshot",
        )
    )

    for aposta in snapshot:
        if not isinstance(
            aposta,
            dict,
        ):
            continue

        previsao = _normalizar_objeto(
            aposta.get(
                "previsao",
            )
        )

        confianca = _normalizar_numero(
            previsao.get(
                "confianca_percentual",
            )
        )

        if confianca > 0:
            confiancas.append(
                confianca,
            )

    if not confiancas:
        return 0.0

    return round(
        sum(confiancas)
        / len(confiancas),
        4,
    )


@dataclass(slots=True)
class FeatureRecord:
    """
    Representa uma amostra utilizada futuramente
    pelo treinamento dos modelos.
    """

    feature_store_version: str
    registrado_em: str

    surebet_id: int | None
    jogo_id: int | None

    esporte: str
    campeonato: str
    mercado: str
    status: str

    lucro_percentual: float
    investimento_total: float
    retorno_garantido: float
    lucro_estimado: float
    soma_probabilidades: float

    opportunity_score: float
    opportunity_intelligence_score: float
    surebet_intelligence_score: float
    decision_score: float
    ai_recommendation_score: float
    prediction_score: float

    survival_probability: float
    disappearance_probability: float
    improvement_probability: float
    estimated_lifetime_minutes: float

    decision_action: str
    ai_recommendation_action: str
    prediction_action: str
    prediction_confidence: str
    prediction_market_direction: str

    tendencia: str
    volatilidade: str
    quantidade_mudancas: int

    total_odds: int
    tendencias_subindo: int
    tendencias_caindo: int
    tendencias_estaveis: int
    tendencias_indefinidas: int
    odds_em_alerta: int

    quantidade_casas: int
    casas_utilizadas: list[str]

    confianca_media_previsoes_odds: float

    ativa: bool

    resultado_observado: str | None
    sobreviveu: bool | None
    tempo_vida_real_minutos: float | None
    lucro_final_percentual: float | None


def criar_feature_record(
    surebet: dict[str, Any],
    *,
    esporte: str | None = None,
    campeonato: str | None = None,
    resultado_observado: str | None = None,
    sobreviveu: bool | None = None,
    tempo_vida_real_minutos: float | None = None,
    lucro_final_percentual: float | None = None,
) -> FeatureRecord:
    """
    Converte uma surebet enriquecida em uma
    amostra pronta para armazenamento.

    Os campos de resultado podem permanecer
    vazios até a oportunidade ser encerrada.
    """

    if not isinstance(
        surebet,
        dict,
    ):
        raise TypeError(
            "A surebet deve ser um dicionário.",
        )

    prediction_center = _normalizar_objeto(
        surebet.get(
            "prediction_center",
        )
    )

    prediction_indicators = _normalizar_objeto(
        prediction_center.get(
            "indicadores",
        )
    )

    surebet_intelligence = _normalizar_objeto(
        surebet.get(
            "surebet_intelligence",
        )
    )

    tendencias = _contar_tendencias(
        surebet,
    )

    casas = _extrair_casas(
        surebet,
    )

    snapshot = _normalizar_lista(
        surebet.get(
            "snapshot",
        )
    )

    surebet_id = surebet.get(
        "id",
    )

    jogo_id = surebet.get(
        "jogo_id",
    )

    return FeatureRecord(
        feature_store_version=(
            FEATURE_STORE_VERSION
        ),
        registrado_em=_agora_iso(),

        surebet_id=(
            _normalizar_inteiro(
                surebet_id,
            )
            if surebet_id is not None
            else None
        ),
        jogo_id=(
            _normalizar_inteiro(
                jogo_id,
            )
            if jogo_id is not None
            else None
        ),

        esporte=_normalizar_texto(
            esporte
            or surebet.get(
                "esporte",
            ),
        ),
        campeonato=_normalizar_texto(
            campeonato
            or surebet.get(
                "campeonato",
            ),
        ),
        mercado=_normalizar_texto(
            surebet.get(
                "mercado",
            ),
        ),
        status=_normalizar_texto(
            surebet.get(
                "status",
                "ATIVA",
            ),
            "ATIVA",
        ).upper(),

        lucro_percentual=_normalizar_numero(
            surebet.get(
                "lucro_percentual",
            )
        ),
        investimento_total=_normalizar_numero(
            surebet.get(
                "investimento_total",
            )
        ),
        retorno_garantido=_normalizar_numero(
            surebet.get(
                "retorno_garantido",
            )
        ),
        lucro_estimado=_normalizar_numero(
            surebet.get(
                "lucro_estimado",
            )
        ),
        soma_probabilidades=_normalizar_numero(
            surebet.get(
                "soma_probabilidades",
            )
        ),

        opportunity_score=_normalizar_numero(
            surebet.get(
                "opportunity_score",
            )
        ),
        opportunity_intelligence_score=(
            _normalizar_numero(
                surebet.get(
                    "opportunity_intelligence_score",
                )
            )
        ),
        surebet_intelligence_score=(
            _normalizar_numero(
                surebet.get(
                    "surebet_intelligence_score",
                    surebet_intelligence.get(
                        "score",
                    ),
                )
            )
        ),
        decision_score=_normalizar_numero(
            surebet.get(
                "decision_score",
            )
        ),
        ai_recommendation_score=(
            _normalizar_numero(
                surebet.get(
                    "ai_recommendation_score",
                )
            )
        ),
        prediction_score=_normalizar_numero(
            surebet.get(
                "prediction_score",
                prediction_center.get(
                    "prediction_score",
                ),
            )
        ),

        survival_probability=_normalizar_numero(
            surebet.get(
                "survival_probability",
                prediction_center.get(
                    "survival_probability",
                ),
            )
        ),
        disappearance_probability=(
            _normalizar_numero(
                surebet.get(
                    "disappearance_probability",
                    prediction_center.get(
                        "disappearance_probability",
                    ),
                )
            )
        ),
        improvement_probability=(
            _normalizar_numero(
                surebet.get(
                    "improvement_probability",
                    prediction_center.get(
                        "improvement_probability",
                    ),
                )
            )
        ),
        estimated_lifetime_minutes=(
            _normalizar_numero(
                surebet.get(
                    "estimated_lifetime_minutes",
                    prediction_center.get(
                        "estimated_lifetime_minutes",
                    ),
                )
            )
        ),

        decision_action=_normalizar_texto(
            surebet.get(
                "decision_action",
            ),
        ).upper(),
        ai_recommendation_action=(
            _normalizar_texto(
                surebet.get(
                    "ai_recommendation_action",
                ),
            ).upper()
        ),
        prediction_action=_normalizar_texto(
            surebet.get(
                "prediction_action",
                prediction_center.get(
                    "recommended_action",
                ),
            ),
        ).upper(),
        prediction_confidence=(
            _normalizar_texto(
                surebet.get(
                    "prediction_confidence",
                    prediction_center.get(
                        "confidence",
                    ),
                ),
            ).upper()
        ),
        prediction_market_direction=(
            _normalizar_texto(
                surebet.get(
                    "prediction_market_direction",
                    prediction_center.get(
                        "market_direction",
                    ),
                ),
            ).upper()
        ),

        tendencia=_normalizar_texto(
            surebet.get(
                "tendencia",
            ),
        ).upper(),
        volatilidade=_normalizar_texto(
            surebet.get(
                "volatilidade",
                prediction_indicators.get(
                    "volatilidade",
                ),
            ),
        ).upper(),
        quantidade_mudancas=max(
            0,
            _normalizar_inteiro(
                surebet.get(
                    "quantidade_mudancas",
                )
            ),
        ),

        total_odds=len(snapshot),
        tendencias_subindo=(
            tendencias["subindo"]
        ),
        tendencias_caindo=(
            tendencias["caindo"]
        ),
        tendencias_estaveis=(
            tendencias["estavel"]
        ),
        tendencias_indefinidas=(
            tendencias["indefinida"]
        ),
        odds_em_alerta=_contar_alertas_odds(
            surebet,
        ),

        quantidade_casas=len(
            casas,
        ),
        casas_utilizadas=casas,

        confianca_media_previsoes_odds=(
            _media_confianca_previsoes(
                surebet,
            )
        ),

        ativa=_normalizar_booleano(
            surebet.get(
                "ativa",
                True,
            )
        ),

        resultado_observado=(
            _normalizar_texto(
                resultado_observado,
                "",
            )
            or None
        ),
        sobreviveu=sobreviveu,
        tempo_vida_real_minutos=(
            _normalizar_numero(
                tempo_vida_real_minutos,
            )
            if tempo_vida_real_minutos
            is not None
            else None
        ),
        lucro_final_percentual=(
            _normalizar_numero(
                lucro_final_percentual,
            )
            if lucro_final_percentual
            is not None
            else None
        ),
    )


def salvar_feature_record(
    registro: FeatureRecord,
    *,
    caminho: Path | str = FEATURE_STORE_PATH,
) -> dict[str, Any]:
    """
    Salva uma amostra em formato JSON Lines.

    Cada linha do arquivo representa uma amostra
    independente do Feature Store.
    """

    destino = Path(
        caminho,
    )

    _garantir_diretorio(
        destino,
    )

    dados = asdict(
        registro,
    )

    linha = json.dumps(
        dados,
        ensure_ascii=False,
        separators=(
            ",",
            ":",
        ),
    )

    with FEATURE_STORE_LOCK:
        with destino.open(
            "a",
            encoding="utf-8",
        ) as arquivo:
            arquivo.write(
                linha,
            )
            arquivo.write(
                "\n",
            )

    return dados


def registrar_surebet(
    surebet: dict[str, Any],
    *,
    esporte: str | None = None,
    campeonato: str | None = None,
    resultado_observado: str | None = None,
    sobreviveu: bool | None = None,
    tempo_vida_real_minutos: float | None = None,
    lucro_final_percentual: float | None = None,
    caminho: Path | str = FEATURE_STORE_PATH,
) -> dict[str, Any]:
    """
    Cria e salva uma amostra a partir de uma
    surebet enriquecida.
    """

    registro = criar_feature_record(
        surebet=surebet,
        esporte=esporte,
        campeonato=campeonato,
        resultado_observado=(
            resultado_observado
        ),
        sobreviveu=sobreviveu,
        tempo_vida_real_minutos=(
            tempo_vida_real_minutos
        ),
        lucro_final_percentual=(
            lucro_final_percentual
        ),
    )

    return salvar_feature_record(
        registro=registro,
        caminho=caminho,
    )


def listar_feature_records(
    *,
    caminho: Path | str = FEATURE_STORE_PATH,
    limite: int | None = None,
) -> list[dict[str, Any]]:
    """
    Lê as amostras armazenadas.

    Linhas inválidas são ignoradas para impedir
    que um registro corrompido quebre o dataset.
    """

    origem = Path(
        caminho,
    )

    if not origem.exists():
        return []

    registros: list[
        dict[str, Any]
    ] = []

    with FEATURE_STORE_LOCK:
        with origem.open(
            "r",
            encoding="utf-8",
        ) as arquivo:
            for linha in arquivo:
                conteudo = linha.strip()

                if not conteudo:
                    continue

                try:
                    registro = json.loads(
                        conteudo,
                    )
                except json.JSONDecodeError:
                    continue

                if isinstance(
                    registro,
                    dict,
                ):
                    registros.append(
                        registro,
                    )

    if limite is None:
        return registros

    quantidade = max(
        0,
        int(limite),
    )

    if quantidade == 0:
        return []

    return registros[
        -quantidade:
    ]


def contar_feature_records(
    *,
    caminho: Path | str = FEATURE_STORE_PATH,
) -> int:
    """
    Conta as amostras disponíveis.
    """

    return len(
        listar_feature_records(
            caminho=caminho,
        )
    )


def iterar_feature_records(
    *,
    caminho: Path | str = FEATURE_STORE_PATH,
) -> Iterable[dict[str, Any]]:
    """
    Permite percorrer o Feature Store sem expor
    detalhes do formato do arquivo.
    """

    yield from listar_feature_records(
        caminho=caminho,
    )


def exportar_feature_store_csv(
    destino: Path | str,
    *,
    origem: Path | str = FEATURE_STORE_PATH,
) -> Path:
    """
    Exporta o Feature Store para CSV.

    Listas e objetos são serializados em JSON
    dentro das células.
    """

    registros = listar_feature_records(
        caminho=origem,
    )

    caminho_destino = Path(
        destino,
    )

    _garantir_diretorio(
        caminho_destino,
    )

    if not registros:
        caminho_destino.write_text(
            "",
            encoding="utf-8",
        )

        return caminho_destino

    colunas = sorted(
        {
            coluna
            for registro in registros
            for coluna in registro.keys()
        }
    )

    with caminho_destino.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as arquivo:
        escritor = csv.DictWriter(
            arquivo,
            fieldnames=colunas,
        )

        escritor.writeheader()

        for registro in registros:
            linha: dict[str, Any] = {}

            for coluna in colunas:
                valor = registro.get(
                    coluna,
                )

                if isinstance(
                    valor,
                    (
                        list,
                        dict,
                    ),
                ):
                    linha[coluna] = json.dumps(
                        valor,
                        ensure_ascii=False,
                    )
                else:
                    linha[coluna] = valor

            escritor.writerow(
                linha,
            )

    return caminho_destino