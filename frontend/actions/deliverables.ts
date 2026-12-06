"use server";

/**
 * Server actions for deliverables.
 * Handles fetching and mutating deliverable data via the backend API.
 */

import { getAuthToken } from "@/lib/auth-cookies";

/**
 * Base URL for the backend API.
 */
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// =========================
// Types
// =========================

export interface DeliverableVersion {
  id: string;
  deliverableId: string;
  version: string;
  uploadedBy: string;
  uploadedByName: string;
  uploadedAt: string;
  note: string;
  fileUrl: string;
  agencyApprovalStatus: string;
  agencyApprovedBy: string | null;
  agencyApprovedByName: string | null;
  agencyApprovedAt: string | null;
  clientApprovalStatus: string;
  clientApprovedBy: string | null;
  clientApprovedByName: string | null;
  clientApprovedAt: string | null;
}

export interface DeliverableDetail {
  id: string;
  projectId: string;
  milestoneId: string;
  milestoneTitle: string;
  taskId: string;
  taskTitle: string;
  title: string;
  description: string;
  assignedTo: string;
  assignedToName: string;
  status: string;
  currentVersion: string;
  approvedBy: string | null;
  approvedByName: string | null;
  approvedAt: string | null;
  versions: DeliverableVersion[];
}

// =========================
// Get Deliverable Detail
// =========================

export interface GetDeliverableDetailResult {
  success: boolean;
  error?: string;
  status?: number;
  deliverable?: DeliverableDetail;
}

export async function getDeliverableDetailAction(
  projectId: string,
  deliverableId: string
): Promise<GetDeliverableDetailResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/deliverables/${deliverableId}`,
      {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
          Cookie: `access_token=${token}`,
        },
        cache: "no-store",
      }
    );

    if (!response.ok) {
      let errorMessage = "Failed to fetch deliverable";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const data = await response.json();
    return { success: true, deliverable: data };
  } catch (error) {
    console.error("Get deliverable detail error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Upload Version
// =========================

export interface UploadVersionData {
  version: string;
  note: string;
  fileUrl: string;
}

export interface UploadVersionResult {
  success: boolean;
  error?: string;
  status?: number;
  version?: DeliverableVersion;
}

export async function uploadDeliverableVersionAction(
  projectId: string,
  deliverableId: string,
  data: UploadVersionData
): Promise<UploadVersionResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/deliverables/${deliverableId}/versions`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Cookie: `access_token=${token}`,
        },
        body: JSON.stringify(data),
        cache: "no-store",
      }
    );

    if (!response.ok) {
      let errorMessage = "Failed to upload version";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const version = await response.json();
    return { success: true, version };
  } catch (error) {
    console.error("Upload version error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Approve Agency
// =========================

export interface ApprovalResult {
  success: boolean;
  error?: string;
  status?: number;
  data?: {
    deliverableId: string;
    version: string;
    agencyApprovalStatus: string;
    clientApprovalStatus: string;
    currentVersion: string;
    status: string;
  };
}

export async function approveAgencyAction(
  projectId: string,
  deliverableId: string,
  version: string
): Promise<ApprovalResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/deliverables/${deliverableId}/versions/${version}/approve-agency`,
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
      let errorMessage = "Failed to approve (agency)";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const data = await response.json();
    return { success: true, data };
  } catch (error) {
    console.error("Approve agency error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Approve Client
// =========================

export async function approveClientAction(
  projectId: string,
  deliverableId: string,
  version: string
): Promise<ApprovalResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/deliverables/${deliverableId}/versions/${version}/approve-client`,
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
      let errorMessage = "Failed to approve (client)";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const data = await response.json();
    return { success: true, data };
  } catch (error) {
    console.error("Approve client error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Comments
// =========================

export interface CommentItem {
  id: string;
  deliverableId: string;
  deliverableVersion: string;
  userId: string;
  userName: string;
  content: string;
  createdAt: string;
  parentId: string | null;
}

export interface GetCommentsResult {
  success: boolean;
  error?: string;
  status?: number;
  comments?: CommentItem[];
}

export async function getDeliverableCommentsAction(
  projectId: string,
  deliverableId: string,
  version: string
): Promise<GetCommentsResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/deliverables/${deliverableId}/versions/${version}/comments`,
      {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
          Cookie: `access_token=${token}`,
        },
        cache: "no-store",
      }
    );

    if (!response.ok) {
      let errorMessage = "Failed to fetch comments";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const data = await response.json();
    return { success: true, comments: data.comments };
  } catch (error) {
    console.error("Get comments error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

export interface AddCommentData {
  content: string;
  parentId?: string;
}

export interface AddCommentResult {
  success: boolean;
  error?: string;
  status?: number;
  comment?: CommentItem;
}

export async function addDeliverableCommentAction(
  projectId: string,
  deliverableId: string,
  version: string,
  data: AddCommentData
): Promise<AddCommentResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/deliverables/${deliverableId}/versions/${version}/comments`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Cookie: `access_token=${token}`,
        },
        body: JSON.stringify(data),
        cache: "no-store",
      }
    );

    if (!response.ok) {
      let errorMessage = "Failed to add comment";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const comment = await response.json();
    return { success: true, comment };
  } catch (error) {
    console.error("Add comment error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}