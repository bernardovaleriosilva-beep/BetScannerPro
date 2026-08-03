from __future__ import annotations

import hashlib
import json
import logging
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.ml.feature_store import (
    FEATURE_STORE_PATH,
    registrar_surebet,
)


LOGGER = logging.getLogger(__name__)

SAMPLE_REGISTRY_PATH = Path(
    os.getenv(
        "ML_SAMPLE_REGISTRY_PATH",
        "data/ml/sample_registry.json",
    )
)

SAMPLE_REGISTRY_VERSION = "1.0.0"

SAMPLE_REGISTRY_LOCK = threading.Lock()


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

        if numero in {
            float("inf"),
            float("-inf"),
        }:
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
    Normaliza um campo textual.
    """

    texto = str(
        valor or "",
    ).strip()

    return texto or padrao


def _normalizar_booleano(
    valor: Any,
) -> bool:
    """
    Converte representações comuns em booleano.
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
    Retorna apenas listas válidas.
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
    Retorna apenas dicionários válidos.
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
    Retorna data e hora atual em UTC.
    """

    return datetime.now(
        timezone.utc,
    ).isoformat()


def _garantir_diretorio(
    caminho: Path,
) -> None:
    """
    Cria o diretório pai do arquivo.
    """

    caminho.parent.mkdir(
        parents=True,
        exist_ok=True,
    )


def _arredondar(
    valor: Any,
    casas: int = 4,
) -> float:
    """
    Normaliza e arredonda números usados na chave.
    """

    return round(
        _normalizar_numero(
            valor,
        ),
        casas,
    )


def _serializar_snapshot(
    surebet: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Extrai apenas os dados relevantes das odds.

    O objetivo é gerar uma representação estável
    para identificar mudanças reais.
    """

    snapshot = _normalizar_lista(
        surebet.get(
            "snapshot",
        )
    )

    itens: list[
        dict[str, Any]
    ] = []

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

        trend_intelligence = (
            _normalizar_objeto(
                aposta.get(
                    "trend_intelligence",
                )
            )
        )

        previsao = _normalizar_objeto(
            aposta.get(
                "previsao",
            )
        )

        itens.append(
            {
                "odd_id": (
                    _normalizar_inteiro(
                        aposta.get(
                            "odd_id",
                        )
                    )
                ),
                "bookmaker_fonte_id": (
                    _normalizar_inteiro(
                        aposta.get(
                            "bookmaker_fonte_id",
                        )
                    )
                ),
                "casa": _normalizar_texto(
                    aposta.get(
                        "casa",
                    ),
                ),
                "resultado": (
                    _normalizar_texto(
                        aposta.get(
                            "resultado",
                        ),
                    )
                ),
                "odd_snapshot": _arredondar(
                    aposta.get(
                        "odd",
                    )
                ),
                "valor_atual": _arredondar(
                    aposta.get(
                        "valor_atual",
                        aposta.get(
                            "odd",
                        ),
                    )
                ),
                "stake": _arredondar(
                    aposta.get(
                        "stake",
                    ),
                    2,
                ),
                "trend_direcao": (
                    _normalizar_texto(
                        trend.get(
                            "direcao",
                        ),
                    ).upper()
                ),
                "trend_forca": _arredondar(
                    trend.get(
                        "forca",
                    ),
                    2,
                ),
                "trend_score": _arredondar(
                    trend_intelligence.get(
                        "score",
                    ),
                    2,
                ),
                "trend_alerta": (
                    _normalizar_booleano(
                        trend_intelligence.get(
                            "alerta",
                            False,
                        )
                    )
                ),
                "previsao_movimento": (
                    _normalizar_texto(
                        previsao.get(
                            "movimento_estimado",
                        ),
                    ).upper()
                ),
                "previsao_confianca": (
                    _arredondar(
                        previsao.get(
                            "confianca_percentual",
                        ),
                        2,
                    )
                ),
            }
        )

    itens.sort(
        key=lambda item: (
            item["odd_id"],
            item["casa"],
            item["resultado"],
        )
    )

    return itens


