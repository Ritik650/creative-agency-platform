"use server";

import { getAuthToken } from "@/lib/auth-cookies";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type ExpenseCategory =
  | "design"
  | "development"
  | "production"
  | "strategy"
  | "materials"
  | "software"
  | "travel"
  | "other";

export type ExpenseStatus = "submitted" | "verified" | "disputed";

export interface Expense {
  id: string;
  projectId: string;
  title: string;
  category: ExpenseCategory;
  amount: number;
  date: string;
  recordedBy: string;
  recordedByName: string;
  status: ExpenseStatus;
  notes: string | null;
}

export interface CreateExpenseRequest {
  projectId: string;
  title: string;
  category: ExpenseCategory;
  amount: number;
  date: string;
  notes?: string;
}

export interface CreateExpenseResult {
  success: boolean;
  error?: string;
  status?: number;
  expense?: Expense;
}

export interface VerifyExpenseResult {
  success: boolean;
  error?: string;
  status?: number;
  message?: string;
  newStatus?: ExpenseStatus;
}

export interface DisputeExpenseResult {
  success: boolean;
  error?: string;
  status?: number;
  message?: string;
  newStatus?: ExpenseStatus;
}

export async function createExpenseAction(
  data: CreateExpenseRequest
): Promise<CreateExpenseResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/expenses`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      body: JSON.stringify(data),
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to create expense";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // ignore
      }
      return { success: false, error: errorMessage, status: response.status };
    }

    const expense = await response.json();
    return { success: true, expense };
  } catch (error) {
    console.error("Create expense error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

export async function verifyExpenseAction(
  expenseId: string
): Promise<VerifyExpenseResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/expenses/${expenseId}/verify`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to verify expense";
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
    console.error("Verify expense error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}

export async function disputeExpenseAction(
  expenseId: string
): Promise<DisputeExpenseResult> {
  const token = await getAuthToken();

  if (!token) {
    return { success: false, error: "Not authenticated", status: 401 };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/expenses/${expenseId}/dispute`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to dispute expense";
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
    console.error("Dispute expense error:", error);
    return { success: false, error: "An unexpected error occurred. Please try again." };
  }
}
