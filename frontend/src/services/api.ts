async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, { cache: 'no-store', ...init });
  const payload: unknown = await response.json();
  if (!response.ok) {
    const message = typeof payload === 'object' && payload !== null && 'error' in payload
      ? String(payload.error)
      : 'Falha na operação. Tente novamente.';
    throw new Error(message);
  }
  return payload as T;
}

export const getJson = <T>(path: string) => request<T>(path);

export const postJson = <T>(path: string, data?: unknown) => request<T>(path, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(data ?? {}),
});
