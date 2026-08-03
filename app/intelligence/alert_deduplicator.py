from __future__ import annotations

import hashlib
import json
import logging
import math
import threading
import time
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


LOGGER = logging.getLogger(__name__)

ALERT_DEDUPLICATOR_VERSION = "1.0.0"

STATUS_LIBERADO = "LIBERADO"
STATUS_BLOQUEADO = "BLOQUEADO"
STATUS_ERRO = "ERRO"

ALERT_LEVEL_ORDER: dict[str, int] = {
    "SEM_ALERTA": 0,
    "INFORMATIVO": 1,
    "BAIXO": 2,
    "MODERADO": 3,
    "ALTO": 4,
    "CRITICO": 5,
}

PRIORITY_ORDER: dict[str, int] = {
    "SEM_DADOS": 0,
    "BAIXA": 1,
    "NORMAL": 2,
    "ALTA": 3,
    "URGENTE": 4,
    "CRITICA": 5,
}

DECISION_ORDER: dict[str, int] = {
    "SEM_DADOS": 0,
    "DESCARTAR": 1,
    "AGUARDAR": 2,
    "OBSERVAR": 3,
    "ENTRAR_AGORA": 4,
}


def _agora_iso() -> str:
    """
    Retorna o momento atual em UTC.
    """

    return datetime.now(
        timezone.utc,
    ).isoformat()


