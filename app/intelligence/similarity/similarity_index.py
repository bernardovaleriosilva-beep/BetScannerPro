from __future__ import annotations

import json
import logging
import os
import threading
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.intelligence.similarity.feature_vector import (
    FEATURE_NAMES,
    FEATURE_VECTOR_VERSION,
    construir_feature_vector,
    validar_vetor,
)
from app.ml.feature_store import FEATURE_STORE_PATH


LOGGER = logging.getLogger(__name__)

SIMILARITY_INDEX_VERSION = "2.0.0"

SIMILARITY_INDEX_LOCK = threading.RLock()

DEFAULT_SIMILARITY_INDEX_PATH = Path(
    os.getenv(
        "ML_SIMILARITY_INDEX_PATH",
        "data/ml/similarity_index.json",
    )
)


@dataclass(slots=True)
class SimilarityIndexItem:
    """
    Representa uma amostra histórica pronta para
    comparação por similaridade.
    """

    index: int

    surebet_id: Any
    jogo_id: Any

    mercado: str
    esporte: str
    campeonato: str

    feature_vector_version: str
    feature_names: list[str]
    vector: list[float]

    sobreviveu: bool | None
    resultado_observado: str | None

    tempo_vida_real_minutos: float | None
    lucro_percentual: float | None
    lucro_final_percentual: float | None

    registrado_em: Any
    metadata: dict[str, Any]

    def to_dict(
        self,
    ) -> dict[str, Any]:
        """
        Converte o item para dicionário.
        """

        return asdict(
            self,
        )


@dataclass(slots=True)
class SimilarityIndexResult:
    """
    Resultado do carregamento do índice.
    """

    version: str
    status: str

    feature_vector_version: str
    feature_count: int

    source_path: str

    total_lines_read: int
    total_valid_records: int
    total_invalid_records: int
    total_incompatible_records: int

    created_at: str

    items: list[dict[str, Any]]
    errors: list[dict[str, Any]]

    def to_dict(
        self,
    ) -> dict[str, Any]:
        """
        Converte o resultado para dicionário.
        """

        return asdict(
            self,
        )


def _agora_iso() -> str:
    """
    Retorna o momento atual em UTC.
    """

    return datetime.now(
        timezone.utc,
    ).isoformat()


def _normalizar_texto(
    valor: Any,
    padrao: str = "SEM_DADOS",
) -> str:
    """
    Normaliza um valor textual.
    """

    texto = str(
        valor or "",
    ).strip()

    return texto or padrao


def _normalizar_numero_opcional(
    valor: Any,
) -> float | None:
    """
    Converte um valor para float ou retorna None.
    """

    if valor is None:
        return None

    try:
        numero = float(
            valor,
        )
    except (
        TypeError,
        ValueError,
    ):
        return None

    if numero != numero:
        return None

    if numero in {
        float("inf"),
        float("-inf"),
    }:
        return None

    return numero


def _normalizar_booleano_opcional(
    valor: Any,
) -> bool | None:
    """
    Converte diferentes representações para bool.
    """

    if valor is None:
        return None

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

        if texto in {
            "1",
            "true",
            "sim",
            "yes",
            "sobreviveu",
            "ativo",
            "ativa",
        }:
            return True

        if texto in {
            "0",
            "false",
            "nao",
            "não",
            "no",
            "desapareceu",
            "inativo",
            "inativa",
        }:
            return False

        return None

    if isinstance(
        valor,
        (
            int,
            float,
        ),
    ):
        return bool(
            valor,
        )

    return None


def _normalizar_objeto(
    valor: Any,
) -> dict[str, Any]:
    """
    Retorna apenas dicionários válidos.
    """

    if isinstance(
        valor,
        dict,
    ):
        return valor

    return {}


