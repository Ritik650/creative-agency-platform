"use server";

/**
 * Server actions for user management.
 * Handles fetching and updating user information.
 */

import { getAuthToken } from "@/lib/auth-cookies";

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
  job_title: string | null;
  weekly_capacity: number;
  avatar: string | null;
}

/**
 * Data for updating a user.
 */
export interface UpdateUserData {
  name?: string;
  email?: string;
  role?: string;
  job_title?: string | null;
  weekly_capacity?: number;
}

/**
 * Result of the update user action.
 */
export interface UpdateUserResult {
  success: boolean;
  user?: User;
  error?: string;
}

/**
 * Result of the get user action.
 */
export interface GetUserResult {
  success: boolean;
  user?: User;
  error?: string;
}

/**
 * Result of the list users action.
 */
export interface ListUsersResult {
  success: boolean;
  items?: User[];
  total?: number;
  page?: number;
  page_size?: number;
  error?: string;
}

/**
 * Server action to get a user by ID.
 * Calls the backend userdetails endpoint.
 *
 * @param userId - The ID of the user to fetch
 * @returns GetUserResult with the user data or error
 */
export async function getUserByIdAction(userId: string): Promise<GetUserResult> {
  const token = await getAuthToken();

  if (!token) {
    return {
      success: false,
      error: "Not authenticated",
    };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/users/userdetails?id=${encodeURIComponent(userId)}`,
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
        return {
          success: false,
          error: "User not found",
        };
      }
      const errorData = await response.json();
      return {
        success: false,
        error: errorData.detail || "Failed to fetch user",
      };
    }

    const user = await response.json();
    return {
      success: true,
      user,
    };
  } catch (error) {
    console.error("Get user error:", error);
    return {
      success: false,
      error: "An unexpected error occurred",
    };
  }
}

/**
 * Server action to update a user.
 * Calls the backend PATCH /api/users/{user_id} endpoint.
 *
 * @param userId - The ID of the user to update
 * @param data - The fields to update
 * @returns UpdateUserResult with the updated user or error
 */
export async function updateUserAction(
  userId: string,
  data: UpdateUserData
): Promise<UpdateUserResult> {
  const token = await getAuthToken();

  if (!token) {
    return {
      success: false,
      error: "Not authenticated",
    };
  }

  // Validate that at least one field is provided
  if (!Object.keys(data).some((key) => data[key as keyof UpdateUserData] !== undefined)) {
    return {
      success: false,
      error: "At least one field must be provided for update",
    };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/users/${encodeURIComponent(userId)}`, {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      body: JSON.stringify(data),
      cache: "no-store",
    });

    if (!response.ok) {
      const errorData = await response.json();
      return {
        success: false,
        error: errorData.detail || "Failed to update user",
      };
    }

    const user = await response.json();
    return {
      success: true,
      user,
    };
  } catch (error) {
    console.error("Update user error:", error);
    return {
      success: false,
      error: "An unexpected error occurred",
    };
  }
}

/**
 * Server action to list all users.
 * Calls the backend GET /api/users/ endpoint.
 *
 * @param options - Optional filters and pagination
 * @returns ListUsersResult with the users list or error
 */
export async function listUsersAction(options?: {
  role?: string;
  search?: string;
  page?: number;
  page_size?: number;
}): Promise<ListUsersResult> {
  const token = await getAuthToken();

  if (!token) {
    return {
      success: false,
      error: "Not authenticated",
    };
  }

  // Build query parameters
  const params = new URLSearchParams();
  if (options?.role) params.append("role", options.role);
  if (options?.search) params.append("search", options.search);
  if (options?.page) params.append("page", options.page.toString());
  if (options?.page_size) params.append("page_size", options.page_size.toString());

  const queryString = params.toString();
  const url = `${API_BASE_URL}/api/users/${queryString ? `?${queryString}` : ""}`;

  try {
    const response = await fetch(url, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      const errorData = await response.json();
      return {
        success: false,
        error: errorData.detail || "Failed to list users",
      };
    }

    const data = await response.json();
    return {
      success: true,
      items: data.items,
      total: data.total,
      page: data.page,
      page_size: data.page_size,
    };
  } catch (error) {
    console.error("List users error:", error);
    return {
      success: false,
      error: "An unexpected error occurred",
    };
  }
}

// =========================
// Create User
// =========================

export interface CreateUserRequest {
  email: string;
  password: string;
  name: string;
  role: string;
  weekly_capacity?: number;
  job_title?: string | null;
  avatar?: string | null;
}

export interface CreateUserResult {
  success: boolean;
  user?: User;
  error?: string;
  status?: number;
}

