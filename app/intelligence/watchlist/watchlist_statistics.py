from __future__ import annotations

from collections import Counter
from copy import deepcopy
from statistics import mean
from typing import Any

from app.intelligence.watchlist.watchlist_storage import (
    WatchlistStorage,
    obter_watchlist_storage,
)

WATCHLIST_STATISTICS_VERSION = "1.0.0"


class WatchlistStatistics:
    """
    Responsável por gerar estatísticas e indicadores da Watchlist.
    """

    version = WATCHLIST_STATISTICS_VERSION

    def __init__(
        self,
        storage: WatchlistStorage | None = None,
    ) -> None:

        self.storage = (
            storage
            if storage is not None
            else obter_watchlist_storage()
        )

    @staticmethod
    def _safe_mean(
        valores: list[float],
    ) -> float:

        if not valores:
            return 0.0

        return round(
            mean(valores),
            4,
        )

    @staticmethod
    def _safe_max(
        valores: list[float],
    ) -> float:

        if not valores:
            return 0.0

        return round(
            max(valores),
            4,
        )

    @staticmethod
    def _safe_min(
        valores: list[float],
    ) -> float:

        if not valores:
            return 0.0

        return round(
            min(valores),
            4,
        )

    def gerar(
        self,
    ) -> dict[str, Any]:

        snapshot = self.storage.snapshot()

        itens = snapshot.get(
            "items",
            [],
        )

        total = len(
            itens,
        )

        ativos = [
            item
            for item in itens
            if item.get(
                "active",
                False,
            )
        ]

        inativos = [
            item
            for item in itens
            if not item.get(
                "active",
                False,
            )
        ]

        near_scores = [
            float(
                item.get(
                    "near_score",
                    0.0,
                )
            )
            for item in itens
        ]

        distancias = [
            float(
                item.get(
                    "distancia_surebet",
                    0.0,
                )
            )
            for item in itens
        ]

        lucros = [
            float(
                item.get(
                    "lucro_teorico_percentual",
                    0.0,
                )
            )
            for item in itens
        ]

        probabilidades = [
            float(
                item.get(
                    "soma_probabilidades",
                    0.0,
                )
            )
            for item in itens
        ]

        classificacoes = Counter(
            item.get(
                "classification",
                "SEM_DADOS",
            )
            for item in itens
        )

        prioridades = Counter(
            item.get(
                "priority",
                "SEM_DADOS",
            )
            for item in itens
        )

        monitoradas = sum(
            1
            for item in itens
            if item.get(
                "classification"
            )
            in (
                "QUASE_PRONTA",
                "MUITO_PROXIMA",
                "PROXIMA",
                "OBSERVAR",
            )
        )

        surebets = sum(
            1
            for item in itens
            if item.get(
                "classification"
            )
            == "SUREBET"
        )

        taxa_conversao = 0.0

        if monitoradas > 0:

            taxa_conversao = round(
                (
                    surebets
                    / monitoradas
                )
                * 100,
                2,
            )

        ranking = sorted(
            deepcopy(
                itens,
            ),
            key=lambda item: (
                item.get(
                    "near_score",
                    0.0,
                ),
                -item.get(
                    "distancia_surebet",
                    0.0,
                ),
            ),
            reverse=True,
        )

        top10 = ranking[:10]

        return {
            "engine": "WATCHLIST_STATISTICS",
            "version": self.version,
            "summary": {
                "total_items": total,
                "active_items": len(
                    ativos,
                ),
                "inactive_items": len(
                    inativos,
                ),
                "monitored_items": monitoradas,
                "surebets": surebets,
                "conversion_rate_percent": (
                    taxa_conversao
                ),
            },
            "near_score": {
                "average": self._safe_mean(
                    near_scores,
                ),
                "highest": self._safe_max(
                    near_scores,
                ),
                "lowest": self._safe_min(
                    near_scores,
                ),
            },
            "distance": {
                "average": self._safe_mean(
                    distancias,
                ),
                "minimum": self._safe_min(
                    distancias,
                ),
                "maximum": self._safe_max(
                    distancias,
                ),
            },
            "expected_profit": {
                "average": self._safe_mean(
                    lucros,
                ),
                "highest": self._safe_max(
                    lucros,
                ),
                "lowest": self._safe_min(
                    lucros,
                ),
            },
            "probability_sum": {
                "average": self._safe_mean(
                    probabilidades,
                ),
                "highest": self._safe_max(
                    probabilidades,
                ),
                "lowest": self._safe_min(
                    probabilidades,
                ),
            },
            "classification_distribution": dict(
                classificacoes,
            ),
            "priority_distribution": dict(
                prioridades,
            ),
            "top_opportunities": top10,
                        "generated_from": {
            "storage_version": snapshot.get(
            "version",
            ),
                "generated_at": snapshot.get(
                    "generated_at",
                ),
            },
        }

    def gerar_resumo(
        self,
    ) -> dict[str, Any]:
        """
        Retorna apenas o resumo principal.
        """

        resultado = self.gerar()

        return {
            "engine": resultado.get(
                "engine",
            ),
            "version": resultado.get(
                "version",
            ),
            "summary": resultado.get(
                "summary",
                {},
            ),
            "near_score": resultado.get(
                "near_score",
                {},
            ),
            "distance": resultado.get(
                "distance",
                {},
            ),
        }

    def melhores_oportunidades(
        self,
        *,
        limit: int = 10,
        apenas_ativas: bool = True,
    ) -> list[dict[str, Any]]:
        """
        Retorna as melhores oportunidades ordenadas
        por Near Score e menor distância.
        """

        snapshot = self.storage.snapshot()

        itens = snapshot.get(
            "items",
            [],
        )

        if apenas_ativas:
            itens = [
                item
                for item in itens
                if item.get(
                    "active",
                    False,
                )
            ]

        ranking = sorted(
            deepcopy(
                itens,
            ),
            key=lambda item: (
                float(
                    item.get(
                        "near_score",
                        0.0,
                    )
                ),
                -float(
                    item.get(
                        "distancia_surebet",
                        0.0,
                    )
                ),
            ),
            reverse=True,
        )

        quantidade = max(
            0,
            int(
                limit,
            ),
        )

        return ranking[
            :quantidade
        ]

    def distribuicao_classificacao(
        self,
    ) -> dict[str, int]:
        """
        Retorna a distribuição por classificação.
        """

        snapshot = self.storage.snapshot()

        itens = snapshot.get(
            "items",
            [],
        )

        contagem = Counter(
            item.get(
                "classification",
                "SEM_DADOS",
            )
            for item in itens
        )

        return dict(
            contagem,
        )

    def distribuicao_prioridade(
        self,
    ) -> dict[str, int]:
        """
        Retorna a distribuição por prioridade.
        """

        snapshot = self.storage.snapshot()

        itens = snapshot.get(
            "items",
            [],
        )

        contagem = Counter(
            item.get(
                "priority",
                "SEM_DADOS",
            )
            for item in itens
        )

        return dict(
            contagem,
        )

    def contar_eventos(
        self,
    ) -> dict[str, int]:
        """
        Conta os eventos registrados no histórico.
        """

        snapshot = self.storage.snapshot()

        itens = snapshot.get(
            "items",
            [],
        )

        eventos: Counter[str] = Counter()

        for item in itens:
            for evento in item.get(
                "history",
                [],
            ):
                nome = evento.get(
                    "event",
                    "SEM_DADOS",
                )

                eventos[
                    nome
                ] += 1

        return dict(
            eventos,
        )

    def contar_melhorias(
        self,
    ) -> dict[str, int]:
        """
        Conta melhorias, pioras e conversões
        registradas no histórico.
        """

        eventos = self.contar_eventos()

        melhorias = 0
        pioras = 0
        conversoes = 0

        for nome, quantidade in eventos.items():
            nome_normalizado = str(
                nome,
            ).upper()

            if nome_normalizado in {
                "SCORE_MELHOROU",
                "CLASSIFICACAO_MELHOROU",
                "PRIORIDADE_SUBIU",
                "OPORTUNIDADE_MELHOROU",
            }:
                melhorias += quantidade

            if nome_normalizado in {
                "SCORE_PIOROU",
                "CLASSIFICACAO_PIOROU",
                "PRIORIDADE_CAIU",
                "OPORTUNIDADE_PIOROU",
            }:
                pioras += quantidade

            if nome_normalizado in {
                "VIROU_SUREBET",
                "CONVERTIDA_EM_SUREBET",
                "SUREBET_DETECTADA",
            }:
                conversoes += quantidade

        return {
            "improvements": melhorias,
            "degradations": pioras,
            "conversions": conversoes,
        }

    def estatisticas_historico(
        self,
    ) -> dict[str, Any]:
        """
        Consolida estatísticas relacionadas ao
        histórico dos itens.
        """

        snapshot = self.storage.snapshot()

        itens = snapshot.get(
            "items",
            [],
        )

        total_eventos = sum(
            len(
                item.get(
                    "history",
                    [],
                )
            )
            for item in itens
        )

        eventos_por_item = [
            len(
                item.get(
                    "history",
                    [],
                )
            )
            for item in itens
        ]

        return {
            "total_events": total_eventos,
            "average_events_per_item": (
                self._safe_mean(
                    [
                        float(
                            valor,
                        )
                        for valor in eventos_por_item
                    ]
                )
            ),
            "highest_events_in_item": (
                max(
                    eventos_por_item,
                )
                if eventos_por_item
                else 0
            ),
            "event_distribution": (
                self.contar_eventos()
            ),
            "evolution": (
                self.contar_melhorias()
            ),
        }


