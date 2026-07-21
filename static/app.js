/**
 * Shared WebSocket client for the display and admin pages.
 * Auto-reconnects with exponential backoff since the kiosk display has
 * no user available to manually refresh a dropped connection.
 */
function connectWS(onMessage, onStatus) {
  let ws;
  let retryDelay = 1000;
  const maxDelay = 10000;

  function connect() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    ws = new WebSocket(`${proto}//${location.host}/ws`);

    ws.onopen = () => {
      retryDelay = 1000;
      if (onStatus) onStatus(true);
    };
    ws.onmessage = (event) => {
      onMessage(JSON.parse(event.data));
    };
    ws.onclose = () => {
      if (onStatus) onStatus(false);
      setTimeout(connect, retryDelay);
      retryDelay = Math.min(retryDelay * 2, maxDelay);
    };
    ws.onerror = () => {
      ws.close();
    };
  }

  connect();

  return {
    send(obj) {
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify(obj));
      }
    },
  };
}

function formatSeconds(totalSeconds) {
  const s = Math.max(0, Math.floor(totalSeconds));
  const hrs = Math.floor(s / 3600);
  const mins = Math.floor((s % 3600) / 60);
  const secs = s % 60;
  const pad = (n) => String(n).padStart(2, "0");
  return hrs > 0 ? `${pad(hrs)}:${pad(mins)}:${pad(secs)}` : `${pad(mins)}:${pad(secs)}`;
}
