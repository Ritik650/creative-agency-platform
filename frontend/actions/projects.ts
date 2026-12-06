"use server";

/**
 * Server actions for projects.
 * Handles fetching project data from the backend API.
 */

import { getAuthToken } from "@/lib/auth-cookies";

/**
 * Base URL for the backend API.
 */
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/**
 * Project interface matching backend response.
 */
export interface Project {
  id: string;
  name: string;
  description: string | null;
  clientId: string | null;
  clientName: string | null;
  projectManagerId: string | null;
  projectManagerName: string | null;
  status: string;
  priority: string;
  startDate: string | null;
  endDate: string | null;
  totalBudget: number | null;
  currency: string | null;
  tags: string[];
  createdAt: string;
  updatedAt: string;
}

/**
 * Result of the list user projects action.
 */
export interface ListUserProjectsResult {
  success: boolean;
  error?: string;
  projects?: Project[];
  total?: number;
  page?: number;
  limit?: number;
  totalPages?: number;
}

/**
 * Server action to list projects accessible to the current user.
 * Uses the auth token from cookies to authenticate.
 *
 * @param search - Optional search query for project/client name
 * @param client_id - Optional client ID filter
 * @param status - Optional status filter
 * @param priority - Optional priority filter
 * @param start_date_from - Optional start date from filter (ISO format)
 * @param start_date_to - Optional start date to filter (ISO format)
 * @param page - Page number (default: 1)
 * @param limit - Items per page (default: 20, max: 100)
 * @returns ListUserProjectsResult with projects array
 */
export async function listUserProjectsAction(
  search?: string,
  client_id?: string,
  status?: string,
  priority?: string,
  start_date_from?: string,
  start_date_to?: string,
  page: number = 1,
  limit: number = 100
): Promise<ListUserProjectsResult> {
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
    if (search) params.append("search", search);
    if (client_id) params.append("client_id", client_id);
    if (status) params.append("status", status);
    if (priority) params.append("priority", priority);
    if (start_date_from) params.append("start_date_from", start_date_from);
    if (start_date_to) params.append("start_date_to", start_date_to);
    params.append("page", page.toString());
    params.append("limit", limit.toString());

    const queryString = params.toString();
    const endpoint = `/api/projects/user${queryString ? `?${queryString}` : ""}`;

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to fetch projects";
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
      projects: data.projects,
      total: data.total,
      page: data.page,
      limit: data.limit,
      totalPages: data.totalPages,
    };
  } catch (error) {
    console.error("List user projects error:", error);
    return {
      success: false,
      error: "An unexpected error occurred. Please try again.",
    };
  }
}

// =========================
// Project Tasks
// =========================

export interface ProjectTaskItem {
  id: string;
  projectId: string;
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
  tags: string[];
}

export interface ProjectTaskStats {
  total: number;
  todo: number;
  inProgress: number;
  inReview: number;
  done: number;
  blocked: number;
}

export interface GetProjectTasksResult {
  success: boolean;
  error?: string;
  status?: number;
  tasks?: ProjectTaskItem[];
  stats?: ProjectTaskStats;
}

/**
 * Server action to get tasks for a specific project.
 *
 * @param projectId - The project ID
 * @param filters - Optional filters: status, milestoneId, assignedTo
 */
