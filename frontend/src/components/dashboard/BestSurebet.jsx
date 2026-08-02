import {
  ArrowRight,
  BrainCircuit,
  Building2,
  ChartNoAxesCombined,
  CheckCircle2,
  CircleDollarSign,
  Clock3,
  Gauge,
  ShieldCheck,
  Sparkles,
  Target,
  TriangleAlert,
  XCircle,
} from "lucide-react";

import "./BestSurebet.css";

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

function formatarPercentual(valor) {
  const numero = Number(valor);

  if (!Number.isFinite(numero)) {
    return "0,00";
  }

  return numero.toLocaleString("pt-BR", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

function limitarNumero(
  valor,
  minimo,
  maximo,
) {
  const numero = Number(valor);

  if (!Number.isFinite(numero)) {
    return minimo;
  }

  return Math.max(
    minimo,
    Math.min(maximo, numero),
  );
}

function obterNivelConfianca(score) {
  if (score >= 90) {
    return {
      titulo: "Muito alta",
      descricao:
        "Oportunidade com excelente pontuação e forte relação entre lucro e retorno.",
      variante: "success",
    };
  }

  if (score >= 75) {
    return {
      titulo: "Alta",
      descricao:
        "Oportunidade bem classificada, com indicadores favoráveis.",
      variante: "good",
    };
  }

  if (score >= 50) {
    return {
      titulo: "Moderada",
      descricao:
        "Oportunidade válida, mas exige atenção às oscilações das odds.",
      variante: "warning",
    };
  }

  return {
    titulo: "Baixa",
    descricao:
      "Oportunidade com pontuação reduzida e maior necessidade de verificação.",
    variante: "danger",
  };
}

function obterNivelRisco({
  score,
  lucroPercentual,
  quantidadeCasas,
}) {
  if (
    score >= 85 &&
    lucroPercentual >= 2 &&
    quantidadeCasas >= 2
  ) {
    return {
      titulo: "Baixo",
      descricao:
        "Boa pontuação, lucro relevante e distribuição entre múltiplas casas.",
      variante: "success",
    };
  }

  if (
    score >= 60 &&
    quantidadeCasas >= 2
  ) {
    return {
      titulo: "Moderado",
      descricao:
        "A oportunidade é interessante, mas as odds devem ser confirmadas antes da entrada.",
      variante: "warning",
    };
  }

  return {
    titulo: "Elevado",
    descricao:
      "Recomenda-se revisar disponibilidade, limites e atualização das odds.",
    variante: "danger",
  };
}

function obterRecomendacao({
  score,
  lucroPercentual,
}) {
  if (
    score >= 90 &&
    lucroPercentual >= 3
  ) {
    return {
      titulo: "Prioridade alta",
      descricao:
        "A oportunidade reúne score elevado e margem de lucro relevante.",
      variante: "success",
    };
  }

  if (score >= 70) {
    return {
      titulo: "Analisar agora",
      descricao:
        "A oportunidade apresenta bons indicadores, mas requer confirmação das odds.",
      variante: "good",
    };
  }

  if (score >= 50) {
    return {
      titulo: "Acompanhar",
      descricao:
        "Mantenha a oportunidade sob observação antes de decidir.",
      variante: "warning",
    };
  }

  return {
    titulo: "Revisar com cautela",
    descricao:
      "Os indicadores atuais não justificam prioridade elevada.",
    variante: "danger",
  };
}

function obterDecisao(surebet) {
  const decision =
    surebet?.decision &&
    typeof surebet.decision === "object"
      ? surebet.decision
      : {};

  const acao = String(
    decision.acao ??
      surebet?.decision_action ??
      "AGUARDAR",
  ).toUpperCase();

  const confianca = limitarNumero(
    decision.confianca ??
      surebet?.decision_score,
    0,
    100,
  );

  const prioridade = String(
    decision.prioridade ??
      surebet?.decision_priority ??
      "SEM_DADOS",
  ).toUpperCase();

  const motivo =
    decision.motivo ??
    surebet?.decision_reason ??
    "Nenhuma justificativa disponível.";

  if (acao === "EXECUTAR") {
    return {
      acao,
      titulo: "Executar",
      confianca,
      prioridade,
      motivo,
      variante: "execute",
      icone: CheckCircle2,
    };
  }

  if (acao === "DESCARTAR") {
    return {
      acao,
      titulo: "Descartar",
      confianca,
      prioridade,
      motivo,
      variante: "discard",
      icone: XCircle,
    };
  }

  return {
    acao: "AGUARDAR",
    titulo: "Aguardar",
    confianca,
    prioridade,
    motivo,
    variante: "wait",
    icone: Clock3,
  };
}

export default function BestSurebet({
  surebet,
}) {
  if (!surebet) {
    return (
      <section className="best-surebet">
        <div className="best-surebet-header">
          <div className="best-surebet-header__title">
            <Sparkles size={17} />

            <span>Melhor oportunidade</span>
          </div>
        </div>

        <div className="best-surebet-empty">
          <Target size={30} />

          <strong>
            Nenhuma surebet ativa
          </strong>

          <p>
            O scanner continua monitorando os mercados
            em tempo real.
          </p>
        </div>
      </section>
    );
  }

  const lucroPercentual = limitarNumero(
    surebet.lucro_percentual,
    0,
    100,
  );

  const lucroEstimado =
    surebet.lucro_estimado ??
    Number(
      surebet.retorno_garantido ?? 0,
    ) -
      Number(
        surebet.investimento_total ?? 0,
      );

  const apostas = Array.isArray(
    surebet.snapshot,
  )
    ? surebet.snapshot
    : [];

  const casas = Array.from(
    new Set(
      apostas
        .map((aposta) => aposta.casa)
        .filter(Boolean),
    ),
  );

  const score = limitarNumero(
    surebet.opportunity_score,
    0,
    100,
  );

  const intelligenceScore = limitarNumero(
    surebet.opportunity_intelligence_score,
    0,
    100,
  );

  const surebetIntelligenceScore =
    limitarNumero(
      surebet.surebet_intelligence_score,
      0,
      100,
    );

  const classificacao =
    surebet.classificacao ?? {};

  const estrelas = limitarNumero(
    classificacao.estrelas ??
      surebet.estrelas ??
      Math.round(score / 20),
    1,
    5,
  );

  const confianca =
    surebet.confianca ??
    obterNivelConfianca(score);

  const risco =
    surebet.risco ??
    obterNivelRisco({
      score,
      lucroPercentual,
      quantidadeCasas: casas.length,
    });

  const recomendacao =
    surebet.recomendacao ??
    obterRecomendacao({
      score,
      lucroPercentual,
    });

  const decisao = obterDecisao(
    surebet,
  );

  const DecisionIcon =
    decisao.icone;

  const jogo =
    surebet.jogo ??
    `${surebet.mandante ?? "Mandante"} x ${
      surebet.visitante ?? "Visitante"
    }`;

  const tendenciasSubindo =
    Number(
      surebet.surebet_intelligence
        ?.tendencias_subindo ?? 0,
    );

  const oddsAnalisadas =
    Number(
      surebet.odds_analisadas ?? 0,
    );

  return (
    <section className="best-surebet">
      <div className="best-surebet-header">
        <div className="best-surebet-header__title">
          <Sparkles size={17} />

          <span>Melhor oportunidade</span>
        </div>

        <span className="best-surebet-profit">
          +
          {formatarPercentual(
            lucroPercentual,
          )}
          %
        </span>
      </div>

      <div
        className={[
          "best-surebet-decision",
          `best-surebet-decision--${decisao.variante}`,
        ].join(" ")}
      >
        <div className="best-surebet-decision__icon">
          <DecisionIcon size={26} />
        </div>

        <div className="best-surebet-decision__content">
          <small>Decisão do sistema</small>

          <strong>
            {decisao.titulo}
          </strong>

          <p>
            {decisao.motivo}
          </p>
        </div>

        <div className="best-surebet-decision__score">
          <small>Confiança</small>

          <strong>
            {formatarPercentual(
              decisao.confianca,
            )}
            %
          </strong>

          <span>
            {decisao.prioridade
              .replaceAll("_", " ")}
          </span>
        </div>
      </div>

      <div className="best-surebet-game">
        <div>
          <span className="best-surebet-game__market">
            <ChartNoAxesCombined size={14} />

            {surebet.mercado ??
              "Mercado não informado"}
          </span>

          <h2>{jogo}</h2>
        </div>

        <div
          className={[
            "best-surebet-classification",
            `best-surebet-classification--${
              classificacao.cor ?? "info"
            }`,
          ].join(" ")}
        >
          {classificacao.titulo ??
            "Não classificada"}
        </div>
      </div>

      <div className="best-surebet-score">
        <div className="best-surebet-score__header">
          <div>
            <small>
              Opportunity Score
            </small>

            <strong>
              {score}
              <span>/100</span>
            </strong>
          </div>

          <div
            className="best-surebet-stars"
            aria-label={`${estrelas} de 5 estrelas`}
          >
            {Array.from(
              { length: 5 },
              (_, index) => (
                <span
                  key={index}
                  className={
                    index < estrelas
                      ? (
                        "best-surebet-star " +
                        "best-surebet-star--active"
                      )
                      : "best-surebet-star"
                  }
                >
                  ★
                </span>
              ),
            )}
          </div>
        </div>

        <div
          className="best-surebet-score-bar"
          role="progressbar"
          aria-label={`Opportunity Score ${score} de 100`}
          aria-valuemin="0"
          aria-valuemax="100"
          aria-valuenow={score}
        >
          <span
            style={{
              width: `${score}%`,
            }}
          />
        </div>

        <p>
          {classificacao.descricao ??
            confianca.descricao}
        </p>
      </div>

      <div className="best-surebet-intelligence-grid">
        <article>
          <small>
            Opportunity Intelligence
          </small>

          <strong>
            {formatarPercentual(
              intelligenceScore,
            )}
          </strong>

          <span>
            {surebet.prioridade ??
              "Sem prioridade"}
          </span>
        </article>

        <article>
          <small>
            Surebet Intelligence
          </small>

          <strong>
            {formatarPercentual(
              surebetIntelligenceScore,
            )}
          </strong>

          <span>
            {surebet.prioridade_surebet ??
              "Sem prioridade"}
          </span>
        </article>

        <article>
          <small>
            Tendências positivas
          </small>

          <strong>
            {tendenciasSubindo}/
            {oddsAnalisadas}
          </strong>

          <span>
            odds subindo
          </span>
        </article>
      </div>

      <div className="best-surebet-analysis-grid">
        <article
          className={[
            "best-surebet-analysis",
            `best-surebet-analysis--${
              confianca.variante ??
              confianca.cor ??
              "good"
            }`,
          ].join(" ")}
        >
          <span className="best-surebet-analysis__icon">
            <ShieldCheck size={19} />
          </span>

          <div>
            <small>Confiança</small>

            <strong>
              {confianca.titulo}
            </strong>
          </div>
        </article>

        <article
          className={[
            "best-surebet-analysis",
            `best-surebet-analysis--${
              risco.variante ??
              risco.cor ??
              "warning"
            }`,
          ].join(" ")}
        >
          <span className="best-surebet-analysis__icon">
            <TriangleAlert size={19} />
          </span>

          <div>
            <small>Risco operacional</small>

            <strong>
              {risco.titulo}
            </strong>
          </div>
        </article>

        <article
          className={[
            "best-surebet-analysis",
            `best-surebet-analysis--${
              recomendacao.variante ??
              recomendacao.cor ??
              "good"
            }`,
          ].join(" ")}
        >
          <span className="best-surebet-analysis__icon">
            <BrainCircuit size={19} />
          </span>

          <div>
            <small>Recomendação</small>

            <strong>
              {recomendacao.titulo}
            </strong>
          </div>
        </article>
      </div>

      <div className="best-surebet-financial">
        <article>
          <span>
            <CircleDollarSign size={17} />
            Investimento
          </span>

          <strong>
            {formatarMoeda(
              surebet.investimento_total,
            )}
          </strong>
        </article>

        <article>
          <span>
            <Gauge size={17} />
            Retorno garantido
          </span>

          <strong>
            {formatarMoeda(
              surebet.retorno_garantido,
            )}
          </strong>
        </article>

        <article>
          <span>
            <Target size={17} />
            Lucro estimado
          </span>

          <strong>
            {formatarMoeda(
              lucroEstimado,
            )}
          </strong>
        </article>
      </div>

      <div className="best-surebet-intelligence">
        <div className="best-surebet-intelligence__icon">
          <BrainCircuit size={21} />
        </div>

        <div>
          <strong>
            Análise da oportunidade
          </strong>

          <p>
            {recomendacao.descricao}{" "}
            {risco.descricao}
          </p>
        </div>
      </div>

      {casas.length > 0 && (
        <div className="best-surebet-houses">
          <div>
            <Building2 size={17} />

            <small>
              Casas utilizadas
            </small>
          </div>

          <strong>
            {casas.join(" • ")}
          </strong>
        </div>
      )}

      <a
        className="best-surebet-details"
        href="#surebets-ativas"
      >
        Ver oportunidade completa

        <ArrowRight size={17} />
      </a>
    </section>
  );
}