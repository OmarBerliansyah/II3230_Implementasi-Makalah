const BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "/api";

export const api = {
  crypto: `${BASE}/crypto`,
  auth: `${BASE}/auth`,
  messages: `${BASE}/messages`,
  experiments: `${BASE}/experiments`,
};
