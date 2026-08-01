import { useEffect } from "react";

import { useSystemStatus } from "../context/SystemStatusContext";
import websocketService from "../services/websocketService";

export default function useRealtimeStatus() {
  const { setStatus } = useSystemStatus();

  useEffect(() => {
    websocketService.connect();

    const verificarConexao = window.setInterval(() => {
      setStatus((atual) => ({
        ...atual,
        websocket: websocketService.connected,
      }));
    }, 1000);

    const unsubscribe =
      websocketService.subscribe((evento) => {
        if (
          evento.tipo === "conexao" &&
          evento.status === "conectado"
        ) {
          setStatus((atual) => ({
            ...atual,
            websocket: true,
            api: true,
            frontend: true,
          }));

          return;
        }

        if (evento.tipo === "scanner_concluido") {
          setStatus((atual) => ({
            ...atual,
            scanner: true,
            banco: true,
            api: true,
          }));

          return;
        }

        if (evento.tipo === "scanner_erro") {
          setStatus((atual) => ({
            ...atual,
            scanner: false,
          }));
        }
      });

    return () => {
      window.clearInterval(verificarConexao);
      unsubscribe();
    };
  }, [setStatus]);
}