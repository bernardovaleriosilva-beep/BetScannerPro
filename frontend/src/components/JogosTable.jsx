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

function obterStatusClasse(status) {
  const statusNormalizado = String(status ?? "")
    .trim()
    .toLowerCase();

  if (
    statusNormalizado.includes("ao vivo") ||
    statusNormalizado.includes("live") ||
    statusNormalizado.includes("in_play")
  ) {
    return "status status-ao-vivo";
  }

  if (
    statusNormalizado.includes("finalizado") ||
    statusNormalizado.includes("finished") ||
    statusNormalizado.includes("encerrado")
  ) {
    return "status status-finalizado";
  }

  if (
    statusNormalizado.includes("cancelado") ||
    statusNormalizado.includes("cancelled")
  ) {
    return "status status-cancelado";
  }

  return "status status-agendado";
}

function obterTextoStatus(jogo) {
  if (jogo.status) {
    return jogo.status;
  }

  if (jogo.ativo === false) {
    return "Inativo";
  }

  return "Agendado";
}

export default function JogosTable({ jogos }) {
  return (
    <section className="secao">
      <div className="titulo-secao">
        <div>
          <p className="subtitulo-secao">
            Monitoramento
          </p>

          <h2>Jogos encontrados</h2>
        </div>

        <span>
          {jogos.length}{" "}
          {jogos.length === 1
            ? "jogo monitorado"
            : "jogos monitorados"}
        </span>
      </div>

      {jogos.length === 0 ? (
        <div className="vazio">
          Nenhum jogo encontrado no momento.
        </div>
      ) : (
        <div className="tabela-container">
          <table className="tabela">
            <thead>
              <tr>
                <th>Jogo</th>
                <th>Esporte</th>
                <th>Início</th>
                <th>Odds</th>
                <th>Casas</th>
                <th>Surebet</th>
                <th>Status</th>
                <th>Atualização</th>
              </tr>
            </thead>

            <tbody>
              {jogos.map((jogo) => {
                const quantidadeOdds =
                  jogo.quantidade_odds ??
                  jogo.total_odds ??
                  0;

                const quantidadeCasas =
                  jogo.quantidade_casas ??
                  jogo.total_casas ??
                  0;

                const possuiSurebet =
                  Boolean(jogo.possui_surebet) ||
                  Number(jogo.surebets_ativas ?? 0) > 0;

                const maiorLucro =
                  jogo.maior_lucro_percentual ??
                  jogo.lucro_percentual;

                return (
                  <tr key={jogo.id}>
                    <td>
                      <div className="jogo-info">
                        <strong>
                          {jogo.mandante ??
                            "Mandante não informado"}
                        </strong>

                        <span>×</span>

                        <strong>
                          {jogo.visitante ??
                            "Visitante não informado"}
                        </strong>
                      </div>
                    </td>

                    <td>
                      {jogo.esporte ?? "Não informado"}
                    </td>

                    <td>
                      {formatarData(jogo.inicio)}
                    </td>

                    <td>{quantidadeOdds}</td>

                    <td>{quantidadeCasas}</td>

                    <td>
                      {possuiSurebet ? (
                        <div className="indicador-surebet">
                          <strong>Sim</strong>

                          {maiorLucro != null && (
                            <span>
                              +
                              {formatarNumero(
                                maiorLucro,
                              )}
                              %
                            </span>
                          )}
                        </div>
                      ) : (
                        <span className="sem-surebet">
                          Não
                        </span>
                      )}
                    </td>

                    <td>
                      <span
                        className={obterStatusClasse(
                          obterTextoStatus(jogo),
                        )}
                      >
                        {obterTextoStatus(jogo)}
                      </span>
                    </td>

                    <td>
                      {formatarData(
                        jogo.ultima_atualizacao,
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}