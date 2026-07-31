const API_BASE = import.meta.env.VITE_API_BASE || "";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!res.ok) {
    const payload = await res.json().catch(() => ({}));
    throw new Error(payload.detail || `Request failed with ${res.status}`);
  }

  return res.json();
}

export const api = {
  getEvents: () => request("/api/events"),
  updateEvent: (id, patch) =>
    request(`/api/events/${id}`, {
      method: "PATCH",
      body: JSON.stringify(patch),
    }),
  addEventNote: (id, payload) =>
    request(`/api/events/${id}/notes`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  addEventReview: (id, payload) =>
    request(`/api/events/${id}/reviews`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getDashboard: () => request("/api/dashboard"),
  getSops: () => request("/api/sops"),
  createSop: (payload) =>
    request("/api/sops", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateSop: (id, patch) =>
    request(`/api/sops/${id}`, {
      method: "PATCH",
      body: JSON.stringify(patch),
    }),
  askAi: (payload) =>
    request("/api/ai/summarize", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
