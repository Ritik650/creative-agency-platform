"use server";

/**
 * Server actions for timesheets.
 * Handles fetching and managing timesheet data from the backend API.
 */

import { getAuthToken } from "@/lib/auth-cookies";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type TimesheetStatus = "draft" | "submitted" | "approved" | "rejected";

export interface ApiTimesheetEntry {
  id: string;
  userId: string;
  taskId: string;
  taskTitle: string;
  projectId: string;
  projectName: string;
  date: string;
  hours: number;
  description: string;
  billable: boolean;
  status: TimesheetStatus;
  approvedBy: string | null;
  submittedAt: string | null;
  rejectedReason: string | null;
}

export interface PendingApprovalEntry {
  id: string;
  userId: string;
  userName: string;
  userRole: string;
  userJobTitle: string | null;
  taskId: string;
  taskTitle: string;
  projectId: string;
  projectName: string;
  date: string;
  hours: number;
  description: string;
  billable: boolean;
  status: string;
  submittedAt: string | null;
}

export interface GetUserTimesheetsResult {
  success: boolean;
  error?: string;
  entries?: ApiTimesheetEntry[];
  total?: number;
}

export interface GetPendingApprovalsResult {
  success: boolean;
  error?: string;
  entries?: PendingApprovalEntry[];
  total?: number;
}

export interface CreateTimesheetRequest {
  projectId: string;
  taskId: string;
  date: string;
  hours: number;
  description: string;
  billable: boolean;
}

export interface CreateTimesheetResult {
  success: boolean;
  error?: string;
  status?: number;
  timesheet?: ApiTimesheetEntry;
}

export interface SubmitTimesheetResult {
  success: boolean;
  error?: string;
  status?: number;
  timesheet?: { id: string; status: string; submittedAt: string };
}

export interface ApproveTimesheetResult {
  success: boolean;
  error?: string;
  status?: number;
  timesheet?: { id: string; status: string; approvedBy: string };
}

export interface RejectTimesheetResult {
  success: boolean;
  error?: string;
  status?: number;
  timesheet?: { id: string; status: string; approvedBy: string; rejectedReason: string };
}

export interface GetTimesheetDetailResult {
  success: boolean;
  error?: string;
  status?: number;
  timesheet?: {
    id: string;
    userId: string;
    userName: string;
    taskId: string;
    taskTitle: string;
    projectId: string;
    projectName: string;
    date: string;
    hours: number;
    description: string;
    billable: boolean;
    status: string;
    approvedBy: string | null;
    approvedByName: string | null;
    submittedAt: string | null;
    rejectedReason: string | null;
  };
}

export async function getUserTimesheetsAction(
  projectId?: string,
  status?: TimesheetStatus
): Promise<GetUserTimesheetsResult> {
  const token = await getAuthToken();
  if (!token) return { success: false, error: "Not authenticated" };

  try {
    const params = new URLSearchParams();
    if (projectId) params.append("project_id", projectId);
    if (status) params.append("status", status);

    const qs = params.toString();
    const response = await fetch(
      `${API_BASE_URL}/api/timesheets/user${qs ? `?${qs}` : ""}`,
      {
        method: "GET",
        headers: { "Content-Type": "application/json", Cookie: `access_token=${token}` },
        cache: "no-store",
      }
    );

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      return { success: false, error: errorData.detail || "Failed to fetch timesheets" };
    }

    const data = await response.json();
    return { success: true, entries: data.entries, total: data.total };
  } catch (error) {
    console.error("Get user timesheets error:", error);
    return { success: false, error: "An unexpected error occurred" };
  }
}

