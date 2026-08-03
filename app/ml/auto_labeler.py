from __future__ import annotations

import json
import logging
import math
import os
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.ml.feature_store import (
    FEATURE_STORE_PATH,
)
from app.models.surebet import Surebet


LOGGER = logging.getLogger(__name__)

AUTO_LABELER_VERSION = "1.0.0"

AUTO_LABELER_LOCK = threading.Lock()

DEFAULT_SURVIVAL_WINDOW_MINUTES = float(
    os.getenv(
        "ML_SURVIVAL_WINDOW_MINUTES",
        "10",
    )
)

DEFAULT_PROFIT_TOLERANCE_PERCENTAGE = float(
    os.getenv(
        "ML_PROFIT_TOLERANCE_PERCENTAGE",
        "0.05",
    )
)


def _agora_utc() -> datetime:
    """
    Retorna o momento atual em UTC.
    """

    return datetime.now(
        timezone.utc,
    )


def _agora_iso() -> str:
    """
    Retorna data e hora atual em formato ISO.
    """

    return _agora_utc().isoformat()


def _normalizar_numero(
    valor: Any,
    padrao: float = 0.0,
) -> float:
    """
    Converte um valor em float finito.
    """

    try:
        numero = float(valor)

        if not math.isfinite(numero):
            return padrao

        return numero
    except (
        TypeError,
        ValueError,
    ):
        return padrao


def _normalizar_inteiro(
    valor: Any,
) -> int | None:
    """
    Converte um valor em inteiro.

    Retorna None quando o valor não for válido.
    """

    try:
        return int(
            float(valor),
        )
    except (
        TypeError,
        ValueError,
    ):
        return None


