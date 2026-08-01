import logging
import time

from database.database import Base, SessionLocal, engine

from app.config import SCAN_INTERVAL
from app.models.surebet import Surebet
from app.providers.provider_factory import obter_provider
from app.services.alerta_service import verificar_alerta
from app.services.bookmaker_service import bookmaker_permitida
from app.services.discovery_service import (
    registrar_fonte_desconhecida,
)
from app.services.estatisticas_service import (
    obter_variacao_percentual,
)
from app.services.event_service import publicar_evento
from app.services.intelligence.opportunity_score import (
    enriquecer_surebet,
)
from app.services.jogo_service import salvar_jogo
from app.services.odd_service import salvar_odd
from app.services.surebet_detector_service import (
    detectar_surebet,
)
from app.services.surebet_persistencia_service import (
    buscar_surebet_ativa,
    desativar_surebet,
    salvar_ou_atualizar_surebet,
)


Base.metadata.create_all(bind=engine)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


BANCA_TOTAL_SUREBET = 1000.0


def processar_surebets_do_jogo(
    banco,
    jogo_id: int,
    mercados_encontrados: set[str],
) -> tuple[int, int, int]:
    """
    Detecta, persiste e publica os eventos das surebets.

    Retorna:
        quantidade_detectadas,
        quantidade_salvas_ou_atualizadas,
        quantidade_desativadas
    """

    quantidade_detectadas = 0
    quantidade_salvas = 0
    quantidade_desativadas = 0

    mercados_ativos = {
        mercado
        for (mercado,) in (
            banco.query(Surebet.mercado)
            .filter(
                Surebet.jogo_id == jogo_id,
                Surebet.ativa.is_(True),
            )
            .all()
        )
    }

    mercados_para_processar = (
        mercados_encontrados | mercados_ativos
    )

    for mercado in mercados_para_processar:
        try:
            surebet_anterior = buscar_surebet_ativa(
                banco=banco,
                jogo_id=jogo_id,
                mercado=mercado,
            )

            oportunidade = detectar_surebet(
                banco=banco,
                jogo_id=jogo_id,
                mercado=mercado,
                banca_total=BANCA_TOTAL_SUREBET,
            )

            if oportunidade is None:
                foi_desativada = desativar_surebet(
                    banco=banco,
                    jogo_id=jogo_id,
                    mercado=mercado,
                )

                if foi_desativada:
                    quantidade_desativadas += 1

                    publicar_evento(
                        tipo="surebet_desativada",
                        dados={
                            "surebet_id": (
                                surebet_anterior.id
                                if surebet_anterior
                                else None
                            ),
                            "jogo_id": jogo_id,
                            "mercado": mercado,
                        },
                    )

                    logger.info(
                        "Surebet desativada | "
                        "Jogo ID: %s | Mercado: %s",
                        jogo_id,
                        mercado,
                    )

                continue

            quantidade_detectadas += 1

            era_nova = surebet_anterior is None

            lucro_anterior = (
                surebet_anterior.lucro_percentual
                if surebet_anterior is not None
                else None
            )

            retorno_anterior = (
                surebet_anterior.retorno_garantido
                if surebet_anterior is not None
                else None
            )

            surebet = salvar_ou_atualizar_surebet(
                banco=banco,
                oportunidade=oportunidade,
                investimento_total=BANCA_TOTAL_SUREBET,
            )

            quantidade_salvas += 1

            valores_foram_alterados = (
                era_nova
                or lucro_anterior
                != surebet.lucro_percentual
                or retorno_anterior
                != surebet.retorno_garantido
            )

            if valores_foram_alterados:
                tipo_evento = (
                    "nova_surebet"
                    if era_nova
                    else "surebet_atualizada"
                )

                dados_evento = enriquecer_surebet(
                    {
                        "surebet_id": surebet.id,
                        "jogo_id": jogo_id,
                        "mercado": mercado,
                        "lucro_percentual": (
                            oportunidade.lucro_percentual
                        ),
                        "investimento_total": (
                            BANCA_TOTAL_SUREBET
                        ),
                        "retorno_garantido": (
                            oportunidade.retorno_garantido
                        ),
                        "snapshot": surebet.snapshot,
                    }
                )

                publicar_evento(
                    tipo=tipo_evento,
                    dados=dados_evento,
                )

            logger.warning(
                "SUREBET ATIVA | ID: %s | "
                "Jogo ID: %s | Mercado: %s | "
                "Lucro: %.2f%% | "
                "Investimento: R$ %.2f | "
                "Retorno garantido: R$ %.2f",
                surebet.id,
                jogo_id,
                mercado,
                oportunidade.lucro_percentual,
                BANCA_TOTAL_SUREBET,
                oportunidade.retorno_garantido,
            )

        except Exception:
            banco.rollback()

            logger.exception(
                "Erro ao processar surebet | "
                "Jogo ID: %s | Mercado: %s",
                jogo_id,
                mercado,
            )

    return (
        quantidade_detectadas,
        quantidade_salvas,
        quantidade_desativadas,
    )


