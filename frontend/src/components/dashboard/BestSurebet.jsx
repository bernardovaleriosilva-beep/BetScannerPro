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

function gerarEstrelas(quantidade) {
  const total = Math.max(
    1,
    Math.min(5, Number(quantidade) || 1),
  );

  return "★".repeat(total) + "☆".repeat(5 - total);
}

export default function BestSurebet({ surebet }) {
  if (!surebet) {
    return (
      <section className="best-surebet">
        <div className="best-surebet-header">
          <span>⭐ Melhor oportunidade</span>
        </div>

        <div className="best-surebet-empty">
          Nenhuma surebet ativa neste momento.
        </div>
      </section>
    );
  }

  const lucroEstimado =
    surebet.lucro_estimado ??
    Number(surebet.retorno_garantido ?? 0) -
      Number(surebet.investimento_total ?? 0);

  const casas = Array.from(
    new Set(
      (Array.isArray(surebet.snapshot)
        ? surebet.snapshot
        : []
      )
        .map((aposta) => aposta.casa)
        .filter(Boolean),
    ),
  );

  const score = Math.max(
    0,
    Math.min(
      100,
      Number(surebet.opportunity_score ?? 0),
    ),
  );

  const classificacao = surebet.classificacao ?? {};

  const estrelas =
    classificacao.estrelas ??
    surebet.estrelas ??
    1;

  return (
    <section className="best-surebet">
      <div className="best-surebet-header">
        <span>⭐ Melhor oportunidade</span>

        <span className="profit">
          +{formatarPercentual(surebet.lucro_percentual)}%
        </span>
      </div>

      <div className="best-surebet-ai">
        <div className="best-surebet-ai__topo">
          <div>
            <small>Opportunity Score</small>

            <strong>
              {score}
              <span>/100</span>
            </strong>
          </div>

          <div
            className={[
              "best-surebet-classificacao",
              `best-surebet-classificacao--${
                classificacao.cor ?? "info"
              }`,
            ].join(" ")}
          >
            {classificacao.titulo ?? "Não classificada"}
          </div>
        </div>

        <div className="best-surebet-stars">
          {gerarEstrelas(estrelas)}
        </div>

        <div
          className="best-surebet-score-bar"
          aria-label={`Opportunity Score ${score} de 100`}
        >
          <span
            style={{
              width: `${score}%`,
            }}
          />
        </div>

        <p className="best-surebet-ai__descricao">
          {classificacao.descricao ??
            "Ainda não há análise inteligente disponível."}
        </p>
      </div>

      <h2>
        {surebet.jogo ??
          `${surebet.mandante ?? "Mandante"} x ${
            surebet.visitante ?? "Visitante"
          }`}
      </h2>

      <p className="market">
        Mercado: {surebet.mercado ?? "Não informado"}
      </p>

      <div className="financial">
        <div>
          <small>Investimento</small>
          <strong>
            {formatarMoeda(surebet.investimento_total)}
          </strong>
        </div>

        <div>
          <small>Retorno garantido</small>
          <strong>
            {formatarMoeda(surebet.retorno_garantido)}
          </strong>
        </div>

        <div>
          <small>Lucro estimado</small>
          <strong>{formatarMoeda(lucroEstimado)}</strong>
        </div>
      </div>

      {casas.length > 0 && (
        <div className="best-surebet-casas">
          <small>Casas utilizadas</small>
          <strong>{casas.join(" • ")}</strong>
        </div>
      )}

      <a
        className="best-surebet-details"
        href="#surebets-ativas"
      >
        Ver detalhes
      </a>
    </section>
  );
}