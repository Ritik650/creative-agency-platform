"use server";

import { getAuthToken } from "@/lib/auth-cookies";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type BudgetStatus =
  | "draft"
  | "pending"
  | "agency_approved"
  | "client_approved"
  | "approved"
  | "rejected"
  | "revised";

export interface BudgetLineItem {
  id: string;
  description: string;
  category: string;
  quantity: number;
  unitCost: number;
  total: number;
}

export interface BudgetListItem {
  id: string;
  projectId: string;
  projectName: string;
  title: string;
  description: string;
  requestedBy: string;
  requestedByName: string;
  status: BudgetStatus;
  totalAmount: number;
  submittedAt: string;
  agencyApprovedBy: string | null;
  agencyApprovedByName: string | null;
  agencyApprovedAt: string | null;
  clientApprovedBy: string | null;
  clientApprovedByName: string | null;
  clientApprovedAt: string | null;
}

export interface BudgetDetail extends BudgetListItem {
  lineItems: BudgetLineItem[];
  notes: string | null;
}

export interface ListBudgetsResult {
  success: boolean;
  error?: string;
  status?: number;
  budgets?: BudgetListItem[];
  total?: number;
}

export interface GetBudgetDetailResult {
  success: boolean;
  error?: string;
  status?: number;
  budget?: BudgetDetail;
}

export interface ApproveBudgetResult {
  success: boolean;
  error?: string;
  status?: number;
  message?: string;
  newStatus?: BudgetStatus;
}

export interface RejectBudgetResult {
  success: boolean;
  error?: string;
  status?: number;
  message?: string;
}

export async function listBudgetsAction(
  filters?: { status?: string; projectId?: string }
): Promise<ListBudgetsResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const params = new URLSearchParams();
    if (filters?.status) params.append("status", filters.status);
    if (filters?.projectId) params.append("project_id", filters.projectId);

    const qs = params.toString();
    const url = `${API_BASE_URL}/api/budgets${qs ? `?${qs}` : ""}`;

    const response = await fetch(url, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to fetch budgets";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const data = await response.json();
    return { success: true, budgets: data.budgets, total: data.total };
  } catch (error) {
    console.error("List budgets error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

export async function getBudgetDetailAction(
  budgetId: string
): Promise<GetBudgetDetailResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/budgets/${budgetId}`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      if (response.status === 404) {
        return { success: false, error: "Budget not found", status: 404 };
      }
      let errorMessage = "Failed to fetch budget details";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const budget = await response.json();
    return { success: true, budget };
  } catch (error) {
    console.error("Get budget detail error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

export async function approveBudgetAction(
  budgetId: string,
  notes?: string
): Promise<ApproveBudgetResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const body: { notes?: string } = {};
    if (notes) body.notes = notes;

    const response = await fetch(`${API_BASE_URL}/api/budgets/${budgetId}/approve`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      body: JSON.stringify(body),
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to approve budget";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const data = await response.json();
    return { success: true, message: data.message, newStatus: data.newStatus };
  } catch (error) {
    console.error("Approve budget error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

export async function rejectBudgetAction(
  budgetId: string,
  reason: string
): Promise<RejectBudgetResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/budgets/${budgetId}/reject`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      body: JSON.stringify({ reason }),
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to reject budget";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const data = await response.json();
    return { success: true, message: data.message };
  } catch (error) {
    console.error("Reject budget error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

export interface CreateBudgetRequest {
  projectId: string;
  title: string;
  description: string;
  lineItems: {
    description: string;
    category: string;
    quantity: number;
    unitCost: number;
  }[];
  notes?: string;
}

export interface CreateBudgetResult {
  success: boolean;
  error?: string;
  status?: number;
  budget?: BudgetDetail;
}

export async function createBudgetAction(
  data: CreateBudgetRequest
): Promise<CreateBudgetResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/budgets`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      body: JSON.stringify(data),
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to create budget";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const budget = await response.json();
    return { success: true, budget };
  } catch (error) {
    console.error("Create budget error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}
