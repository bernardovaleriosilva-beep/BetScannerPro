import { useEffect } from "react";

import { useNotification } from "../context/NotificationContext";
import websocketService from "../services/websocketService";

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

export default function useRealtimeAlerts() {
  const { addNotification } = useNotification();

  useEffect(() => {
    websocketService.connect();

    const unsubscribe =
      websocketService.subscribe((evento) => {
        if (
          evento?.tipo !== "nova_surebet" &&
          evento?.tipo !== "surebet_atualizada" &&
          evento?.tipo !== "alerta"
        ) {
          return;
        }

        const dados = evento.dados ?? evento;

        const alertas = Array.isArray(dados.alertas)
          ? dados.alertas
          : [];

        if (alertas.length === 0) {
          return;
        }

        const lucro = formatarPercentual(
          dados.lucro_percentual,
        );

        addNotification({
          type: "success",
          title:
            evento.tipo === "surebet_atualizada"
              ? "Alertas da surebet atualizada"
              : "Nova oportunidade inteligente",
          message: `${alertas.join(" • ")} • +${lucro}%`,
          duration: 7000,
        });
      });

    return unsubscribe;
  }, [addNotification]);
}