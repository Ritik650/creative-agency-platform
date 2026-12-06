import { describe, expect, it } from "vitest";

import * as perms from "@/lib/permissions";
import type { UserRole } from "@/lib/permissions";

const ROLES: UserRole[] = ["agency_owner", "ops_admin", "project_manager", "team_member", "client"];

function allowed(check: (role: UserRole) => boolean): UserRole[] {
  return ROLES.filter((role) => check(role));
}

describe("role permissions used to show and hide UI", () => {
  it("only managers create and edit tasks", () => {
    expect(allowed(perms.canCreateTask)).toEqual(["agency_owner", "ops_admin", "project_manager"]);
    expect(allowed(perms.canEditTask)).toEqual(allowed(perms.canCreateTask));
  });

  it("clients never get internal management rights", () => {
    const managementChecks = [
      perms.canCreateTask,
      perms.canCreateMilestone,
      perms.canCreateBrief,
      perms.canCreateBudget,
      perms.canManageExpenses,
      perms.canCreateProject,
      perms.canManageTeam,
      perms.canApproveTimesheet,
      perms.canManageClients,
    ];
    for (const check of managementChecks) {
      expect(check("client")).toBe(false);
    }
  });

  it("client-side approvals are only for the client role", () => {
    expect(allowed(perms.canApproveBudgetClient)).toEqual(["client"]);
    expect(allowed(perms.canApproveDeliverableClient)).toEqual(["client"]);
  });

  it("agency-side approvals exclude clients and team members", () => {
    for (const check of [perms.canApproveBudgetAgency, perms.canApproveDeliverableAgency]) {
      expect(check("client")).toBe(false);
      expect(check("team_member")).toBe(false);
    }
  });

  it("role groups are consistent", () => {
    expect(allowed(perms.isInternalRole)).not.toContain("client");
    for (const role of allowed(perms.isAdminRole)) {
      expect(perms.isManagerRole(role)).toBe(true);
      expect(perms.isInternalRole(role)).toBe(true);
    }
  });

  it("brief creation matches the backend rule (owner, ops admin, project manager)", () => {
    expect(allowed(perms.canCreateBrief)).toEqual(["agency_owner", "ops_admin", "project_manager"]);
  });
});
