function normalizarLista(valor) {
  return Array.isArray(valor)
    ? valor
    : [];
}

function normalizarNumero(valor) {
  const numero = Number(valor);

  return Number.isFinite(numero)
    ? numero
    : 0;
}

function normalizarTexto(
  valor,
  padrao = "",
) {
  const texto = String(
    valor ?? "",
  ).trim();

  return texto || padrao;
}

function normalizarDirecao(valor) {
  const direcao = normalizarTexto(
    valor,
    "INDEFINIDA",
  ).toUpperCase();

  if (
    direcao === "SUBINDO" ||
    direcao === "CAINDO" ||
    direcao === "ESTAVEL"
  ) {
    return direcao;
  }

  return "INDEFINIDA";
}

function obterStatusVisual(direcao) {
  if (direcao === "SUBINDO") {
    return "up";
  }

  if (direcao === "CAINDO") {
    return "down";
  }

  return "neutral";
}

function normalizarData(valor) {
  if (!valor) {
    return null;
  }

  const data = new Date(valor);

  if (Number.isNaN(data.getTime())) {
    return null;
  }

  return data.toISOString();
}

function normalizarItemHeatmap(
  item,
  indice,
) {
  const trend =
    item?.trend &&
    typeof item.trend === "object"
      ? item.trend
      : {};

  const trendIntelligence =
    item?.trend_intelligence &&
    typeof item.trend_intelligence === "object"
      ? item.trend_intelligence
      : {};

  const direcao = normalizarDirecao(
    trend.direcao,
  );

  const valorAtual = normalizarNumero(
    item?.valor_atual ??
      item?.odd,
  );

  const valorSnapshot = normalizarNumero(
    item?.odd,
  );

  return {
    id:
      item?.odd_id ??
      `${normalizarTexto(
        item?.casa,
        "casa",
      )}-${normalizarTexto(
        item?.resultado,
        "resultado",
      )}-${indice}`,

    oddId: item?.odd_id ?? null,

    casa: normalizarTexto(
      item?.casa,
      "Casa não informada",
    ),

    resultado: normalizarTexto(
      item?.resultado,
      "Resultado não informado",
    ),

    mercado: normalizarTexto(
      item?.mercado,
      "Mercado não informado",
    ),

    valorAtual,

    valorSnapshot,

    variacaoAbsoluta: normalizarNumero(
      valorAtual - valorSnapshot,
    ),

    direcao,

    statusVisual: obterStatusVisual(
      direcao,
    ),

    forca: normalizarNumero(
      trend.forca,
    ),

    variacaoMedia: normalizarNumero(
      trend.variacao_media,
    ),

    trendStatus: normalizarTexto(
      trend.status,
      "SEM_DADOS",
    ),

    trendDescricao: normalizarTexto(
      trend.descricao,
      "Sem informações de tendência.",
    ),

    trendScore: normalizarNumero(
      trendIntelligence.score,
    ),

    trendPrioridade: normalizarTexto(
      trendIntelligence.prioridade,
      "SEM_DADOS",
    ),

    alerta: Boolean(
      trendIntelligence.alerta,
    ),

    quantidadeRegistros: Math.max(
      0,
      Math.trunc(
        normalizarNumero(
          item?.quantidade_registros_historicos,
        ),
      ),
    ),

    ultimaAtualizacao: normalizarData(
      item?.ultima_atualizacao,
    ),
  };
}

export function montarDadosHeatmap(
  surebet,
) {
  const snapshot = normalizarLista(
    surebet?.snapshot,
  );

  return snapshot.map(
    normalizarItemHeatmap,
  );
}

export function ordenarDadosHeatmap(
  dados,
) {
  return [...normalizarLista(dados)].sort(
    (a, b) => {
      if (b.forca !== a.forca) {
        return b.forca - a.forca;
      }

      if (
        b.trendScore !==
        a.trendScore
      ) {
        return (
          b.trendScore -
          a.trendScore
        );
      }

      return (
        b.valorAtual -
        a.valorAtual
      );
    },
  );
}

export function filtrarDadosHeatmap(
  dados,
  filtros = {},
) {
  const casa = normalizarTexto(
    filtros.casa,
  ).toLowerCase();

  const resultado = normalizarTexto(
    filtros.resultado,
  ).toLowerCase();

  const direcao = normalizarTexto(
    filtros.direcao,
  ).toUpperCase();

  return normalizarLista(dados).filter(
    (item) => {
      const atendeCasa =
        !casa ||
        item.casa
          .toLowerCase()
          .includes(casa);

      const atendeResultado =
        !resultado ||
        item.resultado
          .toLowerCase()
          .includes(resultado);

      const atendeDirecao =
        !direcao ||
        item.direcao === direcao;

      return (
        atendeCasa &&
        atendeResultado &&
        atendeDirecao
      );
    },
  );
}

export function gerarResumoHeatmap(
  dados,
) {
  const lista = normalizarLista(
    dados,
  );

  const subindo = lista.filter(
    (item) =>
      item.direcao === "SUBINDO",
  ).length;

  const caindo = lista.filter(
    (item) =>
      item.direcao === "CAINDO",
  ).length;

  const estaveis = lista.filter(
    (item) =>
      item.direcao === "ESTAVEL" ||
      item.direcao === "INDEFINIDA",
  ).length;

  const alertas = lista.filter(
    (item) => item.alerta,
  ).length;

  const forcaMedia =
    lista.length > 0
      ? (
        lista.reduce(
          (total, item) =>
            total + item.forca,
          0,
        ) / lista.length
      )
      : 0;

  return {
    total: lista.length,
    subindo,
    caindo,
    estaveis,
    alertas,
    forcaMedia: Number(
      forcaMedia.toFixed(1),
    ),
  };
}

export function prepararHeatmap(
  surebet,
  filtros = {},
) {
  const normalizados =
    montarDadosHeatmap(
      surebet,
    );

  const filtrados =
    filtrarDadosHeatmap(
      normalizados,
      filtros,
    );

  const ordenados =
    ordenarDadosHeatmap(
      filtrados,
    );

  return {
    dados: ordenados,
    resumo: gerarResumoHeatmap(
      ordenados,
    ),
  };
}