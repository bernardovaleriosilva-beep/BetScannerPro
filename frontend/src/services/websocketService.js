const WS_URL = "ws://127.0.0.1:8000/ws";
const TEMPO_RECONEXAO = 3_000;

class WebSocketService {
  constructor() {
    this.socket = null;
    this.listeners = new Set();
    this.connected = false;
    this.reconnectTimer = null;
    this.shouldReconnect = true;
  }

  connect() {
    if (
      this.socket &&
      (
        this.socket.readyState === WebSocket.OPEN ||
        this.socket.readyState === WebSocket.CONNECTING
      )
    ) {
      return;
    }

    this.shouldReconnect = true;
    this.socket = new WebSocket(WS_URL);

    this.socket.onopen = () => {
      this.connected = true;

      console.log("🟢 WebSocket conectado");
    };

    this.socket.onmessage = (event) => {
      try {
        const dados = JSON.parse(event.data);

        this.listeners.forEach((listener) => {
          listener(dados);
        });
      } catch (error) {
        console.error(
          "Mensagem WebSocket inválida:",
          error,
        );
      }
    };

    this.socket.onerror = (error) => {
      console.error(
        "Erro WebSocket:",
        error,
      );
    };

    this.socket.onclose = () => {
      this.connected = false;
      this.socket = null;

      console.log("🔴 WebSocket desconectado");

      if (this.shouldReconnect) {
        this.agendarReconexao();
      }
    };
  }

  agendarReconexao() {
    if (this.reconnectTimer) {
      return;
    }

    this.reconnectTimer = window.setTimeout(
      () => {
        this.reconnectTimer = null;
        this.connect();
      },
      TEMPO_RECONEXAO,
    );
  }

  subscribe(callback) {
    this.listeners.add(callback);

    return () => {
      this.listeners.delete(callback);
    };
  }

  send(message) {
    if (
      this.socket?.readyState === WebSocket.OPEN
    ) {
      this.socket.send(message);
      return true;
    }

    return false;
  }

  disconnect() {
    this.shouldReconnect = false;
    this.connected = false;

    if (this.reconnectTimer) {
      window.clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }

    if (this.socket) {
      this.socket.close();
      this.socket = null;
    }
  }
}

export default new WebSocketService();