/**
 * Centralized permission helper functions for Role-Based Access Control (RBAC)
 * 
 * Roles hierarchy:
 * - agency_owner: Full administrative access
 * - ops_admin: Operations admin - manages projects, budgets, team
 * - project_manager: Manages assigned projects and related items
 * - team_member: Works on assigned tasks, logs timesheets
 * - client: Client portal access - views and approves items
 */

export type UserRole =
  | "agency_owner"
  | "ops_admin"
  | "project_manager"
  | "client"
  | "team_member";

// ─── Task Permissions ───────────────────────────────────────────────────────

/**
 * Check if a user can create tasks
 * Only agency_owner, ops_admin, and project_manager can create tasks
 */
export function canCreateTask(role: UserRole): boolean {
  return role === "agency_owner" || role === "ops_admin" || role === "project_manager";
}

/**
 * Check if a user can edit tasks
 * Only agency_owner, ops_admin, and project_manager can edit tasks
 */
export function canEditTask(role: UserRole): boolean {
  return canCreateTask(role);
}

/**
 * Check if a user can delete tasks
 * Only agency_owner, ops_admin, and project_manager can delete tasks
 */
export function canDeleteTask(role: UserRole): boolean {
  return canCreateTask(role);
}

// ─── Milestone Permissions ──────────────────────────────────────────────────

/**
 * Check if a user can create milestones
 * Only agency_owner, ops_admin, and project_manager can create milestones
 */
export function canCreateMilestone(role: UserRole): boolean {
  return role === "agency_owner" || role === "ops_admin" || role === "project_manager";
}

/**
 * Check if a user can edit milestones
 * Only agency_owner, ops_admin, and project_manager can edit milestones
 */
export function canEditMilestone(role: UserRole): boolean {
  return canCreateMilestone(role);
}

/**
 * Check if a user can delete milestones
 * Only agency_owner, ops_admin, and project_manager can delete milestones
 */
export function canDeleteMilestone(role: UserRole): boolean {
  return canCreateMilestone(role);
}

// ─── Brief Permissions ──────────────────────────────────────────────────────

/**
 * Check if a user can create briefs
 * Only agency_owner, ops_admin, and project_manager can create briefs
 */
export function canCreateBrief(role: UserRole): boolean {
  return role === "agency_owner" || role === "ops_admin" || role === "project_manager";
}

/**
 * Check if a user can edit briefs
 * Only agency_owner, ops_admin, and project_manager can edit briefs
 */
export function canEditBrief(role: UserRole): boolean {
  return canCreateBrief(role);
}

/**
 * Check if a user can approve briefs (client approval)
 * Only clients can approve briefs
 */
export function canApproveBrief(role: UserRole): boolean {
  return role === "client";
}

// ─── Budget Permissions ─────────────────────────────────────────────────────

/**
 * Check if a user can create budget requests
 * Only agency_owner, ops_admin, and project_manager can create budgets
 */
export function canCreateBudget(role: UserRole): boolean {
  return role === "agency_owner" || role === "ops_admin" || role === "project_manager";
}

/**
 * Check if a user can edit budget requests
 * Only agency_owner, ops_admin, and project_manager can edit budgets
 */
export function canEditBudget(role: UserRole): boolean {
  return canCreateBudget(role);
}

/**
 * Check if a user can approve budget requests on the agency side
 * Only agency_owner and ops_admin can approve budgets on agency side
 */
export function canApproveBudgetAgency(role: UserRole): boolean {
  return role === "agency_owner" || role === "ops_admin";
}

/**
 * Check if a user can approve budget requests on the client side
 * Only clients can approve budgets on client side
 */
export function canApproveBudgetClient(role: UserRole): boolean {
  return role === "client";
}

// ─── Expense Permissions ────────────────────────────────────────────────────

/**
 * Check if a user can manage expenses (create/edit)
 * Only agency_owner and ops_admin can manage expenses
 */
