import { useEffect } from "react";

import { useNotification } from "../context/NotificationContext";
import websocketService from "../services/websocketService";

function formatarPercentual(valor) {
  const numero = Number(valor);

  if (!Number.isFinite(numero)) {
    return null;
  }

  return numero.toLocaleString("pt-BR", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

function criarNotificacao(evento) {
  if (!evento?.tipo) {
    return null;
  }

  if (evento.tipo === "nova_surebet") {
    const lucro = formatarPercentual(
      evento.lucro_percentual,
    );

    return {
      type: "success",
      title: "Nova surebet encontrada",
      message: lucro
        ? `Lucro garantido de +${lucro}%.`
        : "Uma nova oportunidade foi encontrada.",
    };
  }

  if (evento.tipo === "surebet_atualizada") {
    const lucro = formatarPercentual(
      evento.lucro_percentual,
    );

    return {
      type: "warning",
      title: "Surebet atualizada",
      message: lucro
        ? `Novo lucro estimado: +${lucro}%.`
        : "Os dados da oportunidade foram atualizados.",
    };
  }

  if (evento.tipo === "surebet_desativada") {
    return {
      type: "danger",
      title: "Surebet encerrada",
      message: `A oportunidade do mercado ${
        evento.mercado ?? "não informado"
      } deixou de estar ativa.`,
    };
  }

  if (evento.tipo === "scanner_erro") {
    return {
      type: "danger",
      title: "Erro no scanner",
      message:
        evento.mensagem ??
        "O scanner encontrou um erro durante a execução.",
      duration: 8000,
    };
  }

  return null;
}

export default function useRealtimeNotifications() {
  const { addNotification } = useNotification();

  useEffect(() => {
    websocketService.connect();

    const unsubscribe =
      websocketService.subscribe((evento) => {
        const notificacao =
          criarNotificacao(evento);

        if (notificacao) {
          addNotification(notificacao);
        }
      });

    return unsubscribe;
  }, [addNotification]);
}