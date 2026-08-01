import { useEffect } from "react";

import { useNotifications } from "../context/NotificationContext";

const WS_URL = "ws://127.0.0.1:8000/ws";

export default function useRealtimeAlerts() {
  const { adicionarNotificacao } = useNotifications();

  useEffect(() => {
    const ws = new WebSocket(WS_URL);

    ws.onmessage = (evento) => {
      try {
        const mensagem = JSON.parse(evento.data);

        if (mensagem.tipo !== "alerta") {
          return;
        }

        const alerta = mensagem.dados;

        adicionarNotificacao({
          tipo: "success",
          titulo: "Nova oportunidade",
          mensagem: `${alerta.jogo} • +${alerta.lucro_percentual}%`,
        });
      } catch (erro) {
        console.error("Erro ao processar alerta:", erro);
      }
    };

    return () => {
      ws.close();
    };
  }, [adicionarNotificacao]);
}