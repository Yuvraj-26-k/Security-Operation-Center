import { eventsSocketURL, getAccessToken } from "../api/client";

type EventCallback = (event: unknown) => void;

class WebSocketService {
  private socket: WebSocket | null = null;
  private listeners = new Set<EventCallback>();
  private reconnectTimer: number | null = null;

  connect() {
    const token = getAccessToken();
    if (!token || this.socket) return;

    const socket = new WebSocket(eventsSocketURL());
    this.socket = socket;
    socket.onopen = () => socket.send(token);
    socket.onmessage = (message) => {
      try {
        const event = JSON.parse(message.data);
        if (event?.type !== "authenticated") {
          this.listeners.forEach((listener) => listener(event));
        }
      } catch {
        // An invalid event cannot be rendered by subscribers.
      }
    };
    socket.onclose = (event) => {
      if (this.socket !== socket) return;
      this.socket = null;
      if (event.code === 1008) {
        if (getAccessToken() === token) window.dispatchEvent(new Event("soc:session-expired"));
        return;
      }
      this.reconnectTimer = window.setTimeout(() => {
        this.reconnectTimer = null;
        this.connect();
      }, 3000);
    };
    socket.onerror = () => socket.close();
  }

  subscribe(callback: EventCallback) {
    this.listeners.add(callback);
    return () => {
      this.listeners.delete(callback);
    };
  }

  disconnect() {
    if (this.reconnectTimer !== null) {
      window.clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    const socket = this.socket;
    this.socket = null;
    socket?.close();
  }
}

export default new WebSocketService();
