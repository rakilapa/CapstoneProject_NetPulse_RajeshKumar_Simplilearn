export class ApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function getConfiguredApiBase(): URL {
  const configuredBase = import.meta.env.VITE_API_BASE_URL?.trim();
  return new URL(configuredBase || window.location.origin, window.location.origin);
}

export async function apiFetch(
  path: string,
  options: RequestInit = {},
  accessToken?: string | null,
): Promise<Response> {
  if (!path.startsWith("/") || path.startsWith("//")) {
    throw new Error("API requests must use a local path.");
  }
  const base = getConfiguredApiBase();
  const url = new URL(path, base);
  if (url.origin !== base.origin) {
    throw new Error("Refusing to send credentials outside the configured API origin.");
  }

  const headers = new Headers(options.headers);
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
  return fetch(url, {
    ...options,
    headers,
    credentials: "omit",
  });
}

export async function responseError(response: Response): Promise<ApiError> {
  let message = `Request failed (HTTP ${response.status}).`;
  try {
    const body: unknown = await response.json();
    if (typeof body === "object" && body !== null && "detail" in body) {
      const detail = body.detail;
      if (typeof detail === "string") {
        message = detail;
      } else if (Array.isArray(detail)) {
        message = detail
          .map((issue: unknown) => {
            if (typeof issue === "object" && issue !== null && "msg" in issue) {
              return String(issue.msg);
            }
            return "";
          })
          .filter(Boolean)
          .join("; ") || message;
      }
    }
  } catch {
    return new ApiError(message, response.status);
  }
  return new ApiError(message, response.status);
}

export async function requireSuccess(response: Response): Promise<void> {
  if (!response.ok) throw await responseError(response);
}
