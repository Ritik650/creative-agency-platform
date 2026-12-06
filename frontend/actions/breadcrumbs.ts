"use server";

import { getAuthToken } from "@/lib/auth-cookies";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface BreadcrumbLookupResult {
  success: boolean;
  error?: string;
  projects?: { id: string; name: string }[];
  tasks?: { id: string; name: string }[];
  milestones?: { id: string; name: string }[];
  budgets?: { id: string; name: string }[];
  briefs?: { id: string; name: string }[];
}

export async function getBreadcrumbLookupAction(ids: {
  projectIds?: string[];
  taskIds?: string[];
  milestoneIds?: string[];
  budgetIds?: string[];
  briefIds?: string[];
}): Promise<BreadcrumbLookupResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated" };
  }

  try {
    const params = new URLSearchParams();
    if (ids.projectIds?.length) params.append("project_ids", ids.projectIds.join(","));
    if (ids.taskIds?.length) params.append("task_ids", ids.taskIds.join(","));
    if (ids.milestoneIds?.length) params.append("milestone_ids", ids.milestoneIds.join(","));
    if (ids.budgetIds?.length) params.append("budget_ids", ids.budgetIds.join(","));
    if (ids.briefIds?.length) params.append("brief_ids", ids.briefIds.join(","));

    const response = await fetch(`${API_BASE_URL}/api/breadcrumbs/lookup?${params.toString()}`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      if (response.status === 404) {
        return { success: true, projects: [], tasks: [], milestones: [], budgets: [], briefs: [] };
      }
      let errorMessage = "Failed to fetch breadcrumb data";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {}
      return { success: false, error: errorMessage };
    }

    const data = await response.json();
    return {
      success: true,
      projects: data.projects || [],
      tasks: data.tasks || [],
      milestones: data.milestones || [],
      budgets: data.budgets || [],
      briefs: data.briefs || [],
    };
  } catch (error) {
    console.error("Get breadcrumb lookup error:", error);
    return { success: false, error: "An unexpected error occurred" };
  }
}
