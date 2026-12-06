// Shared API configuration for the separated frontend.
// If opened with VS Code Live Server (usually port 5500), send API calls to FastAPI.
(function () {
  const host = window.location.hostname;
  const isLocalHost = host === "localhost" || host === "127.0.0.1";
  const isServedByFastAPI = window.location.port === "8000";
  const apiBase = isLocalHost && !isServedByFastAPI
    ? "http://127.0.0.1:8000"
    : "";

  window.apiUrl = function (path) {
    return apiBase + path;
  };

  // Parse JSON safely so a plain-text Forbidden/404 page gives a useful message.
  window.readApiJson = async function (response) {
    const contentType = response.headers.get("content-type") || "";
    if (!contentType.toLowerCase().includes("application/json")) {
      const text = await response.text();
      const preview = text.trim().slice(0, 160) || "Empty response";
      throw new Error(
        `API returned a non-JSON response (HTTP ${response.status}): ${preview}. ` +
        "Start the FastAPI backend on http://127.0.0.1:8000 and open the frontend again."
      );
    }
    return response.json();
  };
})();
