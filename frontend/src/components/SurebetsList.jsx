import { useState } from "react";

import FavoriteButton from "./favorites/FavoriteButton";
import OddHistoryPanel from "./odds/OddHistoryPanel";
import Drawer from "../ui/Drawer";

function formatarNumero(valor, casasDecimais = 2) {
  const numero = Number(valor);

  if (!Number.isFinite(numero)) {
    return "0";
  }

  return numero.toLocaleString("pt-BR", {
    minimumFractionDigits: casasDecimais,
    maximumFractionDigits: casasDecimais,
  });
}

function formatarMoeda(valor) {
  const numero = Number(valor);

  if (!Number.isFinite(numero)) {
    return "R$ 0,00";
  }

  return numero.toLocaleString("pt-BR", {
    style: "currency",
    currency: "BRL",
  });
}

function formatarData(data) {
  if (!data) {
    return "Não informada";
  }

  const dataConvertida = new Date(data);

  if (Number.isNaN(dataConvertida.getTime())) {
    return data;
  }

  return dataConvertida.toLocaleString("pt-BR");
}

function normalizarSnapshot(snapshot) {
  if (!snapshot) {
    return null;
  }

  if (typeof snapshot === "object") {
    return snapshot;
  }

  if (typeof snapshot === "string") {
    try {
      return JSON.parse(snapshot);
    } catch {
      return null;
    }
  }

  return null;
}

function obterApostas(snapshot) {
  const dados = normalizarSnapshot(snapshot);

  if (!dados) {
    return [];
  }

  if (Array.isArray(dados)) {
    return dados;
  }

  if (Array.isArray(dados.apostas)) {
    return dados.apostas;
  }

  if (Array.isArray(dados.melhores_odds)) {
    return dados.melhores_odds;
  }

  if (
    dados.melhores_odds &&
    typeof dados.melhores_odds === "object"
  ) {
    return Object.entries(dados.melhores_odds).map(
      ([resultado, informacoes]) => ({
        resultado,
        ...(typeof informacoes === "object"
          ? informacoes
          : { odd: informacoes }),
      }),
    );
  }

  return [];
}

export default function SurebetsList({ surebets }) {
  const [oddSelecionada, setOddSelecionada] =
    useState(null);

  function abrirHistorico(aposta, surebet) {
    if (!aposta.odd_id) {
      return;
    }

    setOddSelecionada({
      oddId: aposta.odd_id,
      oddAtual: aposta.odd ?? aposta.preco,
      casa:
        aposta.casa ??
        aposta.bookmaker ??
        "Casa não informada",
      resultado:
        aposta.resultado ??
        aposta.nome ??
        "Resultado",
      jogo:
        surebet.jogo ??
        `${surebet.mandante} x ${surebet.visitante}`,
    });
  }

  function fecharHistorico() {
    setOddSelecionada(null);
  }

  return (
    <>
      <section className="secao">
        <div className="titulo-secao">
          <div>
            <p className="subtitulo-secao">
              Oportunidades
            </p>

            <h2>Surebets ativas</h2>
          </div>

          <span>
            {surebets.length}{" "}
            {surebets.length === 1
              ? "encontrada"
              : "encontradas"}
          </span>
        </div>

        {surebets.length === 0 ? (
          <div className="vazio">
            Nenhuma surebet ativa neste momento.
          </div>
        ) : (
          <div className="grade-oportunidades">
            {surebets.map((surebet) => {
              const apostas = obterApostas(
                surebet.snapshot,
              );

              return (
                <article
                  className="oportunidade"
                  key={surebet.id}
                >
                  <div className="oportunidade-topo">
                    <div>
                      <span className="mercado">
                        {surebet.mercado}
                      </span>

                      <h3>
                        {surebet.jogo ??
                          `${surebet.mandante} x ${surebet.visitante}`}
                      </h3>
                    </div>

                    <div className="oportunidade-acoes">
                      <span className="lucro">
                        +
                        {formatarNumero(
                          surebet.lucro_percentual,
                        )}
                        %
                      </span>

                      <FavoriteButton
                        id={surebet.id}
                         dados={{
                          jogo:
                           surebet.jogo ??
                           `${surebet.mandante} x ${surebet.visitante}`,
                           mercado: surebet.mercado,
                           lucro_percentual:
                          surebet.lucro_percentual,
                        opportunity_score:
                        surebet.opportunity_score,
                        }}
                       />
                    </div>
                  </div>

                  <div className="resumo-financeiro">
                    <span>
                      <small>Investimento</small>

                      <strong>
                        {formatarMoeda(
                          surebet.investimento_total,
                        )}
                      </strong>
                    </span>

                    <span>
                      <small>Retorno garantido</small>

                      <strong>
                        {formatarMoeda(
                          surebet.retorno_garantido,
                        )}
                      </strong>
                    </span>

                    <span>
                      <small>Lucro estimado</small>

                      <strong>
                        {formatarMoeda(
                          surebet.lucro_estimado,
                        )}
                      </strong>
                    </span>
                  </div>

                  {apostas.length > 0 && (
                    <div className="apostas">
                      {apostas.map(
                        (aposta, indice) => (
                          <div
                            className="aposta"
                            key={`${surebet.id}-${aposta.resultado ?? indice}`}
                          >
                            <strong>
                              {aposta.resultado ??
                                aposta.nome ??
                                "Resultado"}
                            </strong>

                            <span>
                              {aposta.casa ??
                                aposta.bookmaker ??
                                "Casa não informada"}
                            </span>

                            <span>
                              Odd{" "}
                              {formatarNumero(
                                aposta.odd ??
                                  aposta.preco,
                              )}
                            </span>

                            {(aposta.valor_apostar ??
                              aposta.stake) != null && (
                              <span>
                                Apostar{" "}
                                {formatarMoeda(
                                  aposta.valor_apostar ??
                                    aposta.stake,
                                )}
                              </span>
                            )}

                            {aposta.odd_id && (
                              <button
                                type="button"
                                className="aposta-historico"
                                onClick={() =>
                                  abrirHistorico(
                                    aposta,
                                    surebet,
                                  )
                                }
                              >
                                📈 Ver histórico
                              </button>
                            )}
                          </div>
                        ),
                      )}
                    </div>
                  )}

                  <footer className="oportunidade-rodape">
                    Atualizada em{" "}
                    {formatarData(
                      surebet.atualizada_em,
                    )}
                  </footer>
                </article>
              );
            })}
          </div>
        )}
      </section>

      <Drawer
        open={Boolean(oddSelecionada)}
        title={
          oddSelecionada
            ? `Histórico — ${oddSelecionada.jogo}`
            : "Histórico da odd"
        }
        onClose={fecharHistorico}
      >
        <OddHistoryPanel
          oddId={oddSelecionada?.oddId}
          oddAtual={oddSelecionada?.oddAtual}
          casa={oddSelecionada?.casa}
          resultado={oddSelecionada?.resultado}
        />
      </Drawer>
    </>
  );
}