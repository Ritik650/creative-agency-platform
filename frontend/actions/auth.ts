"use server";

/**
 * Server actions for authentication.
 * Handles login, logout, and getting current user info.
 */

import { redirect } from "next/navigation";
import { setAuthCookie, clearAuthCookie, getAuthToken } from "@/lib/auth-cookies";

/**
 * Base URL for the backend API.
 */
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/**
 * User information returned from the API.
 */
export interface User {
  id: string;
  email: string;
  name: string;
  role: string;
}

/**
 * Result of the login action.
 */
export interface LoginResult {
  success: boolean;
  error?: string;
  user?: User;
}

/**
 * Server action to handle login form submission.
 * Calls the backend login endpoint and sets the auth cookie.
 *
 * @param formData - Form data containing email and password
 * @returns LoginResult with success status and optional error message
 */
export async function loginAction(formData: FormData): Promise<LoginResult> {
  const email = formData.get("email") as string;
  const password = formData.get("password") as string;

  // Validate input
  if (!email || !password) {
    return {
      success: false,
      error: "Email and password are required",
    };
  }

  try {
    // Call backend login endpoint
    const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ email, password }),
      cache: "no-store", // Prevent caching of login requests
    });

    if (!response.ok) {
      // Try to parse error message from response
      let errorMessage = "Invalid email or password";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // Ignore JSON parsing errors
      }

      return {
        success: false,
        error: errorMessage,
      };
    }

    // Extract the token from the Set-Cookie header
    const setCookieHeader = response.headers.get("set-cookie");
    let token: string | undefined;

    if (setCookieHeader) {
      // Parse the access_token from the Set-Cookie header
      const match = setCookieHeader.match(/access_token=([^;]+)/);
      if (match) {
        token = match[1];
      }
    }

    // Parse the response body
    const data = await response.json();

    // Set the auth cookie if we got a token
    if (token) {
      await setAuthCookie(token);
    }

    return {
      success: true,
      user: data.user,
    };
  } catch (error) {
    console.error("Login error:", error);
    return {
      success: false,
      error: "An unexpected error occurred. Please try again.",
    };
  }
}

/**
 * Server action to handle logout.
 * Calls the backend logout endpoint and clears the auth cookie.
 * Redirects to the login page.
 */
export async function logoutAction(): Promise<void> {
  try {
    // Get the current token to send with the logout request
    const token = await getAuthToken();

    // Call backend logout endpoint
    await fetch(`${API_BASE_URL}/api/auth/logout`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Cookie: `access_token=${token}` } : {}),
      },
      cache: "no-store", // Prevent caching of logout requests
    });
  } catch (error) {
    console.error("Logout error:", error);
    // Continue with logout even if the API call fails
  }

  // Clear the auth cookie
  await clearAuthCookie();

  // Redirect to login page
  redirect("/auth/signin");
}

/**
 * Server action to get the current user from the backend.
 * Uses the auth token from cookies to authenticate.
 *
 * @returns The current user or null if not authenticated
 */
export async function getCurrentUser(): Promise<User | null> {
  const token = await getAuthToken();

  if (!token) {
    return null;
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/auth/me`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store", // Prevent caching of auth requests
    });

    if (!response.ok) {
      return null;
    }

    return await response.json();
  } catch (error) {
    console.error("Get current user error:", error);
    return null;
  }
}

/**
 * Result of the change password action.
 */
export interface ChangePasswordResult {
  success: boolean;
  error?: string;
  message?: string;
}

/**
 * Server action to change the user's password.
 * Calls the backend change-password endpoint.
 *
 * @param currentPassword - The user's current password
 * @param newPassword - The new password to set
 * @returns ChangePasswordResult with success status and optional error/message
 */
export async function changePasswordAction(
  currentPassword: string,
  newPassword: string
): Promise<ChangePasswordResult> {
  const token = await getAuthToken();

  if (!token) {
    return {
      success: false,
      error: "Not authenticated",
    };
  }

  // Validate input
  if (!currentPassword || !newPassword) {
    return {
      success: false,
      error: "Current password and new password are required",
    };
  }

  if (newPassword.length < 6) {
    return {
      success: false,
      error: "New password must be at least 6 characters",
    };
  }

  try {
    // Call backend change-password endpoint
    const response = await fetch(`${API_BASE_URL}/api/auth/change-password`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      body: JSON.stringify({
        current_password: currentPassword,
        new_password: newPassword,
      }),
      cache: "no-store", // Prevent caching of password change requests
    });

    if (!response.ok) {
      // Try to parse error message from response
      let errorMessage = "Failed to change password";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // Ignore JSON parsing errors
      }

      return {
        success: false,
        error: errorMessage,
      };
    }

    // Parse the response body
    const data = await response.json();

    return {
      success: true,
      message: data.message || "Password updated successfully",
    };
  } catch (error) {
    console.error("Change password error:", error);
    return {
      success: false,
      error: "An unexpected error occurred. Please try again.",
    };
  }
}

/**
 * Full profile of the signed-in user (job title, capacity, avatar).
 * Runs on the server so the httpOnly cookie is forwarded to the API; the
 * browser cannot send that cookie to a different API domain itself.
 */
export interface UserProfile {
  id: string;
  email: string;
  name: string;
  role: string;
  weekly_capacity: number;
  job_title: string | null;
  avatar: string | null;
}

export async function getProfileAction(): Promise<UserProfile | null> {
  const token = await getAuthToken();
  if (!token) return null;
  try {
    const response = await fetch(`${API_BASE_URL}/api/auth/profile`, {
      method: "GET",
      headers: { Cookie: `access_token=${token}` },
      cache: "no-store",
    });
    if (!response.ok) return null;
    return (await response.json()) as UserProfile;
  } catch {
    return null;
  }
}