export async function getPendingApprovalsAction(): Promise<GetPendingApprovalsResult> {
  const token = await getAuthToken();
  if (!token) return { success: false, error: "Not authenticated" };

  try {
    const response = await fetch(`${API_BASE_URL}/api/timesheets/pending-approval`, {
      method: "GET",
      headers: { "Content-Type": "application/json", Cookie: `access_token=${token}` },
      cache: "no-store",
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      return { success: false, error: errorData.detail || "Failed to fetch pending approvals" };
    }

    const data = await response.json();
    return { success: true, entries: data.entries, total: data.total };
  } catch (error) {
    console.error("Get pending approvals error:", error);
    return { success: false, error: "An unexpected error occurred" };
  }
}

export async function createTimesheetAction(
  data: CreateTimesheetRequest
): Promise<CreateTimesheetResult> {
  const token = await getAuthToken();
  if (!token) return { success: false, error: "Not authenticated", status: 401 };

  try {
    const response = await fetch(`${API_BASE_URL}/api/timesheets`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Cookie: `access_token=${token}` },
      body: JSON.stringify(data),
      cache: "no-store",
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      return { success: false, error: errorData.detail || "Failed to create timesheet", status: response.status };
    }

    const timesheet = await response.json();
    return { success: true, timesheet };
  } catch (error) {
    console.error("Create timesheet error:", error);
    return { success: false, error: "An unexpected error occurred" };
  }
}

export async function submitTimesheetAction(id: string): Promise<SubmitTimesheetResult> {
  const token = await getAuthToken();
  if (!token) return { success: false, error: "Not authenticated", status: 401 };

  try {
    const response = await fetch(`${API_BASE_URL}/api/timesheets/${id}/submit`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Cookie: `access_token=${token}` },
      cache: "no-store",
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      return { success: false, error: errorData.detail || "Failed to submit timesheet", status: response.status };
    }

    const timesheet = await response.json();
    return { success: true, timesheet };
  } catch (error) {
    console.error("Submit timesheet error:", error);
    return { success: false, error: "An unexpected error occurred" };
  }
}

export async function approveTimesheetAction(id: string): Promise<ApproveTimesheetResult> {
  const token = await getAuthToken();
  if (!token) return { success: false, error: "Not authenticated", status: 401 };

  try {
    const response = await fetch(`${API_BASE_URL}/api/timesheets/${id}/approve`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Cookie: `access_token=${token}` },
      cache: "no-store",
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      return { success: false, error: errorData.detail || "Failed to approve timesheet", status: response.status };
    }

    const timesheet = await response.json();
    return { success: true, timesheet };
  } catch (error) {
    console.error("Approve timesheet error:", error);
    return { success: false, error: "An unexpected error occurred" };
  }
}

export async function rejectTimesheetAction(
  id: string,
  reason: string
): Promise<RejectTimesheetResult> {
  const token = await getAuthToken();
  if (!token) return { success: false, error: "Not authenticated", status: 401 };

  try {
    const response = await fetch(`${API_BASE_URL}/api/timesheets/${id}/reject`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Cookie: `access_token=${token}` },
      body: JSON.stringify({ reason }),
      cache: "no-store",
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      return { success: false, error: errorData.detail || "Failed to reject timesheet", status: response.status };
    }

    const timesheet = await response.json();
    return { success: true, timesheet };
  } catch (error) {
    console.error("Reject timesheet error:", error);
    return { success: false, error: "An unexpected error occurred" };
  }
}

export async function getTimesheetDetailAction(
  id: string
): Promise<GetTimesheetDetailResult> {
  const token = await getAuthToken();
  if (!token) return { success: false, error: "Not authenticated", status: 401 };

  try {
    const response = await fetch(`${API_BASE_URL}/api/timesheets/${id}`, {
      method: "GET",
      headers: { "Content-Type": "application/json", Cookie: `access_token=${token}` },
      cache: "no-store",
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      return { success: false, error: errorData.detail || "Failed to fetch timesheet", status: response.status };
    }

    const timesheet = await response.json();
    return { success: true, timesheet };
  } catch (error) {
    console.error("Get timesheet detail error:", error);
    return { success: false, error: "An unexpected error occurred" };
  }
}