def executar_scanner() -> None:
    banco = SessionLocal()

    try:
        logger.info(
            "Iniciando nova execução do scanner."
        )

        provider = obter_provider()
        jogos = provider.buscar_jogos()

        if not jogos:
            logger.warning(
                "Nenhum jogo encontrado."
            )

            publicar_evento(
                tipo="scanner_concluido",
                dados={
                    "jogos": 0,
                    "odds": 0,
                    "surebets_detectadas": 0,
                    "surebets_salvas": 0,
                    "surebets_desativadas": 0,
                },
            )

            return

        quantidade_jogos = 0
        quantidade_odds = 0
        casas_ignoradas = 0
        fontes_descobertas = 0
        surebets_detectadas = 0
        surebets_salvas = 0
        surebets_desativadas = 0

        for dados_jogo in jogos:
            try:
                jogo_salvo = salvar_jogo(
                    banco=banco,
                    dados_jogo=dados_jogo,
                )

                if jogo_salvo.id is None:
                    logger.warning(
                        "Jogo sem ID persistido | "
                        "Mandante: %s | Visitante: %s",
                        dados_jogo.get(
                            "home_team",
                            "Não informado",
                        ),
                        dados_jogo.get(
                            "away_team",
                            "Não informado",
                        ),
                    )
                    continue

                quantidade_jogos += 1
                mercados_encontrados: set[str] = set()

                for casa in dados_jogo.get(
                    "bookmakers",
                    [],
                ):
                    api_nome_casa = casa.get("key")

                    nome_casa = casa.get(
                        "title",
                        "Casa não informada",
                    )

                    if not api_nome_casa:
                        casas_ignoradas += 1
                        continue

                    fonte, fonte_foi_criada = (
                        registrar_fonte_desconhecida(
                            banco=banco,
                            api_nome=api_nome_casa,
                            nome_exibicao=nome_casa,
                            regiao=None,
                        )
                    )

                    if fonte_foi_criada:
                        fontes_descobertas += 1

                    if not bookmaker_permitida(
                        banco=banco,
                        api_nome=api_nome_casa,
                    ):
                        casas_ignoradas += 1
                        continue

                    if fonte.id is None:
                        logger.warning(
                            "Fonte sem ID persistido | "
                            "API nome: %s",
                            api_nome_casa,
                        )
                        casas_ignoradas += 1
                        continue

                    for mercado in casa.get(
                        "markets",
                        [],
                    ):
                        nome_mercado = mercado.get(
                            "key"
                        )

                        if not nome_mercado:
                            continue

                        mercados_encontrados.add(
                            nome_mercado
                        )

                        for resultado in mercado.get(
                            "outcomes",
                            [],
                        ):
                            nome_resultado = resultado.get(
                                "name"
                            )

                            valor_odd = resultado.get(
                                "price"
                            )

                            if (
                                not nome_resultado
                                or valor_odd is None
                            ):
                                continue

                            try:
                                valor_odd = float(
                                    valor_odd
                                )
                            except (
                                TypeError,
                                ValueError,
                            ):
                                continue

                            if valor_odd <= 1:
                                continue

                            odd_salva = salvar_odd(
                                banco=banco,
                                jogo_id=jogo_salvo.id,
                                bookmaker_fonte_id=(
                                    fonte.id
                                ),
                                casa=nome_casa,
                                mercado=nome_mercado,
                                resultado=nome_resultado,
                                odd=valor_odd,
                            )

                            quantidade_odds += 1

                            variacao = (
                                obter_variacao_percentual(
                                    banco=banco,
                                    odd_id=odd_salva.id,
                                )
                            )

                            mensagem_alerta = (
                                verificar_alerta(
                                    banco=banco,
                                    odd=odd_salva,
                                    variacao_percentual=(
                                        variacao
                                    ),
                                )
                            )

                            if mensagem_alerta:
                                logger.warning(
                                    "%s | "
                                    "Jogo: %s x %s | "
                                    "Casa: %s | "
                                    "Mercado: %s | "
                                    "Resultado: %s",
                                    mensagem_alerta,
                                    jogo_salvo.mandante,
                                    jogo_salvo.visitante,
                                    nome_casa,
                                    nome_mercado,
                                    nome_resultado,
                                )

                (
                    detectadas,
                    salvas,
                    desativadas,
                ) = processar_surebets_do_jogo(
                    banco=banco,
                    jogo_id=jogo_salvo.id,
                    mercados_encontrados=(
                        mercados_encontrados
                    ),
                )

                surebets_detectadas += detectadas
                surebets_salvas += salvas
                surebets_desativadas += desativadas

            except Exception:
                banco.rollback()

                logger.exception(
                    "Erro ao processar jogo | "
                    "Mandante: %s | Visitante: %s",
                    dados_jogo.get(
                        "home_team",
                        "Não informado",
                    ),
                    dados_jogo.get(
                        "away_team",
                        "Não informado",
                    ),
                )

        publicar_evento(
            tipo="scanner_concluido",
            dados={
                "jogos": quantidade_jogos,
                "odds": quantidade_odds,
                "casas_ignoradas": casas_ignoradas,
                "fontes_descobertas": fontes_descobertas,
                "surebets_detectadas": (
                    surebets_detectadas
                ),
                "surebets_salvas": surebets_salvas,
                "surebets_desativadas": (
                    surebets_desativadas
                ),
            },
        )

        logger.info(
            "Execução concluída | "
            "Jogos: %s | "
            "Odds: %s | "
            "Casas ignoradas: %s | "
            "Fontes descobertas: %s | "
            "Surebets detectadas: %s | "
            "Surebets salvas/atualizadas: %s | "
            "Surebets desativadas: %s",
            quantidade_jogos,
            quantidade_odds,
            casas_ignoradas,
            fontes_descobertas,
            surebets_detectadas,
            surebets_salvas,
            surebets_desativadas,
        )

    except Exception:
        banco.rollback()

        logger.exception(
            "Erro durante a execução do scanner."
        )

        publicar_evento(
            tipo="scanner_erro",
            dados={
                "mensagem": (
                    "Erro durante a execução "
                    "do scanner."
                ),
            },
        )

    finally:
        banco.close()


def iniciar_scanner_continuo() -> None:
    logger.info(
        "Scanner contínuo iniciado. "
        "Intervalo: %s segundos.",
        SCAN_INTERVAL,
    )

    try:
        while True:
            executar_scanner()

            logger.info(
                "Próxima execução em %s segundos.",
                SCAN_INTERVAL,
            )

            time.sleep(SCAN_INTERVAL)

    except KeyboardInterrupt:
        logger.info(
            "Scanner encerrado pelo usuário."
        )


if __name__ == "__main__":
    iniciar_scanner_continuo()