export function canManageExpenses(role: UserRole): boolean {
  return role === "agency_owner" || role === "ops_admin";
}

/**
 * Check if a user can view expenses
 * Agency roles can view, team_member and client cannot
 */
export function canViewExpenses(role: UserRole): boolean {
  return role !== "team_member" && role !== "client";
}

// ─── Deliverable Permissions ────────────────────────────────────────────────

/**
 * Check if a user can create deliverables
 * Only agency_owner, ops_admin, and project_manager can create deliverables
 */
export function canCreateDeliverable(role: UserRole): boolean {
  return role === "agency_owner" || role === "ops_admin" || role === "project_manager";
}

/**
 * Check if a user can edit deliverables
 * Only agency_owner, ops_admin, and project_manager can edit deliverables
 */
export function canEditDeliverable(role: UserRole): boolean {
  return canCreateDeliverable(role);
}

/**
 * Check if a user can approve deliverables on the agency side
 * Only agency_owner and project_manager can approve deliverables
 */
export function canApproveDeliverableAgency(role: UserRole): boolean {
  return role === "agency_owner" || role === "project_manager";
}

/**
 * Check if a user can approve deliverables on the client side
 * Only clients can approve deliverables
 */
export function canApproveDeliverableClient(role: UserRole): boolean {
  return role === "client";
}

// ─── Project Permissions ────────────────────────────────────────────────────

/**
 * Check if a user can create projects
 * Only agency_owner, ops_admin, and project_manager can create projects
 */
export function canCreateProject(role: UserRole): boolean {
  return role === "agency_owner" || role === "ops_admin" || role === "project_manager";
}

/**
 * Check if a user can edit projects
 * Only agency_owner, ops_admin, and project_manager can edit projects
 */
export function canEditProject(role: UserRole): boolean {
  return canCreateProject(role);
}

/**
 * Check if a user can delete projects
 * Only agency_owner and ops_admin can delete projects
 */
export function canDeleteProject(role: UserRole): boolean {
  return role === "agency_owner" || role === "ops_admin";
}

// ─── Team Management Permissions ────────────────────────────────────────────

/**
 * Check if a user can view team list
 * Only agency_owner and ops_admin can view team list
 */
export function canViewTeam(role: UserRole): boolean {
  return role === "agency_owner" || role === "ops_admin";
}

/**
 * Check if a user can manage team members (add/edit)
 * Only agency_owner and ops_admin can manage team members
 */
export function canManageTeam(role: UserRole): boolean {
  return role === "agency_owner" || role === "ops_admin";
}

// ─── Timesheet Permissions ──────────────────────────────────────────────────

/**
 * Check if a user can create timesheets
 * All agency roles can create timesheets (not clients)
 */
export function canCreateTimesheet(role: UserRole): boolean {
  return role !== "client";
}

/**
 * Check if a user can approve timesheets
 * Agency owner, ops_admin, and project_manager can approve timesheets
 */
export function canApproveTimesheet(role: UserRole): boolean {
  return role === "agency_owner" || role === "ops_admin" || role === "project_manager";
}

// ─── Client Management Permissions ────────────────────────────────────────────

/**
 * Check if a user can manage clients (create/edit/delete)
 * Only agency_owner and ops_admin can manage clients
 */
export function canManageClients(role: UserRole): boolean {
  return role === "agency_owner" || role === "ops_admin";
}

// ─── Utility Functions ──────────────────────────────────────────────────────

/**
 * Check if user is an internal agency role (not client)
 */
export function isInternalRole(role: UserRole): boolean {
  return role !== "client";
}

/**
 * Check if user is a manager role (agency_owner, ops_admin, project_manager)
 */
export function isManagerRole(role: UserRole): boolean {
  return role === "agency_owner" || role === "ops_admin" || role === "project_manager";
}

/**
 * Check if user is an admin role (agency_owner, ops_admin)
 */
export function isAdminRole(role: UserRole): boolean {
  return role === "agency_owner" || role === "ops_admin";
}
