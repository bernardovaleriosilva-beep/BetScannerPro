from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from app.ml.dataset_builder import (
    FEATURES_CATEGORICAS_PADRAO,
    FEATURES_NUMERICAS_PADRAO,
    DatasetSample,
)
from app.ml.feature_engineering import (
    FeatureSchema,
    carregar_feature_schema,
    transformar_features,
)
from app.ml.feature_store import (
    criar_feature_record,
)
from app.ml.trainer import (
    DEFAULT_METADATA_PATH,
    DEFAULT_MODEL_PATH,
    DEFAULT_SCHEMA_PATH,
    carregar_metadata,
    carregar_modelo,
)


PREDICTOR_VERSION = "1.0.0"


def _normalizar_numero(
    valor: Any,
    padrao: float = 0.0,
) -> float:
    """
    Converte um valor para float com segurança.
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
    Converte um valor para inteiro com segurança.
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
    Converte diferentes formatos para booleano.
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
        texto = valor.strip().lower()

        return texto in {
            "1",
            "true",
            "sim",
            "yes",
            "ativo",
            "sobreviveu",
        }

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


def _limitar(
    valor: float,
    minimo: float = 0.0,
    maximo: float = 100.0,
) -> float:
    """
    Mantém um valor dentro do intervalo.
    """

    return max(
        minimo,
        min(
            maximo,
            valor,
        ),
    )


def _classificar_confianca(
    probabilidade: float,
) -> str:
    """
    Classifica a confiança da previsão.
    """

    if probabilidade >= 90:
        return "MUITO_ALTA"

    if probabilidade >= 75:
        return "ALTA"

    if probabilidade >= 55:
        return "MEDIA"

    if probabilidade >= 35:
        return "BAIXA"

    return "MUITO_BAIXA"


def _obter_acao_recomendada(
    *,
    sobrevive: bool,
    probabilidade: float,
) -> str:
    """
    Converte a previsão do modelo em uma
    orientação operacional.
    """

    if (
        sobrevive
        and probabilidade >= 80
    ):
        return "EXECUTAR"

    if (
        sobrevive
        and probabilidade >= 60
    ):
        return "MONITORAR"

    if probabilidade >= 45:
        return "AGUARDAR"

    return "DESCARTAR"


def _obter_classe_positiva(
    modelo: Any,
) -> int | None:
    """
    Localiza o índice da classe positiva.
    """

    classes = getattr(
        modelo,
        "classes_",
        None,
    )

    if classes is None:
        return None

    for indice, classe in enumerate(
        classes,
    ):
        if _normalizar_booleano(
            classe,
        ):
            return indice

    return None


def _obter_probabilidade_positiva(
    modelo: Any,
    matriz: list[list[float]],
    previsao: bool,
) -> float:
    """
    Calcula a probabilidade da classe positiva.
    """

    if not hasattr(
        modelo,
        "predict_proba",
    ):
        return (
            100.0
            if previsao
            else 0.0
        )

    probabilidades = modelo.predict_proba(
        matriz,
    )

    if len(
        probabilidades,
    ) == 0:
        return 0.0

    indice_positivo = (
        _obter_classe_positiva(
            modelo,
        )
    )

    if indice_positivo is None:
        if len(
            probabilidades[0],
        ) >= 2:
            indice_positivo = 1
        else:
            return (
                100.0
                if previsao
                else 0.0
            )

    valor = _normalizar_numero(
        probabilidades[0][
            indice_positivo
        ],
    )

    return round(
        _limitar(
            valor * 100,
        ),
        2,
    )


def _criar_features_para_inferencia(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Converte uma surebet enriquecida para o
    mesmo formato utilizado no dataset.
    """

    registro = criar_feature_record(
        surebet,
    )

    dados = asdict(
        registro,
    )

    features: dict[str, Any] = {}

    for nome in (
        FEATURES_NUMERICAS_PADRAO
    ):
        features[nome] = dados.get(
            nome,
            0,
        )

    for nome in (
        FEATURES_CATEGORICAS_PADRAO
    ):
        features[nome] = dados.get(
            nome,
            "SEM_DADOS",
        )

    return features


def _criar_matriz(
    features_transformadas: dict[str, float],
    schema: FeatureSchema,
) -> list[list[float]]:
    """
    Cria uma matriz com a ordem exata do schema.
    """

    linha = [
        _normalizar_numero(
            features_transformadas.get(
                coluna,
                0,
            )
        )
        for coluna in (
            schema.colunas_finais
        )
    ]

    return [
        linha,
    ]


