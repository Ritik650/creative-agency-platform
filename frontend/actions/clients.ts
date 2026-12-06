"use server";

/**
 * Server actions for clients.
 * Handles fetching client data from the backend API.
 */

import { getAuthToken } from "@/lib/auth-cookies";

/**
 * Base URL for the backend API.
 */
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/**
 * Client interface matching backend response.
 */
export interface Client {
  id: string;
  name: string;
  industry: string;
  contactName: string;
  contactEmail: string;
  contactPhone: string;
  address: string;
  status: string;
  since: string;
  userId?: string;
  projects?: Array<{
    id: string;
    name: string;
    status: string;
  }>;
}

/**
 * Result of the list clients action.
 */
export interface ListClientsResult {
  success: boolean;
  error?: string;
  clients?: Client[];
  total?: number;
}

/**
 * Result of the get client action.
 */
export interface GetClientResult {
  success: boolean;
  error?: string;
  client?: Client;
}

/**
 * Server action to list all clients.
 * Uses the auth token from cookies to authenticate.
 *
 * @param status - Optional status filter
 * @param search - Optional search query
 * @returns ListClientsResult with clients array
 */
export async function listClientsAction(
  status?: string,
  search?: string
): Promise<ListClientsResult> {
  const token = await getAuthToken();

  if (!token) {
    return {
      success: false,
      error: "Not authenticated",
    };
  }

  try {
    // Build query params
    const params = new URLSearchParams();
    if (status) params.append("status", status);
    if (search) params.append("search", search);

    const queryString = params.toString();
    const endpoint = `/api/clients/${queryString ? `?${queryString}` : ""}`;

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to fetch clients";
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

    const data = await response.json();

    return {
      success: true,
      clients: data.clients,
      total: data.total,
    };
  } catch (error) {
    console.error("List clients error:", error);
    return {
      success: false,
      error: "An unexpected error occurred. Please try again.",
    };
  }
}

/**
 * Server action to get a single client by ID.
 * Uses the auth token from cookies to authenticate.
 *
 * @param id - Client ID
 * @returns GetClientResult with client data
 */
export async function getClientAction(id: string): Promise<GetClientResult> {
  const token = await getAuthToken();

  if (!token) {
    return {
      success: false,
      error: "Not authenticated",
    };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/clients/${id}`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to fetch client";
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

    const data = await response.json();

    return {
      success: true,
      client: data,
    };
  } catch (error) {
    console.error("Get client error:", error);
    return {
      success: false,
      error: "An unexpected error occurred. Please try again.",
    };
  }
}

// =========================
// Create Client
// =========================

export interface CreateClientRequest {
  name: string;
  industry: string;
  contactName: string;
  contactEmail: string;
  contactPhone: string;
  address: string;
  userId?: string | null;
}

export interface CreateClientResult {
  success: boolean;
  client?: Client;
  error?: string;
  status?: number;
}

export async function createClientAction(
  data: CreateClientRequest
): Promise<CreateClientResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/clients/`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      body: JSON.stringify(data),
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to create client";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const client = await response.json();
    return { success: true, client };
  } catch (error) {
    console.error("Create client error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Update Client
// =========================

export interface UpdateClientRequest {
  name?: string;
  industry?: string;
  contactName?: string;
  contactEmail?: string;
  contactPhone?: string;
  address?: string;
  status?: string;
  userId?: string | null;
}

export interface UpdateClientResult {
  success: boolean;
  client?: Client;
  error?: string;
}

export async function updateClientAction(
  id: string,
  data: UpdateClientRequest
): Promise<UpdateClientResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated" };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/clients/${encodeURIComponent(id)}`, {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      body: JSON.stringify(data),
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to update client";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage };
    }

    const client = await response.json();
    return { success: true, client };
  } catch (error) {
    console.error("Update client error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Delete Client
// =========================

export interface DeleteClientResult {
  success: boolean;
  error?: string;
}

export async function deleteClientAction(id: string): Promise<DeleteClientResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated" };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/clients/${encodeURIComponent(id)}`, {
      method: "DELETE",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to delete client";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage };
    }

    return { success: true };
  } catch (error) {
    console.error("Delete client error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}