def _normalizar_booleano(
    valor: Any,
) -> bool:
    """
    Converte representações comuns para booleano.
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


def _normalizar_data(
    valor: Any,
) -> datetime | None:
    """
    Converte datas ISO ou datetime para UTC.
    """

    if isinstance(
        valor,
        datetime,
    ):
        data = valor

    elif isinstance(
        valor,
        str,
    ):
        texto = valor.strip()

        if not texto:
            return None

        try:
            data = datetime.fromisoformat(
                texto.replace(
                    "Z",
                    "+00:00",
                )
            )
        except ValueError:
            return None

    else:
        return None

    if data.tzinfo is None:
        return data.replace(
            tzinfo=timezone.utc,
        )

    return data.astimezone(
        timezone.utc,
    )


def _calcular_diferenca_minutos(
    inicio: datetime,
    fim: datetime,
) -> float:
    """
    Calcula a diferença entre duas datas em minutos.
    """

    segundos = (
        fim - inicio
    ).total_seconds()

    return round(
        max(
            0.0,
            segundos / 60,
        ),
        4,
    )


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


def _amostra_ja_rotulada(
    registro: dict[str, Any],
) -> bool:
    """
    Verifica se a amostra já possui alvo final.
    """

    return (
        registro.get(
            "sobreviveu",
        )
        is not None
        or registro.get(
            "resultado_observado",
        )
        is not None
    )


def _obter_data_registro(
    registro: dict[str, Any],
) -> datetime | None:
    """
    Retorna o momento em que a amostra foi criada.
    """

    return _normalizar_data(
        registro.get(
            "registrado_em",
        )
    )


def _janela_atingida(
    *,
    registrado_em: datetime,
    referencia: datetime,
    janela_minutos: float,
) -> bool:
    """
    Verifica se a amostra já pode ser rotulada.
    """

    idade = _calcular_diferenca_minutos(
        registrado_em,
        referencia,
    )

    return idade >= janela_minutos


def _obter_lucro_atual(
    surebet: Surebet | None,
) -> float | None:
    """
    Obtém o lucro percentual atual da surebet.
    """

    if surebet is None:
        return None

    valor = getattr(
        surebet,
        "lucro_percentual",
        None,
    )

    if valor is None:
        return None

    return _normalizar_numero(
        valor,
    )


def _obter_data_encerramento(
    surebet: Surebet | None,
    *,
    referencia: datetime,
) -> datetime:
    """
    Obtém a melhor aproximação disponível para o
    encerramento da oportunidade.

    Quando não existe uma data confiável, utiliza o
    momento da avaliação.
    """

    if surebet is None:
        return referencia

    atualizada_em = _normalizar_data(
        getattr(
            surebet,
            "atualizada_em",
            None,
        )
    )

    if atualizada_em is not None:
        return min(
            atualizada_em,
            referencia,
        )

    return referencia


def _classificar_variacao_lucro(
    *,
    lucro_inicial: float,
    lucro_final: float | None,
    tolerancia: float,
) -> str:
    """
    Classifica a evolução do lucro observado.
    """

    if lucro_final is None:
        return "SEM_DADOS"

    variacao = (
        lucro_final
        - lucro_inicial
    )

    if variacao > tolerancia:
        return "MELHOROU"

    if variacao < -tolerancia:
        return "PIOROU"

    return "ESTAVEL"


def _definir_resultado_observado(
    *,
    sobreviveu: bool,
    classificacao_lucro: str,
) -> str:
    """
    Gera o rótulo textual final da amostra.
    """

    if not sobreviveu:
        return "DESAPARECEU"

    if classificacao_lucro == "MELHOROU":
        return "SOBREVIVEU_E_MELHOROU"

    if classificacao_lucro == "PIOROU":
        return "SOBREVIVEU_E_PIOROU"

    return "SOBREVIVEU_ESTAVEL"


def _buscar_surebet(
    banco: Session,
    surebet_id: int,
) -> Surebet | None:
    """
    Busca uma surebet pelo identificador.
    """

    return (
        banco.query(Surebet)
        .filter(
            Surebet.id == surebet_id,
        )
        .first()
    )


def _ler_feature_store(
    caminho: Path,
) -> tuple[
    list[dict[str, Any]],
    int,
]:
    """
    Lê o Feature Store.

    Retorna os registros válidos e a quantidade
    de linhas inválidas encontradas.
    """

    if not caminho.exists():
        return (
            [],
            0,
        )

    registros: list[
        dict[str, Any]
    ] = []

    linhas_invalidas = 0

    with caminho.open(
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
                linhas_invalidas += 1
                continue

            if not isinstance(
                registro,
                dict,
            ):
                linhas_invalidas += 1
                continue

            registros.append(
                registro,
            )

    return (
        registros,
        linhas_invalidas,
    )


def _salvar_feature_store_atomico(
    registros: list[dict[str, Any]],
    caminho: Path,
) -> None:
    """
    Reescreve o Feature Store de forma atômica.
    """

    _garantir_diretorio(
        caminho,
    )

    temporario = caminho.with_suffix(
        caminho.suffix + ".tmp",
    )

    with temporario.open(
        "w",
        encoding="utf-8",
    ) as arquivo:
        for registro in registros:
            arquivo.write(
                json.dumps(
                    registro,
                    ensure_ascii=False,
                    separators=(
                        ",",
                        ":",
                    ),
                )
            )

            arquivo.write(
                "\n",
            )

    temporario.replace(
        caminho,
    )


@dataclass(slots=True)
class LabelResult:
    """
    Resultado da rotulagem de uma amostra.
    """

    rotulada: bool
    motivo: str

    surebet_id: int | None

    sobreviveu: bool | None
    resultado_observado: str | None

    tempo_vida_real_minutos: float | None
    lucro_final_percentual: float | None

    classificacao_lucro: str | None

    def to_dict(
        self,
    ) -> dict[str, Any]:
        """
        Converte o resultado em dicionário.
        """

        return {
            "rotulada": self.rotulada,
            "motivo": self.motivo,
            "surebet_id": self.surebet_id,
            "sobreviveu": self.sobreviveu,
            "resultado_observado": (
                self.resultado_observado
            ),
            "tempo_vida_real_minutos": (
                self.tempo_vida_real_minutos
            ),
            "lucro_final_percentual": (
                self.lucro_final_percentual
            ),
            "classificacao_lucro": (
                self.classificacao_lucro
            ),
        }


def rotular_registro(
    banco: Session,
    registro: dict[str, Any],
    *,
    referencia: datetime | None = None,
    janela_sobrevivencia_minutos: float = (
        DEFAULT_SURVIVAL_WINDOW_MINUTES
    ),
    tolerancia_lucro_percentual: float = (
        DEFAULT_PROFIT_TOLERANCE_PERCENTAGE
    ),
) -> tuple[
    dict[str, Any],
    LabelResult,
]:
    """
    Avalia uma amostra individual.

    A regra desta primeira versão é:

    - somente rotular após a janela configurada;
    - se a surebet continuar ativa, sobreviveu=True;
    - se estiver inativa ou não existir, sobreviveu=False;
    - comparar lucro inicial e lucro final;
    - registrar a versão da regra utilizada.
    """

    if not isinstance(
        registro,
        dict,
    ):
        raise TypeError(
            "O registro deve ser um dicionário.",
        )

    surebet_id = _normalizar_inteiro(
        registro.get(
            "surebet_id",
        )
    )

    if _amostra_ja_rotulada(
        registro,
    ):
        return (
            registro,
            LabelResult(
                rotulada=False,
                motivo="AMOSTRA_JA_ROTULADA",
                surebet_id=surebet_id,
                sobreviveu=registro.get(
                    "sobreviveu",
                ),
                resultado_observado=(
                    registro.get(
                        "resultado_observado",
                    )
                ),
                tempo_vida_real_minutos=(
                    registro.get(
                        "tempo_vida_real_minutos",
                    )
                ),
                lucro_final_percentual=(
                    registro.get(
                        "lucro_final_percentual",
                    )
                ),
                classificacao_lucro=(
                    registro.get(
                        "classificacao_lucro",
                    )
                ),
            ),
        )

    registrado_em = _obter_data_registro(
        registro,
    )

    if registrado_em is None:
        return (
            registro,
            LabelResult(
                rotulada=False,
                motivo="DATA_REGISTRO_INVALIDA",
                surebet_id=surebet_id,
                sobreviveu=None,
                resultado_observado=None,
                tempo_vida_real_minutos=None,
                lucro_final_percentual=None,
                classificacao_lucro=None,
            ),
        )

    agora = (
        referencia.astimezone(
            timezone.utc,
        )
        if referencia is not None
        and referencia.tzinfo is not None
        else (
            referencia.replace(
                tzinfo=timezone.utc,
            )
            if referencia is not None
            else _agora_utc()
        )
    )

    janela = max(
        1.0,
        _normalizar_numero(
            janela_sobrevivencia_minutos,
            DEFAULT_SURVIVAL_WINDOW_MINUTES,
        ),
    )

    if not _janela_atingida(
        registrado_em=registrado_em,
        referencia=agora,
        janela_minutos=janela,
    ):
        return (
            registro,
            LabelResult(
                rotulada=False,
                motivo="JANELA_AINDA_NAO_ATINGIDA",
                surebet_id=surebet_id,
                sobreviveu=None,
                resultado_observado=None,
                tempo_vida_real_minutos=None,
                lucro_final_percentual=None,
                classificacao_lucro=None,
            ),
        )

    surebet = (
        _buscar_surebet(
            banco,
            surebet_id,
        )
        if surebet_id is not None
        else None
    )

    ativa = (
        bool(
            getattr(
                surebet,
                "ativa",
                False,
            )
        )
        if surebet is not None
        else False
    )

    sobreviveu = ativa

    lucro_inicial = _normalizar_numero(
        registro.get(
            "lucro_percentual",
        )
    )

    lucro_final = _obter_lucro_atual(
        surebet,
    )

    tolerancia = max(
        0.0,
        _normalizar_numero(
            tolerancia_lucro_percentual,
            DEFAULT_PROFIT_TOLERANCE_PERCENTAGE,
        ),
    )

    classificacao_lucro = (
        _classificar_variacao_lucro(
            lucro_inicial=lucro_inicial,
            lucro_final=lucro_final,
            tolerancia=tolerancia,
        )
    )

    if sobreviveu:
        fim_vida = agora
    else:
        fim_vida = _obter_data_encerramento(
            surebet,
            referencia=agora,
        )

        if fim_vida < registrado_em:
            fim_vida = agora

    tempo_vida = (
        _calcular_diferenca_minutos(
            registrado_em,
            fim_vida,
        )
    )

    resultado_observado = (
        _definir_resultado_observado(
            sobreviveu=sobreviveu,
            classificacao_lucro=(
                classificacao_lucro
            ),
        )
    )

    atualizado = {
        **registro,
        "resultado_observado": (
            resultado_observado
        ),
        "sobreviveu": sobreviveu,
        "tempo_vida_real_minutos": (
            tempo_vida
        ),
        "lucro_final_percentual": (
            lucro_final
        ),
        "classificacao_lucro": (
            classificacao_lucro
        ),
        "rotulado_em": agora.isoformat(),
        "auto_labeler_version": (
            AUTO_LABELER_VERSION
        ),
        "janela_sobrevivencia_minutos": (
            janela
        ),
        "tolerancia_lucro_percentual": (
            tolerancia
        ),
    }

    return (
        atualizado,
        LabelResult(
            rotulada=True,
            motivo="ROTULADA_COM_SUCESSO",
            surebet_id=surebet_id,
            sobreviveu=sobreviveu,
            resultado_observado=(
                resultado_observado
            ),
            tempo_vida_real_minutos=(
                tempo_vida
            ),
            lucro_final_percentual=(
                lucro_final
            ),
            classificacao_lucro=(
                classificacao_lucro
            ),
        ),
    )


def executar_auto_labeling(
    banco: Session,
    *,
    caminho_feature_store: Path | str = (
        FEATURE_STORE_PATH
    ),
    janela_sobrevivencia_minutos: float = (
        DEFAULT_SURVIVAL_WINDOW_MINUTES
    ),
    tolerancia_lucro_percentual: float = (
        DEFAULT_PROFIT_TOLERANCE_PERCENTAGE
    ),
    limite: int | None = None,
    referencia: datetime | None = None,
) -> dict[str, Any]:
    """
    Processa as amostras pendentes do Feature Store.

    O arquivo somente é reescrito quando pelo menos
    uma amostra recebe um novo rótulo.
    """

    caminho = Path(
        caminho_feature_store,
    )

    with AUTO_LABELER_LOCK:
        (
            registros,
            linhas_invalidas,
        ) = _ler_feature_store(
            caminho,
        )

        if not registros:
            return {
                "status": "SEM_AMOSTRAS",
                "auto_labeler_version": (
                    AUTO_LABELER_VERSION
                ),
                "total_registros": 0,
                "rotuladas": 0,
                "ja_rotuladas": 0,
                "aguardando_janela": 0,
                "sem_data_valida": 0,
                "erros": 0,
                "linhas_invalidas": (
                    linhas_invalidas
                ),
                "resultados": [],
            }

        maximo_processamento = (
            max(
                0,
                int(limite),
            )
            if limite is not None
            else None
        )

        novos_registros: list[
            dict[str, Any]
        ] = []

        resultados: list[
            dict[str, Any]
        ] = []

        rotuladas = 0
        ja_rotuladas = 0
        aguardando_janela = 0
        sem_data_valida = 0
        erros = 0
        processadas = 0

        houve_alteracao = False

        for registro in registros:
            deve_processar = (
                maximo_processamento is None
                or processadas
                < maximo_processamento
            )

            if not deve_processar:
                novos_registros.append(
                    registro,
                )
                continue

            processadas += 1

            try:
                (
                    registro_atualizado,
                    resultado,
                ) = rotular_registro(
                    banco=banco,
                    registro=registro,
                    referencia=referencia,
                    janela_sobrevivencia_minutos=(
                        janela_sobrevivencia_minutos
                    ),
                    tolerancia_lucro_percentual=(
                        tolerancia_lucro_percentual
                    ),
                )

                novos_registros.append(
                    registro_atualizado,
                )

                resultado_dict = (
                    resultado.to_dict()
                )

                resultados.append(
                    resultado_dict,
                )

                if resultado.rotulada:
                    rotuladas += 1
                    houve_alteracao = True

                elif (
                    resultado.motivo
                    == "AMOSTRA_JA_ROTULADA"
                ):
                    ja_rotuladas += 1

                elif (
                    resultado.motivo
                    == "JANELA_AINDA_NAO_ATINGIDA"
                ):
                    aguardando_janela += 1

                elif (
                    resultado.motivo
                    == "DATA_REGISTRO_INVALIDA"
                ):
                    sem_data_valida += 1

            except Exception as erro:
                erros += 1

                novos_registros.append(
                    registro,
                )

                resultados.append(
                    {
                        "rotulada": False,
                        "motivo": "ERRO",
                        "surebet_id": (
                            registro.get(
                                "surebet_id",
                            )
                        ),
                        "erro": str(erro),
                    }
                )

                LOGGER.exception(
                    "Erro ao rotular amostra "
                    "da surebet %s.",
                    registro.get(
                        "surebet_id",
                    ),
                )

        if houve_alteracao:
            _salvar_feature_store_atomico(
                novos_registros,
                caminho,
            )

        return {
            "status": "OK",
            "auto_labeler_version": (
                AUTO_LABELER_VERSION
            ),
            "executado_em": _agora_iso(),
            "janela_sobrevivencia_minutos": (
                janela_sobrevivencia_minutos
            ),
            "total_registros": len(
                registros,
            ),
            "processadas": processadas,
            "rotuladas": rotuladas,
            "ja_rotuladas": ja_rotuladas,
            "aguardando_janela": (
                aguardando_janela
            ),
            "sem_data_valida": (
                sem_data_valida
            ),
            "erros": erros,
            "linhas_invalidas": (
                linhas_invalidas
            ),
            "arquivo_reescrito": (
                houve_alteracao
            ),
            "resultados": resultados,
        }


def executar_auto_labeling_seguro(
    banco: Session,
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Executa a rotulagem sem interromper o scanner
    quando ocorrer uma falha inesperada.
    """

    try:
        return executar_auto_labeling(
            banco=banco,
            **kwargs,
        )

    except Exception as erro:
        LOGGER.exception(
            "Erro durante a execução do "
            "Auto Labeler."
        )

        return {
            "status": "ERRO",
            "auto_labeler_version": (
                AUTO_LABELER_VERSION
            ),
            "rotuladas": 0,
            "erro": str(erro),
            "mensagem": (
                "A rotulagem falhou, mas o scanner "
                "pode continuar operando."
            ),
        }


