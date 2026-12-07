const API_BASE = import.meta.env.VITE_API_BASE || "";

async function parseJson(res) {
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  return res.json();
}

export async function startSelection(payload) {
  const res = await fetch(`${API_BASE}/selection/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return parseJson(res);
}

export async function getState(taskId) {
  const res = await fetch(`${API_BASE}/selection/${taskId}/state`);
  return parseJson(res);
}

export async function resumeSelection(taskId, body) {
  const res = await fetch(`${API_BASE}/selection/${taskId}/resume`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return parseJson(res);
}

export async function getReport(taskId) {
  const res = await fetch(`${API_BASE}/selection/${taskId}/report`);
  return parseJson(res);
}