export async function createUserAction(
  data: CreateUserRequest
): Promise<CreateUserResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/users/`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      body: JSON.stringify(data),
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to create user";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const user = await response.json();
    return { success: true, user };
  } catch (error) {
    console.error("Create user error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Team Members
// =========================

export interface TeamMember {
  id: string;
  name: string;
  email: string;
  role: string;
  jobTitle: string | null;
  weeklyCapacity: number;
  assignedHours: number;
  utilizationPercent: number;
  isOverloaded: boolean;
  taskCount: number;
  projectCount: number;
}

export interface GetTeamMembersResult {
  success: boolean;
  members?: TeamMember[];
  error?: string;
}

/**
 * Server action to get all team members with stats.
 * Calls the backend GET /api/teams/members endpoint.
 *
 * @returns GetTeamMembersResult with the members list or error
 */
export async function getTeamMembersAction(): Promise<GetTeamMembersResult> {
  const token = await getAuthToken();

  if (!token) {
    return {
      success: false,
      error: "Not authenticated",
    };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/teams/members`, {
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
      members: data.members,
    };
  } catch (error) {
    console.error("Get team members error:", error);
    return {
      success: false,
      error: "An unexpected error occurred. Please try again.",
    };
  }
}

// =========================
// Team Member Detail
// =========================

export interface MemberTaskSummary {
  total: number;
  todo: number;
  inProgress: number;
  inReview: number;
  done: number;
  blocked: number;
  estimatedHours: number;
  loggedHours: number;
}

export interface MemberCapacity {
  assignedHours: number;
  capacity: number;
  utilizationPercent: number;
  isOverloaded: boolean;
}

export interface MemberProject {
  id: string;
  name: string;
  status: string;
  startDate: string | null;
  endDate: string | null;
  role: string;
  taskCount: number;
  doneTaskCount: number;
}

export interface TeamMemberDetail {
  id: string;
  name: string;
  email: string;
  role: string;
  jobTitle: string | null;
  weeklyCapacity: number;
  taskSummary: MemberTaskSummary;
  capacity: MemberCapacity;
  projects: MemberProject[];
}

export interface GetTeamMemberDetailResult {
  success: boolean;
  member?: TeamMemberDetail;
  error?: string;
}

/**
 * Server action to get a team member's detail by ID.
 * Calls the backend GET /api/teams/members/{member_id} endpoint.
 *
 * @param memberId - The ID of the team member to fetch
 * @returns GetTeamMemberDetailResult with the member data or error
 */
export async function getTeamMemberByIdAction(
  memberId: string
): Promise<GetTeamMemberDetailResult> {
  const token = await getAuthToken();

  if (!token) {
    return {
      success: false,
      error: "Not authenticated",
    };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/teams/members/${encodeURIComponent(memberId)}`,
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
        return {
          success: false,
          error: "Member not found",
        };
      }
      let errorMessage = "Failed to fetch team member";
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

    const member = await response.json();

    return {
      success: true,
      member,
    };
  } catch (error) {
    console.error("Get team member detail error:", error);
    return {
      success: false,
      error: "An unexpected error occurred. Please try again.",
    };
  }
}

// =========================
// Member Tasks
// =========================

export interface MemberTask {
  id: string;
  projectId: string;
  milestoneId: string;
  title: string;
  description: string;
  assignedTo: string;
  status: string;
  priority: string;
  estimatedHours: number;
  loggedHours: number;
  dueDate: string | null;
  tags: string[];
}

export interface GetMemberTasksResult {
  success: boolean;
  tasks?: MemberTask[];
  error?: string;
}

/**
 * Server action to get all tasks for a team member.
 */
export async function getMemberTasksAction(
  memberId: string
): Promise<GetMemberTasksResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated" };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/teams/members/${encodeURIComponent(memberId)}/tasks`,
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
      let errorMessage = "Failed to fetch member tasks";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // Ignore
      }
      return { success: false, error: errorMessage };
    }

    const data = await response.json();
    return { success: true, tasks: data.tasks };
  } catch (error) {
    console.error("Get member tasks error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

// =========================
// Member Projects
// =========================

export interface MemberProjectItem {
  id: string;
  name: string;
  status: string;
  startDate: string | null;
  endDate: string | null;
  role: string;
  taskCount: number;
  doneTaskCount: number;
}

export interface GetMemberProjectsResult {
  success: boolean;
  projects?: MemberProjectItem[];
  error?: string;
}

/**
 * Server action to get all projects for a team member.
 */
export async function getMemberProjectsAction(
  memberId: string
): Promise<GetMemberProjectsResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated" };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/teams/members/${encodeURIComponent(memberId)}/projects`,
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
      let errorMessage = "Failed to fetch member projects";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // Ignore
      }
      return { success: false, error: errorMessage };
    }

    const data = await response.json();
    return { success: true, projects: data.projects };
  } catch (error) {
    console.error("Get member projects error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}
