"use server";

/**
 * Server actions for tasks.
 * Handles fetching task data from the backend API.
 */

import { getAuthToken } from "@/lib/auth-cookies";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/**
 * Task interface matching the backend GET /api/tasks response.
 */
export interface ApiTask {
  id: string;
  projectId: string;
  projectName: string;
  milestoneId: string;
  milestoneTitle: string;
  title: string;
  description: string | null;
  assignedTo: string;
  assignedToName: string;
  status: string;
  priority: string;
  estimatedHours: number | null;
  loggedHours: number | null;
  dueDate: string | null;
  completedAt: string | null;
  tags: string[];
  isOverdue: boolean;
}

export interface ListTasksResult {
  success: boolean;
  error?: string;
  tasks?: ApiTask[];
  total?: number;
  page?: number;
  limit?: number;
}

/**
 * Server action to list tasks accessible to the current user.
 *
 * @param projectId - Optional project ID filter
 * @param milestoneId - Optional milestone ID filter
 * @param assignedTo - Optional assignee user ID filter
 * @param status - Optional status filter
 * @param priority - Optional priority filter
 * @param search - Optional title search
 * @param overdue - Only return overdue tasks
 * @param page - Page number (default: 1)
 * @param limit - Items per page (default: 50, max: 100)
 */
// ============================================================
// Task Detail Types
// ============================================================

export interface ApiTaskProject {
  id: string;
  name: string;
  status: string;
  projectManager?: {
    id: string;
    name: string;
  } | null;
}

export interface ApiTaskMilestone {
  id: string;
  title: string;
  status: string;
}

export interface ApiTaskAssignee {
  id: string;
  name: string;
  role: string;
  jobTitle: string | null;
}

export interface ApiTaskTimesheetEntry {
  id: string;
  date: string;
  hours: number;
  description: string;
  status: string;
}

export interface ApiTaskDeliverable {
  id: string;
  title: string;
  status: string;
}

export interface ApiTaskDetail {
  id: string;
  projectId: string;
  project: ApiTaskProject;
  milestoneId: string;
  milestone: ApiTaskMilestone;
  title: string;
  description: string | null;
  assignedTo: string;
  assignee: ApiTaskAssignee;
  status: string;
  priority: string;
  estimatedHours: number | null;
  loggedHours: number | null;
  dueDate: string | null;
  completedAt: string | null;
  tags: string[];
  timesheetEntries: ApiTaskTimesheetEntry[];
  deliverable: ApiTaskDeliverable | null;
}

export interface GetTaskDetailResult {
  success: boolean;
  error?: string;
  status?: number;
  task?: ApiTaskDetail;
}

/**
 * Server action to get a single task's full details.
 *
 * @param taskId - The task ID (e.g. "tsk_001")
 * @returns GetTaskDetailResult with the task or an error
 */
