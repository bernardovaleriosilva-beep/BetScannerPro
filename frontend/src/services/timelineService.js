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

function normalizarData(valor) {
  if (!valor) {
    return null;
  }

  const data = new Date(valor);

  if (Number.isNaN(data.getTime())) {
    return null;
  }

  return data;
}

function calcularVariacaoPercentual(
  valorAnterior,
  valorAtual,
) {
  const anterior = normalizarNumero(
    valorAnterior,
  );

  const atual = normalizarNumero(
    valorAtual,
  );

  if (anterior === 0) {
    return 0;
  }

  return (
    (atual - anterior) /
    anterior
  ) * 100;
}

function calcularDesvioPadrao(
  valores,
) {
  if (valores.length < 2) {
    return 0;
  }

  const media =
    valores.reduce(
      (total, valor) =>
        total + valor,
      0,
    ) / valores.length;

  const variancia =
    valores.reduce(
      (total, valor) =>
        total +
        Math.pow(
          valor - media,
          2,
        ),
      0,
    ) / valores.length;

  return Math.sqrt(
    variancia,
  );
}

function classificarVolatilidade(
  desvioPercentual,
) {
  if (desvioPercentual >= 3) {
    return "ALTA";
  }

  if (desvioPercentual >= 1) {
    return "MEDIA";
  }

  return "BAIXA";
}

function classificarDirecao(
  variacaoPercentual,
) {
  if (variacaoPercentual > 0.25) {
    return "SUBINDO";
  }

  if (variacaoPercentual < -0.25) {
    return "CAINDO";
  }

  return "ESTAVEL";
}

function normalizarHistorico(
  historico,
) {
  return normalizarLista(
    historico,
  )
    .map((item, indice) => {
      const data = normalizarData(
        item?.data_hora,
      );

      return {
        id:
          item?.id ??
          `${indice}-${item?.data_hora ?? "sem-data"}`,

        oddId:
          item?.odd_id ??
          null,

        valor: normalizarNumero(
          item?.valor,
        ),

        dataHora:
          data?.toISOString() ??
          null,

        timestamp:
          data?.getTime() ??
          indice,
      };
    })
    .filter(
      (item) =>
        item.valor > 0,
    )
    .sort(
      (a, b) =>
        a.timestamp -
        b.timestamp,
    );
}

function calcularMudancas(
  historico,
) {
  const mudancas = [];

  for (
    let indice = 1;
    indice < historico.length;
    indice += 1
  ) {
    const anterior =
      historico[indice - 1];

    const atual =
      historico[indice];

    const variacaoAbsoluta =
      atual.valor -
      anterior.valor;

    const variacaoPercentual =
      calcularVariacaoPercentual(
        anterior.valor,
        atual.valor,
      );

    const tempoMs =
      atual.timestamp -
      anterior.timestamp;

    const tempoMinutos =
      tempoMs > 0
        ? tempoMs / 60_000
        : 0;

    const velocidadePorMinuto =
      tempoMinutos > 0
        ? variacaoPercentual /
          tempoMinutos
        : 0;

    mudancas.push({
      indice,
      valorAnterior:
        anterior.valor,
      valorAtual:
        atual.valor,
      variacaoAbsoluta,
      variacaoPercentual,
      velocidadePorMinuto,
      dataHora:
        atual.dataHora,
    });
  }

  return mudancas;
}

function obterMaiorAlta(
  mudancas,
) {
  const altas = mudancas.filter(
    (mudanca) =>
      mudanca.variacaoPercentual > 0,
  );

  if (altas.length === 0) {
    return null;
  }

  return altas.reduce(
    (maior, atual) =>
      atual.variacaoPercentual >
      maior.variacaoPercentual
        ? atual
        : maior,
  );
}

function obterMaiorQueda(
  mudancas,
) {
  const quedas = mudancas.filter(
    (mudanca) =>
      mudanca.variacaoPercentual < 0,
  );

  if (quedas.length === 0) {
    return null;
  }

  return quedas.reduce(
    (maior, atual) =>
      atual.variacaoPercentual <
      maior.variacaoPercentual
        ? atual
        : maior,
  );
}

function calcularVelocidadeMedia(
  mudancas,
) {
  if (mudancas.length === 0) {
    return 0;
  }

  const soma =
    mudancas.reduce(
      (total, mudanca) =>
        total +
        mudanca.velocidadePorMinuto,
      0,
    );

  return soma /
    mudancas.length;
}

