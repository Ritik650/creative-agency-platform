"use client";

import { useState, useMemo } from "react";
import {
  formatCurrency,
  formatLabel,
  budgetStatusColors,
} from "@/lib/utils";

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
  category:
    | "design"
    | "development"
    | "production"
    | "strategy"
    | "materials"
    | "software"
    | "other";
  quantity: number;
  unitCost: number;
  total: number;
}

export interface BudgetRequest {
  id: string;
  projectId: string;
  title: string;
  description: string;
  requestedBy: string;
  requestedByName?: string;
  status: BudgetStatus;
  lineItems: BudgetLineItem[];
  totalAmount: number;
  submittedAt: string;
  agencyApprovedBy?: string;
  agencyApprovedByName?: string;
  agencyApprovedAt?: string;
  agencyRejectionNotes?: string;
  clientApprovedBy?: string;
  clientApprovedByName?: string;
  clientApprovedAt?: string;
  clientApprovalNotes?: string;
  notes?: string;
}

export function computeBudgetStatus(budget: BudgetRequest): BudgetStatus {
  if (budget.status === "draft" || budget.status === "revised") {
    return budget.status;
  }
  const hasAgency = !!budget.agencyApprovedBy;
  const hasClient = !!budget.clientApprovedBy;
  if (hasAgency && hasClient) return "approved";
  if (!hasAgency && !hasClient) return "pending";
  if (hasAgency && !hasClient) return "agency_approved";
  return "client_approved";
}
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import {
  Circle,
  CircleDot,
  CheckCircle2,
  XCircle,
  RefreshCw,
  ChevronRight,
  ChevronDown,
  Calendar,
  User,
  ListFilter,
  X,
  Clock,
} from "lucide-react";
import Link from "next/link";

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

const statusIcons: Record<string, React.ReactNode> = {
  draft: <Circle className="size-4 text-muted-foreground" />,
  pending: <CircleDot className="size-4 text-priority-medium" />,
  agency_approved: <Clock className="size-4 text-blue-500" />,
  client_approved: <Clock className="size-4 text-purple-500" />,
  approved: <CheckCircle2 className="size-4 text-status-completed-foreground" />,
  rejected: <XCircle className="size-4 text-status-blocked-foreground" />,
  revised: <RefreshCw className="size-4 text-status-review-foreground" />,
};

const statuses: (BudgetStatus | "all")[] = [
  "all",
  "draft",
  "pending",
  "agency_approved",
  "client_approved",
  "approved",
  "rejected",
  "revised",
];

