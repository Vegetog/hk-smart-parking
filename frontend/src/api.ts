let csrfToken = "";
export const setCSRF = (token: string) => {
  csrfToken = token;
};
export async function get<T>(path: string): Promise<T> {
  const response = await fetch(`/api${path}`, {
    credentials: "same-origin",
    signal: AbortSignal.timeout(30000),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "Unable to load data. Please try again.");
  return data as T;
}
export async function post<T>(
  path: string,
  body: Record<string, unknown> = {},
): Promise<T> {
  const key = crypto.randomUUID();
  for (let attempt = 0; attempt < 2; attempt++) {
    let response: Response;
    try {
      response = await fetch(`/api${path}`, {
        method: "POST",
        credentials: "same-origin",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrfToken,
          "Idempotency-Key": key,
        },
        body: JSON.stringify(body),
        signal: AbortSignal.timeout(130000),
      });
    } catch (error) {
      if (attempt === 0) continue;
      throw error;
    }
    const data = await response
      .json()
      .catch(() => ({ detail: "Please reload the page and try again." }));
    if (!response.ok) throw new Error(data.detail || "The action could not be completed.");
    return data as T;
  }
  throw new Error("Network connection interrupted.");
}