export async function getProjectTasksAction(
  projectId: string,
  filters?: { status?: string; milestoneId?: string; assignedTo?: string }
): Promise<GetProjectTasksResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const params = new URLSearchParams();
    if (filters?.status) params.append("status", filters.status);
    if (filters?.milestoneId) params.append("milestoneId", filters.milestoneId);
    if (filters?.assignedTo) params.append("assignedTo", filters.assignedTo);

    const qs = params.toString();
    const url = `${API_BASE_URL}/api/projects/${projectId}/tasks${qs ? `?${qs}` : ""}`;

    const response = await fetch(url, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to fetch project tasks";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const data = await response.json();
    return { success: true, tasks: data.tasks, stats: data.stats };
  } catch (error) {
    console.error("Get project tasks error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Project Overview Stats
// =========================

export interface OverviewClientInfo {
  id: string;
  name: string;
  industry: string;
}

export interface OverviewManagerInfo {
  id: string;
  name: string;
  email: string;
  jobTitle: string | null;
}

export interface OverviewTeamMemberInfo {
  id: string;
  name: string;
  role: string;
  jobTitle: string | null;
}

export interface OverviewTaskStats {
  total: number;
  todo: number;
  inProgress: number;
  inReview: number;
  done: number;
  blocked: number;
}

export interface OverviewMilestoneStats {
  total: number;
  completed: number;
  inProgress: number;
  pending: number;
}

export interface OverviewBudgetStats {
  total: number;
  approved: number;
  pending: number;
  spent: number;
}

export interface OverviewTimeStats {
  estimated: number;
  logged: number;
  billable: number;
  nonBillable: number;
}

export interface OverviewTeamStats {
  size: number;
  capacity: number;
  allocated: number;
}

export interface ProjectOverviewStats {
  projectId: string;
  name: string;
  description: string | null;
  status: string;
  priority: string;
  startDate: string | null;
  endDate: string | null;
  totalBudget: number | null;
  currency: string | null;
  tags: string[];
  createdAt: string;
  updatedAt: string;
  client: OverviewClientInfo | null;
  projectManager: OverviewManagerInfo | null;
  teamMembers: OverviewTeamMemberInfo[];
  progress: number;
  tasks: OverviewTaskStats;
  milestones: OverviewMilestoneStats;
  budget: OverviewBudgetStats;
  time: OverviewTimeStats;
  team: OverviewTeamStats;
}

export interface GetOverviewStatsResult {
  success: boolean;
  error?: string;
  data?: ProjectOverviewStats;
}

/**
 * Server action to get project overview stats by project ID.
 * Uses the auth token from cookies to authenticate.
 *
 * @param projectId - The project ID to fetch overview stats for
 * @returns GetOverviewStatsResult with aggregated stats
 */
export async function getProjectOverviewStatsAction(
  projectId: string
): Promise<GetOverviewStatsResult> {
  const token = await getAuthToken();

  if (!token) {
    return {
      success: false,
      error: "Not authenticated",
    };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/overviewstats`,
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
      let errorMessage = "Failed to fetch project overview stats";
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
      data,
    };
  } catch (error) {
    console.error("Get project overview stats error:", error);
    return {
      success: false,
      error: "An unexpected error occurred. Please try again.",
    };
  }
}

// =========================
// Update Project
// =========================

export interface UpdateProjectRequest {
  name?: string;
  description?: string;
  clientId?: string;
  projectManagerId?: string;
  teamMemberIds?: string[];
  status?: string;
  priority?: string;
  startDate?: string;
  endDate?: string;
  totalBudget?: number;
  currency?: string;
  tags?: string[];
}

export interface UpdateProjectResult {
  success: boolean;
  error?: string;
  status?: number;
  project?: {
    id: string;
    name: string;
    status: string;
    priority: string;
    updatedAt: string;
  };
}

// =========================
// Team Capacity
// =========================

export interface TeamCapacityUser {
  id: string;
  name: string;
  email: string;
  role: string;
  jobTitle: string | null;
  weeklyCapacity: number;
}

export interface OtherProject {
  id: string;
  name: string;
}

export interface TeamCapacityMember {
  user: TeamCapacityUser;
  assignedHours: number;
  capacity: number;
  utilizationPercent: number;
  isOverloaded: boolean;
  otherProjects: OtherProject[];
}

export interface GetProjectTeamCapacityResult {
  success: boolean;
  error?: string;
  members?: TeamCapacityMember[];
}

export async function getProjectTeamCapacityAction(
  projectId: string
): Promise<GetProjectTeamCapacityResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated" };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/team-capacity`,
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
      let errorMessage = "Failed to fetch team capacity";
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
      members: data.members,
    };
  } catch (error) {
    console.error("Get team capacity error:", error);
    return {
      success: false,
      error: "An unexpected error occurred. Please try again.",
    };
  }
}

/**
 * Server action to partially update a project.
 *
 * @param projectId - The project ID (e.g. "prj_001")
 * @param data - Fields to update (all optional)
 * @returns UpdateProjectResult with updated fields or an error
 */
export async function updateProjectAction(
  projectId: string,
  data: UpdateProjectRequest
): Promise<UpdateProjectResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/projects/${projectId}`, {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      body: JSON.stringify(data),
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to update project";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const project = await response.json();
    return { success: true, project };
  } catch (error) {
    console.error("Update project error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Project Milestones
// =========================

export interface ProjectMilestoneItem {
  id: string;
  projectId: string;
  title: string;
  description: string;
  dueDate: string;
  status: string;
  order: number;
  totalTasks: number;
  completedTasks: number;
}

export interface ProjectMilestoneStats {
  total: number;
  pending: number;
  inProgress: number;
  completed: number;
  overdue: number;
}

export interface GetProjectMilestonesResult {
  success: boolean;
  error?: string;
  status?: number;
  milestones?: ProjectMilestoneItem[];
  stats?: ProjectMilestoneStats;
}

export async function getProjectMilestonesAction(
  projectId: string
): Promise<GetProjectMilestonesResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/milestones`,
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
      let errorMessage = "Failed to fetch project milestones";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const data = await response.json();
    return { success: true, milestones: data.milestones, stats: data.stats };
  } catch (error) {
    console.error("Get project milestones error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Project Timesheets
// =========================

export interface ApiTimesheetEntry {
  id: string;
  userId: string;
  userName: string;
  taskId: string;
  taskTitle: string;
  projectId: string;
  date: string;
  hours: number;
  description: string;
  billable: boolean;
  status: string;
  approvedBy: string | null;
  submittedAt: string | null;
  rejectedReason: string | null;
}

export interface ApiTimesheetSummary {
  billable: number;
  nonBillable: number;
  total: number;
}

export interface GetProjectTimesheetsResult {
  success: boolean;
  error?: string;
  status?: number;
  entries?: ApiTimesheetEntry[];
  summary?: ApiTimesheetSummary;
}

/**
 * Server action to get timesheet entries for a specific project.
 *
 * @param projectId - The project ID
 */
export async function getProjectTimesheetsAction(
  projectId: string
): Promise<GetProjectTimesheetsResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/timesheets`,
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
      let errorMessage = "Failed to fetch project timesheets";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const data = await response.json();
    return { success: true, entries: data.entries, summary: data.summary };
  } catch (error) {
    console.error("Get project timesheets error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Project Deliverables
// =========================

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

export interface ApiDeliverable {
  id: string;
  projectId: string;
  milestoneId: string;
  taskId: string;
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

export interface GetProjectDeliverablesResult {
  success: boolean;
  error?: string;
  status?: number;
  deliverables?: ApiDeliverable[];
}

/**
 * Server action to get deliverables for a specific project.
 *
 * @param projectId - The project ID
 */
export async function getProjectDeliverablesAction(
  projectId: string
): Promise<GetProjectDeliverablesResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/deliverables`,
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
      let errorMessage = "Failed to fetch project deliverables";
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
    console.error("Get project deliverables error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Project Activity
// =========================

export interface ApiActivityLogEntry {
  id: string;
  projectId: string;
  userId: string;
  userName: string;
  type: string;
  description: string;
  metadata: Record<string, string> | null;
  timestamp: string;
}

export interface GetProjectActivityResult {
  success: boolean;
  error?: string;
  status?: number;
  activities?: ApiActivityLogEntry[];
}

/**
 * Server action to get activity log entries for a specific project.
 *
 * @param projectId - The project ID
 */
export async function getProjectActivityAction(
  projectId: string
): Promise<GetProjectActivityResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/activity`,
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
      let errorMessage = "Failed to fetch project activity";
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
    console.error("Get project activity error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Project Expenses
// =========================

export interface ProjectExpenseItem {
  id: string;
  projectId: string;
  title: string;
  category: import("./expenses").ExpenseCategory;
  amount: number;
  date: string;
  recordedBy: string;
  recordedByName: string;
  status: import("./expenses").ExpenseStatus;
  notes: string | null;
}

export interface ProjectExpenseStats {
  totalVerified: number;
  totalSubmitted: number;
  totalDisputed: number;
  totalAll: number;
  count: number;
}

export interface GetProjectExpensesResult {
  success: boolean;
  error?: string;
  status?: number;
  expenses?: ProjectExpenseItem[];
  stats?: ProjectExpenseStats;
}

/**
 * Server action to get expenses for a specific project.
 *
 * @param projectId - The project ID
 * @param filters - Optional filters: status, category
 */
export async function getProjectExpensesAction(
  projectId: string,
  filters?: { status?: string; category?: string }
): Promise<GetProjectExpensesResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const params = new URLSearchParams();
    if (filters?.status) params.append("status", filters.status);
    if (filters?.category) params.append("category", filters.category);

    const qs = params.toString();
    const url = `${API_BASE_URL}/api/projects/${projectId}/expenses${qs ? `?${qs}` : ""}`;

    const response = await fetch(url, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to fetch project expenses";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const data = await response.json();
    return { success: true, expenses: data.expenses, stats: data.stats };
  } catch (error) {
    console.error("Get project expenses error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Project Budgets
// =========================

export interface ProjectBudgetLineItem {
  id: string;
  description: string;
  category: string;
  quantity: number;
  unitCost: number;
  total: number;
}

export interface ProjectBudgetItem {
  id: string;
  projectId: string;
  title: string;
  description: string;
  requestedBy: string;
  requestedByName: string;
  status: string;
  lineItems: ProjectBudgetLineItem[];
  totalAmount: number;
  submittedAt: string;
  agencyApprovedBy: string | null;
  agencyApprovedByName: string | null;
  agencyApprovedAt: string | null;
  clientApprovedBy: string | null;
  clientApprovedByName: string | null;
  clientApprovedAt: string | null;
  notes: string | null;
}

export interface GetProjectBudgetsResult {
  success: boolean;
  error?: string;
  status?: number;
  budgets?: ProjectBudgetItem[];
}

/**
 * Server action to get budget requests for a specific project.
 *
 * @param projectId - The project ID
 * @param filters - Optional filters: status
 */
export async function getProjectBudgetsAction(
  projectId: string,
  filters?: { status?: string }
): Promise<GetProjectBudgetsResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const params = new URLSearchParams();
    if (filters?.status) params.append("status", filters.status);

    const qs = params.toString();
    const url = `${API_BASE_URL}/api/projects/${projectId}/budgets${qs ? `?${qs}` : ""}`;

    const response = await fetch(url, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to fetch project budgets";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const data = await response.json();
    return { success: true, budgets: data.budgets };
  } catch (error) {
    console.error("Get project budgets error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Project Briefs
// =========================

export type BriefStatus =
  | "draft"
  | "pending_approval"
  | "approved"
  | "revision_requested"
  | "rejected";

export interface ApiBriefAttachment {
  id: string;
  name: string;
  type: "document" | "image" | "audio" | "video" | "file";
  source: "email" | "call" | "message" | "meeting" | "direct" | "other";
  url: string;
  uploadedBy: string;
  uploadedByName: string;
  uploadedAt: string;
  note: string;
}

export interface ApiBriefVersion {
  version: number;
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
  attachments: ApiBriefAttachment[];
  updatedBy: string;
  updatedByName: string;
  updatedAt: string;
  changeNote: string;
}

export interface ApiBrief {
  id: string;
  projectId: string;
  currentVersion: number;
  status: BriefStatus;
  submittedBy?: string;
  submittedByName?: string;
  submittedAt?: string;
  approvedBy?: string;
  approvedByName?: string;
  approvedAt?: string;
  approvalDeadline?: string;
  reviewDeadline?: string;
  createdAt: string;
  updatedAt: string;
  versions: ApiBriefVersion[];
}

export interface GetProjectBriefResult {
  success: boolean;
  error?: string;
  status?: number;
  brief?: ApiBrief | null;
}

/**
 * Server action to get the brief for a specific project.
 *
 * @param projectId - The project ID
 */
export async function getProjectBriefAction(
  projectId: string
): Promise<GetProjectBriefResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/briefs`,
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
      let errorMessage = "Failed to fetch project brief";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const data = await response.json();
    return { success: true, brief: data.brief };
  } catch (error) {
    console.error("Get project brief error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Project By ID
// =========================

export interface ProjectClientInfo {
  id: string;
  name: string;
  industry: string;
}

export interface ProjectManagerInfo {
  id: string;
  name: string;
  email: string;
  jobTitle: string | null;
}

export interface ProjectTeamMemberInfo {
  id: string;
  name: string;
  role: string;
  jobTitle: string | null;
}

export interface GetProjectByIdResult {
  success: boolean;
  error?: string;
  status?: number;
  project?: {
    projectId: string;
    name: string;
    description: string | null;
    status: string;
    priority: string;
    startDate: string | null;
    endDate: string | null;
    totalBudget: number | null;
    currency: string | null;
    tags: string[];
    createdAt: string;
    updatedAt: string;
    client: ProjectClientInfo | null;
    projectManager: ProjectManagerInfo | null;
    teamMembers: ProjectTeamMemberInfo[];
  };
}

/**
 * Server action to get project details by ID.
 * Calls the backend GET /api/projects/{id}/overviewstats endpoint.
 *
 * @param projectId - The project ID to fetch
 * @returns GetProjectByIdResult with the project data or error
 */
export async function getProjectByIdAction(
  projectId: string
): Promise<GetProjectByIdResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/overviewstats`,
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
      if (response.status === 404) {
        return { success: false, error: "Project not found", status: 404 };
      }
      let errorMessage = "Failed to fetch project";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const data = await response.json();
    return {
      success: true,
      project: {
        projectId: data.projectId,
        name: data.name,
        description: data.description,
        status: data.status,
        priority: data.priority,
        startDate: data.startDate,
        endDate: data.endDate,
        totalBudget: data.totalBudget,
        currency: data.currency,
        tags: data.tags,
        createdAt: data.createdAt,
        updatedAt: data.updatedAt,
        client: data.client,
        projectManager: data.projectManager,
        teamMembers: data.teamMembers,
      },
    };
  } catch (error) {
    console.error("Get project by ID error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Create Deliverable
// =========================

export interface CreateDeliverableRequest {
  title: string;
  description: string;
  milestoneId: string;
  taskId: string;
}

export interface CreateDeliverableResult {
  success: boolean;
  error?: string;
  status?: number;
  deliverable?: {
    id: string;
    projectId: string;
    milestoneId: string;
    taskId: string;
    title: string;
    description: string;
    assignedTo: string;
    assignedToName: string;
    status: string;
    currentVersion: string;
  };
}

/**
 * Server action to create a new deliverable for a project.
 *
 * @param projectId - The project ID
 * @param data - Deliverable details (title, description, milestoneId, taskId)
 */
export async function createDeliverableAction(
  projectId: string,
  data: CreateDeliverableRequest
): Promise<CreateDeliverableResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/deliverables`,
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
      let errorMessage = "Failed to create deliverable";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const deliverable = await response.json();
    return { success: true, deliverable };
  } catch (error) {
    console.error("Create deliverable error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Assignable Users
// =========================

export interface AssignableUser {
  id: string;
  name: string;
  email: string;
  role: string;
  jobTitle: string | null;
  weeklyCapacity: number;
  totalAssignedHours: number;
  utilizationPercent: number;
  isOverloaded: boolean;
}

export interface GetAssignableUsersResult {
  success: boolean;
  error?: string;
  status?: number;
  users?: AssignableUser[];
}

export async function getProjectAssignableUsersAction(
  projectId: string
): Promise<GetAssignableUsersResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/projects/${projectId}/assignable-users`,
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
      let errorMessage = "Failed to fetch assignable users";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const data = await response.json();
    return { success: true, users: data.users };
  } catch (error) {
    console.error("Get assignable users error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}