def obter_status_auto_labeler(
    *,
    caminho_feature_store: Path | str = (
        FEATURE_STORE_PATH
    ),
) -> dict[str, Any]:
    """
    Retorna a situação atual dos rótulos.
    """

    caminho = Path(
        caminho_feature_store,
    )

    with AUTO_LABELER_LOCK:
        (
            registros,
            linhas_invalidas,
        ) = _ler_feature_store(
            caminho,
        )

    rotuladas = sum(
        1
        for registro in registros
        if _amostra_ja_rotulada(
            registro,
        )
    )

    pendentes = (
        len(registros)
        - rotuladas
    )

    sobreviventes = sum(
        1
        for registro in registros
        if registro.get(
            "sobreviveu",
        )
        is True
    )

    desaparecidas = sum(
        1
        for registro in registros
        if registro.get(
            "sobreviveu",
        )
        is False
    )

    return {
        "auto_labeler_version": (
            AUTO_LABELER_VERSION
        ),
        "feature_store_existe": (
            caminho.exists()
        ),
        "caminho_feature_store": str(
            caminho,
        ),
        "janela_padrao_minutos": (
            DEFAULT_SURVIVAL_WINDOW_MINUTES
        ),
        "total_registros": len(
            registros,
        ),
        "rotuladas": rotuladas,
        "pendentes": pendentes,
        "sobreviventes": sobreviventes,
        "desaparecidas": desaparecidas,
        "linhas_invalidas": (
            linhas_invalidas
        ),
    }