def _obter_metadata_registro(
    registro: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém metadados existentes no registro.
    """

    metadata = _normalizar_objeto(
        registro.get(
            "metadata",
        )
    )

    if metadata:
        return metadata

    feature_vector = _normalizar_objeto(
        registro.get(
            "feature_vector",
        )
    )

    return _normalizar_objeto(
        feature_vector.get(
            "metadata",
        )
    )


def _obter_valor(
    registro: dict[str, Any],
    metadata: dict[str, Any],
    *chaves: str,
) -> Any:
    """
    Procura um valor primeiro no registro e depois
    nos metadados.
    """

    for chave in chaves:
        if (
            chave in registro
            and registro.get(
                chave,
            )
            is not None
        ):
            return registro.get(
                chave,
            )

        if (
            chave in metadata
            and metadata.get(
                chave,
            )
            is not None
        ):
            return metadata.get(
                chave,
            )

    return None


def _registro_possui_vetor_pronto(
    registro: dict[str, Any],
) -> bool:
    """
    Verifica se o registro já contém vetor pronto.
    """

    vetor = registro.get(
        "vector",
    )

    if isinstance(
        vetor,
        list,
    ):
        return True

    feature_vector = _normalizar_objeto(
        registro.get(
            "feature_vector",
        )
    )

    return isinstance(
        feature_vector.get(
            "vector",
        ),
        list,
    )


def _obter_vetor_existente(
    registro: dict[str, Any],
) -> tuple[
    list[float] | None,
    str | None,
    list[str] | None,
]:
    """
    Obtém vetor, versão e nomes das features quando
    já estiverem persistidos.
    """

    vetor = registro.get(
        "vector",
    )

    versao = registro.get(
        "feature_vector_version",
        registro.get(
            "version",
        ),
    )

    nomes = registro.get(
        "feature_names",
    )

    if not isinstance(
        vetor,
        list,
    ):
        feature_vector = _normalizar_objeto(
            registro.get(
                "feature_vector",
            )
        )

        vetor = feature_vector.get(
            "vector",
        )

        versao = feature_vector.get(
            "version",
            versao,
        )

        nomes = feature_vector.get(
            "feature_names",
            nomes,
        )

    if not isinstance(
        vetor,
        list,
    ):
        return (
            None,
            None,
            None,
        )

    nomes_validos = (
        [
            str(
                nome,
            )
            for nome in nomes
        ]
        if isinstance(
            nomes,
            list,
        )
        else None
    )

    return (
        vetor,
        (
            str(
                versao,
            )
            if versao is not None
            else None
        ),
        nomes_validos,
    )


def _vetor_compativel(
    vetor: list[Any],
    versao: str | None,
    feature_names: list[str] | None,
) -> tuple[
    bool,
    list[str],
]:
    """
    Valida compatibilidade com o schema atual.
    """

    erros: list[str] = []

    validacao = validar_vetor(
        vetor,
    )

    if not validacao.get(
        "valido",
        False,
    ):
        erros.extend(
            validacao.get(
                "erros",
                [],
            )
        )

    if len(
        vetor,
    ) != len(
        FEATURE_NAMES,
    ):
        erros.append(
            "Quantidade de features incompatível "
            "com o schema atual."
        )

    if (
        versao is not None
        and versao
        != FEATURE_VECTOR_VERSION
    ):
        erros.append(
            "Versão do Feature Vector incompatível."
        )

    if (
        feature_names is not None
        and feature_names
        != list(
            FEATURE_NAMES,
        )
    ):
        erros.append(
            "Ordem ou nomes das features incompatíveis."
        )

    return (
        not erros,
        erros,
    )


def _construir_vetor_registro(
    registro: dict[str, Any],
) -> tuple[
    list[float],
    dict[str, Any],
]:
    """
    Constrói ou reaproveita o vetor de um registro.
    """

    if _registro_possui_vetor_pronto(
        registro,
    ):
        (
            vetor_existente,
            versao,
            nomes,
        ) = _obter_vetor_existente(
            registro,
        )

        if vetor_existente is None:
            raise ValueError(
                "O registro informa possuir vetor, "
                "mas o vetor não pôde ser carregado."
            )

        compatível, erros = _vetor_compativel(
            vetor_existente,
            versao,
            nomes,
        )

        if not compatível:
            raise ValueError(
                "Vetor incompatível: "
                + "; ".join(
                    erros,
                )
            )

        metadata = _obter_metadata_registro(
            registro,
        )

        return (
            [
                float(
                    valor,
                )
                for valor in vetor_existente
            ],
            metadata,
        )

    resultado = construir_feature_vector(
        registro,
    )

    return (
        resultado.vector,
        resultado.metadata,
    )


def _criar_item_indice(
    registro: dict[str, Any],
    *,
    indice: int,
) -> SimilarityIndexItem:
    """
    Converte um registro histórico em item do índice.
    """

    vetor, metadata_vector = (
        _construir_vetor_registro(
            registro,
        )
    )

    metadata_registro = (
        _obter_metadata_registro(
            registro,
        )
    )

    metadata = {
        **metadata_registro,
        **metadata_vector,
    }

    surebet_id = _obter_valor(
        registro,
        metadata,
        "surebet_id",
        "id",
    )

    jogo_id = _obter_valor(
        registro,
        metadata,
        "jogo_id",
    )

    mercado = _normalizar_texto(
        _obter_valor(
            registro,
            metadata,
            "mercado",
        )
    )

    esporte = _normalizar_texto(
        _obter_valor(
            registro,
            metadata,
            "esporte",
        )
    )

    campeonato = _normalizar_texto(
        _obter_valor(
            registro,
            metadata,
            "campeonato",
        )
    )

    sobreviveu = (
        _normalizar_booleano_opcional(
            _obter_valor(
                registro,
                metadata,
                "sobreviveu",
            )
        )
    )

    resultado_observado = (
        _obter_valor(
            registro,
            metadata,
            "resultado_observado",
        )
    )

    tempo_vida = _normalizar_numero_opcional(
        _obter_valor(
            registro,
            metadata,
            "tempo_vida_real_minutos",
        )
    )

    lucro_percentual = (
        _normalizar_numero_opcional(
            _obter_valor(
                registro,
                metadata,
                "lucro_percentual",
            )
        )
    )

    lucro_final = _normalizar_numero_opcional(
        _obter_valor(
            registro,
            metadata,
            "lucro_final_percentual",
        )
    )

    registrado_em = _obter_valor(
        registro,
        metadata,
        "registrado_em",
    )

    metadata_final = {
        **metadata,
        "surebet_id": surebet_id,
        "jogo_id": jogo_id,
        "mercado": mercado,
        "esporte": esporte,
        "campeonato": campeonato,
        "sobreviveu": sobreviveu,
        "resultado_observado": (
            resultado_observado
        ),
        "tempo_vida_real_minutos": (
            tempo_vida
        ),
        "lucro_percentual": (
            lucro_percentual
        ),
        "lucro_final_percentual": (
            lucro_final
        ),
        "registrado_em": registrado_em,
    }

    return SimilarityIndexItem(
        index=indice,
        surebet_id=surebet_id,
        jogo_id=jogo_id,
        mercado=mercado,
        esporte=esporte,
        campeonato=campeonato,
        feature_vector_version=(
            FEATURE_VECTOR_VERSION
        ),
        feature_names=list(
            FEATURE_NAMES,
        ),
        vector=vetor,
        sobreviveu=sobreviveu,
        resultado_observado=(
            str(
                resultado_observado,
            )
            if resultado_observado
            is not None
            else None
        ),
        tempo_vida_real_minutos=(
            tempo_vida
        ),
        lucro_percentual=(
            lucro_percentual
        ),
        lucro_final_percentual=(
            lucro_final
        ),
        registrado_em=registrado_em,
        metadata=metadata_final,
    )


def carregar_feature_store(
    *,
    caminho: Path | str = FEATURE_STORE_PATH,
    limite: int | None = None,
) -> SimilarityIndexResult:
    """
    Lê o Feature Store e constrói os itens válidos
    do índice de similaridade.

    Linhas inválidas ou vetores incompatíveis são
    ignorados e registrados na lista de erros.
    """

    origem = Path(
        caminho,
    )

    if not origem.exists():
        return SimilarityIndexResult(
            version=SIMILARITY_INDEX_VERSION,
            status="ARQUIVO_NAO_ENCONTRADO",
            feature_vector_version=(
                FEATURE_VECTOR_VERSION
            ),
            feature_count=len(
                FEATURE_NAMES,
            ),
            source_path=str(
                origem,
            ),
            total_lines_read=0,
            total_valid_records=0,
            total_invalid_records=0,
            total_incompatible_records=0,
            created_at=_agora_iso(),
            items=[],
            errors=[],
        )

    itens: list[
        dict[str, Any]
    ] = []

    erros: list[
        dict[str, Any]
    ] = []

    total_lidas = 0
    total_invalidas = 0
    total_incompativeis = 0

    limite_processamento = (
        max(
            0,
            int(
                limite,
            ),
        )
        if limite is not None
        else None
    )

    with origem.open(
        "r",
        encoding="utf-8",
    ) as arquivo:
        for numero_linha, linha in enumerate(
            arquivo,
            start=1,
        ):
            if (
                limite_processamento
                is not None
                and total_lidas
                >= limite_processamento
            ):
                break

            conteudo = linha.strip()

            if not conteudo:
                continue

            total_lidas += 1

            try:
                registro = json.loads(
                    conteudo,
                )
            except json.JSONDecodeError as erro:
                total_invalidas += 1

                erros.append(
                    {
                        "linha": numero_linha,
                        "tipo": "JSON_INVALIDO",
                        "erro": str(
                            erro,
                        ),
                    }
                )

                continue

            if not isinstance(
                registro,
                dict,
            ):
                total_invalidas += 1

                erros.append(
                    {
                        "linha": numero_linha,
                        "tipo": (
                            "REGISTRO_INVALIDO"
                        ),
                        "erro": (
                            "O conteúdo não é um "
                            "objeto JSON."
                        ),
                    }
                )

                continue

            try:
                item = _criar_item_indice(
                    registro,
                    indice=len(
                        itens,
                    ),
                )

                itens.append(
                    item.to_dict(),
                )

            except ValueError as erro:
                total_incompativeis += 1

                erros.append(
                    {
                        "linha": numero_linha,
                        "tipo": (
                            "VETOR_INCOMPATIVEL"
                        ),
                        "erro": str(
                            erro,
                        ),
                    }
                )

            except Exception as erro:
                total_invalidas += 1

                erros.append(
                    {
                        "linha": numero_linha,
                        "tipo": (
                            "ERRO_PROCESSAMENTO"
                        ),
                        "erro": str(
                            erro,
                        ),
                    }
                )

                LOGGER.exception(
                    "Erro ao processar linha %s "
                    "do Feature Store.",
                    numero_linha,
                )

    status = (
        "OK"
        if itens
        else "SEM_REGISTROS_VALIDOS"
    )

    return SimilarityIndexResult(
        version=SIMILARITY_INDEX_VERSION,
        status=status,
        feature_vector_version=(
            FEATURE_VECTOR_VERSION
        ),
        feature_count=len(
            FEATURE_NAMES,
        ),
        source_path=str(
            origem,
        ),
        total_lines_read=total_lidas,
        total_valid_records=len(
            itens,
        ),
        total_invalid_records=(
            total_invalidas
        ),
        total_incompatible_records=(
            total_incompativeis
        ),
        created_at=_agora_iso(),
        items=itens,
        errors=erros,
    )


def salvar_indice(
    indice: SimilarityIndexResult
    | dict[str, Any],
    *,
    caminho: Path | str = (
        DEFAULT_SIMILARITY_INDEX_PATH
    ),
) -> Path:
    """
    Salva o índice de forma atômica.
    """

    destino = Path(
        caminho,
    )

    destino.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    dados = (
        indice.to_dict()
        if isinstance(
            indice,
            SimilarityIndexResult,
        )
        else indice
    )

    temporario = destino.with_suffix(
        destino.suffix + ".tmp",
    )

    temporario.write_text(
        json.dumps(
            dados,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        ),
        encoding="utf-8",
    )

    temporario.replace(
        destino,
    )

    return destino


def carregar_indice_persistido(
    *,
    caminho: Path | str = (
        DEFAULT_SIMILARITY_INDEX_PATH
    ),
) -> dict[str, Any]:
    """
    Carrega um índice previamente persistido.
    """

    origem = Path(
        caminho,
    )

    if not origem.exists():
        return {
            "status": "ARQUIVO_NAO_ENCONTRADO",
            "items": [],
            "errors": [],
        }

    try:
        dados = json.loads(
            origem.read_text(
                encoding="utf-8",
            )
        )
    except (
        OSError,
        json.JSONDecodeError,
    ) as erro:
        return {
            "status": "ERRO",
            "items": [],
            "errors": [
                {
                    "tipo": (
                        "ERRO_CARREGAMENTO"
                    ),
                    "erro": str(
                        erro,
                    ),
                }
            ],
        }

    if not isinstance(
        dados,
        dict,
    ):
        return {
            "status": "FORMATO_INVALIDO",
            "items": [],
            "errors": [],
        }

    return dados


def reconstruir_indice(
    *,
    caminho_feature_store: Path | str = (
        FEATURE_STORE_PATH
    ),
    caminho_indice: Path | str = (
        DEFAULT_SIMILARITY_INDEX_PATH
    ),
    limite: int | None = None,
) -> dict[str, Any]:
    """
    Reconstrói e persiste o índice completo.
    """

    with SIMILARITY_INDEX_LOCK:
        resultado = carregar_feature_store(
            caminho=caminho_feature_store,
            limite=limite,
        )

        destino = salvar_indice(
            resultado,
            caminho=caminho_indice,
        )

    return {
        **resultado.to_dict(),
        "index_path": str(
            destino,
        ),
    }


def obter_status_similarity_index(
    *,
    caminho_feature_store: Path | str = (
        FEATURE_STORE_PATH
    ),
    caminho_indice: Path | str = (
        DEFAULT_SIMILARITY_INDEX_PATH
    ),
) -> dict[str, Any]:
    """
    Retorna o estado atual do Similarity Index.
    """

    feature_store = Path(
        caminho_feature_store,
    )

    indice = Path(
        caminho_indice,
    )

    indice_persistido = (
        carregar_indice_persistido(
            caminho=indice,
        )
        if indice.exists()
        else {}
    )

    items = indice_persistido.get(
        "items",
        [],
    )

    if not isinstance(
        items,
        list,
    ):
        items = []

    return {
        "similarity_index_version": (
            SIMILARITY_INDEX_VERSION
        ),
        "feature_vector_version": (
            FEATURE_VECTOR_VERSION
        ),
        "feature_count": len(
            FEATURE_NAMES,
        ),
        "feature_store_exists": (
            feature_store.exists()
        ),
        "index_exists": indice.exists(),
        "feature_store_path": str(
            feature_store,
        ),
        "index_path": str(
            indice,
        ),
        "indexed_records": len(
            items,
        ),
        "last_index_status": (
            indice_persistido.get(
                "status",
            )
        ),
        "created_at": (
            indice_persistido.get(
                "created_at",
            )
        ),
    }


class SimilarityIndex:
    """
    Interface orientada a objetos para carregamento
    e persistência do índice.
    """

    version = SIMILARITY_INDEX_VERSION

    def __init__(
        self,
        *,
        feature_store_path: Path | str = (
            FEATURE_STORE_PATH
        ),
        index_path: Path | str = (
            DEFAULT_SIMILARITY_INDEX_PATH
        ),
    ) -> None:
        self.feature_store_path = Path(
            feature_store_path,
        )

        self.index_path = Path(
            index_path,
        )

        self._data: dict[str, Any] | None = None

    @property
    def items(
        self,
    ) -> list[dict[str, Any]]:
        """
        Retorna os itens atualmente carregados.
        """

        if not isinstance(
            self._data,
            dict,
        ):
            return []

        items = self._data.get(
            "items",
            [],
        )

        if not isinstance(
            items,
            list,
        ):
            return []

        return [
            item
            for item in items
            if isinstance(
                item,
                dict,
            )
        ]

    def build(
        self,
        *,
        limit: int | None = None,
        persist: bool = True,
    ) -> dict[str, Any]:
        """
        Reconstrói o índice a partir do Feature Store.
        """

        with SIMILARITY_INDEX_LOCK:
            resultado = carregar_feature_store(
                caminho=self.feature_store_path,
                limite=limit,
            )

            dados = resultado.to_dict()

            if persist:
                salvar_indice(
                    resultado,
                    caminho=self.index_path,
                )

            self._data = dados

        return dados

    def load(
        self,
    ) -> dict[str, Any]:
        """
        Carrega o índice persistido.
        """

        with SIMILARITY_INDEX_LOCK:
            self._data = (
                carregar_indice_persistido(
                    caminho=self.index_path,
                )
            )

        return self._data

    def ensure_loaded(
        self,
    ) -> dict[str, Any]:
        """
        Carrega ou constrói o índice quando necessário.
        """

        if isinstance(
            self._data,
            dict,
        ):
            return self._data

        if self.index_path.exists():
            return self.load()

        return self.build(
            persist=True,
        )

    def status(
        self,
    ) -> dict[str, Any]:
        """
        Retorna o status do índice.
        """

        return obter_status_similarity_index(
            caminho_feature_store=(
                self.feature_store_path
            ),
            caminho_indice=(
                self.index_path
            ),
        )

from app.intelligence.similarity.distance import (
    METRIC_COMBINED,
    SUPPORTED_METRICS,
    comparar_vetores,
)
from app.intelligence.similarity.ranking import (
    RankingResult,
    construir_ranking,
)


def _normalizar_metrica(
    valor: Any,
) -> str:
    """
    Normaliza e valida a métrica de comparação.
    """

    metrica = _normalizar_texto(
        valor,
        METRIC_COMBINED,
    ).upper()

    if metrica not in SUPPORTED_METRICS:
        raise ValueError(
            "Métrica de similaridade inválida. "
            "Opções disponíveis: "
            + ", ".join(
                SUPPORTED_METRICS,
            )
            + "."
        )

    return metrica


def _normalizar_filtro_textual(
    valor: Any,
) -> str | None:
    """
    Normaliza filtros opcionais.

    None e strings vazias significam que o filtro
    não deve ser aplicado.
    """

    if valor is None:
        return None

    texto = str(
        valor,
    ).strip()

    if not texto:
        return None

    return texto.casefold()


def _valores_textuais_iguais(
    valor_a: Any,
    valor_b: Any,
) -> bool:
    """
    Compara textos sem diferenciar maiúsculas,
    minúsculas ou espaços externos.
    """

    return (
        str(
            valor_a or "",
        )
        .strip()
        .casefold()
        ==
        str(
            valor_b or "",
        )
        .strip()
        .casefold()
    )


def _obter_items_indice(
    indice: SimilarityIndexResult
    | dict[str, Any]
    | SimilarityIndex
    | None,
    *,
    reconstruir_se_necessario: bool = True,
    caminho_feature_store: Path | str = (
        FEATURE_STORE_PATH
    ),
    caminho_indice: Path | str = (
        DEFAULT_SIMILARITY_INDEX_PATH
    ),
) -> list[dict[str, Any]]:
    """
    Obtém os itens históricos de diferentes formas
    de índice aceitas pela API pública.
    """

    if isinstance(
        indice,
        SimilarityIndexResult,
    ):
        return [
            item
            for item in indice.items
            if isinstance(
                item,
                dict,
            )
        ]

    if isinstance(
        indice,
        SimilarityIndex,
    ):
        indice.ensure_loaded()

        return indice.items

    if isinstance(
        indice,
        dict,
    ):
        items = indice.get(
            "items",
            [],
        )

        return [
            item
            for item in items
            if isinstance(
                item,
                dict,
            )
        ]

    caminho_indice_objeto = Path(
        caminho_indice,
    )

    if caminho_indice_objeto.exists():
        dados = carregar_indice_persistido(
            caminho=caminho_indice_objeto,
        )

        items = dados.get(
            "items",
            [],
        )

        if isinstance(
            items,
            list,
        ):
            itens_validos = [
                item
                for item in items
                if isinstance(
                    item,
                    dict,
                )
            ]

            if itens_validos:
                return itens_validos

    if not reconstruir_se_necessario:
        return []

    resultado = carregar_feature_store(
        caminho=caminho_feature_store,
    )

    return [
        item
        for item in resultado.items
        if isinstance(
            item,
            dict,
        )
    ]


def _item_compativel_com_filtros(
    item: dict[str, Any],
    *,
    mercado: str | None,
    esporte: str | None,
    campeonato: str | None,
    apenas_rotulados: bool,
) -> bool:
    """
    Verifica se um item histórico atende aos
    filtros solicitados.
    """

    filtro_mercado = (
        _normalizar_filtro_textual(
            mercado,
        )
    )

    filtro_esporte = (
        _normalizar_filtro_textual(
            esporte,
        )
    )

    filtro_campeonato = (
        _normalizar_filtro_textual(
            campeonato,
        )
    )

    if (
        filtro_mercado is not None
        and not _valores_textuais_iguais(
            item.get(
                "mercado",
            ),
            filtro_mercado,
        )
    ):
        return False

    if (
        filtro_esporte is not None
        and not _valores_textuais_iguais(
            item.get(
                "esporte",
            ),
            filtro_esporte,
        )
    ):
        return False

    if (
        filtro_campeonato is not None
        and not _valores_textuais_iguais(
            item.get(
                "campeonato",
            ),
            filtro_campeonato,
        )
    ):
        return False

    if (
        apenas_rotulados
        and item.get(
            "sobreviveu",
        )
        is None
    ):
        return False

    return True


def _representa_mesma_amostra(
    item: dict[str, Any],
    *,
    surebet_id: Any,
    jogo_id: Any,
    mercado: Any,
    registrado_em: Any,
) -> bool:
    """
    Verifica se o item histórico representa a
    própria amostra consultada.
    """

    item_surebet_id = item.get(
        "surebet_id",
    )

    if (
        surebet_id is not None
        and item_surebet_id is not None
        and str(
            surebet_id,
        )
        == str(
            item_surebet_id,
        )
    ):
        item_registrado_em = item.get(
            "registrado_em",
        )

        if (
            registrado_em is not None
            and item_registrado_em is not None
        ):
            return (
                str(
                    registrado_em,
                )
                == str(
                    item_registrado_em,
                )
            )

        return True

    item_jogo_id = item.get(
        "jogo_id",
    )

    item_mercado = item.get(
        "mercado",
    )

    if (
        jogo_id is not None
        and item_jogo_id is not None
        and str(
            jogo_id,
        )
        == str(
            item_jogo_id,
        )
        and mercado is not None
        and _valores_textuais_iguais(
            mercado,
            item_mercado,
        )
        and registrado_em is not None
        and str(
            registrado_em,
        )
        == str(
            item.get(
                "registrado_em",
            ),
        )
    ):
        return True

    return False


def _preparar_candidato_comparado(
    *,
    item: dict[str, Any],
    comparacao: dict[str, Any],
) -> dict[str, Any]:
    """
    Monta a estrutura esperada pelo ranking.
    """

    metadata = _normalizar_objeto(
        item.get(
            "metadata",
        )
    )

    metadata_completa = {
        **metadata,
        "surebet_id": item.get(
            "surebet_id",
        ),
        "jogo_id": item.get(
            "jogo_id",
        ),
        "mercado": item.get(
            "mercado",
        ),
        "esporte": item.get(
            "esporte",
        ),
        "campeonato": item.get(
            "campeonato",
        ),
        "sobreviveu": item.get(
            "sobreviveu",
        ),
        "resultado_observado": item.get(
            "resultado_observado",
        ),
        "tempo_vida_real_minutos": (
            item.get(
                "tempo_vida_real_minutos",
            )
        ),
        "lucro_percentual": item.get(
            "lucro_percentual",
        ),
        "lucro_final_percentual": (
            item.get(
                "lucro_final_percentual",
            )
        ),
        "registrado_em": item.get(
            "registrado_em",
        ),
    }

    return {
        "index": item.get(
            "index",
        ),
        "candidate_index": item.get(
            "index",
        ),
        "similarity_score": (
            comparacao.get(
                "final_score",
                0.0,
            )
        ),
        "final_score": comparacao.get(
            "final_score",
            0.0,
        ),
        "combined_score": comparacao.get(
            "combined_score",
            0.0,
        ),
        "classification": comparacao.get(
            "classification",
            "SEM_DADOS",
        ),
        "valid": comparacao.get(
            "valid",
            False,
        ),
        "surebet_id": item.get(
            "surebet_id",
        ),
        "jogo_id": item.get(
            "jogo_id",
        ),
        "mercado": item.get(
            "mercado",
        ),
        "esporte": item.get(
            "esporte",
        ),
        "campeonato": item.get(
            "campeonato",
        ),
        "sobreviveu": item.get(
            "sobreviveu",
        ),
        "resultado_observado": item.get(
            "resultado_observado",
        ),
        "tempo_vida_real_minutos": (
            item.get(
                "tempo_vida_real_minutos",
            )
        ),
        "lucro_percentual": item.get(
            "lucro_percentual",
        ),
        "lucro_final_percentual": (
            item.get(
                "lucro_final_percentual",
            )
        ),
        "registrado_em": item.get(
            "registrado_em",
        ),
        "metadata": metadata_completa,
        "comparison": comparacao,
    }


def buscar_similares(
    surebet: dict[str, Any],
    *,
    indice: SimilarityIndexResult
    | dict[str, Any]
    | SimilarityIndex
    | None = None,
    metrica: str = METRIC_COMBINED,
    score_minimo: float = 70.0,
    top_k: int | None = 10,
    filtrar_mesmo_mercado: bool = True,
    filtrar_mesmo_esporte: bool = False,
    filtrar_mesmo_campeonato: bool = False,
    mercado: str | None = None,
    esporte: str | None = None,
    campeonato: str | None = None,
    excluir_propria_amostra: bool = True,
    apenas_rotulados: bool = True,
    remover_repetidos: bool = True,
    caminho_feature_store: Path | str = (
        FEATURE_STORE_PATH
    ),
    caminho_indice: Path | str = (
        DEFAULT_SIMILARITY_INDEX_PATH
    ),
    reconstruir_se_necessario: bool = True,
) -> dict[str, Any]:
    """
    Busca casos históricos semelhantes à surebet.

    Fluxo:

    1. Constrói o vetor da surebet atual.
    2. Carrega os itens históricos.
    3. Aplica os filtros.
    4. Exclui a própria amostra.
    5. Compara os vetores.
    6. Constrói o ranking.
    7. Retorna estatísticas históricas.
    """

    if not isinstance(
        surebet,
        dict,
    ):
        raise TypeError(
            "A surebet deve ser um dicionário.",
        )

    metrica_normalizada = (
        _normalizar_metrica(
            metrica,
        )
    )

    feature_vector_atual = (
        construir_feature_vector(
            surebet,
        )
    )

    vetor_atual = (
        feature_vector_atual.vector
    )

    metadata_atual = (
        feature_vector_atual.metadata
    )

    surebet_id_atual = (
        metadata_atual.get(
            "surebet_id",
        )
    )

    jogo_id_atual = (
        metadata_atual.get(
            "jogo_id",
        )
    )

    mercado_atual = (
        mercado
        if mercado is not None
        else metadata_atual.get(
            "mercado",
        )
    )

    esporte_atual = (
        esporte
        if esporte is not None
        else metadata_atual.get(
            "esporte",
        )
    )

    campeonato_atual = (
        campeonato
        if campeonato is not None
        else metadata_atual.get(
            "campeonato",
        )
    )

    registrado_em_atual = (
        metadata_atual.get(
            "registrado_em",
        )
    )

    filtro_mercado = (
        mercado_atual
        if filtrar_mesmo_mercado
        else mercado
    )

    filtro_esporte = (
        esporte_atual
        if filtrar_mesmo_esporte
        else esporte
    )

    filtro_campeonato = (
        campeonato_atual
        if filtrar_mesmo_campeonato
        else campeonato
    )

    itens_indice = _obter_items_indice(
        indice,
        reconstruir_se_necessario=(
            reconstruir_se_necessario
        ),
        caminho_feature_store=(
            caminho_feature_store
        ),
        caminho_indice=(
            caminho_indice
        ),
    )

    candidatos_filtrados: list[
        dict[str, Any]
    ] = []

    descartados_filtro = 0
    descartados_mesma_amostra = 0
    descartados_vetor = 0
    erros_comparacao = 0

    for item in itens_indice:
        if not _item_compativel_com_filtros(
            item,
            mercado=filtro_mercado,
            esporte=filtro_esporte,
            campeonato=filtro_campeonato,
            apenas_rotulados=(
                apenas_rotulados
            ),
        ):
            descartados_filtro += 1
            continue

        if (
            excluir_propria_amostra
            and _representa_mesma_amostra(
                item,
                surebet_id=(
                    surebet_id_atual
                ),
                jogo_id=jogo_id_atual,
                mercado=mercado_atual,
                registrado_em=(
                    registrado_em_atual
                ),
            )
        ):
            descartados_mesma_amostra += 1
            continue

        vetor_candidato = item.get(
            "vector",
        )

        if not isinstance(
            vetor_candidato,
            list,
        ):
            descartados_vetor += 1
            continue

        comparacao_resultado = (
            comparar_vetores(
                vetor_atual,
                vetor_candidato,
                metrica=(
                    metrica_normalizada
                ),
                exigir_intervalo_normalizado=True,
            )
        )

        comparacao = (
            comparacao_resultado.to_dict()
        )

        if not comparacao.get(
            "valid",
            False,
        ):
            erros_comparacao += 1
            continue

        candidatos_filtrados.append(
            _preparar_candidato_comparado(
                item=item,
                comparacao=comparacao,
            )
        )

    ranking = construir_ranking(
        candidatos_filtrados,
        score_minimo=score_minimo,
        top_k=top_k,
        remover_repetidos=(
            remover_repetidos
        ),
    )

    return {
        "version": (
            SIMILARITY_INDEX_VERSION
        ),
        "status": ranking.status,
        "metric": metrica_normalizada,
        "feature_vector_version": (
            FEATURE_VECTOR_VERSION
        ),
        "feature_count": len(
            FEATURE_NAMES,
        ),
        "query": {
            "metadata": metadata_atual,
            "vector": vetor_atual,
        },
        "filters": {
            "mercado": filtro_mercado,
            "esporte": filtro_esporte,
            "campeonato": (
                filtro_campeonato
            ),
            "same_market": (
                filtrar_mesmo_mercado
            ),
            "same_sport": (
                filtrar_mesmo_esporte
            ),
            "same_championship": (
                filtrar_mesmo_campeonato
            ),
            "only_labeled": (
                apenas_rotulados
            ),
            "exclude_self": (
                excluir_propria_amostra
            ),
            "minimum_score": float(
                score_minimo,
            ),
            "top_k": top_k,
        },
        "processing": {
            "indexed_records": len(
                itens_indice,
            ),
            "compared_records": len(
                candidatos_filtrados,
            ),
            "discarded_by_filters": (
                descartados_filtro
            ),
            "discarded_as_self": (
                descartados_mesma_amostra
            ),
            "discarded_invalid_vector": (
                descartados_vetor
            ),
            "comparison_errors": (
                erros_comparacao
            ),
        },
        "ranking": ranking.to_dict(),
        "statistics": ranking.statistics,
        "matches": ranking.items,
    }


def buscar_similares_seguro(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Executa a busca sem interromper o restante do
    sistema caso ocorra uma falha inesperada.
    """

    try:
        return buscar_similares(
            surebet,
            **kwargs,
        )

    except Exception as erro:
        LOGGER.exception(
            "Erro ao buscar casos semelhantes.",
        )

        return {
            "version": (
                SIMILARITY_INDEX_VERSION
            ),
            "status": "ERRO",
            "metric": kwargs.get(
                "metrica",
                METRIC_COMBINED,
            ),
            "feature_vector_version": (
                FEATURE_VECTOR_VERSION
            ),
            "feature_count": len(
                FEATURE_NAMES,
            ),
            "ranking": {
                "status": "SEM_RESULTADOS",
                "items": [],
                "statistics": {},
            },
            "statistics": {},
            "matches": [],
            "erro": str(
                erro,
            ),
            "mensagem": (
                "A busca por similaridade falhou, "
                "mas o restante do sistema pode "
                "continuar funcionando."
            ),
        }


def obter_melhor_caso_semelhante(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any] | None:
    """
    Retorna somente o caso mais semelhante.
    """

    resultado = buscar_similares(
        surebet,
        top_k=1,
        **kwargs,
    )

    matches = resultado.get(
        "matches",
        [],
    )

    if not isinstance(
        matches,
        list,
    ) or not matches:
        return None

    primeiro = matches[0]

    return (
        primeiro
        if isinstance(
            primeiro,
            dict,
        )
        else None
    )


def _similarity_index_search(
    self: SimilarityIndex,
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Método de busca associado à classe já existente.
    """

    self.ensure_loaded()

    return buscar_similares(
        surebet,
        indice=self,
        caminho_feature_store=(
            self.feature_store_path
        ),
        caminho_indice=self.index_path,
        reconstruir_se_necessario=False,
        **kwargs,
    )


def _similarity_index_safe_search(
    self: SimilarityIndex,
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Versão segura da busca associada à classe.
    """

    try:
        return _similarity_index_search(
            self,
            surebet,
            **kwargs,
        )

    except Exception as erro:
        LOGGER.exception(
            "Erro na busca do SimilarityIndex.",
        )

        return {
            "version": (
                SIMILARITY_INDEX_VERSION
            ),
            "status": "ERRO",
            "matches": [],
            "statistics": {},
            "erro": str(
                erro,
            ),
        }


SimilarityIndex.search = _similarity_index_search
SimilarityIndex.safe_search = (
    _similarity_index_safe_search
)