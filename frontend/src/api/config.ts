import type { ErrorOut } from '../types/domain';

/**
 * Single switch between local mock data and the live FastAPI backend.
 * Flip to false once backend routes in app/api/routes.py are wired up.
 */
export const USE_MOCK_API = false;

export class ApiError extends Error {
  status: number;
  code?: ErrorOut['code'];

  constructor(message: string, status: number, code?: ErrorOut['code']) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
  }
}

export async function requestJson<T>(url: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(url, {
    ...options,
    credentials: 'include',
  });

  if (response.ok) {
    return response.json() as Promise<T>;
  }

  const errorBody = (await response.json().catch(() => null)) as Partial<ErrorOut> | null;
  let message = `Request failed (${response.status})`;
  let code: ErrorOut['code'] | undefined;

  if (errorBody && typeof errorBody.message === 'string' && errorBody.message.length > 0) {
    message = errorBody.message;
  }
  if (errorBody && (errorBody.code === 'AI_UNAVAILABLE' || errorBody.code === 'AI_REQUIRED')) {
    code = errorBody.code;
  }

  throw new ApiError(message, response.status, code);
}
