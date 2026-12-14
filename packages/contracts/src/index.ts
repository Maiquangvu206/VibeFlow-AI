export const healthUrl = "http://127.0.0.1:8765/api/v1/health";

export async function ready(signal: AbortSignal): Promise<boolean> {
  try {
    const response = await fetch(healthUrl, {
      signal, credentials: "omit", cache: "no-store", redirect: "error"
    });
    if (response.status !== 200) return false;
    const body: unknown = await response.json();
    return typeof body === "object" && body !== null && "status" in body &&
      body.status === "ok" && Object.keys(body).length === 1;
  } catch {
    return false;
  }
}