function calcularIntervaloMedio(
  historico,
) {
  if (historico.length < 2) {
    return 0;
  }

  const intervalos = [];

  for (
    let indice = 1;
    indice < historico.length;
    indice += 1
  ) {
    const intervaloMs =
      historico[indice].timestamp -
      historico[indice - 1]
        .timestamp;

    if (intervaloMs > 0) {
      intervalos.push(
        intervaloMs / 60_000,
      );
    }
  }

  if (intervalos.length === 0) {
    return 0;
  }

  return (
    intervalos.reduce(
      (total, intervalo) =>
        total + intervalo,
      0,
    ) / intervalos.length
  );
}

function calcularVolatilidade(
  valores,
) {
  if (valores.length < 2) {
    return {
      valor: 0,
      percentual: 0,
      nivel: "SEM_DADOS",
    };
  }

  const media =
    valores.reduce(
      (total, valor) =>
        total + valor,
      0,
    ) / valores.length;

  const desvioPadrao =
    calcularDesvioPadrao(
      valores,
    );

  const percentual =
    media > 0
      ? (
        desvioPadrao /
        media
      ) * 100
      : 0;

  return {
    valor: desvioPadrao,
    percentual,
    nivel:
      classificarVolatilidade(
        percentual,
      ),
  };
}

export function prepararTimeline(
  historico,
) {
  const dados =
    normalizarHistorico(
      historico,
    );

  if (dados.length === 0) {
    return {
      dados: [],
      resumo: {
        totalRegistros: 0,
        valorInicial: 0,
        valorAtual: 0,
        valorMinimo: 0,
        valorMaximo: 0,
        variacaoAbsoluta: 0,
        variacaoPercentual: 0,
        direcao: "SEM_DADOS",
        velocidadeMedia: 0,
        intervaloMedioMinutos: 0,
        volatilidade: {
          valor: 0,
          percentual: 0,
          nivel: "SEM_DADOS",
        },
        maiorAlta: null,
        maiorQueda: null,
      },
    };
  }

  const valores = dados.map(
    (item) => item.valor,
  );

  const valorInicial =
    valores[0];

  const valorAtual =
    valores[
      valores.length - 1
    ];

  const valorMinimo =
    Math.min(...valores);

  const valorMaximo =
    Math.max(...valores);

  const variacaoAbsoluta =
    valorAtual -
    valorInicial;

  const variacaoPercentual =
    calcularVariacaoPercentual(
      valorInicial,
      valorAtual,
    );

  const mudancas =
    calcularMudancas(
      dados,
    );

  const maiorAlta =
    obterMaiorAlta(
      mudancas,
    );

  const maiorQueda =
    obterMaiorQueda(
      mudancas,
    );

  const velocidadeMedia =
    calcularVelocidadeMedia(
      mudancas,
    );

  const intervaloMedioMinutos =
    calcularIntervaloMedio(
      dados,
    );

  const volatilidade =
    calcularVolatilidade(
      valores,
    );

  return {
    dados: dados.map(
      (item) => ({
        id: item.id,
        odd_id: item.oddId,
        valor: item.valor,
        data_hora:
          item.dataHora,
      }),
    ),

    resumo: {
      totalRegistros:
        dados.length,

      valorInicial,

      valorAtual,

      valorMinimo,

      valorMaximo,

      variacaoAbsoluta,

      variacaoPercentual,

      direcao:
        classificarDirecao(
          variacaoPercentual,
        ),

      velocidadeMedia,

      intervaloMedioMinutos,

      volatilidade,

      maiorAlta,

      maiorQueda,
    },
  };
}

export function prepararTimelineDaAnalise(
  analise,
) {
  const historico =
    normalizarLista(
      analise?.historico,
    );

  const timeline =
    prepararTimeline(
      historico,
    );

  return {
    ...timeline,

    odd:
      analise?.odd ??
      null,

    estatisticas:
      analise?.estatisticas ??
      null,

    previsao:
      analise?.previsao ??
      null,

    trend:
      analise?.trend ??
      null,

    trendIntelligence:
      analise?.trend_intelligence ??
      null,
  };
}

export function obterResumoVisual(
  resumo,
) {
  if (!resumo) {
    return {
      titulo: "Sem dados",
      descricao:
        "Ainda não há histórico suficiente.",
      classe: "neutral",
    };
  }

  if (
    resumo.direcao === "SUBINDO"
  ) {
    return {
      titulo: "Tendência de alta",
      descricao:
        "A odd apresenta valorização no período analisado.",
      classe: "up",
    };
  }

  if (
    resumo.direcao === "CAINDO"
  ) {
    return {
      titulo: "Tendência de queda",
      descricao:
        "A odd apresenta redução no período analisado.",
      classe: "down",
    };
  }

  return {
    titulo: "Mercado estável",
    descricao:
      "A odd apresenta pouca variação no período analisado.",
    classe: "neutral",
  };
}