export async function getTaskDetailAction(taskId: string): Promise<GetTaskDetailResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/tasks/${taskId}`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to fetch task";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const task: ApiTaskDetail = await response.json();
    return { success: true, task };
  } catch (error) {
    console.error("Get task detail error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// ============================================================
// Update Task
// ============================================================

export interface UpdateTaskRequest {
  title?: string;
  description?: string;
  assignedTo?: string;
  status?: string;
  priority?: string;
  estimatedHours?: number;
  dueDate?: string;
  tags?: string[];
  addToProject?: boolean;
}

export interface UpdateTaskResult {
  success: boolean;
  error?: string;
  status?: number;
  task?: {
    id: string;
    title: string;
    status: string;
    priority: string;
    updatedAt: string;
  };
}

/**
 * Server action to partially update a task.
 *
 * @param taskId - The task ID (e.g. "tsk_001")
 * @param data - Fields to update (all optional)
 * @returns UpdateTaskResult with updated fields or an error
 */
export async function updateTaskAction(taskId: string, data: UpdateTaskRequest): Promise<UpdateTaskResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/tasks/${taskId}`, {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      body: JSON.stringify(data),
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to update task";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const task = await response.json();
    return { success: true, task };
  } catch (error) {
    console.error("Update task error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// ============================================================
// Delete Task
// ============================================================

export interface DeleteTaskResult {
  success: boolean;
  error?: string;
  status?: number;
}

/**
 * Server action to delete a task.
 *
 * @param taskId - The task ID (e.g. "tsk_001")
 * @returns DeleteTaskResult with success or an error
 */
export async function deleteTaskAction(taskId: string): Promise<DeleteTaskResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/tasks/${taskId}`, {
      method: "DELETE",
      headers: {
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to delete task";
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
    console.error("Delete task error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// ============================================================
// Create Task
// ============================================================

export interface CreateTaskRequest {
  projectId: string;
  milestoneId: string;
  title: string;
  description?: string | null;
  assignedTo: string;
  status?: string;
  priority?: string;
  estimatedHours?: number | null;
  dueDate?: string | null;
  tags?: string[];
  addToProject?: boolean;
}

export interface CreateTaskResult {
  success: boolean;
  error?: string;
  status?: number;
  task?: {
    id: string;
    projectId: string;
    milestoneId: string;
    title: string;
    description: string | null;
    assignedTo: string;
    status: string;
    priority: string;
    estimatedHours: number | null;
    loggedHours: number;
    dueDate: string | null;
    tags: string[];
  };
}

/**
 * Server action to create a new task.
 *
 * @param data - Task creation payload
 * @returns CreateTaskResult with the created task or an error
 */
export async function createTaskAction(data: CreateTaskRequest): Promise<CreateTaskResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/tasks`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      body: JSON.stringify(data),
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to create task";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const task = await response.json();
    return { success: true, task };
  } catch (error) {
    console.error("Create task error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// ============================================================
// List Tasks
// ============================================================

export async function listTasksAction(
  projectId?: string,
  milestoneId?: string,
  assignedTo?: string,
  status?: string,
  priority?: string,
  search?: string,
  overdue?: boolean,
  page: number = 1,
  limit: number = 100
): Promise<ListTasksResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated" };
  }

  try {
    const params = new URLSearchParams();
    if (projectId) params.append("projectId", projectId);
    if (milestoneId) params.append("milestoneId", milestoneId);
    if (assignedTo) params.append("assignedTo", assignedTo);
    if (status) params.append("status", status);
    if (priority) params.append("priority", priority);
    if (search) params.append("search", search);
    if (overdue) params.append("overdue", "true");
    params.append("page", page.toString());
    params.append("limit", limit.toString());

    const queryString = params.toString();
    const endpoint = `/api/tasks${queryString ? `?${queryString}` : ""}`;

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to fetch tasks";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore JSON parse errors
      }
      return { success: false, error: errorMessage };
    }

    const data = await response.json();
    return {
      success: true,
      tasks: data.tasks,
      total: data.total,
      page: data.page,
      limit: data.limit,
    };
  } catch (error) {
    console.error("List tasks error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// ============================================================
// Task Comments
// ============================================================

export interface ApiTaskComment {
  id: string;
  taskId: string;
  userId: string;
  userName: string;
  content: string;
  createdAt: string;
  parentId: string | null;
}

export interface GetTaskCommentsResult {
  success: boolean;
  error?: string;
  status?: number;
  comments?: ApiTaskComment[];
}

export async function getTaskCommentsAction(taskId: string): Promise<GetTaskCommentsResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/tasks/${taskId}/comments`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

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
    console.error("Get task comments error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

export interface AddTaskCommentRequest {
  content: string;
  parentId?: string;
}

export interface AddTaskCommentResult {
  success: boolean;
  error?: string;
  status?: number;
  comment?: ApiTaskComment;
}

export async function addTaskCommentAction(
  taskId: string,
  data: AddTaskCommentRequest
): Promise<AddTaskCommentResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/tasks/${taskId}/comments`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      body: JSON.stringify(data),
      cache: "no-store",
    });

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
    console.error("Add task comment error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// ============================================================
// Task Activity
// ============================================================

export interface ApiTaskActivity {
  id: string;
  projectId: string;
  userId: string;
  userName: string;
  type: string;
  description: string;
  metadata: Record<string, string> | null;
  timestamp: string;
}

export interface GetTaskActivityResult {
  success: boolean;
  error?: string;
  status?: number;
  activities?: ApiTaskActivity[];
}

export async function getTaskActivityAction(taskId: string): Promise<GetTaskActivityResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/tasks/${taskId}/activity`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to fetch activity";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const data = await response.json();
    return { success: true, activities: data.activities };
  } catch (error) {
    console.error("Get task activity error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// ============================================================
// Task Deliverables
// ============================================================

export interface ApiDeliverableVersion {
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

export interface ApiTaskDeliverable {
  id: string;
  projectId: string;
  milestoneId: string;
  milestoneTitle: string;
  title: string;
  description: string;
  assignedTo: string;
  assignedToName: string;
  status: string;
  currentVersion: string;
  approvedBy: string | null;
  approvedByName: string | null;
  approvedAt: string | null;
  versions: ApiDeliverableVersion[];
}

export interface GetTaskDeliverablesResult {
  success: boolean;
  error?: string;
  status?: number;
  deliverables?: ApiTaskDeliverable[];
}

export async function getTaskDeliverablesAction(taskId: string): Promise<GetTaskDeliverablesResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/tasks/${taskId}/deliverables`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to fetch deliverables";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const data = await response.json();
    return { success: true, deliverables: data.deliverables };
  } catch (error) {
    console.error("Get task deliverables error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// ============================================================
// Milestone Tasks
// ============================================================

export interface ApiMilestoneTask {
  id: string;
  title: string;
  status: string;
}

export interface ApiMilestoneTasksData {
  milestoneId: string;
  milestoneTitle: string;
  tasks: ApiMilestoneTask[];
  completedCount: number;
  totalCount: number;
  completionPercent: number;
}

export interface GetMilestoneTasksResult {
  success: boolean;
  error?: string;
  status?: number;
  data?: ApiMilestoneTasksData;
}

export async function getMilestoneTasksAction(taskId: string): Promise<GetMilestoneTasksResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/tasks/${taskId}/milestone-tasks`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to fetch milestone tasks";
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
    console.error("Get milestone tasks error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}
