window.SupportDesk = (() => {
  async function responsePayload(response) {
    return response.json().catch(() => ({}));
  }

  function requestError(payload, response) {
    const error = new Error(
      payload.error?.message || `Request failed (${response.status}).`
    );
    error.status = response.status;
    return error;
  }

  async function csrfToken() {
    const response = await fetch("/api/auth/csrf", {
      credentials: "same-origin",
      cache: "no-store",
    });
    const payload = await responsePayload(response);
    if (!response.ok) throw requestError(payload, response);
    return payload.csrf_token;
  }

  async function apiRequest(path, options = {}) {
    const method = (options.method || "GET").toUpperCase();
    const headers = new Headers(options.headers || {});
    if (options.body && !headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }
    if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
      headers.set("X-CSRF-Token", await csrfToken());
    }

    const response = await fetch(path, {
      ...options,
      method,
      credentials: "same-origin",
      headers,
    });
    const payload = await responsePayload(response);
    if (!response.ok) throw requestError(payload, response);
    return payload;
  }

  return { apiRequest };
})();
