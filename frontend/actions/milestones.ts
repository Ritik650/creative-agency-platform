"use server";

/**
 * Server actions for milestones.
 * Handles fetching milestone data from the backend API.
 */

import { getAuthToken } from "@/lib/auth-cookies";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type MilestoneStatus = "pending" | "in_progress" | "completed" | "overdue";

export interface ApiMilestone {
  id: string;
  projectId: string;
  projectName: string;
  title: string;
  description: string;
  dueDate: string;
  status: MilestoneStatus;
  order: number;
  totalTasks: number;
  completedTasks: number;
}

export interface MilestoneStats {
  total: number;
  pending: number;
  inProgress: number;
  completed: number;
  overdue: number;
}

export interface ListMilestonesResult {
  success: boolean;
  error?: string;
  milestones?: ApiMilestone[];
  total?: number;
  page?: number;
  limit?: number;
  totalPages?: number;
  stats?: MilestoneStats;
}

export interface MilestoneTask {
  id: string;
  title: string;
  description: string;
  assignedTo: string;
  assignedToName: string;
  status: string;
  priority: string;
  dueDate: string;
  completedAt: string | null;
}

export interface MilestoneProject {
  id: string;
  name: string;
  status: string;
}

export interface MilestoneDetail {
  id: string;
  projectId: string;
  project: MilestoneProject;
  title: string;
  description: string;
  dueDate: string;
  status: MilestoneStatus;
  order: number;
  tasks: MilestoneTask[];
  totalTasks: number;
  completedTasks: number;
}

export interface GetMilestoneDetailResult {
  success: boolean;
  error?: string;
  status?: number;
  milestone?: MilestoneDetail;
}

/**
 * Server action to list milestones accessible to the current user.
 *
 * @param status - Optional status filter
 * @param projectId - Optional project ID filter
 * @param page - Page number (default: 1)
 * @param limit - Items per page (default: 100)
 */
export async function listMilestonesAction(
  status?: MilestoneStatus,
  projectId?: string,
  page: number = 1,
  limit: number = 100
): Promise<ListMilestonesResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated" };
  }

  try {
    const params = new URLSearchParams();
    if (status) params.append("status", status);
    if (projectId) params.append("project_id", projectId);
    params.append("page", page.toString());
    params.append("limit", limit.toString());

    const queryString = params.toString();
    const endpoint = `/api/milestones/${queryString ? `?${queryString}` : ""}`;

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to fetch milestones";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage };
    }

    const data = await response.json();
    return {
      success: true,
      milestones: data.milestones,
      total: data.total,
      page: data.page,
      limit: data.limit,
      totalPages: data.totalPages,
      stats: data.stats,
    };
  } catch (error) {
    console.error("List milestones error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

/**
 * Server action to get a single milestone's details with tasks.
 *
 * @param milestoneId - The milestone ID (e.g. "ms_001")
 * @returns GetMilestoneDetailResult with the milestone or an error
 */
export async function getMilestoneDetailAction(
  milestoneId: string
): Promise<GetMilestoneDetailResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/milestones/${milestoneId}`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to fetch milestone";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const milestone: MilestoneDetail = await response.json();
    return { success: true, milestone };
  } catch (error) {
    console.error("Get milestone detail error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

export interface CreateMilestoneRequest {
  projectId: string;
  title: string;
  description?: string;
  dueDate: string;
  status: MilestoneStatus;
  order: number;
}

export interface CreateMilestoneResult {
  success: boolean;
  error?: string;
  status?: number;
  milestone?: {
    id: string;
    projectId: string;
    title: string;
    description: string | null;
    dueDate: string;
    status: MilestoneStatus;
    order: number;
  };
}

export async function createMilestoneAction(
  data: CreateMilestoneRequest
): Promise<CreateMilestoneResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/milestones`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      body: JSON.stringify(data),
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to create milestone";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const milestone = await response.json();
    return { success: true, milestone };
  } catch (error) {
    console.error("Create milestone error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

export interface UpdateMilestoneRequest {
  projectId?: string;
  title?: string;
  description?: string;
  dueDate?: string;
  status?: MilestoneStatus;
  order?: number;
}

export interface UpdateMilestoneResult {
  success: boolean;
  error?: string;
  status?: number;
  milestone?: {
    id: string;
    projectId: string;
    title: string;
    description: string | null;
    dueDate: string;
    status: MilestoneStatus;
    order: number;
    updatedAt: string;
  };
}

export async function updateMilestoneAction(
  milestoneId: string,
  data: UpdateMilestoneRequest
): Promise<UpdateMilestoneResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/milestones/${milestoneId}`, {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      body: JSON.stringify(data),
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to update milestone";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const milestone = await response.json();
    return { success: true, milestone };
  } catch (error) {
    console.error("Update milestone error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}