def _carregar_training_result(
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """
    Extrai os dados principais do treinamento.
    """

    training_result = metadata.get(
        "training_result",
        {},
    )

    return _normalizar_objeto(
        training_result,
    )


def _obter_importancias(
    metadata: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Obtém a importância das features registrada
    durante o treinamento.
    """

    resultado = _carregar_training_result(
        metadata,
    )

    importancias = resultado.get(
        "feature_importance",
        [],
    )

    return [
        item
        for item in _normalizar_lista(
            importancias,
        )
        if isinstance(
            item,
            dict,
        )
    ]


def _gerar_explicacoes(
    *,
    surebet: dict[str, Any],
    probabilidade: float,
    sobrevive: bool,
    metadata: dict[str, Any],
) -> list[str]:
    """
    Gera explicações simples e auditáveis para
    a previsão do modelo.
    """

    explicacoes: list[str] = []

    lucro = _normalizar_numero(
        surebet.get(
            "lucro_percentual",
        )
    )

    prediction_score = _normalizar_numero(
        surebet.get(
            "prediction_score",
        )
    )

    decision_score = _normalizar_numero(
        surebet.get(
            "decision_score",
        )
    )

    opportunity_score = _normalizar_numero(
        surebet.get(
            "opportunity_score",
        )
    )

    volatilidade = _normalizar_texto(
        surebet.get(
            "volatilidade",
        ),
        "SEM_DADOS",
    ).upper()

    prediction_center = _normalizar_objeto(
        surebet.get(
            "prediction_center",
        )
    )

    indicadores = _normalizar_objeto(
        prediction_center.get(
            "indicadores",
        )
    )

    tendencias_subindo = (
        _normalizar_inteiro(
            indicadores.get(
                "tendencias_subindo",
            )
        )
    )

    total_odds = _normalizar_inteiro(
        indicadores.get(
            "total_odds",
            surebet.get(
                "odds_analisadas",
            ),
        )
    )

    odds_em_alerta = (
        _normalizar_inteiro(
            indicadores.get(
                "odds_em_alerta",
            )
        )
    )

    if probabilidade >= 80:
        explicacoes.append(
            "O modelo encontrou forte semelhança "
            "com oportunidades históricas "
            "classificadas como sobreviventes."
        )

    elif probabilidade < 45:
        explicacoes.append(
            "O modelo encontrou baixa semelhança "
            "com oportunidades historicamente "
            "duradouras."
        )

    if lucro >= 5:
        explicacoes.append(
            "A margem de lucro atual está em "
            "nível elevado."
        )

    if opportunity_score >= 85:
        explicacoes.append(
            "O Opportunity Score está em nível "
            "favorável."
        )

    if decision_score >= 80:
        explicacoes.append(
            "O Decision Engine apresenta alta "
            "confiança."
        )

    if prediction_score >= 80:
        explicacoes.append(
            "O Prediction Center heurístico também "
            "apresenta score elevado."
        )

    if (
        total_odds > 0
        and tendências_positivas(
            tendencias_subindo,
            total_odds,
        )
    ):
        explicacoes.append(
            "A maioria das odds analisadas apresenta "
            "tendência positiva."
        )

    if volatilidade == "ALTA":
        explicacoes.append(
            "A alta volatilidade reduz a estabilidade "
            "esperada da oportunidade."
        )

    if odds_em_alerta > 0:
        explicacoes.append(
            f"{odds_em_alerta} odd(s) possui(em) "
            "alerta ativo."
        )

    importancias = _obter_importancias(
        metadata,
    )

    if importancias:
        principais = [
            _normalizar_texto(
                item.get(
                    "feature",
                ),
                "",
            )
            for item in importancias[:3]
        ]

        principais = [
            item
            for item in principais
            if item
        ]

        if principais:
            explicacoes.append(
                "Principais variáveis do modelo: "
                + ", ".join(
                    principais,
                )
                + "."
            )

    if not explicacoes:
        explicacoes.append(
            "A previsão foi calculada a partir do "
            "modelo treinado e do esquema atual "
            "de features."
        )

    if not sobrevive:
        explicacoes.append(
            "A classificação final do modelo indica "
            "risco de encerramento da oportunidade."
        )

    return explicacoes


def tendências_positivas(
    tendencias_subindo: int,
    total_odds: int,
) -> bool:
    """
    Verifica se a maioria das odds está subindo.
    """

    if total_odds <= 0:
        return False

    return (
        tendencias_subindo
        / total_odds
    ) >= 0.5


def _obter_model_version(
    metadata: dict[str, Any],
) -> str:
    """
    Obtém a versão do treinamento.
    """

    resultado = _carregar_training_result(
        metadata,
    )

    return _normalizar_texto(
        resultado.get(
            "treinado_em",
        ),
        "SEM_VERSAO",
    )


def _obter_model_type(
    metadata: dict[str, Any],
    modelo: Any,
) -> str:
    """
    Obtém o tipo do modelo.
    """

    resultado = _carregar_training_result(
        metadata,
    )

    return _normalizar_texto(
        resultado.get(
            "model_type",
        ),
        modelo.__class__.__name__,
    )


@dataclass(slots=True)
class PredictionResult:
    """
    Resultado estruturado da inferência.
    """

    status: str
    predictor_version: str

    model_available: bool
    model_type: str
    model_version: str

    sobrevive: bool | None
    probabilidade_sobrevivencia: float
    probabilidade_desaparecimento: float

    confianca: str
    acao_recomendada: str

    explicacoes: list[str]

    quantidade_features: int
    schema_version: str

    aviso: str

    def to_dict(
        self,
    ) -> dict[str, Any]:
        """
        Converte o resultado em dicionário.
        """

        return asdict(
            self,
        )


def gerar_resultado_sem_modelo(
    motivo: str,
) -> PredictionResult:
    """
    Retorna uma resposta segura quando ainda não
    existe um modelo treinado.
    """

    return PredictionResult(
        status="MODELO_INDISPONIVEL",
        predictor_version=(
            PREDICTOR_VERSION
        ),
        model_available=False,
        model_type="SEM_MODELO",
        model_version="SEM_VERSAO",
        sobrevive=None,
        probabilidade_sobrevivencia=0.0,
        probabilidade_desaparecimento=0.0,
        confianca="SEM_DADOS",
        acao_recomendada="AGUARDAR",
        explicacoes=[
            motivo,
        ],
        quantidade_features=0,
        schema_version="SEM_SCHEMA",
        aviso=(
            "Ainda não existe um modelo treinado "
            "disponível. A API continuará operando "
            "sem previsão de Machine Learning."
        ),
    )


def verificar_modelo_disponivel(
    *,
    model_path: Path | str = (
        DEFAULT_MODEL_PATH
    ),
    schema_path: Path | str = (
        DEFAULT_SCHEMA_PATH
    ),
    metadata_path: Path | str = (
        DEFAULT_METADATA_PATH
    ),
) -> bool:
    """
    Verifica se todos os artefatos necessários
    estão disponíveis.
    """

    return all(
        Path(caminho).exists()
        for caminho in (
            model_path,
            schema_path,
            metadata_path,
        )
    )


def prever_surebet(
    surebet: dict[str, Any],
    *,
    model_path: Path | str = (
        DEFAULT_MODEL_PATH
    ),
    schema_path: Path | str = (
        DEFAULT_SCHEMA_PATH
    ),
    metadata_path: Path | str = (
        DEFAULT_METADATA_PATH
    ),
    falhar_sem_modelo: bool = False,
) -> dict[str, Any]:
    """
    Executa a previsão de Machine Learning para
    uma surebet enriquecida.

    Quando o modelo ainda não existe, retorna uma
    resposta segura e não interrompe a API.
    """

    if not isinstance(
        surebet,
        dict,
    ):
        raise TypeError(
            "A surebet deve ser um dicionário.",
        )

    artefatos_disponiveis = (
        verificar_modelo_disponivel(
            model_path=model_path,
            schema_path=schema_path,
            metadata_path=metadata_path,
        )
    )

    if not artefatos_disponiveis:
        mensagem = (
            "Os artefatos do modelo ainda não "
            "foram gerados."
        )

        if falhar_sem_modelo:
            raise FileNotFoundError(
                mensagem,
            )

        return gerar_resultado_sem_modelo(
            mensagem,
        ).to_dict()

    try:
        modelo = carregar_modelo(
            model_path,
        )

        schema = carregar_feature_schema(
            schema_path,
        )

        metadata = carregar_metadata(
            metadata_path,
        )

        features_brutas = (
            _criar_features_para_inferencia(
                surebet,
            )
        )

        features_transformadas = (
            transformar_features(
                features_brutas,
                schema,
            )
        )

        matriz = _criar_matriz(
            features_transformadas,
            schema,
        )

        previsao_bruta = modelo.predict(
            matriz,
        )

        if len(
            previsao_bruta,
        ) == 0:
            raise RuntimeError(
                "O modelo não retornou uma "
                "classificação."
            )

        sobrevive = _normalizar_booleano(
            previsao_bruta[0],
        )

        probabilidade = (
            _obter_probabilidade_positiva(
                modelo,
                matriz,
                sobrevive,
            )
        )

        probabilidade_desaparecimento = round(
            100
            - probabilidade,
            2,
        )

        confianca = (
            _classificar_confianca(
                probabilidade,
            )
        )

        acao = _obter_acao_recomendada(
            sobrevive=sobrevive,
            probabilidade=probabilidade,
        )

        explicacoes = _gerar_explicacoes(
            surebet=surebet,
            probabilidade=probabilidade,
            sobrevive=sobrevive,
            metadata=metadata,
        )

        resultado = PredictionResult(
            status="OK",
            predictor_version=(
                PREDICTOR_VERSION
            ),
            model_available=True,
            model_type=_obter_model_type(
                metadata,
                modelo,
            ),
            model_version=_obter_model_version(
                metadata,
            ),
            sobrevive=sobrevive,
            probabilidade_sobrevivencia=(
                probabilidade
            ),
            probabilidade_desaparecimento=(
                probabilidade_desaparecimento
            ),
            confianca=confianca,
            acao_recomendada=acao,
            explicacoes=explicacoes,
            quantidade_features=len(
                schema.colunas_finais,
            ),
            schema_version=(
                schema.version
            ),
            aviso=(
                "Previsão produzida por modelo "
                "estatístico treinado com dados "
                "históricos. Não representa garantia "
                "de permanência, lucro ou resultado."
            ),
        )

        return resultado.to_dict()

    except Exception as erro:
        if falhar_sem_modelo:
            raise

        return PredictionResult(
            status="ERRO_INFERENCIA",
            predictor_version=(
                PREDICTOR_VERSION
            ),
            model_available=True,
            model_type="DESCONHECIDO",
            model_version="DESCONHECIDA",
            sobrevive=None,
            probabilidade_sobrevivencia=0.0,
            probabilidade_desaparecimento=0.0,
            confianca="SEM_DADOS",
            acao_recomendada="AGUARDAR",
            explicacoes=[
                (
                    "Não foi possível executar a "
                    f"previsão: {erro}"
                ),
            ],
            quantidade_features=0,
            schema_version="DESCONHECIDA",
            aviso=(
                "A inferência falhou, mas o restante "
                "da API pode continuar operando."
            ),
        ).to_dict()


def obter_status_predictor(
    *,
    model_path: Path | str = (
        DEFAULT_MODEL_PATH
    ),
    schema_path: Path | str = (
        DEFAULT_SCHEMA_PATH
    ),
    metadata_path: Path | str = (
        DEFAULT_METADATA_PATH
    ),
) -> dict[str, Any]:
    """
    Retorna o estado atual dos artefatos de ML.
    """

    modelo_existe = Path(
        model_path,
    ).exists()

    schema_existe = Path(
        schema_path,
    ).exists()

    metadata_existe = Path(
        metadata_path,
    ).exists()

    resultado: dict[str, Any] = {
        "predictor_version": (
            PREDICTOR_VERSION
        ),
        "disponivel": (
            modelo_existe
            and schema_existe
            and metadata_existe
        ),
        "artefatos": {
            "modelo": {
                "existe": modelo_existe,
                "caminho": str(
                    model_path,
                ),
            },
            "schema": {
                "existe": schema_existe,
                "caminho": str(
                    schema_path,
                ),
            },
            "metadata": {
                "existe": metadata_existe,
                "caminho": str(
                    metadata_path,
                ),
            },
        },
    }

    if metadata_existe:
        try:
            metadata = carregar_metadata(
                metadata_path,
            )

            resultado[
                "training_result"
            ] = _carregar_training_result(
                metadata,
            )
        except Exception as erro:
            resultado[
                "metadata_error"
            ] = str(erro)

    return resultado


def exportar_status_predictor(
    destino: Path | str,
) -> Path:
    """
    Exporta o estado atual do predictor para JSON.
    """

    caminho = Path(
        destino,
    )

    caminho.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    caminho.write_text(
        json.dumps(
            obter_status_predictor(),
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    return caminho