export function BudgetList({ budgets, action }: { budgets: BudgetRequest[]; action?: React.ReactNode }) {
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [expandedId, setExpandedId] = useState<string | null>(null);

  // Compute effective status on each budget
  const enrichedBudgets = useMemo(() => {
    return budgets.map((b) => ({
      ...b,
      status: computeBudgetStatus(b),
    }));
  }, [budgets]);

  const filteredBudgets = useMemo(() => {
    return enrichedBudgets.filter((b) => {
      if (statusFilter !== "all" && b.status !== statusFilter) return false;
      return true;
    });
  }, [enrichedBudgets, statusFilter]);

  const totalApproved = enrichedBudgets
    .filter((b) => b.status === "approved")
    .reduce((sum, b) => sum + b.totalAmount, 0);

  const totalPending = enrichedBudgets
    .filter((b) => b.status === "pending" || b.status === "agency_approved" || b.status === "client_approved")
    .reduce((sum, b) => sum + b.totalAmount, 0);

  if (budgets.length === 0) {
    return (
      <p className="py-6 text-center text-sm text-muted-foreground">
        No budget requests yet.
      </p>
    );
  }

  return (
    <div className="flex flex-col gap-3">
      {/* Summary + Filters */}
      <div className="flex flex-wrap items-center gap-2">
        <ListFilter className="size-4 text-muted-foreground" />

        <Select value={statusFilter} onValueChange={setStatusFilter}>
          <SelectTrigger size="sm" className="w-[140px]">
            <SelectValue placeholder="Status" />
          </SelectTrigger>
          <SelectContent>
            {statuses.map((s) => (
              <SelectItem key={s} value={s}>
                {s === "all" ? "All Statuses" : formatLabel(s)}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        {statusFilter !== "all" && (
          <Button
            variant="ghost"
            size="sm"
            className="h-7 px-2 text-muted-foreground"
            onClick={() => setStatusFilter("all")}
          >
            <X className="size-3" />
            Clear
          </Button>
        )}

        {action && <span className="ml-auto">{action}</span>}

        <div className="flex items-center gap-4 text-xs text-muted-foreground">
          <span className="text-status-completed-foreground font-medium">
            {formatCurrency(totalApproved)} approved
          </span>
          {totalPending > 0 && (
            <span className="text-priority-medium font-medium">
              {formatCurrency(totalPending)} pending
            </span>
          )}
          <span className="tabular-nums">
            {filteredBudgets.length} of {enrichedBudgets.length} requests
          </span>
        </div>
      </div>

      {/* Table */}
      <div className="rounded-lg border">
        {/* Column Headers */}
        <div className="grid grid-cols-14 items-center gap-4 border-b bg-muted/40 px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
          <div className="col-span-1" />
          <div className="col-span-4 min-w-0">Budget Request</div>
          <div className="col-span-1 hidden sm:block">Status</div>
          <div className="col-span-1 hidden md:block text-right">Amount</div>
          <div className="col-span-2 hidden lg:block">Submitted</div>
          <div className="col-span-2 hidden lg:block text-center">Agency</div>
          <div className="col-span-2 hidden lg:block text-center">Client</div>
          <div className="col-span-1" />
        </div>

        {/* Budget Rows */}
        {filteredBudgets.length === 0 ? (
          <div className="py-8 text-center text-sm text-muted-foreground">
            No budget requests match the current filter.
          </div>
        ) : (
          <div className="divide-y">
            {filteredBudgets.map((budget) => {
              const isExpanded = expandedId === budget.id;
              const isRejected = budget.status === "rejected";
              const requesterName = budget.requestedByName;
              const agencyApproverName = budget.agencyApprovedByName;
              const clientApproverName = budget.clientApprovedByName;

              return (
                <div key={budget.id}>
                  <div
                    className={`grid grid-cols-14 items-center gap-4 px-4 py-3 cursor-pointer transition-colors hover:bg-muted/40 ${
                      isRejected
                        ? "bg-status-blocked/10 hover:bg-status-blocked/15"
                        : ""
                    }`}
                    onClick={() =>
                      setExpandedId(isExpanded ? null : budget.id)
                    }
                  >
                    {/* Expand icon */}
                    <div className="col-span-1 flex items-center justify-center">
                      {isExpanded ? (
                        <ChevronDown className="size-4 text-muted-foreground" />
                      ) : (
                        <ChevronRight className="size-4 text-muted-foreground" />
                      )}
                    </div>

                    {/* Title + description */}
                    <div className="col-span-4 min-w-0">
                      <span className="text-sm font-medium">
                        {budget.title}
                      </span>
                      <p className="mt-0.5 truncate text-xs text-muted-foreground">
                        {budget.description}
                      </p>
                    </div>

                    {/* Status */}
                    <div className="col-span-1 hidden sm:block">
                      <span
                        className={`inline-block rounded-md px-2 py-0.5 text-[11px] font-medium ${budgetStatusColors[budget.status]}`}
                      >
                        {formatLabel(budget.status)}
                      </span>
                    </div>

                    {/* Amount */}
                    <div className="col-span-1 hidden md:flex items-center justify-end text-sm font-medium tabular-nums">
                      {formatCurrency(budget.totalAmount)}
                    </div>

                    {/* Submitted */}
                    <div className="col-span-2 hidden lg:flex items-center gap-1.5 text-xs text-muted-foreground">
                      <Calendar className="size-3.5 shrink-0" />
                      <span className="tabular-nums">
                        {formatDate(budget.submittedAt)}
                      </span>
                    </div>

                    {/* Agency Approval */}
                    <div className="col-span-2 hidden lg:flex items-center justify-center gap-1 text-xs">
                      {agencyApproverName ? (
                        <span className="flex items-center gap-1 text-status-completed-foreground">
                          <CheckCircle2 className="size-3" />
                          <span className="truncate">{agencyApproverName}</span>
                        </span>
                      ) : (
                        <span className="text-muted-foreground/50">Pending</span>
                      )}
                    </div>

                    {/* Client Approval */}
                    <div className="col-span-2 hidden lg:flex items-center justify-center gap-1 text-xs">
                      {clientApproverName ? (
                        <span className="flex items-center gap-1 text-status-completed-foreground">
                          <CheckCircle2 className="size-3" />
                          <span className="truncate">{clientApproverName}</span>
                        </span>
                      ) : (
                        <span className="text-muted-foreground/50">Pending</span>
                      )}
                    </div>

                    {/* Chevron */}
                    <div className="col-span-1 flex items-center justify-center">
                      <ChevronRight
                        className={`size-4 text-muted-foreground transition-transform ${
                          isExpanded ? "rotate-90" : ""
                        }`}
                      />
                    </div>
                  </div>

                  {/* Expanded Line Items */}
                  {isExpanded && (
                    <div className="border-t bg-muted/20 px-4 py-3">
                      <div className="mb-2 flex items-center gap-4 text-xs text-muted-foreground">
                        <span className="flex items-center gap-1.5">
                          <User className="size-3.5 shrink-0" />
                          Requested by{" "}
                          <span className="font-medium text-foreground">
                            {requesterName ?? "Unknown"}
                          </span>
                        </span>
                        {agencyApproverName && (
                          <span className="flex items-center gap-1.5">
                            Agency approved by{" "}
                            <span className="font-medium text-foreground">
                              {agencyApproverName}
                            </span>
                            {budget.agencyApprovedAt && (
                              <span className="tabular-nums">
                                on {formatDate(budget.agencyApprovedAt)}
                              </span>
                            )}
                          </span>
                        )}
                        {clientApproverName && (
                          <span className="flex items-center gap-1.5">
                            Client approved by{" "}
                            <span className="font-medium text-foreground">
                              {clientApproverName}
                            </span>
                            {budget.clientApprovedAt && (
                              <span className="tabular-nums">
                                on {formatDate(budget.clientApprovedAt)}
                              </span>
                            )}
                          </span>
                        )}
                      </div>
                      {budget.notes && (
                        <p className="mb-3 text-xs italic text-muted-foreground">
                          &ldquo;{budget.notes}&rdquo;
                        </p>
                      )}

                      {/* Line items table */}
                      <div className="rounded-md border">
                        <div className="grid grid-cols-14 items-center gap-3 border-b bg-muted/40 px-3 py-2 text-[10px] font-semibold uppercase tracking-wide text-muted-foreground">
                          <div className="col-span-7 min-w-0">Description</div>
                          <div className="col-span-2 text-center">Qty</div>
                          <div className="col-span-2 text-right">Unit Cost</div>
                          <div className="col-span-2 text-right">Total</div>
                          <div className="col-span-1" />
                        </div>
                        <div className="divide-y">
                          {budget.lineItems.map((item) => (
                            <div
                              key={item.id}
                              className="grid grid-cols-14 items-center gap-3 px-3 py-2 text-sm"
                            >
                              <div className="col-span-7 min-w-0">
                                <span className="text-xs">
                                  {item.description}
                                </span>
                                <span className="ml-2 rounded bg-muted px-1.5 py-0.5 text-[10px] font-medium text-muted-foreground capitalize">
                                  {item.category}
                                </span>
                              </div>
                              <div className="col-span-2 text-center text-xs text-muted-foreground tabular-nums">
                                {item.quantity}
                              </div>
                              <div className="col-span-2 text-right text-xs tabular-nums text-muted-foreground">
                                {formatCurrency(item.unitCost)}
                              </div>
                              <div className="col-span-2 text-right text-xs font-medium tabular-nums">
                                {formatCurrency(item.total)}
                              </div>
                            </div>
                          ))}
                        </div>
                        <div className="border-t border-border">
                          <div className="grid grid-cols-14 items-center gap-3 px-3 py-2.5 bg-muted/40 rounded-b-lg text-sm font-semibold tabular-nums">
                            <div className="col-span-7" />
                            <div className="col-span-2 text-center text-xs font-medium text-muted-foreground">
                              {budget.lineItems.reduce((sum, li) => sum + li.quantity, 0)}
                            </div>
                            <div className="col-span-2 text-right text-xs text-muted-foreground">—</div>
                            <div className="col-span-2 text-right">
                              {formatCurrency(budget.totalAmount)}
                            </div>
                            <div className="col-span-1" />
                          </div>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
