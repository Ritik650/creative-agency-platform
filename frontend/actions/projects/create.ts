"use server";

/**
 * Server actions for project creation.
 * Handles fetching data and creating projects using the backend API.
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
  status: string;
  since: string;
  userId: string | null;
}

/**
 * Project Manager interface matching backend response.
 */
export interface ProjectManager {
  id: string;
  email: string;
  name: string;
  role: string;
  jobTitle: string | null;
  weeklyCapacity: number | null;
}

/**
 * Team Member interface matching backend response.
 */
export interface TeamMember {
  id: string;
  email: string;
  name: string;
  role: string;
  jobTitle: string | null;
  weeklyCapacity: number | null;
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
 * Server action to list clients for project creation.
 * Uses the auth token from cookies to authenticate.
 *
 * @returns ListClientsResult with clients array
 */
export async function listClientsAction(): Promise<ListClientsResult> {
  const token = await getAuthToken();

  if (!token) {
    return {
      success: false,
      error: "Not authenticated",
    };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/projects/clients`, {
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
 * Result of the list project managers action.
 */
export interface ListProjectManagersResult {
  success: boolean;
  error?: string;
  projectManagers?: ProjectManager[];
  total?: number;
}

/**
 * Server action to list project managers for project creation.
 * Uses the auth token from cookies to authenticate.
 *
 * @returns ListProjectManagersResult with project managers array
 */
export async function listProjectManagersAction(): Promise<ListProjectManagersResult> {
  const token = await getAuthToken();

  if (!token) {
    return {
      success: false,
      error: "Not authenticated",
    };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/projects/project-managers`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to fetch project managers";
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
      projectManagers: data.projectManagers,
      total: data.total,
    };
  } catch (error) {
    console.error("List project managers error:", error);
    return {
      success: false,
      error: "An unexpected error occurred. Please try again.",
    };
  }
}

/**
 * Result of the list team members action.
 */
export interface ListTeamMembersResult {
  success: boolean;
  error?: string;
  teamMembers?: TeamMember[];
  total?: number;
}

/**
 * Server action to list team members for project creation.
 * Uses the auth token from cookies to authenticate.
 *
 * @returns ListTeamMembersResult with team members array
 */
export async function listTeamMembersAction(): Promise<ListTeamMembersResult> {
  const token = await getAuthToken();

  if (!token) {
    return {
      success: false,
      error: "Not authenticated",
    };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/projects/team-members`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to fetch team members";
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
      teamMembers: data.teamMembers,
      total: data.total,
    };
  } catch (error) {
    console.error("List team members error:", error);
    return {
      success: false,
      error: "An unexpected error occurred. Please try again.",
    };
  }
}

/**
 * Project creation request interface.
 */
export interface ProjectCreateRequest {
  name: string;
  description: string | null;
  clientId: string;
  projectManagerId: string;
  teamMemberIds: string[];
  status: string;
  priority: string;
  startDate: string;
  endDate: string;
  totalBudget: number;
  currency: string;
  tags: string[];
}

/**
 * Result of the create project action.
 */
export interface CreateProjectResult {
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

/**
 * Server action to create a new project.
 * Uses the auth token from cookies to authenticate.
 *
 * @param data - Project creation data
 * @returns CreateProjectResult with created project or error
 */
export async function createProjectAction(
  data: ProjectCreateRequest
): Promise<CreateProjectResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/projects/create`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      body: JSON.stringify(data),
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to create project";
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
    console.error("Create project error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}
