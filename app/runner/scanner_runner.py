import logging
import time
from typing import Any

from database.database import (
    Base,
    SessionLocal,
    engine,
)

from app.config import SCAN_INTERVAL
from app.ml.auto_labeler import (
    executar_auto_labeling_seguro,
)
from app.ml.auto_trainer import (
    executar_auto_trainer_seguro,
)
from app.ml.sample_registry import (
    registrar_amostra_segura,
)
from app.models.surebet import Surebet
from app.providers.provider_factory import (
    obter_provider,
)
from app.services.alerta_service import (
    verificar_alerta,
)
from app.services.bookmaker_service import (
    bookmaker_permitida,
)
from app.services.discovery_service import (
    registrar_fonte_desconhecida,
)
from app.services.estatisticas_service import (
    obter_variacao_percentual,
)
from app.services.event_service import (
    publicar_evento,
)
from app.services.intelligence.opportunity_score import (
    enriquecer_surebet,
)
from app.services.jogo_service import (
    salvar_jogo,
)
from app.services.odd_service import (
    salvar_odd,
)
from app.services.surebet_detector_service import (
    detectar_surebet,
)
from app.services.surebet_persistencia_service import (
    buscar_surebet_ativa,
    desativar_surebet,
    salvar_ou_atualizar_surebet,
)


Base.metadata.create_all(
    bind=engine,
)

logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(message)s"
    ),
)

logger = logging.getLogger(
    __name__,
)


BANCA_TOTAL_SUREBET = 1000.0


def normalizar_numero(
    valor: Any,
) -> float:
    """
    Converte um valor em float com segurança.
    """

    try:
        return float(
            valor or 0,
        )
    except (
        TypeError,
        ValueError,
    ):
        return 0.0


def normalizar_inteiro(
    valor: Any,
) -> int:
    """
    Converte um valor em inteiro não negativo.
    """

    try:
        numero = int(
            float(valor or 0),
        )
    except (
        TypeError,
        ValueError,
    ):
        return 0

    return max(
        numero,
        0,
    )


