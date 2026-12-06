"use server";

/**
 * Server actions for brief approval workflow.
 * Handles submitting, approving, rejecting, and requesting revisions for briefs.
 */

import { getAuthToken } from "@/lib/auth-cookies";
import { getProjectBriefAction } from "./projects";

/**
 * Base URL for the backend API.
 */
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// =========================
// Types
// =========================

export interface BriefActionResult {
  success: boolean;
  error?: string;
  status?: number;
  brief?: unknown;
}

// =========================
// Actions
// =========================

/**
 * Server action to submit a brief for approval.
 *
 * @param projectId - The project ID
 * @param briefId - The brief ID
 * @returns BriefActionResult indicating success or failure
 */
export async function submitBriefForApprovalAction(
  projectId: string,
  briefId: string
): Promise<BriefActionResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/briefs/${briefId}/submit`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Cookie: `access_token=${token}`,
        },
        cache: "no-store",
      }
    );

    if (!response.ok) {
      let errorMessage = "Failed to submit brief";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const briefResult = await getProjectBriefAction(projectId);
    return { success: true, brief: briefResult.brief };
  } catch (error) {
    console.error("Submit brief error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

/**
 * Server action to approve a brief.
 *
 * @param projectId - The project ID
 * @param briefId - The brief ID
 * @param note - Optional note for the approval
 * @returns BriefActionResult indicating success or failure
 */
export async function approveBriefAction(
  projectId: string,
  briefId: string,
  note: string = ""
): Promise<BriefActionResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/briefs/${briefId}/approve`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Cookie: `access_token=${token}`,
        },
        body: JSON.stringify({ note }),
        cache: "no-store",
      }
    );

    if (!response.ok) {
      let errorMessage = "Failed to approve brief";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const briefResult = await getProjectBriefAction(projectId);
    return { success: true, brief: briefResult.brief };
  } catch (error) {
    console.error("Approve brief error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

/**
 * Server action to reject a brief.
 *
 * @param projectId - The project ID
 * @param briefId - The brief ID
 * @param reason - Reason for rejection
 * @returns BriefActionResult indicating success or failure
 */
export async function rejectBriefAction(
  projectId: string,
  briefId: string,
  reason: string = ""
): Promise<BriefActionResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/briefs/${briefId}/reject`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Cookie: `access_token=${token}`,
        },
        body: JSON.stringify({ reason }),
        cache: "no-store",
      }
    );

    if (!response.ok) {
      let errorMessage = "Failed to reject brief";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const briefResult = await getProjectBriefAction(projectId);
    return { success: true, brief: briefResult.brief };
  } catch (error) {
    console.error("Reject brief error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

/**
 * Server action to request revision for a brief.
 *
 * @param projectId - The project ID
 * @param briefId - The brief ID
 * @param changesNeeded - Description of changes needed
 * @returns BriefActionResult indicating success or failure
 */
export async function requestRevisionAction(
  projectId: string,
  briefId: string,
  changesNeeded: string = ""
): Promise<BriefActionResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/briefs/${briefId}/request-revision`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Cookie: `access_token=${token}`,
        },
        body: JSON.stringify({ changes_needed: changesNeeded }),
        cache: "no-store",
      }
    );

    if (!response.ok) {
      let errorMessage = "Failed to request revision";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const briefResult = await getProjectBriefAction(projectId);
    return { success: true, brief: briefResult.brief };
  } catch (error) {
    console.error("Request revision error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}