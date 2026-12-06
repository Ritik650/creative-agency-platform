import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatCurrency(amount: number): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(amount);
}

export function formatLabel(str: string): string {
  return str
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

// ─── Badge Colors (using globals.css CSS variables) ─────────

export const projectStatusColors: Record<string, string> = {
  planning: "bg-status-backlog text-status-backlog-foreground",
  in_progress: "bg-status-in-progress text-status-in-progress-foreground",
  review: "bg-status-review text-status-review-foreground",
  on_hold: "bg-status-hold text-status-hold-foreground",
  completed: "bg-status-completed text-status-completed-foreground",
  cancelled: "bg-status-cancelled text-status-cancelled-foreground",
};

export const priorityColors: Record<string, string> = {
  low: "text-priority-low",
  medium: "text-priority-medium",
  high: "text-priority-high",
  urgent: "text-priority-critical",
};

export const taskStatusColors: Record<string, string> = {
  todo: "bg-status-todo text-status-todo-foreground",
  in_progress: "bg-status-in-progress text-status-in-progress-foreground",
  in_review: "bg-status-review text-status-review-foreground",
  done: "bg-status-completed text-status-completed-foreground",
  blocked: "bg-status-blocked text-status-blocked-foreground",
};

export const budgetStatusColors: Record<string, string> = {
  draft: "bg-status-draft text-status-draft-foreground",
  pending: "bg-status-pending text-status-pending-foreground",
  agency_approved: "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200",
  client_approved: "bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200",
  approved: "bg-status-completed text-status-completed-foreground",
  rejected: "bg-status-cancelled text-status-cancelled-foreground",
  revised: "bg-status-review text-status-review-foreground",
};

export const expenseStatusColors: Record<string, string> = {
  submitted: "bg-status-pending text-status-pending-foreground",
  verified: "bg-status-completed text-status-completed-foreground",
  disputed: "bg-status-cancelled text-status-cancelled-foreground",
};

export const deliverableStatusColors: Record<string, string> = {
  in_progress: "bg-status-in-progress text-status-in-progress-foreground",
  in_review: "bg-status-review text-status-review-foreground",
  approved: "bg-status-completed text-status-completed-foreground",
  revision_requested: "bg-status-blocked text-status-blocked-foreground",
};

export const milestoneStatusColors: Record<string, string> = {
  pending: "bg-status-todo text-status-todo-foreground",
  in_progress: "bg-status-in-progress text-status-in-progress-foreground",
  completed: "bg-status-completed text-status-completed-foreground",
  overdue: "bg-status-blocked text-status-blocked-foreground",
};

export const timesheetStatusColors: Record<string, string> = {
  draft: "bg-status-draft text-status-draft-foreground",
  submitted: "bg-status-pending text-status-pending-foreground",
  approved: "bg-status-completed text-status-completed-foreground",
  rejected: "bg-status-cancelled text-status-cancelled-foreground",
};
