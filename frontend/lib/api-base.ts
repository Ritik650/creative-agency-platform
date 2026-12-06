/**
 * Backend API base URL, read on the server at runtime.
 *
 * API_URL is server-only (not inlined into browser bundles), so one Docker
 * image can point at any backend. NEXT_PUBLIC_API_URL is still honoured for
 * existing setups.
 */
export const API_BASE_URL =
  process.env.API_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
