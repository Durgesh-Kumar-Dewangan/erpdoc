const API = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
let token = "";

export function setToken(value: string) {
  token = value;
}

function errorText(detail: any, fallback: string): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((item: { msg?: string } | string) => (typeof item === "string" ? item : item.msg ?? JSON.stringify(item))).join("; ");
  }
  return fallback;
}

export async function api(path: string, method = "GET", body?: unknown, extra: Record<string, string> = {}) {
  const r = await fetch(API + path, {
    method,
    headers: { Authorization: "Bearer " + token, "Content-Type": "application/json", ...extra },
    body: body ? JSON.stringify(body) : undefined,
  }).catch(() => {
    throw new Error("Cannot reach the API. Check VITE_API_BASE_URL and that FRONTEND_URL on the backend matches this site.");
  });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(errorText(j.detail, r.statusText));
  return j;
}
