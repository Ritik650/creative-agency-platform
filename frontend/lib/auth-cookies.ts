/**
 * Server-side cookie utilities for authentication.
 * Uses Next.js cookies() API from next/headers.
 */

import { cookies } from "next/headers";

const AUTH_COOKIE_NAME = "access_token";

/**
 * Get the authentication token from cookies.
 * Must be called in a Server Component or Server Action.
 */
export async function getAuthToken(): Promise<string | undefined> {
  const cookieStore = await cookies();
  return cookieStore.get(AUTH_COOKIE_NAME)?.value;
}

/**
 * Set the authentication cookie.
 * Must be called in a Server Action.
 */
export async function setAuthCookie(token: string): Promise<void> {
  const cookieStore = await cookies();
  cookieStore.set(AUTH_COOKIE_NAME, token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    maxAge: 24 * 60 * 60, // 24 hours in seconds
    path: "/",
  });
}

/**
 * Clear the authentication cookie.
 * Must be called in a Server Action.
 */
export async function clearAuthCookie(): Promise<void> {
  const cookieStore = await cookies();
  cookieStore.delete(AUTH_COOKIE_NAME);
}

/**
 * Check if the user is authenticated by checking for the auth cookie.
 * Must be called in a Server Component or Server Action.
 */
export async function isAuthenticated(): Promise<boolean> {
  const token = await getAuthToken();
  return !!token;
}
