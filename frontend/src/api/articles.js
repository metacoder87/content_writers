const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers ?? {})
    },
    ...options
  });

  const rawBody = await response.text();
  const payload = rawBody ? JSON.parse(rawBody) : null;

  if (!response.ok) {
    const message = payload?.detail ?? "The request failed.";
    throw new Error(message);
  }

  return payload;
}

export function generateArticle(body) {
  return request("/generate", {
    method: "POST",
    body: JSON.stringify(body)
  });
}

export function regenerateArticle(body) {
  return request("/regenerate", {
    method: "POST",
    body: JSON.stringify(body)
  });
}

export function saveArticle(body) {
  return request("/save", {
    method: "POST",
    body: JSON.stringify(body)
  });
}

export function fetchArticles() {
  return request("/articles");
}
