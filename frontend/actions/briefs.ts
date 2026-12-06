"use server";

/**
 * Server actions for briefs.
 * Handles creating and updating briefs via the backend API.
 */

import { getAuthToken } from "@/lib/auth-cookies";

/**
 * Base URL for the backend API.
 */
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// =========================
// Types
// =========================

export interface BriefVersionInput {
  content: string;
  objectives: string;
  targetAudience: string;
  deliverables: string[];
  brandGuidelines: string;
  messaging: string;
  channels: string[];
  specialInstructions: string;
  timeline: string;
  budgetNotes: string;
  changeNote: string;
}

/**
 * Convert camelCase to snake_case for API compatibility
 */
function toSnakeCase(obj: BriefVersionInput) {
  return {
    content: obj.content,
    objectives: obj.objectives,
    target_audience: obj.targetAudience,
    deliverables: obj.deliverables,
    brand_guidelines: obj.brandGuidelines,
    messaging: obj.messaging,
    channels: obj.channels,
    special_instructions: obj.specialInstructions,
    timeline: obj.timeline,
    budget_notes: obj.budgetNotes,
    change_note: obj.changeNote,
  };
}

export interface CreateBriefResult {
  success: boolean;
  error?: string;
  status?: number;
  brief?: { id: string };
}

export interface UpdateBriefResult {
  success: boolean;
  error?: string;
  status?: number;
}

// =========================
// Actions
// =========================

/**
 * Server action to create a new brief for a project.
 *
 * @param projectId - The project ID
 * @param version - The initial version data
 * @returns CreateBriefResult with the new brief ID or error
 */
export async function createBriefAction(
  projectId: string,
  version: BriefVersionInput
): Promise<CreateBriefResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/briefs`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Cookie: `access_token=${token}`,
        },
        body: JSON.stringify({ version: toSnakeCase(version) }),
        cache: "no-store",
      }
    );

    if (!response.ok) {
      let errorMessage = "Failed to create brief";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const data = await response.json();
    return { success: true, brief: data };
  } catch (error) {
    console.error("Create brief error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

/**
 * Server action to update an existing brief version.
 *
 * @param projectId - The project ID
 * @param briefId - The brief ID
 * @param data - The updated version data
 * @returns UpdateBriefResult indicating success or failure
 */
export async function updateBriefAction(
  projectId: string,
  briefId: string,
  data: BriefVersionInput
): Promise<UpdateBriefResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/briefs/${briefId}`,
      {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Cookie: `access_token=${token}`,
        },
        body: JSON.stringify(toSnakeCase(data)),
        cache: "no-store",
      }
    );

    if (!response.ok) {
      let errorMessage = "Failed to update brief";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    return { success: true };
  } catch (error) {
    console.error("Update brief error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}