/**
 * API utility for server components.
 * Provides a fetch wrapper that handles authentication via cookies.
 */

import { getAuthToken } from "./auth-cookies";

/**
 * Base URL for the backend API.
 * Can be configured via NEXT_PUBLIC_API_URL environment variable.
 */
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/**
 * Custom error class for API errors.
 */
export class ApiError extends Error {
  status: number;
  statusText: string;

  constructor(status: number, statusText: string, message?: string) {
    super(message || `API Error: ${status} ${statusText}`);
    this.name = "ApiError";
    this.status = status;
    this.statusText = statusText;
  }
}

/**
 * Fetch wrapper for making authenticated API requests.
 * Automatically includes the auth token from cookies in the request.
 *
 * @param endpoint - API endpoint path (e.g., "/api/auth/me")
 * @param options - Standard fetch options
 * @returns Parsed JSON response
 * @throws ApiError for non-OK responses
 */
export async function apiFetch<T = unknown>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const token = await getAuthToken();

  const url = `${API_BASE_URL}${endpoint}`;

  const headers = new Headers(options.headers);

  // Set Content-Type if not already set and body is present
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  // Add auth token as cookie header for backend to read
  if (token) {
    headers.set("Cookie", `access_token=${token}`);
  }

  const response = await fetch(url, {
    ...options,
    headers,
    credentials: "include", // Include cookies in the request
  });

  if (!response.ok) {
    // Try to parse error message from response
    let errorMessage: string | undefined;
    try {
      const errorData = await response.json();
      errorMessage = errorData.detail || errorData.message;
    } catch {
      // Ignore JSON parsing errors
    }

    throw new ApiError(
      response.status,
      response.statusText,
      errorMessage
    );
  }

  // Handle empty responses (e.g., 204 No Content)
  if (response.status === 204) {
    return {} as T;
  }

  return response.json();
}

/**
 * Convenience method for GET requests.
 */
export async function apiGet<T = unknown>(endpoint: string): Promise<T> {
  return apiFetch<T>(endpoint, { method: "GET" });
}

/**
 * Convenience method for POST requests.
 */
export async function apiPost<T = unknown>(
  endpoint: string,
  data: unknown
): Promise<T> {
  return apiFetch<T>(endpoint, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

/**
 * Convenience method for PUT requests.
 */
export async function apiPut<T = unknown>(
  endpoint: string,
  data: unknown
): Promise<T> {
  return apiFetch<T>(endpoint, {
    method: "PUT",
    body: JSON.stringify(data),
  });
}

/**
 * Convenience method for DELETE requests.
 */
export async function apiDelete<T = unknown>(endpoint: string): Promise<T> {
  return apiFetch<T>(endpoint, { method: "DELETE" });
}
