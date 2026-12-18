const DAEMON_URL = "http://127.0.0.1:49152/capture";
// Match this token with KEYCLIP_BRIDGE_TOKEN in daemon/config.py
const BRIDGE_TOKEN = "local-dev-bridge-secret-change-me";

chrome.runtime.onMessage.addListener((message) => {
  if (message.type !== "CLIPBOARD_CAPTURE") return;

  fetch(DAEMON_URL, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Authorization": `Bearer ${BRIDGE_TOKEN}`
    },
    body: JSON.stringify(message.payload)
  }).catch(() => {
    // Daemon offline or unreachable; fail silently without disrupting browsing
  });
});
