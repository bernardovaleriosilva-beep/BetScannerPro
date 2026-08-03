from __future__ import annotations

import logging
import threading
from collections import OrderedDict
from copy import deepcopy
from typing import Any

from app.intelligence.watchlist.watchlist_models import (
    WatchlistItem,
    WatchlistSnapshot,
)


LOGGER = logging.getLogger(__name__)

WATCHLIST_STORAGE_VERSION = "1.0.0"

STATUS_OK = "OK"
STATUS_CRIADO = "CRIADO"
STATUS_ATUALIZADO = "ATUALIZADO"
STATUS_REMOVIDO = "REMOVIDO"
STATUS_NAO_ENCONTRADO = "NAO_ENCONTRADO"
STATUS_ERRO = "ERRO"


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


def _normalizar_numero(
    valor: Any,
    padrao: float = 0.0,
) -> float:
    """
    Converte um valor para float.
    """

    try:
        return float(
            valor,
        )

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
    Converte um valor para inteiro.
    """

    try:
        return int(
            float(
                valor,
            )
        )

    except (
        TypeError,
        ValueError,
    ):
        return padrao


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


def criar_chave_watchlist(
    *,
    jogo_id: Any,
    mercado: Any,
) -> str:
    """
    Cria uma chave única para um jogo e mercado.
    """

    mercado_normalizado = _normalizar_texto(
        mercado,
        "SEM_DADOS",
    ).upper()

    return (
        f"jogo:{jogo_id}:"
        f"mercado:{mercado_normalizado}"
    )


class WatchlistStorage:
    """
    Armazenamento em memória da Watchlist.

    Responsabilidades:

    - adicionar itens;
    - atualizar itens existentes;
    - listar ativos e inativos;
    - desativar e reativar;
    - remover registros;
    - limitar quantidade total;
    - limitar histórico por item;
    - operar com segurança entre threads.
    """

    version = WATCHLIST_STORAGE_VERSION

    def __init__(
        self,
        *,
        max_items: int = 10000,
        max_history_per_item: int = 200,
    ) -> None:
        self.max_items = max(
            1,
            _normalizar_inteiro(
                max_items,
                10000,
            ),
        )

        self.max_history_per_item = max(
            1,
            _normalizar_inteiro(
                max_history_per_item,
                200,
            ),
        )

        self._lock = threading.RLock()

        self._items: OrderedDict[
            str,
            WatchlistItem,
        ] = OrderedDict()

        self._total_created = 0
        self._total_updated = 0
        self._total_removed = 0
        self._total_deactivated = 0
        self._total_reactivated = 0
        self._errors = 0

    def _limitar_historico(
        self,
        item: WatchlistItem,
    ) -> None:
        """
        Limita o histórico de eventos do item.
        """

        excesso = (
            len(
                item.history,
            )
            - self.max_history_per_item
        )

        if excesso > 0:
            del item.history[
                :excesso
            ]

    def _limitar_itens(
        self,
    ) -> None:
        """
        Remove os itens mais antigos quando o limite
        máximo for ultrapassado.
        """

        while (
            len(
                self._items,
            )
            > self.max_items
        ):
            self._items.popitem(
                last=False,
            )

            self._total_removed += 1

    def adicionar(
        self,
        item: WatchlistItem,
    ) -> dict[str, Any]:
        """
        Adiciona um novo item à Watchlist.

        Se a chave já existir, o item será atualizado.
        """

        if not isinstance(
            item,
            WatchlistItem,
        ):
            raise TypeError(
                "item deve ser uma instância de "
                "WatchlistItem."
            )

        with self._lock:
            existente = self._items.get(
                item.key,
            )

            if existente is not None:
                return self.atualizar(
                    item.key,
                    {
                        "jogo_id": item.jogo_id,
                        "surebet_id": item.surebet_id,
                        "mandante": item.mandante,
                        "visitante": item.visitante,
                        "mercado": item.mercado,
                        "classification": (
                            item.classification
                        ),
                        "priority": item.priority,
                        "near_score": (
                            item.near_score
                        ),
                        "soma_probabilidades": (
                            item.soma_probabilidades
                        ),
                        "lucro_teorico_percentual": (
                            item.lucro_teorico_percentual
                        ),
                        "distancia_surebet": (
                            item.distancia_surebet
                        ),
                        "active": item.active,
                        "metadata": item.metadata,
                    },
                    event="ITEM_REINSERIDO",
                )

            item.add_event(
                "ITEM_CRIADO",
            )

            self._limitar_historico(
                item,
            )

            self._items[
                item.key
            ] = item

            self._items.move_to_end(
                item.key,
            )

            self._total_created += 1

            self._limitar_itens()

            return {
                "status": STATUS_CRIADO,
                "created": True,
                "updated": False,
                "key": item.key,
                "item": deepcopy(
                    item.to_dict(),
                ),
            }

    def adicionar_dict(
        self,
        dados: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Cria e adiciona um item a partir de um
        dicionário.
        """

        if not isinstance(
            dados,
            dict,
        ):
            raise TypeError(
                "dados deve ser um dicionário."
            )

        jogo_id = dados.get(
            "jogo_id",
        )

        mercado = _normalizar_texto(
            dados.get(
                "mercado",
            ),
        )

        chave = _normalizar_texto(
            dados.get(
                "key",
            ),
            "",
        )

        if not chave:
            chave = criar_chave_watchlist(
                jogo_id=jogo_id,
                mercado=mercado,
            )

        item = WatchlistItem(
            key=chave,
            jogo_id=jogo_id,
            surebet_id=dados.get(
                "surebet_id",
            ),
            mandante=_normalizar_texto(
                dados.get(
                    "mandante",
                ),
            ),
            visitante=_normalizar_texto(
                dados.get(
                    "visitante",
                ),
            ),
            mercado=mercado,
            classification=_normalizar_texto(
                dados.get(
                    "classification",
                ),
            ).upper(),
            priority=_normalizar_texto(
                dados.get(
                    "priority",
                ),
            ).upper(),
            near_score=_normalizar_numero(
                dados.get(
                    "near_score",
                ),
            ),
            soma_probabilidades=(
                _normalizar_numero(
                    dados.get(
                        "soma_probabilidades",
                    ),
                )
            ),
            lucro_teorico_percentual=(
                _normalizar_numero(
                    dados.get(
                        "lucro_teorico_percentual",
                    ),
                )
            ),
            distancia_surebet=(
                _normalizar_numero(
                    dados.get(
                        "distancia_surebet",
                    ),
                )
            ),
            active=bool(
                dados.get(
                    "active",
                    True,
                )
            ),
            metadata=_normalizar_objeto(
                dados.get(
                    "metadata",
                )
            ),
        )

        return self.adicionar(
            item,
        )

    def atualizar(
        self,
        chave: str,
        dados: dict[str, Any],
        *,
        event: str = "ITEM_ATUALIZADO",
    ) -> dict[str, Any]:
        """
        Atualiza os campos de um item existente.
        """

        if not isinstance(
            dados,
            dict,
        ):
            raise TypeError(
                "dados deve ser um dicionário."
            )

        with self._lock:
            item = self._items.get(
                chave,
            )

            if item is None:
                return {
                    "status": STATUS_NAO_ENCONTRADO,
                    "updated": False,
                    "key": chave,
                    "item": None,
                }

            campos_alterados: dict[
                str,
                dict[str, Any],
            ] = {}

            campos_simples = (
                "jogo_id",
                "surebet_id",
                "mandante",
                "visitante",
                "mercado",
                "classification",
                "priority",
                "near_score",
                "soma_probabilidades",
                "lucro_teorico_percentual",
                "distancia_surebet",
                "active",
            )

            for campo in campos_simples:
                if campo not in dados:
                    continue

                valor_anterior = getattr(
                    item,
                    campo,
                )

                valor_novo = dados[
                    campo
                ]

                if campo in {
                    "mandante",
                    "visitante",
                    "mercado",
                    "classification",
                    "priority",
                }:
                    valor_novo = _normalizar_texto(
                        valor_novo,
                    )

                    if campo in {
                        "classification",
                        "priority",
                    }:
                        valor_novo = valor_novo.upper()

                elif campo in {
                    "near_score",
                    "soma_probabilidades",
                    "lucro_teorico_percentual",
                    "distancia_surebet",
                }:
                    valor_novo = (
                        _normalizar_numero(
                            valor_novo,
                        )
                    )

                elif campo == "active":
                    valor_novo = bool(
                        valor_novo,
                    )

                if valor_anterior != valor_novo:
                    setattr(
                        item,
                        campo,
                        valor_novo,
                    )

                    campos_alterados[
                        campo
                    ] = {
                        "previous": (
                            valor_anterior
                        ),
                        "current": valor_novo,
                    }

            if "metadata" in dados:
                metadata_nova = (
                    _normalizar_objeto(
                        dados.get(
                            "metadata",
                        )
                    )
                )

                if metadata_nova:
                    item.metadata.update(
                        metadata_nova,
                    )

                    campos_alterados[
                        "metadata"
                    ] = {
                        "updated_keys": list(
                            metadata_nova.keys()
                        ),
                    }

            item.touch()

            item.add_event(
                event,
                changed_fields=(
                    campos_alterados
                ),
            )

            self._limitar_historico(
                item,
            )

            self._items.move_to_end(
                chave,
            )

            self._total_updated += 1

            return {
                "status": STATUS_ATUALIZADO,
                "updated": True,
                "key": chave,
                "changed": bool(
                    campos_alterados
                ),
                "changed_fields": (
                    campos_alterados
                ),
                "item": deepcopy(
                    item.to_dict(),
                ),
            }

    def obter(
        self,
        chave: str,
    ) -> dict[str, Any] | None:
        """
        Retorna um item pela chave.
        """

        with self._lock:
            item = self._items.get(
                chave,
            )

            if item is None:
                return None

            return deepcopy(
                item.to_dict(),
            )

    def obter_objeto(
        self,
        chave: str,
    ) -> WatchlistItem | None:
        """
        Retorna uma cópia do objeto WatchlistItem.
        """

        with self._lock:
            item = self._items.get(
                chave,
            )

            if item is None:
                return None

            return deepcopy(
                item,
            )

    def existe(
        self,
        chave: str,
    ) -> bool:
        """
        Verifica se uma chave existe.
        """

        with self._lock:
            return chave in self._items

    def desativar(
        self,
        chave: str,
        *,
        reason: str,
    ) -> dict[str, Any]:
        """
        Desativa um item.
        """

        with self._lock:
            item = self._items.get(
                chave,
            )

            if item is None:
                return {
                    "status": STATUS_NAO_ENCONTRADO,
                    "deactivated": False,
                    "key": chave,
                }

            if not item.active:
                return {
                    "status": STATUS_OK,
                    "deactivated": False,
                    "already_inactive": True,
                    "key": chave,
                    "item": deepcopy(
                        item.to_dict(),
                    ),
                }

            item.deactivate(
                reason,
            )

            self._limitar_historico(
                item,
            )

            self._total_deactivated += 1

            return {
                "status": STATUS_OK,
                "deactivated": True,
                "key": chave,
                "reason": reason,
                "item": deepcopy(
                    item.to_dict(),
                ),
            }

    def reativar(
        self,
        chave: str,
    ) -> dict[str, Any]:
        """
        Reativa um item.
        """

        with self._lock:
            item = self._items.get(
                chave,
            )

            if item is None:
                return {
                    "status": STATUS_NAO_ENCONTRADO,
                    "reactivated": False,
                    "key": chave,
                }

            if item.active:
                return {
                    "status": STATUS_OK,
                    "reactivated": False,
                    "already_active": True,
                    "key": chave,
                    "item": deepcopy(
                        item.to_dict(),
                    ),
                }

            item.activate()

            self._limitar_historico(
                item,
            )

            self._total_reactivated += 1

            return {
                "status": STATUS_OK,
                "reactivated": True,
                "key": chave,
                "item": deepcopy(
                    item.to_dict(),
                ),
            }

    def remover(
        self,
        chave: str,
    ) -> dict[str, Any]:
        """
        Remove definitivamente um item.
        """

        with self._lock:
            item = self._items.pop(
                chave,
                None,
            )

            if item is None:
                return {
                    "status": STATUS_NAO_ENCONTRADO,
                    "removed": False,
                    "key": chave,
                }

            self._total_removed += 1

            return {
                "status": STATUS_REMOVIDO,
                "removed": True,
                "key": chave,
                "item": deepcopy(
                    item.to_dict(),
                ),
            }

    def listar(
        self,
        *,
        apenas_ativos: bool | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Lista itens da Watchlist.

        apenas_ativos:
        - True: somente ativos;
        - False: somente inativos;
        - None: todos.
        """

        with self._lock:
            itens = list(
                reversed(
                    self._items.values()
                )
            )

            if apenas_ativos is not None:
                itens = [
                    item
                    for item in itens
                    if item.active
                    is apenas_ativos
                ]

            if limit is not None:
                quantidade = max(
                    0,
                    _normalizar_inteiro(
                        limit,
                    ),
                )

                itens = itens[
                    :quantidade
                ]

            return [
                deepcopy(
                    item.to_dict(),
                )
                for item in itens
            ]

    def ativos(
        self,
        *,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Retorna somente itens ativos.
        """

        return self.listar(
            apenas_ativos=True,
            limit=limit,
        )

    def inativos(
        self,
        *,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Retorna somente itens inativos.
        """

        return self.listar(
            apenas_ativos=False,
            limit=limit,
        )

    def snapshot(
        self,
    ) -> dict[str, Any]:
        """
        Gera um snapshot completo da Watchlist.
        """

        with self._lock:
            itens = list(
                self._items.values()
            )

            ativos = sum(
                1
                for item in itens
                if item.active
            )

            inativos = (
                len(
                    itens,
                )
                - ativos
            )

            snapshot = WatchlistSnapshot(
                total_items=len(
                    itens,
                ),
                active_items=ativos,
                inactive_items=inativos,
                items=[
                    deepcopy(
                        item,
                    )
                    for item in itens
                ],
            )

            return snapshot.to_dict()

    def limpar(
        self,
    ) -> dict[str, Any]:
        """
        Limpa todos os itens.
        """

        with self._lock:
            quantidade = len(
                self._items,
            )

            self._items.clear()

            self._total_removed += (
                quantidade
            )

            return {
                "status": STATUS_OK,
                "removed": quantidade,
                "remaining": 0,
            }

    def stats(
        self,
    ) -> dict[str, Any]:
        """
        Retorna estatísticas do armazenamento.
        """

        with self._lock:
            ativos = sum(
                1
                for item in self._items.values()
                if item.active
            )

            inativos = (
                len(
                    self._items,
                )
                - ativos
            )

            total_eventos = sum(
                len(
                    item.history,
                )
                for item in self._items.values()
            )

            return {
                "version": self.version,
                "items": len(
                    self._items,
                ),
                "active_items": ativos,
                "inactive_items": inativos,
                "history_events": (
                    total_eventos
                ),
                "total_created": (
                    self._total_created
                ),
                "total_updated": (
                    self._total_updated
                ),
                "total_removed": (
                    self._total_removed
                ),
                "total_deactivated": (
                    self._total_deactivated
                ),
                "total_reactivated": (
                    self._total_reactivated
                ),
                "errors": self._errors,
                "max_items": self.max_items,
                "max_history_per_item": (
                    self.max_history_per_item
                ),
            }


_WATCHLIST_STORAGE = WatchlistStorage()


def obter_watchlist_storage(
) -> WatchlistStorage:
    """
    Retorna a instância global da Watchlist.
    """

    return _WATCHLIST_STORAGE


def adicionar_watchlist_item(
    dados: dict[str, Any],
) -> dict[str, Any]:
    """
    Adiciona um item usando a instância global.
    """

    return _WATCHLIST_STORAGE.adicionar_dict(
        dados,
    )


def atualizar_watchlist_item(
    chave: str,
    dados: dict[str, Any],
    *,
    event: str = "ITEM_ATUALIZADO",
) -> dict[str, Any]:
    """
    Atualiza um item global.
    """

    return _WATCHLIST_STORAGE.atualizar(
        chave,
        dados,
        event=event,
    )


def obter_watchlist_item(
    chave: str,
) -> dict[str, Any] | None:
    """
    Obtém um item global.
    """

    return _WATCHLIST_STORAGE.obter(
        chave,
    )


def listar_watchlist(
    *,
    apenas_ativos: bool | None = None,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """
    Lista itens da Watchlist global.
    """

    return _WATCHLIST_STORAGE.listar(
        apenas_ativos=apenas_ativos,
        limit=limit,
    )


def obter_snapshot_watchlist(
) -> dict[str, Any]:
    """
    Retorna o snapshot global.
    """

    return _WATCHLIST_STORAGE.snapshot()


def obter_status_watchlist_storage(
) -> dict[str, Any]:
    """
    Retorna estatísticas globais.
    """

    return _WATCHLIST_STORAGE.stats()


def limpar_watchlist(
) -> dict[str, Any]:
    """
    Limpa a Watchlist global.
    """

    return _WATCHLIST_STORAGE.limpar()