_WATCHLIST_STATISTICS = WatchlistStatistics()


def obter_watchlist_statistics(
) -> WatchlistStatistics:
    """
    Retorna a instância global.
    """

    return _WATCHLIST_STATISTICS


def gerar_estatisticas_watchlist(
) -> dict[str, Any]:
    """
    Gera as estatísticas completas da Watchlist.
    """

    return _WATCHLIST_STATISTICS.gerar()


def gerar_resumo_watchlist(
) -> dict[str, Any]:
    """
    Retorna o resumo principal da Watchlist.
    """

    return _WATCHLIST_STATISTICS.gerar_resumo()


def obter_melhores_watchlist(
    *,
    limit: int = 10,
    apenas_ativas: bool = True,
) -> list[dict[str, Any]]:
    """
    Retorna as melhores oportunidades.
    """

    return (
        _WATCHLIST_STATISTICS
        .melhores_oportunidades(
            limit=limit,
            apenas_ativas=apenas_ativas,
        )
    )


def obter_distribuicao_classificacao_watchlist(
) -> dict[str, int]:
    """
    Retorna a distribuição por classificação.
    """

    return (
        _WATCHLIST_STATISTICS
        .distribuicao_classificacao()
    )


def obter_distribuicao_prioridade_watchlist(
) -> dict[str, int]:
    """
    Retorna a distribuição por prioridade.
    """

    return (
        _WATCHLIST_STATISTICS
        .distribuicao_prioridade()
    )


def obter_estatisticas_historico_watchlist(
) -> dict[str, Any]:
    """
    Retorna estatísticas do histórico.
    """

    return (
        _WATCHLIST_STATISTICS
        .estatisticas_historico()
    )