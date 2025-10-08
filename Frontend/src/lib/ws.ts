import { WS_URL } from "./config";

type Listener = (msg: any) => void;

let socket: WebSocket | null = null;
let listeners: { type: string | null; fn: Listener }[] = [];
let connListeners: ((connected: boolean) => void)[] = [];

function notifyConn(state: boolean) {
  connListeners.forEach((fn) => {
    try { fn(state); } catch {}
  });
}

export function connect() {
  if (socket && (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING)) {
    return socket;
  }
  socket = new WebSocket(WS_URL);

  socket.addEventListener("open", () => {
    notifyConn(true);
    // subscribe to all channels by default for dashboard
    try { socket?.send(JSON.stringify({ type: "subscribe", subscriptions: ["zones", "routes", "incidents", "system", "all"] })); } catch {}
  });

  socket.addEventListener("close", () => {
    notifyConn(false);
    // simple retry after delay
    setTimeout(() => connect(), 1000);
  });

  socket.addEventListener("error", () => {
    notifyConn(false);
  });

  socket.addEventListener("message", (ev) => {
    let data: any;
    try { data = JSON.parse(ev.data); } catch { return; }
    const mtype = data?.type ?? null;
    listeners.forEach(({ type, fn }) => {
      if (!type || type === mtype) {
        try { fn(data); } catch {}
      }
    });
  });

  return socket;
}

export function subscribe(type: string | null, fn: Listener) {
  listeners.push({ type, fn });
  return () => {
    listeners = listeners.filter((l) => l.fn !== fn);
  };
}

export function onConnection(fn: (connected: boolean) => void) {
  connListeners.push(fn);
  return () => {
    connListeners = connListeners.filter((f) => f !== fn);
  };
}

