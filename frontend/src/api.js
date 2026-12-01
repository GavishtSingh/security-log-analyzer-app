// Thin client for the FastAPI backend. The JWT lives in sessionStorage, so it is
// cleared when the browser tab closes, and the server also expires it after 30 minutes.
const TOKEN_KEY = "sla_session";

export function loadSession() {
  try {
    return JSON.parse(sessionStorage.getItem(TOKEN_KEY)) || null;
  } catch {
    return null;
  }
}

export function saveSession(session) {
  try {
    if (session) sessionStorage.setItem(TOKEN_KEY, JSON.stringify(session));
    else sessionStorage.removeItem(TOKEN_KEY);
  } catch {
    /* storage can be unavailable; the session then lasts for this page only */
  }
}

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

let onUnauthorized = () => {};
export function setUnauthorizedHandler(handler) {
  onUnauthorized = handler;
}

function errorMessage(body, status) {
  if (!body) return `Request failed (${status})`;
  if (typeof body.detail === "string") return body.detail;
  if (Array.isArray(body.detail)) return body.detail.map((d) => d.msg.replace(/^Value error, /, "")).join("; ");
  return `Request failed (${status})`;
}

export async function api(path, { method = "GET", json, form, body } = {}) {
  const session = loadSession();
  const headers = {};
  if (session?.token) headers.Authorization = `Bearer ${session.token}`;
  let payload = body;
  if (json !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(json);
  } else if (form) {
    payload = form;
  }
  const response = await fetch(path, { method, headers, body: payload });
  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && session?.token) onUnauthorized();
    throw new ApiError(response.status, errorMessage(data, response.status));
  }
  return data;
}

export async function login(username, password) {
  const form = new URLSearchParams({ username, password });
  const response = await fetch("/api/auth/login", { method: "POST", body: form });
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(response.status, errorMessage(data, response.status));
  return {
    token: data.access_token,
    username: data.username,
    role: data.role,
    expiresAt: Date.now() + data.expires_in * 1000,
  };
}

export function query(params) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") search.set(key, value);
  });
  const text = search.toString();
  return text ? `?${text}` : "";
}