def normalizar_texto(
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


def obter_esporte_jogo(
    dados_jogo: dict[str, Any],
) -> str:
    """
    Obtém o identificador do esporte recebido
    pelo provider.
    """

    return normalizar_texto(
        dados_jogo.get(
            "sport_key",
            dados_jogo.get(
                "esporte",
                dados_jogo.get(
                    "sport",
                ),
            ),
        )
    )


def obter_campeonato_jogo(
    dados_jogo: dict[str, Any],
) -> str:
    """
    Obtém o nome do campeonato recebido
    pelo provider.
    """

    return normalizar_texto(
        dados_jogo.get(
            "sport_title",
            dados_jogo.get(
                "campeonato",
                dados_jogo.get(
                    "league",
                ),
            ),
        )
    )


def montar_dados_ml(
    *,
    surebet: Surebet,
    oportunidade: Any,
    jogo_id: int,
    mercado: str,
) -> dict[str, Any]:
    """
    Monta o objeto utilizado pelo Feature Store.

    Esta estrutura reúne os dados disponíveis
    diretamente durante a execução do scanner.
    """

    investimento_total = normalizar_numero(
        getattr(
            surebet,
            "investimento_total",
            BANCA_TOTAL_SUREBET,
        )
    )

    retorno_garantido = normalizar_numero(
        getattr(
            surebet,
            "retorno_garantido",
            getattr(
                oportunidade,
                "retorno_garantido",
                0,
            ),
        )
    )

    lucro_percentual = normalizar_numero(
        getattr(
            surebet,
            "lucro_percentual",
            getattr(
                oportunidade,
                "lucro_percentual",
                0,
            ),
        )
    )

    soma_probabilidades = normalizar_numero(
        getattr(
            surebet,
            "soma_probabilidades",
            getattr(
                oportunidade,
                "soma_probabilidades",
                0,
            ),
        )
    )

    lucro_estimado = round(
        retorno_garantido
        - investimento_total,
        2,
    )

    dados_base = {
        "id": surebet.id,
        "surebet_id": surebet.id,
        "jogo_id": jogo_id,
        "mercado": mercado,
        "soma_probabilidades": (
            soma_probabilidades
        ),
        "lucro_percentual": (
            lucro_percentual
        ),
        "investimento_total": (
            investimento_total
        ),
        "retorno_garantido": (
            retorno_garantido
        ),
        "lucro_estimado": (
            lucro_estimado
        ),
        "snapshot": (
            surebet.snapshot
            if isinstance(
                surebet.snapshot,
                list,
            )
            else []
        ),
        "ativa": bool(
            surebet.ativa,
        ),
        "status": (
            "ATIVA"
            if surebet.ativa
            else "INATIVA"
        ),
        "criada_em": (
            surebet.criada_em
        ),
        "atualizada_em": (
            surebet.atualizada_em
        ),
    }

    # O enriquecimento disponível neste runner é
    # o Opportunity Score. Os demais motores mais
    # avançados continuam sendo calculados no fluxo
    # do dashboard.

    return enriquecer_surebet(
        dados_base,
    )


def registrar_amostra_ml(
    *,
    surebet: Surebet,
    oportunidade: Any,
    jogo_id: int,
    mercado: str,
    esporte: str,
    campeonato: str,
) -> dict[str, Any]:
    """
    Registra a amostra no Feature Store sem
    interromper o scanner em caso de falha.
    """

    dados_ml = montar_dados_ml(
        surebet=surebet,
        oportunidade=oportunidade,
        jogo_id=jogo_id,
        mercado=mercado,
    )

    resultado = registrar_amostra_segura(
        surebet=dados_ml,
        esporte=esporte,
        campeonato=campeonato,
    )

    status_registro = resultado.get(
        "status",
        "ERRO",
    )

    if status_registro == "REGISTRADA":
        logger.info(
            "ML | Amostra registrada | "
            "Surebet ID: %s | "
            "Jogo ID: %s | "
            "Mercado: %s | "
            "Total no Feature Store: %s",
            surebet.id,
            jogo_id,
            mercado,
            resultado.get(
                "total_registros",
                0,
            ),
        )

    elif status_registro == "DUPLICADA":
        logger.debug(
            "ML | Amostra duplicada ignorada | "
            "Surebet ID: %s | "
            "Jogo ID: %s | "
            "Mercado: %s",
            surebet.id,
            jogo_id,
            mercado,
        )

    else:
        logger.warning(
            "ML | Falha ao registrar amostra | "
            "Surebet ID: %s | "
            "Jogo ID: %s | "
            "Mercado: %s | "
            "Erro: %s",
            surebet.id,
            jogo_id,
            mercado,
            resultado.get(
                "erro",
                resultado.get(
                    "mensagem",
                    "Erro não informado.",
                ),
            ),
        )

    return resultado


def executar_auto_labeler_scanner(
    banco,
) -> tuple[int, int]:
    """
    Executa o Auto Labeler de forma segura.

    Retorna:
        quantidade_rotuladas,
        quantidade_erros
    """

    resultado = executar_auto_labeling_seguro(
        banco=banco,
    )

    status = resultado.get(
        "status",
        "ERRO",
    )

    if status in {
        "OK",
        "SEM_AMOSTRAS",
    }:
        rotuladas = normalizar_inteiro(
            resultado.get(
                "rotuladas",
                0,
            )
        )

        aguardando_janela = (
            normalizar_inteiro(
                resultado.get(
                    "aguardando_janela",
                    0,
                )
            )
        )

        ja_rotuladas = normalizar_inteiro(
            resultado.get(
                "ja_rotuladas",
                0,
            )
        )

        logger.info(
            "AUTO LABELER | "
            "Status: %s | "
            "Rotuladas: %s | "
            "Aguardando janela: %s | "
            "Já rotuladas: %s",
            status,
            rotuladas,
            aguardando_janela,
            ja_rotuladas,
        )

        return (
            rotuladas,
            0,
        )

    logger.warning(
        "AUTO LABELER | Falha na execução | "
        "Erro: %s",
        resultado.get(
            "erro",
            resultado.get(
                "mensagem",
                "Erro não informado.",
            ),
        ),
    )

    return (
        0,
        1,
    )

def executar_auto_trainer_scanner():
    """
    Executa o Auto Trainer de forma segura.
    """

    resultado = executar_auto_trainer_seguro()

    status = resultado.get(
        "status",
        "ERRO",
    )

    if status in {
        "MODELO_PROMOVIDO",
        "MODELO_REJEITADO",
        "AGUARDANDO_DADOS",
        "SEM_NOVOS_DADOS_SUFICIENTES",
    }:
        logger.info(
            "AUTO TRAINER | Status: %s",
            status,
        )

        return status, 0

    logger.warning(
        "AUTO TRAINER | %s",
        resultado.get(
            "erro",
            resultado.get(
                "mensagem",
            ),
        ),
    )

    return status, 1

def processar_surebets_do_jogo(
    banco,
    jogo_id: int,
    mercados_encontrados: set[str],
    *,
    esporte: str,
    campeonato: str,
) -> tuple[
    int,
    int,
    int,
    int,
    int,
    int,
]:
    """
    Detecta, persiste e publica eventos das
    surebets.

    Também registra amostras no Feature Store,
    utilizando deduplicação por estado.

    Retorna:
        quantidade_detectadas,
        quantidade_salvas_ou_atualizadas,
        quantidade_desativadas,
        amostras_ml_registradas,
        amostras_ml_duplicadas,
        erros_ml
    """

    quantidade_detectadas = 0
    quantidade_salvas = 0
    quantidade_desativadas = 0

    amostras_ml_registradas = 0
    amostras_ml_duplicadas = 0
    erros_ml = 0

    mercados_ativos = {
        mercado
        for (mercado,) in (
            banco.query(
                Surebet.mercado,
            )
            .filter(
                Surebet.jogo_id
                == jogo_id,
                Surebet.ativa.is_(
                    True,
                ),
            )
            .all()
        )
    }

    mercados_para_processar = (
        mercados_encontrados
        | mercados_ativos
    )

    for mercado in (
        mercados_para_processar
    ):
        try:
            surebet_anterior = (
                buscar_surebet_ativa(
                    banco=banco,
                    jogo_id=jogo_id,
                    mercado=mercado,
                )
            )

            oportunidade = detectar_surebet(
                banco=banco,
                jogo_id=jogo_id,
                mercado=mercado,
                banca_total=(
                    BANCA_TOTAL_SUREBET
                ),
            )

            if oportunidade is None:
                foi_desativada = (
                    desativar_surebet(
                        banco=banco,
                        jogo_id=jogo_id,
                        mercado=mercado,
                    )
                )

                if foi_desativada:
                    quantidade_desativadas += 1

                    publicar_evento(
                        tipo=(
                            "surebet_desativada"
                        ),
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
                        "Jogo ID: %s | "
                        "Mercado: %s",
                        jogo_id,
                        mercado,
                    )

                continue

            quantidade_detectadas += 1

            era_nova = (
                surebet_anterior is None
            )

            lucro_anterior = (
                surebet_anterior
                .lucro_percentual
                if surebet_anterior
                is not None
                else None
            )

            retorno_anterior = (
                surebet_anterior
                .retorno_garantido
                if surebet_anterior
                is not None
                else None
            )

            surebet = (
                salvar_ou_atualizar_surebet(
                    banco=banco,
                    oportunidade=(
                        oportunidade
                    ),
                    investimento_total=(
                        BANCA_TOTAL_SUREBET
                    ),
                )
            )

            quantidade_salvas += 1

            valores_foram_alterados = (
                era_nova
                or lucro_anterior
                != surebet.lucro_percentual
                or retorno_anterior
                != surebet.retorno_garantido
            )

            dados_evento = montar_dados_ml(
                surebet=surebet,
                oportunidade=oportunidade,
                jogo_id=jogo_id,
                mercado=mercado,
            )

            if valores_foram_alterados:
                tipo_evento = (
                    "nova_surebet"
                    if era_nova
                    else "surebet_atualizada"
                )

                publicar_evento(
                    tipo=tipo_evento,
                    dados=dados_evento,
                )

            resultado_ml = (
                registrar_amostra_ml(
                    surebet=surebet,
                    oportunidade=(
                        oportunidade
                    ),
                    jogo_id=jogo_id,
                    mercado=mercado,
                    esporte=esporte,
                    campeonato=campeonato,
                )
            )

            status_ml = resultado_ml.get(
                "status",
            )

            if status_ml == "REGISTRADA":
                amostras_ml_registradas += 1

            elif status_ml == "DUPLICADA":
                amostras_ml_duplicadas += 1

            else:
                erros_ml += 1

            logger.warning(
                "SUREBET ATIVA | "
                "ID: %s | "
                "Jogo ID: %s | "
                "Mercado: %s | "
                "Lucro: %.2f%% | "
                "Investimento: R$ %.2f | "
                "Retorno garantido: R$ %.2f",
                surebet.id,
                jogo_id,
                mercado,
                normalizar_numero(
                    oportunidade
                    .lucro_percentual
                ),
                BANCA_TOTAL_SUREBET,
                normalizar_numero(
                    oportunidade
                    .retorno_garantido
                ),
            )

        except Exception:
            banco.rollback()

            logger.exception(
                "Erro ao processar surebet | "
                "Jogo ID: %s | "
                "Mercado: %s",
                jogo_id,
                mercado,
            )

    return (
        quantidade_detectadas,
        quantidade_salvas,
        quantidade_desativadas,
        amostras_ml_registradas,
        amostras_ml_duplicadas,
        erros_ml,
    )


def executar_scanner() -> None:
    banco = SessionLocal()

    try:
        logger.info(
            "Iniciando nova execução "
            "do scanner."
        )

        provider = obter_provider()
        jogos = provider.buscar_jogos()

        if not jogos:
            logger.warning(
                "Nenhum jogo encontrado."
            )

            (
                auto_labeler_rotuladas,
                auto_labeler_erros,
            ) = executar_auto_labeler_scanner(
                banco,
            )
            (
                auto_trainer_status,
                auto_trainer_erros,
            ) = executar_auto_trainer_scanner()

            publicar_evento(
                tipo="scanner_concluido",
                dados={
                    "jogos": 0,
                    "odds": 0,
                    "surebets_detectadas": 0,
                    "surebets_salvas": 0,
                    "surebets_desativadas": 0,
                    "ml_amostras_registradas": 0,
                    "ml_amostras_duplicadas": 0,
                    "ml_erros": 0,
                    "auto_labeler_rotuladas": (
                        auto_labeler_rotuladas
                    ),
                    "auto_labeler_erros": (
                        auto_labeler_erros
                    ),
                    "auto_trainer_status": auto_trainer_status,
                    "auto_trainer_erros": auto_trainer_erros,
                },
            )

            logger.info(
                "Execução concluída sem jogos | "
                "Auto Labeler rotuladas: %s | "
                "Auto Labeler erros: %s",
                auto_labeler_rotuladas,
                auto_labeler_erros,
                " | Auto Trainer: %s"
                " | Trainer erros: %s"
            )

            return

        quantidade_jogos = 0
        quantidade_odds = 0
        casas_ignoradas = 0
        fontes_descobertas = 0

        surebets_detectadas = 0
        surebets_salvas = 0
        surebets_desativadas = 0

        ml_amostras_registradas = 0
        ml_amostras_duplicadas = 0
        ml_erros = 0

        auto_labeler_rotuladas = 0
        auto_labeler_erros = 0

        for dados_jogo in jogos:
            try:
                jogo_salvo = salvar_jogo(
                    banco=banco,
                    dados_jogo=dados_jogo,
                )

                if jogo_salvo.id is None:
                    logger.warning(
                        "Jogo sem ID persistido | "
                        "Mandante: %s | "
                        "Visitante: %s",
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

                esporte = obter_esporte_jogo(
                    dados_jogo,
                )

                campeonato = (
                    obter_campeonato_jogo(
                        dados_jogo,
                    )
                )

                mercados_encontrados: (
                    set[str]
                ) = set()

                for casa in dados_jogo.get(
                    "bookmakers",
                    [],
                ):
                    api_nome_casa = casa.get(
                        "key",
                    )

                    nome_casa = casa.get(
                        "title",
                        "Casa não informada",
                    )

                    if not api_nome_casa:
                        casas_ignoradas += 1
                        continue

                    (
                        fonte,
                        fonte_foi_criada,
                    ) = (
                        registrar_fonte_desconhecida(
                            banco=banco,
                            api_nome=(
                                api_nome_casa
                            ),
                            nome_exibicao=(
                                nome_casa
                            ),
                            regiao=None,
                        )
                    )

                    if fonte_foi_criada:
                        fontes_descobertas += 1

                    if not bookmaker_permitida(
                        banco=banco,
                        api_nome=(
                            api_nome_casa
                        ),
                    ):
                        casas_ignoradas += 1
                        continue

                    if fonte.id is None:
                        logger.warning(
                            "Fonte sem ID "
                            "persistido | "
                            "API nome: %s",
                            api_nome_casa,
                        )

                        casas_ignoradas += 1
                        continue

                    for mercado in casa.get(
                        "markets",
                        [],
                    ):
                        nome_mercado = (
                            mercado.get(
                                "key",
                            )
                        )

                        if not nome_mercado:
                            continue

                        mercados_encontrados.add(
                            nome_mercado,
                        )

                        for resultado in (
                            mercado.get(
                                "outcomes",
                                [],
                            )
                        ):
                            nome_resultado = (
                                resultado.get(
                                    "name",
                                )
                            )

                            valor_odd = (
                                resultado.get(
                                    "price",
                                )
                            )

                            if (
                                not nome_resultado
                                or valor_odd
                                is None
                            ):
                                continue

                            try:
                                valor_odd = float(
                                    valor_odd,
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
                                jogo_id=(
                                    jogo_salvo.id
                                ),
                                bookmaker_fonte_id=(
                                    fonte.id
                                ),
                                casa=nome_casa,
                                mercado=(
                                    nome_mercado
                                ),
                                resultado=(
                                    nome_resultado
                                ),
                                odd=valor_odd,
                            )

                            quantidade_odds += 1

                            variacao = (
                                obter_variacao_percentual(
                                    banco=banco,
                                    odd_id=(
                                        odd_salva.id
                                    ),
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
                                    jogo_salvo
                                    .mandante,
                                    jogo_salvo
                                    .visitante,
                                    nome_casa,
                                    nome_mercado,
                                    nome_resultado,
                                )

                (
                    detectadas,
                    salvas,
                    desativadas,
                    amostras_registradas,
                    amostras_duplicadas,
                    erros_registro_ml,
                ) = processar_surebets_do_jogo(
                    banco=banco,
                    jogo_id=jogo_salvo.id,
                    mercados_encontrados=(
                        mercados_encontrados
                    ),
                    esporte=esporte,
                    campeonato=campeonato,
                )

                surebets_detectadas += (
                    detectadas
                )

                surebets_salvas += salvas

                surebets_desativadas += (
                    desativadas
                )

                ml_amostras_registradas += (
                    amostras_registradas
                )

                ml_amostras_duplicadas += (
                    amostras_duplicadas
                )

                ml_erros += (
                    erros_registro_ml
                )

            except Exception:
                banco.rollback()

                logger.exception(
                    "Erro ao processar jogo | "
                    "Mandante: %s | "
                    "Visitante: %s",
                    dados_jogo.get(
                        "home_team",
                        "Não informado",
                    ),
                    dados_jogo.get(
                        "away_team",
                        "Não informado",
                    ),
                )

        (
            auto_labeler_rotuladas,
            auto_labeler_erros,
        ) = executar_auto_labeler_scanner(
            banco,
        )

        publicar_evento(
            tipo="scanner_concluido",
            dados={
                "jogos": quantidade_jogos,
                "odds": quantidade_odds,
                "casas_ignoradas": (
                    casas_ignoradas
                ),
                "fontes_descobertas": (
                    fontes_descobertas
                ),
                "surebets_detectadas": (
                    surebets_detectadas
                ),
                "surebets_salvas": (
                    surebets_salvas
                ),
                "surebets_desativadas": (
                    surebets_desativadas
                ),
                "ml_amostras_registradas": (
                    ml_amostras_registradas
                ),
                "ml_amostras_duplicadas": (
                    ml_amostras_duplicadas
                ),
                "ml_erros": ml_erros,
                "auto_labeler_rotuladas": (
                    auto_labeler_rotuladas
                ),
                "auto_labeler_erros": (
                    auto_labeler_erros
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
            "Surebets desativadas: %s | "
            "ML registradas: %s | "
            "ML duplicadas: %s | "
            "ML erros: %s | "
            "Auto Labeler rotuladas: %s | "
            "Auto Labeler erros: %s",
            quantidade_jogos,
            quantidade_odds,
            casas_ignoradas,
            fontes_descobertas,
            surebets_detectadas,
            surebets_salvas,
            surebets_desativadas,
            ml_amostras_registradas,
            ml_amostras_duplicadas,
            ml_erros,
            auto_labeler_rotuladas,
            auto_labeler_erros,
        )

    except Exception:
        banco.rollback()

        logger.exception(
            "Erro durante a execução "
            "do scanner."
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
                "Próxima execução em "
                "%s segundos.",
                SCAN_INTERVAL,
            )

            time.sleep(
                SCAN_INTERVAL,
            )

    except KeyboardInterrupt:
        logger.info(
            "Scanner encerrado "
            "pelo usuário."
        )


if __name__ == "__main__":
    iniciar_scanner_continuo()