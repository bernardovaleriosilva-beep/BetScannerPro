from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query

from app.intelligence.alert_deduplicator import (
    limpar_alert_deduplicator,
    obter_status_alert_deduplicator,
)
from app.intelligence.alert_dispatcher import (
    limpar_alertas_dashboard,
    obter_alertas_dashboard,
    obter_status_alert_dispatcher,
)
from app.intelligence.scheduler import (
    configurar_scheduler,
    executar_ciclo_scheduler,
    iniciar_scheduler,
    obter_status_scheduler,
    obter_ultimo_antispam_scheduler,
    obter_ultimo_dispatch_scheduler,
    obter_ultimos_alertas_brutos_scheduler,
    obter_ultimos_alertas_scheduler,
    parar_scheduler,
)
from app.scanner.odds_scanner import (
    buscar_surebets,
)


router = APIRouter(
    prefix="/api/ai",
    tags=["Inteligência Artificial"],
)


def _fonte_surebets_padrao() -> list[Any]:
    """
    Fonte padrão usada pelo Scheduler.

    Busca as surebets atuais usando banca de 100
    e lucro mínimo de 0%.
    """

    resultado = buscar_surebets(
        banca_total=100.0,
        lucro_minimo=0.0,
    )

    if resultado is None:
        return []

    if isinstance(
        resultado,
        list,
    ):
        return resultado

    if isinstance(
        resultado,
        dict,
    ):
        for chave in (
            "surebets",
            "items",
            "resultados",
            "oportunidades",
            "data",
        ):
            itens = resultado.get(
                chave,
            )

            if isinstance(
                itens,
                list,
            ):
                return itens

    raise TypeError(
        "buscar_surebets retornou um formato "
        "incompatível com o Scheduler."
    )


def _garantir_scheduler_configurado(
) -> None:
    """
    Configura o Scheduler global quando ainda não
    existe uma instância ativa.
    """

    status = obter_status_scheduler()

    if status.get(
        "status",
    ) != "NAO_CONFIGURADO":
        return

    configurar_scheduler(
        fonte_surebets=(
            _fonte_surebets_padrao
        ),
        intervalo_segundos=10.0,
        paralelo=True,
        max_workers=8,
        usar_cache=True,
        similarity_kwargs={
            "score_minimo": 70.0,
            "top_k": 10,
        },
        incluir_resultado_completo=False,
        executar_imediatamente=True,
        alertas_habilitados=True,
        minimum_alert_score=50.0,
        alert_channels=[
            "dashboard",
        ],
        somente_alertas_ativos=True,
        antispam_habilitado=True,
        dispatcher_habilitado=True,
    )


@router.get(
    "/scheduler/status",
)
def scheduler_status() -> dict[str, Any]:
    """
    Retorna o estado atual do Scheduler.
    """

    try:
        return obter_status_scheduler()

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=str(
                erro,
            ),
        ) from erro


@router.post(
    "/scheduler/start",
)
def scheduler_start() -> dict[str, Any]:
    """
    Configura e inicia o Scheduler.
    """

    try:
        _garantir_scheduler_configurado()

        return iniciar_scheduler()

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=str(
                erro,
            ),
        ) from erro


@router.post(
    "/scheduler/stop",
)
def scheduler_stop(
    timeout: float = Query(
        default=10.0,
        ge=0.0,
        le=60.0,
    ),
) -> dict[str, Any]:
    """
    Para o Scheduler com segurança.
    """

    try:
        _garantir_scheduler_configurado()

        return parar_scheduler(
            timeout=timeout,
        )

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=str(
                erro,
            ),
        ) from erro


@router.post(
    "/scheduler/run",
)
def scheduler_run(
    forcar_recalculo: bool = Query(
        default=False,
    ),
) -> dict[str, Any]:
    """
    Executa manualmente um ciclo completo.
    """

    try:
        _garantir_scheduler_configurado()

        return executar_ciclo_scheduler(
            forcar_recalculo=(
                forcar_recalculo
            ),
        )

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=str(
                erro,
            ),
        ) from erro


@router.get(
    "/alerts",
)
def listar_alertas_liberados(
) -> dict[str, Any]:
    """
    Retorna somente os alertas liberados pelo
    anti-spam no último ciclo.
    """

    try:
        alertas = obter_ultimos_alertas_scheduler()

        return {
            "status": "OK",
            "total": len(
                alertas,
            ),
            "alerts": alertas,
        }

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=str(
                erro,
            ),
        ) from erro


@router.get(
    "/alerts/raw",
)
def listar_alertas_brutos(
) -> dict[str, Any]:
    """
    Retorna os alertas brutos do último ciclo,
    antes da deduplicação.
    """

    try:
        resultado = (
            obter_ultimos_alertas_brutos_scheduler()
        )

        return (
            resultado
            if isinstance(
                resultado,
                dict,
            )
            else {
                "status": "SEM_DADOS",
                "total_alerts": 0,
                "alerts": [],
            }
        )

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=str(
                erro,
            ),
        ) from erro


@router.get(
    "/alerts/dashboard",
)
def listar_alertas_dashboard(
    limit: int = Query(
        default=100,
        ge=1,
        le=1000,
    ),
) -> dict[str, Any]:
    """
    Retorna os alertas armazenados pelo canal
    dashboard.
    """

    try:
        alertas = obter_alertas_dashboard(
            limit=limit,
        )

        return {
            "status": "OK",
            "total": len(
                alertas,
            ),
            "limit": limit,
            "alerts": alertas,
        }

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=str(
                erro,
            ),
        ) from erro


@router.delete(
    "/alerts/dashboard",
)
def apagar_alertas_dashboard(
) -> dict[str, Any]:
    """
    Limpa a fila de alertas do dashboard.
    """

    try:
        return limpar_alertas_dashboard()

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=str(
                erro,
            ),
        ) from erro


@router.get(
    "/alerts/antispam",
)
def status_antispam() -> dict[str, Any]:
    """
    Retorna o último processamento anti-spam e as
    estatísticas acumuladas.
    """

    try:
        return {
            "status": "OK",
            "last_result": (
                obter_ultimo_antispam_scheduler()
            ),
            "statistics": (
                obter_status_alert_deduplicator()
            ),
        }

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=str(
                erro,
            ),
        ) from erro


@router.delete(
    "/alerts/antispam",
)
def limpar_antispam() -> dict[str, Any]:
    """
    Limpa o estado de deduplicação.
    """

    try:
        return limpar_alert_deduplicator()

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=str(
                erro,
            ),
        ) from erro


@router.get(
    "/dispatcher/status",
)
def dispatcher_status() -> dict[str, Any]:
    """
    Retorna o estado do Alert Dispatcher.
    """

    try:
        return {
            "status": "OK",
            "dispatcher": (
                obter_status_alert_dispatcher()
            ),
            "last_dispatch": (
                obter_ultimo_dispatch_scheduler()
            ),
        }

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=str(
                erro,
            ),
        ) from erro