def _normalizar_numero(
    valor: Any,
    padrao: float = 0.0,
) -> float:
    """
    Converte um valor em float finito.
    """

    try:
        numero = float(
            valor,
        )

        if not math.isfinite(
            numero,
        ):
            return padrao

        return numero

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
    Normaliza valores textuais.
    """

    texto = str(
        valor or "",
    ).strip()

    return texto or padrao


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


def _normalizar_lista(
    valor: Any,
) -> list[Any]:
    """
    Retorna apenas listas válidas.
    """

    if isinstance(
        valor,
        list,
    ):
        return valor

    return []


def _arredondar(
    valor: Any,
    casas: int = 2,
) -> float:
    """
    Normaliza e arredonda um número.
    """

    return round(
        _normalizar_numero(
            valor,
        ),
        casas,
    )


def _limitar(
    valor: Any,
    minimo: float = 0.0,
    maximo: float = 100.0,
) -> float:
    """
    Mantém um valor dentro do intervalo informado.
    """

    numero = _normalizar_numero(
        valor,
    )

    return max(
        minimo,
        min(
            maximo,
            numero,
        ),
    )


@dataclass(slots=True)
class AlertState:
    """
    Estado do último alerta liberado para uma
    oportunidade.
    """

    key: str
    fingerprint: str

    surebet_id: Any
    jogo_id: Any
    mercado: str

    decision: str
    priority: str
    alert_level: str

    alert_score: float

    emitted_at: float
    emitted_at_iso: str

    blocked_count: int = 0
    emitted_count: int = 1

    last_blocked_at: float | None = None
    last_blocked_at_iso: str | None = None

    def to_dict(
        self,
    ) -> dict[str, Any]:
        """
        Converte o estado para dicionário.
        """

        return {
            "key": self.key,
            "fingerprint": self.fingerprint,
            "surebet_id": self.surebet_id,
            "jogo_id": self.jogo_id,
            "mercado": self.mercado,
            "decision": self.decision,
            "priority": self.priority,
            "alert_level": self.alert_level,
            "alert_score": self.alert_score,
            "emitted_at": self.emitted_at,
            "emitted_at_iso": self.emitted_at_iso,
            "blocked_count": self.blocked_count,
            "emitted_count": self.emitted_count,
            "last_blocked_at": self.last_blocked_at,
            "last_blocked_at_iso": (
                self.last_blocked_at_iso
            ),
        }


class AlertDeduplicator:
    """
    Controla deduplicação e anti-spam dos alertas.

    Um novo alerta é liberado quando:

    - não existe histórico para a oportunidade;
    - o cooldown expirou;
    - a decisão melhorou;
    - a prioridade subiu;
    - o nível do alerta subiu;
    - o Alert Score aumentou acima do limite;
    - o fingerprint mudou de forma relevante.
    """

    version = ALERT_DEDUPLICATOR_VERSION

    def __init__(
        self,
        *,
        cooldown_seconds: float = 120.0,
        minimum_score_increase: float = 10.0,
        max_records: int = 10000,
    ) -> None:
        self.cooldown_seconds = max(
            1.0,
            _normalizar_numero(
                cooldown_seconds,
                120.0,
            ),
        )

        self.minimum_score_increase = max(
            0.0,
            _normalizar_numero(
                minimum_score_increase,
                10.0,
            ),
        )

        self.max_records = max(
            1,
            int(
                _normalizar_numero(
                    max_records,
                    10000,
                )
            ),
        )

        self._lock = threading.RLock()

        self._states: dict[
            str,
            AlertState,
        ] = {}

        self._total_checked = 0
        self._total_emitted = 0
        self._total_blocked = 0
        self._total_expired = 0
        self._total_removed = 0
        self._errors = 0

    def _obter_metadata_alerta(
        self,
        alerta: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Obtém os metadados do alerta.
        """

        return _normalizar_objeto(
            alerta.get(
                "metadata",
            )
        )

    def _criar_chave(
        self,
        alerta: dict[str, Any],
    ) -> str:
        """
        Cria a chave lógica da oportunidade.

        A prioridade é:

        1. surebet_id;
        2. jogo_id + mercado;
        3. fingerprint do conteúdo.
        """

        metadata = self._obter_metadata_alerta(
            alerta,
        )

        surebet_id = metadata.get(
            "surebet_id",
            alerta.get(
                "surebet_id",
            ),
        )

        jogo_id = metadata.get(
            "jogo_id",
            alerta.get(
                "jogo_id",
            ),
        )

        mercado = _normalizar_texto(
            metadata.get(
                "mercado",
                alerta.get(
                    "mercado",
                ),
            ),
            "SEM_DADOS",
        ).upper()

        if surebet_id is not None:
            return (
                f"surebet:{surebet_id}:"
                f"mercado:{mercado}"
            )

        if jogo_id is not None:
            return (
                f"jogo:{jogo_id}:"
                f"mercado:{mercado}"
            )

        payload = {
            "title": alerta.get(
                "title",
            ),
            "decision": alerta.get(
                "decision",
            ),
            "priority": alerta.get(
                "priority",
            ),
            "alert_level": alerta.get(
                "alert_level",
            ),
            "message": alerta.get(
                "message",
            ),
        }

        serializado = json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            default=str,
        )

        digest = hashlib.sha256(
            serializado.encode(
                "utf-8",
            )
        ).hexdigest()

        return f"anonimo:{digest}"

    def _criar_fingerprint(
        self,
        alerta: dict[str, Any],
    ) -> str:
        """
        Gera uma assinatura do conteúdo relevante.
        """

        payload = {
            "decision": _normalizar_texto(
                alerta.get(
                    "decision",
                ),
                "SEM_DADOS",
            ).upper(),
            "priority": _normalizar_texto(
                alerta.get(
                    "priority",
                ),
                "SEM_DADOS",
            ).upper(),
            "alert_level": _normalizar_texto(
                alerta.get(
                    "alert_level",
                ),
                "SEM_ALERTA",
            ).upper(),
            "reasons": sorted(
                str(item)
                for item in _normalizar_lista(
                    alerta.get(
                        "reasons",
                    )
                )
            ),
            "critical_reasons": sorted(
                str(item)
                for item in _normalizar_lista(
                    alerta.get(
                        "critical_reasons",
                    )
                )
            ),
        }

        serializado = json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            default=str,
        )

        return hashlib.sha256(
            serializado.encode(
                "utf-8",
            )
        ).hexdigest()

    def _extrair_campos(
        self,
        alerta: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Extrai os campos usados na comparação.
        """

        metadata = self._obter_metadata_alerta(
            alerta,
        )

        return {
            "surebet_id": metadata.get(
                "surebet_id",
                alerta.get(
                    "surebet_id",
                ),
            ),
            "jogo_id": metadata.get(
                "jogo_id",
                alerta.get(
                    "jogo_id",
                ),
            ),
            "mercado": _normalizar_texto(
                metadata.get(
                    "mercado",
                    alerta.get(
                        "mercado",
                    ),
                ),
                "SEM_DADOS",
            ).upper(),
            "decision": _normalizar_texto(
                alerta.get(
                    "decision",
                ),
                "SEM_DADOS",
            ).upper(),
            "priority": _normalizar_texto(
                alerta.get(
                    "priority",
                ),
                "SEM_DADOS",
            ).upper(),
            "alert_level": _normalizar_texto(
                alerta.get(
                    "alert_level",
                ),
                "SEM_ALERTA",
            ).upper(),
            "alert_score": _limitar(
                alerta.get(
                    "alert_score",
                    0.0,
                )
            ),
        }

    def _comparar(
        self,
        *,
        estado: AlertState,
        campos: dict[str, Any],
        fingerprint: str,
        agora: float,
    ) -> dict[str, Any]:
        """
        Decide se o novo alerta deve ser liberado.
        """

        tempo_decorrido = max(
            0.0,
            agora - estado.emitted_at,
        )

        cooldown_expirado = (
            tempo_decorrido
            >= self.cooldown_seconds
        )

        decisao_anterior = (
            DECISION_ORDER.get(
                estado.decision,
                0,
            )
        )

        decisao_atual = (
            DECISION_ORDER.get(
                campos["decision"],
                0,
            )
        )

        prioridade_anterior = (
            PRIORITY_ORDER.get(
                estado.priority,
                0,
            )
        )

        prioridade_atual = (
            PRIORITY_ORDER.get(
                campos["priority"],
                0,
            )
        )

        nivel_anterior = (
            ALERT_LEVEL_ORDER.get(
                estado.alert_level,
                0,
            )
        )

        nivel_atual = (
            ALERT_LEVEL_ORDER.get(
                campos["alert_level"],
                0,
            )
        )

        aumento_score = (
            campos["alert_score"]
            - estado.alert_score
        )

        motivos_liberacao: list[str] = []

        if cooldown_expirado:
            motivos_liberacao.append(
                "COOLDOWN_EXPIRADO"
            )

        if decisao_atual > decisao_anterior:
            motivos_liberacao.append(
                "DECISAO_MELHOROU"
            )

        if prioridade_atual > prioridade_anterior:
            motivos_liberacao.append(
                "PRIORIDADE_SUBIU"
            )

        if nivel_atual > nivel_anterior:
            motivos_liberacao.append(
                "NIVEL_ALERTA_SUBIU"
            )

        if (
            aumento_score
            >= self.minimum_score_increase
        ):
            motivos_liberacao.append(
                "SCORE_AUMENTOU"
            )

        fingerprint_mudou = (
            fingerprint
            != estado.fingerprint
        )

        mudanca_relevante = bool(
            motivos_liberacao
        )

        return {
            "liberar": mudanca_relevante,
            "motivos_liberacao": (
                motivos_liberacao
            ),
            "tempo_decorrido_seconds": (
                tempo_decorrido
            ),
            "cooldown_remaining_seconds": max(
                0.0,
                self.cooldown_seconds
                - tempo_decorrido,
            ),
            "cooldown_expirado": (
                cooldown_expirado
            ),
            "fingerprint_mudou": (
                fingerprint_mudou
            ),
            "aumento_score": (
                aumento_score
            ),
            "decision_previous": (
                estado.decision
            ),
            "decision_current": (
                campos["decision"]
            ),
            "priority_previous": (
                estado.priority
            ),
            "priority_current": (
                campos["priority"]
            ),
            "alert_level_previous": (
                estado.alert_level
            ),
            "alert_level_current": (
                campos["alert_level"]
            ),
            "score_previous": (
                estado.alert_score
            ),
            "score_current": (
                campos["alert_score"]
            ),
        }

    def _limitar_registros(
        self,
    ) -> None:
        """
        Remove os registros mais antigos quando o
        limite for ultrapassado.
        """

        excesso = (
            len(
                self._states,
            )
            - self.max_records
        )

        if excesso <= 0:
            return

        ordenados = sorted(
            self._states.items(),
            key=lambda item: item[
                1
            ].emitted_at,
        )

        for chave, _ in ordenados[
            :excesso
        ]:
            self._states.pop(
                chave,
                None,
            )

            self._total_removed += 1

    def processar(
        self,
        alerta: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Processa um alerta individual.
        """

        if not isinstance(
            alerta,
            dict,
        ):
            raise TypeError(
                "O alerta deve ser um dicionário."
            )

        with self._lock:
            self._total_checked += 1

            if not bool(
                alerta.get(
                    "alert",
                    False,
                )
            ):
                return {
                    "deduplicator": (
                        "ALERT_DEDUPLICATOR"
                    ),
                    "version": self.version,
                    "status": STATUS_BLOQUEADO,
                    "emit": False,
                    "reason": "ALERTA_INATIVO",
                    "alert": deepcopy(
                        alerta,
                    ),
                }

            agora = time.time()
            agora_iso = _agora_iso()

            chave = self._criar_chave(
                alerta,
            )

            fingerprint = (
                self._criar_fingerprint(
                    alerta,
                )
            )

            campos = self._extrair_campos(
                alerta,
            )

            estado_anterior = self._states.get(
                chave,
            )

            if estado_anterior is None:
                novo_estado = AlertState(
                    key=chave,
                    fingerprint=fingerprint,
                    surebet_id=campos[
                        "surebet_id"
                    ],
                    jogo_id=campos[
                        "jogo_id"
                    ],
                    mercado=campos[
                        "mercado"
                    ],
                    decision=campos[
                        "decision"
                    ],
                    priority=campos[
                        "priority"
                    ],
                    alert_level=campos[
                        "alert_level"
                    ],
                    alert_score=campos[
                        "alert_score"
                    ],
                    emitted_at=agora,
                    emitted_at_iso=agora_iso,
                )

                self._states[
                    chave
                ] = novo_estado

                self._total_emitted += 1

                self._limitar_registros()

                return {
                    "deduplicator": (
                        "ALERT_DEDUPLICATOR"
                    ),
                    "version": self.version,
                    "status": STATUS_LIBERADO,
                    "emit": True,
                    "reason": "PRIMEIRO_ALERTA",
                    "release_reasons": [
                        "PRIMEIRO_ALERTA",
                    ],
                    "key": chave,
                    "state": (
                        novo_estado.to_dict()
                    ),
                    "alert": deepcopy(
                        alerta,
                    ),
                }

            comparacao = self._comparar(
                estado=estado_anterior,
                campos=campos,
                fingerprint=fingerprint,
                agora=agora,
            )

            if comparacao["liberar"]:
                estado_anterior.fingerprint = (
                    fingerprint
                )

                estado_anterior.decision = (
                    campos["decision"]
                )

                estado_anterior.priority = (
                    campos["priority"]
                )

                estado_anterior.alert_level = (
                    campos["alert_level"]
                )

                estado_anterior.alert_score = (
                    campos["alert_score"]
                )

                estado_anterior.emitted_at = agora
                estado_anterior.emitted_at_iso = (
                    agora_iso
                )

                estado_anterior.emitted_count += 1

                self._total_emitted += 1

                if comparacao[
                    "cooldown_expirado"
                ]:
                    self._total_expired += 1

                return {
                    "deduplicator": (
                        "ALERT_DEDUPLICATOR"
                    ),
                    "version": self.version,
                    "status": STATUS_LIBERADO,
                    "emit": True,
                    "reason": (
                        "MUDANCA_RELEVANTE"
                    ),
                    "release_reasons": (
                        comparacao[
                            "motivos_liberacao"
                        ]
                    ),
                    "key": chave,
                    "comparison": comparacao,
                    "state": (
                        estado_anterior.to_dict()
                    ),
                    "alert": deepcopy(
                        alerta,
                    ),
                }

            estado_anterior.blocked_count += 1

            estado_anterior.last_blocked_at = (
                agora
            )

            estado_anterior.last_blocked_at_iso = (
                agora_iso
            )

            self._total_blocked += 1

            return {
                "deduplicator": (
                    "ALERT_DEDUPLICATOR"
                ),
                "version": self.version,
                "status": STATUS_BLOQUEADO,
                "emit": False,
                "reason": (
                    "ALERTA_DUPLICADO_NO_COOLDOWN"
                ),
                "release_reasons": [],
                "key": chave,
                "comparison": comparacao,
                "state": (
                    estado_anterior.to_dict()
                ),
                "alert": deepcopy(
                    alerta,
                ),
            }

    def processar_lote(
        self,
        alert_result: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Processa os alertas produzidos pelo
        Alert Engine Batch.
        """

        if not isinstance(
            alert_result,
            dict,
        ):
            raise TypeError(
                "alert_result deve ser um dicionário."
            )

        alertas = _normalizar_lista(
            alert_result.get(
                "alerts",
            )
        )

        liberados: list[
            dict[str, Any]
        ] = []

        bloqueados: list[
            dict[str, Any]
        ] = []

        erros: list[
            dict[str, Any]
        ] = []

        for indice, alerta in enumerate(
            alertas,
        ):
            try:
                resultado = self.processar(
                    alerta,
                )

                resultado[
                    "alert_index"
                ] = indice

                if resultado.get(
                    "emit",
                    False,
                ):
                    liberados.append(
                        resultado,
                    )
                else:
                    bloqueados.append(
                        resultado,
                    )

            except Exception as erro:
                self._errors += 1

                LOGGER.exception(
                    "Erro ao deduplicar alerta."
                )

                erros.append(
                    {
                        "alert_index": indice,
                        "status": STATUS_ERRO,
                        "erro": str(
                            erro,
                        ),
                    }
                )

        return {
            "deduplicator": (
                "ALERT_DEDUPLICATOR_BATCH"
            ),
            "version": self.version,
            "status": (
                STATUS_ERRO
                if erros
                and not liberados
                and not bloqueados
                else STATUS_LIBERADO
            ),
            "generated_at": _agora_iso(),
            "total_received": len(
                alertas,
            ),
            "total_emitted": len(
                liberados,
            ),
            "total_blocked": len(
                bloqueados,
            ),
            "total_errors": len(
                erros,
            ),
            "emitted": liberados,
            "blocked": bloqueados,
            "errors": erros,
            "statistics": self.stats(),
        }

    def limpar_expirados(
        self,
        *,
        older_than_seconds: float | None = None,
    ) -> dict[str, Any]:
        """
        Remove registros antigos do estado interno.
        """

        limite_segundos = max(
            self.cooldown_seconds,
            _normalizar_numero(
                older_than_seconds,
                self.cooldown_seconds
                * 10,
            )
            if older_than_seconds
            is not None
            else self.cooldown_seconds
            * 10,
        )

        agora = time.time()

        with self._lock:
            chaves = [
                chave
                for chave, estado
                in self._states.items()
                if (
                    agora
                    - estado.emitted_at
                )
                >= limite_segundos
            ]

            for chave in chaves:
                self._states.pop(
                    chave,
                    None,
                )

                self._total_removed += 1

            return {
                "status": "OK",
                "removed": len(
                    chaves,
                ),
                "remaining": len(
                    self._states,
                ),
                "older_than_seconds": (
                    limite_segundos
                ),
            }

    def limpar(
        self,
    ) -> dict[str, Any]:
        """
        Limpa todos os estados.
        """

        with self._lock:
            quantidade = len(
                self._states,
            )

            self._states.clear()

            return {
                "status": "OK",
                "removed": quantidade,
                "remaining": 0,
            }

    def obter_estado(
        self,
        chave: str,
    ) -> dict[str, Any] | None:
        """
        Retorna um estado específico.
        """

        with self._lock:
            estado = self._states.get(
                chave,
            )

            if estado is None:
                return None

            return deepcopy(
                estado.to_dict()
            )

    def stats(
        self,
    ) -> dict[str, Any]:
        """
        Retorna estatísticas do deduplicador.
        """

        with self._lock:
            total_decisoes = (
                self._total_emitted
                + self._total_blocked
            )

            block_rate = (
                self._total_blocked
                / total_decisoes
                * 100
                if total_decisoes
                else 0.0
            )

            return {
                "version": self.version,
                "records": len(
                    self._states,
                ),
                "total_checked": (
                    self._total_checked
                ),
                "total_emitted": (
                    self._total_emitted
                ),
                "total_blocked": (
                    self._total_blocked
                ),
                "total_expired_releases": (
                    self._total_expired
                ),
                "total_removed": (
                    self._total_removed
                ),
                "errors": self._errors,
                "block_rate_percent": (
                    _arredondar(
                        block_rate,
                    )
                ),
                "cooldown_seconds": (
                    self.cooldown_seconds
                ),
                "minimum_score_increase": (
                    self.minimum_score_increase
                ),
                "max_records": (
                    self.max_records
                ),
            }


_DEDUPLICATOR_INSTANCE = (
    AlertDeduplicator()
)


def obter_alert_deduplicator(
) -> AlertDeduplicator:
    """
    Retorna a instância global.
    """

    return _DEDUPLICATOR_INSTANCE


def processar_alerta_antispam(
    alerta: dict[str, Any],
) -> dict[str, Any]:
    """
    Processa um alerta usando a instância global.
    """

    return (
        _DEDUPLICATOR_INSTANCE
        .processar(
            alerta,
        )
    )


def processar_alertas_antispam(
    alert_result: dict[str, Any],
) -> dict[str, Any]:
    """
    Processa um lote de alertas.
    """

    return (
        _DEDUPLICATOR_INSTANCE
        .processar_lote(
            alert_result,
        )
    )


def obter_status_alert_deduplicator(
) -> dict[str, Any]:
    """
    Retorna as estatísticas atuais.
    """

    return (
        _DEDUPLICATOR_INSTANCE
        .stats()
    )


def limpar_alert_deduplicator(
) -> dict[str, Any]:
    """
    Limpa o estado global.
    """

    return (
        _DEDUPLICATOR_INSTANCE
        .limpar()
    )