def _montar_estado_relevante(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Monta o estado relevante da oportunidade.

    Datas de atualização não são incluídas para
    evitar duplicidade quando o conteúdo não muda.
    """

    prediction_center = _normalizar_objeto(
        surebet.get(
            "prediction_center",
        )
    )

    return {
        "surebet_id": (
            _normalizar_inteiro(
                surebet.get(
                    "id",
                )
            )
        ),
        "jogo_id": (
            _normalizar_inteiro(
                surebet.get(
                    "jogo_id",
                )
            )
        ),
        "mercado": _normalizar_texto(
            surebet.get(
                "mercado",
            ),
        ),
        "ativa": _normalizar_booleano(
            surebet.get(
                "ativa",
                True,
            )
        ),
        "lucro_percentual": _arredondar(
            surebet.get(
                "lucro_percentual",
            ),
            3,
        ),
        "soma_probabilidades": _arredondar(
            surebet.get(
                "soma_probabilidades",
            ),
            6,
        ),
        "investimento_total": _arredondar(
            surebet.get(
                "investimento_total",
            ),
            2,
        ),
        "retorno_garantido": _arredondar(
            surebet.get(
                "retorno_garantido",
            ),
            2,
        ),
        "opportunity_score": _arredondar(
            surebet.get(
                "opportunity_score",
            ),
            2,
        ),
        "opportunity_intelligence_score": (
            _arredondar(
                surebet.get(
                    "opportunity_intelligence_score",
                ),
                2,
            )
        ),
        "surebet_intelligence_score": (
            _arredondar(
                surebet.get(
                    "surebet_intelligence_score",
                ),
                2,
            )
        ),
        "decision_score": _arredondar(
            surebet.get(
                "decision_score",
            ),
            2,
        ),
        "decision_action": (
            _normalizar_texto(
                surebet.get(
                    "decision_action",
                ),
            ).upper()
        ),
        "ai_recommendation_score": (
            _arredondar(
                surebet.get(
                    "ai_recommendation_score",
                ),
                2,
            )
        ),
        "ai_recommendation_action": (
            _normalizar_texto(
                surebet.get(
                    "ai_recommendation_action",
                ),
            ).upper()
        ),
        "prediction_score": _arredondar(
            surebet.get(
                "prediction_score",
                prediction_center.get(
                    "prediction_score",
                ),
            ),
            2,
        ),
        "prediction_action": (
            _normalizar_texto(
                surebet.get(
                    "prediction_action",
                    prediction_center.get(
                        "recommended_action",
                    ),
                ),
            ).upper()
        ),
        "survival_probability": (
            _arredondar(
                surebet.get(
                    "survival_probability",
                    prediction_center.get(
                        "survival_probability",
                    ),
                ),
                2,
            )
        ),
        "disappearance_probability": (
            _arredondar(
                surebet.get(
                    "disappearance_probability",
                    prediction_center.get(
                        "disappearance_probability",
                    ),
                ),
                2,
            )
        ),
        "improvement_probability": (
            _arredondar(
                surebet.get(
                    "improvement_probability",
                    prediction_center.get(
                        "improvement_probability",
                    ),
                ),
                2,
            )
        ),
        "estimated_lifetime_minutes": (
            _arredondar(
                surebet.get(
                    "estimated_lifetime_minutes",
                    prediction_center.get(
                        "estimated_lifetime_minutes",
                    ),
                ),
                2,
            )
        ),
        "tendencia": (
            _normalizar_texto(
                surebet.get(
                    "tendencia",
                ),
            ).upper()
        ),
        "volatilidade": (
            _normalizar_texto(
                surebet.get(
                    "volatilidade",
                ),
            ).upper()
        ),
        "quantidade_mudancas": (
            max(
                0,
                _normalizar_inteiro(
                    surebet.get(
                        "quantidade_mudancas",
                    )
                ),
            )
        ),
        "snapshot": _serializar_snapshot(
            surebet,
        ),
    }


def gerar_chave_amostra(
    surebet: dict[str, Any],
) -> str:
    """
    Gera uma chave SHA-256 baseada no estado
    relevante da surebet.
    """

    if not isinstance(
        surebet,
        dict,
    ):
        raise TypeError(
            "A surebet deve ser um dicionário.",
        )

    estado = _montar_estado_relevante(
        surebet,
    )

    conteudo = json.dumps(
        estado,
        ensure_ascii=False,
        sort_keys=True,
        separators=(
            ",",
            ":",
        ),
    )

    return hashlib.sha256(
        conteudo.encode(
            "utf-8",
        )
    ).hexdigest()


def _criar_indice_vazio() -> dict[str, Any]:
    """
    Cria a estrutura inicial do índice.
    """

    return {
        "version": (
            SAMPLE_REGISTRY_VERSION
        ),
        "atualizado_em": _agora_iso(),
        "total_registros": 0,
        "surebets": {},
    }


def carregar_indice_amostras(
    *,
    caminho: Path | str = (
        SAMPLE_REGISTRY_PATH
    ),
) -> dict[str, Any]:
    """
    Carrega o índice de deduplicação.

    Caso o arquivo esteja ausente ou inválido,
    retorna um índice vazio.
    """

    origem = Path(
        caminho,
    )

    if not origem.exists():
        return _criar_indice_vazio()

    try:
        dados = json.loads(
            origem.read_text(
                encoding="utf-8",
            )
        )
    except (
        OSError,
        json.JSONDecodeError,
    ):
        LOGGER.exception(
            "Não foi possível carregar o índice "
            "de amostras."
        )

        return _criar_indice_vazio()

    if not isinstance(
        dados,
        dict,
    ):
        return _criar_indice_vazio()

    surebets = dados.get(
        "surebets",
        {},
    )

    if not isinstance(
        surebets,
        dict,
    ):
        surebets = {}

    return {
        "version": _normalizar_texto(
            dados.get(
                "version",
            ),
            SAMPLE_REGISTRY_VERSION,
        ),
        "atualizado_em": _normalizar_texto(
            dados.get(
                "atualizado_em",
            ),
            _agora_iso(),
        ),
        "total_registros": max(
            0,
            _normalizar_inteiro(
                dados.get(
                    "total_registros",
                    0,
                )
            ),
        ),
        "surebets": surebets,
    }


def salvar_indice_amostras(
    indice: dict[str, Any],
    *,
    caminho: Path | str = (
        SAMPLE_REGISTRY_PATH
    ),
) -> Path:
    """
    Salva o índice de forma atômica.
    """

    destino = Path(
        caminho,
    )

    _garantir_diretorio(
        destino,
    )

    indice["version"] = (
        SAMPLE_REGISTRY_VERSION
    )

    indice["atualizado_em"] = (
        _agora_iso()
    )

    arquivo_temporario = destino.with_suffix(
        destino.suffix + ".tmp",
    )

    arquivo_temporario.write_text(
        json.dumps(
            indice,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        ),
        encoding="utf-8",
    )

    arquivo_temporario.replace(
        destino,
    )

    return destino


def _obter_identificador_surebet(
    surebet: dict[str, Any],
) -> str:
    """
    Gera o identificador usado no índice.
    """

    surebet_id = surebet.get(
        "id",
    )

    if surebet_id is not None:
        return str(
            _normalizar_inteiro(
                surebet_id,
            )
        )

    jogo_id = _normalizar_inteiro(
        surebet.get(
            "jogo_id",
        )
    )

    mercado = _normalizar_texto(
        surebet.get(
            "mercado",
        ),
    )

    return (
        f"jogo-{jogo_id}"
        f"-mercado-{mercado}"
    )


def verificar_amostra_duplicada(
    surebet: dict[str, Any],
    *,
    caminho_indice: Path | str = (
        SAMPLE_REGISTRY_PATH
    ),
) -> bool:
    """
    Verifica se o estado atual já foi registrado.
    """

    identificador = (
        _obter_identificador_surebet(
            surebet,
        )
    )

    chave = gerar_chave_amostra(
        surebet,
    )

    with SAMPLE_REGISTRY_LOCK:
        indice = carregar_indice_amostras(
            caminho=caminho_indice,
        )

        registro = _normalizar_objeto(
            indice.get(
                "surebets",
                {},
            ).get(
                identificador,
            )
        )

        return (
            registro.get(
                "ultima_chave",
            )
            == chave
        )


def registrar_amostra_controlada(
    surebet: dict[str, Any],
    *,
    esporte: str | None = None,
    campeonato: str | None = None,
    caminho_feature_store: Path | str = (
        FEATURE_STORE_PATH
    ),
    caminho_indice: Path | str = (
        SAMPLE_REGISTRY_PATH
    ),
    forcar: bool = False,
) -> dict[str, Any]:
    """
    Registra uma surebet somente quando o estado
    relevante tiver mudado.

    O índice só é atualizado depois que o Feature
    Store confirma a gravação.
    """

    if not isinstance(
        surebet,
        dict,
    ):
        raise TypeError(
            "A surebet deve ser um dicionário.",
        )

    identificador = (
        _obter_identificador_surebet(
            surebet,
        )
    )

    chave = gerar_chave_amostra(
        surebet,
    )

    with SAMPLE_REGISTRY_LOCK:
        indice = carregar_indice_amostras(
            caminho=caminho_indice,
        )

        surebets_indice = (
            indice.setdefault(
                "surebets",
                {},
            )
        )

        registro_anterior = (
            _normalizar_objeto(
                surebets_indice.get(
                    identificador,
                )
            )
        )

        chave_anterior = (
            registro_anterior.get(
                "ultima_chave",
            )
        )

        if (
            not forcar
            and chave_anterior == chave
        ):
            return {
                "status": "DUPLICADA",
                "registrada": False,
                "surebet_id": (
                    surebet.get(
                        "id",
                    )
                ),
                "identificador": (
                    identificador
                ),
                "chave": chave,
                "mensagem": (
                    "O estado atual da surebet "
                    "já foi registrado."
                ),
            }

        amostra = registrar_surebet(
            surebet=surebet,
            esporte=esporte,
            campeonato=campeonato,
            caminho=caminho_feature_store,
        )

        agora = _agora_iso()

        quantidade_registros = max(
            0,
            _normalizar_inteiro(
                registro_anterior.get(
                    "quantidade_registros",
                    0,
                )
            ),
        ) + 1

        surebets_indice[
            identificador
        ] = {
            "surebet_id": (
                surebet.get(
                    "id",
                )
            ),
            "jogo_id": (
                surebet.get(
                    "jogo_id",
                )
            ),
            "mercado": (
                surebet.get(
                    "mercado",
                )
            ),
            "ultima_chave": chave,
            "primeiro_registro_em": (
                registro_anterior.get(
                    "primeiro_registro_em",
                    agora,
                )
            ),
            "ultimo_registro_em": agora,
            "quantidade_registros": (
                quantidade_registros
            ),
            "ativa": _normalizar_booleano(
                surebet.get(
                    "ativa",
                    True,
                )
            ),
        }

        indice["total_registros"] = (
            max(
                0,
                _normalizar_inteiro(
                    indice.get(
                        "total_registros",
                        0,
                    )
                ),
            )
            + 1
        )

        salvar_indice_amostras(
            indice,
            caminho=caminho_indice,
        )

        return {
            "status": "REGISTRADA",
            "registrada": True,
            "surebet_id": (
                surebet.get(
                    "id",
                )
            ),
            "identificador": (
                identificador
            ),
            "chave": chave,
            "quantidade_registros_surebet": (
                quantidade_registros
            ),
            "total_registros": (
                indice["total_registros"]
            ),
            "amostra": amostra,
        }


def registrar_amostra_segura(
    surebet: dict[str, Any],
    *,
    esporte: str | None = None,
    campeonato: str | None = None,
    caminho_feature_store: Path | str = (
        FEATURE_STORE_PATH
    ),
    caminho_indice: Path | str = (
        SAMPLE_REGISTRY_PATH
    ),
    forcar: bool = False,
) -> dict[str, Any]:
    """
    Versão segura para uso no scanner.

    Qualquer falha é convertida em resposta e não
    interrompe a execução principal.
    """

    try:
        return registrar_amostra_controlada(
            surebet=surebet,
            esporte=esporte,
            campeonato=campeonato,
            caminho_feature_store=(
                caminho_feature_store
            ),
            caminho_indice=(
                caminho_indice
            ),
            forcar=forcar,
        )
    except Exception as erro:
        LOGGER.exception(
            "Erro ao registrar amostra de ML "
            "para a surebet %s.",
            surebet.get(
                "id",
            )
            if isinstance(
                surebet,
                dict,
            )
            else None,
        )

        return {
            "status": "ERRO",
            "registrada": False,
            "surebet_id": (
                surebet.get(
                    "id",
                )
                if isinstance(
                    surebet,
                    dict,
                )
                else None
            ),
            "erro": str(erro),
            "mensagem": (
                "A amostra não foi registrada, "
                "mas o scanner pode continuar."
            ),
        }


def registrar_varias_amostras(
    surebets: list[dict[str, Any]],
    *,
    esporte: str | None = None,
    campeonato: str | None = None,
    caminho_feature_store: Path | str = (
        FEATURE_STORE_PATH
    ),
    caminho_indice: Path | str = (
        SAMPLE_REGISTRY_PATH
    ),
) -> dict[str, Any]:
    """
    Registra uma coleção de surebets com resumo
    consolidado.
    """

    resultados: list[
        dict[str, Any]
    ] = []

    registradas = 0
    duplicadas = 0
    erros = 0

    for surebet in surebets:
        if not isinstance(
            surebet,
            dict,
        ):
            erros += 1

            resultados.append(
                {
                    "status": "ERRO",
                    "registrada": False,
                    "erro": (
                        "A surebet não é um "
                        "dicionário válido."
                    ),
                }
            )

            continue

        resultado = registrar_amostra_segura(
            surebet=surebet,
            esporte=esporte,
            campeonato=campeonato,
            caminho_feature_store=(
                caminho_feature_store
            ),
            caminho_indice=(
                caminho_indice
            ),
        )

        resultados.append(
            resultado,
        )

        status = resultado.get(
            "status",
        )

        if status == "REGISTRADA":
            registradas += 1

        elif status == "DUPLICADA":
            duplicadas += 1

        else:
            erros += 1

    return {
        "total_processadas": len(
            surebets,
        ),
        "registradas": registradas,
        "duplicadas": duplicadas,
        "erros": erros,
        "resultados": resultados,
    }


def obter_status_registro(
    *,
    caminho_indice: Path | str = (
        SAMPLE_REGISTRY_PATH
    ),
    caminho_feature_store: Path | str = (
        FEATURE_STORE_PATH
    ),
) -> dict[str, Any]:
    """
    Retorna o estado atual do registro de amostras.
    """

    with SAMPLE_REGISTRY_LOCK:
        indice = carregar_indice_amostras(
            caminho=caminho_indice,
        )

    surebets = _normalizar_objeto(
        indice.get(
            "surebets",
        )
    )

    quantidade_ativas = sum(
        1
        for registro in surebets.values()
        if isinstance(
            registro,
            dict,
        )
        and _normalizar_booleano(
            registro.get(
                "ativa",
                False,
            )
        )
    )

    return {
        "registry_version": (
            SAMPLE_REGISTRY_VERSION
        ),
        "indice_existe": Path(
            caminho_indice,
        ).exists(),
        "feature_store_existe": Path(
            caminho_feature_store,
        ).exists(),
        "total_registros": max(
            0,
            _normalizar_inteiro(
                indice.get(
                    "total_registros",
                    0,
                )
            ),
        ),
        "surebets_indexadas": len(
            surebets,
        ),
        "surebets_ativas": (
            quantidade_ativas
        ),
        "atualizado_em": (
            indice.get(
                "atualizado_em",
            )
        ),
        "caminhos": {
            "indice": str(
                caminho_indice,
            ),
            "feature_store": str(
                caminho_feature_store,
            ),
        },
    }