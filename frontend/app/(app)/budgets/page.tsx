"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { formatCurrency, formatLabel, budgetStatusColors } from "@/lib/utils";
import {
  listBudgetsAction,
  type BudgetListItem,
  type BudgetStatus,
} from "@/actions/budgets";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Input } from "@/components/ui/input";
import { Separator } from "@/components/ui/separator";
import {
  DollarSign,
  Clock,
  CheckCircle2,
  Search,
  Plus,
  ArrowRight,
  Filter,
} from "lucide-react";

function formatDate(dateStr: string) {
  if (!dateStr) return "";
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

const allStatusFilters: (BudgetStatus | "all")[] = [
  "all",
  "pending",
  "agency_approved",
  "client_approved",
  "approved",
  "rejected",
  "draft",
  "revised",
];

function canCreateBudget(role: string): boolean {
  return role === "agency_owner" || role === "ops_admin" || role === "project_manager";
}

export default function BudgetsPage() {
  const { user, isLoading } = useAuth();
  const router = useRouter();
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [projectFilter, setProjectFilter] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [budgets, setBudgets] = useState<BudgetListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!isLoading && !user) {
      router.push("/auth/signin");
    }
  }, [user, isLoading, router]);

  useEffect(() => {
    async function fetchBudgets() {
      if (!user) return;
      setLoading(true);
      setError(null);
      const result = await listBudgetsAction();
      if (result.success && result.budgets) {
        setBudgets(result.budgets);
      } else {
        setError(result.error || "Failed to load budgets");
      }
      setLoading(false);
    }
    if (user && user.role !== "team_member") {
      fetchBudgets();
    }
  }, [user]);

  const userCanCreate = user ? canCreateBudget(user.role) : false;

  const filteredBudgets = budgets.filter((b) => {
    if (statusFilter !== "all" && b.status !== statusFilter) return false;
    if (projectFilter !== "all" && b.projectId !== projectFilter) return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      if (
        !b.title.toLowerCase().includes(q) &&
        !b.description.toLowerCase().includes(q)
      )
        return false;
    }
    return true;
  });

  const totalApproved = budgets
    .filter((b) => b.status === "approved")
    .reduce((sum, b) => sum + b.totalAmount, 0);

  const isClient = user?.role === "client";
  const totalPending = budgets
    .filter((b) =>
      isClient
        ? b.status === "agency_approved"
        : b.status === "pending" || b.status === "agency_approved" || b.status === "client_approved"
    )
    .reduce((sum, b) => sum + b.totalAmount, 0);
  const approvedCount = budgets.filter((b) => b.status === "approved").length;
  const pendingCount = budgets.filter((b) =>
    isClient
      ? b.status === "agency_approved"
      : b.status === "pending" || b.status === "agency_approved" || b.status === "client_approved"
  ).length;

  const projects = Array.from(
    new Map(budgets.map((b) => [b.projectId, b.projectName])).entries()
  ).map(([id, name]) => ({ id, name }));

  if (isLoading || loading) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  if (!user) {
    return null;
  }

  if (user.role === "team_member") {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4 p-6">
        <DollarSign className="h-12 w-12 text-muted-foreground" />
        <h1 className="text-xl font-semibold">Access Denied</h1>
        <p className="text-sm text-muted-foreground">
          Budget information is not available for your role.
        </p>
        <Button asChild variant="outline">
          <Link href="/">Go to Dashboard</Link>
        </Button>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6 p-6">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Budgets</h1>
          <p className="text-sm text-muted-foreground">
            Manage and track budget requests across all projects
          </p>
        </div>
        {userCanCreate && (
          <Button asChild>
            <Link href="/budgets/new">
              <Plus className="mr-2 h-4 w-4" />
              New Budget Request
            </Link>
          </Button>
        )}
      </div>

      {/* Summary Stats */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="py-0 px-4">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Total Approved
            </CardTitle>
          </CardHeader>
          <CardContent className="py-0 px-4">
            <p className="text-2xl font-bold text-status-completed-foreground">
              {formatCurrency(totalApproved)}
            </p>
            <p className="text-xs text-muted-foreground">
              {approvedCount} approved request{approvedCount !== 1 && "s"}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="py-0 px-4">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Total Pending
            </CardTitle>
          </CardHeader>
          <CardContent className="py-0 px-4">
            <p className="text-2xl font-bold text-priority-medium">
              {formatCurrency(totalPending)}
            </p>
            <p className="text-xs text-muted-foreground">
              {pendingCount} pending request{pendingCount !== 1 && "s"}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="py-0 px-4">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              {isClient ? "Awaiting Your Approval" : "Agency Approved"}
            </CardTitle>
          </CardHeader>
          <CardContent className="py-0 px-4">
            <p className="text-2xl font-bold">
              {
                budgets.filter((b) =>
                  isClient
                    ? b.status === "agency_approved"
                    : b.status === "agency_approved" ||
                      b.status === "client_approved" ||
                      b.status === "approved"
                ).length
              }
            </p>
            <p className="text-xs text-muted-foreground">
              {isClient ? "agency has approved" : "awaiting client approval"}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="py-0 px-4">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Total Requests
            </CardTitle>
          </CardHeader>
          <CardContent className="py-0 px-4">
            <p className="text-2xl font-bold">{budgets.length}</p>
            <p className="text-xs text-muted-foreground">
              across {projects.length} project{projects.length !== 1 && "s"}
            </p>
          </CardContent>
        </Card>
      </div>

      <Separator />

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2">
          <Filter className="h-4 w-4 text-muted-foreground" />
          <Select value={statusFilter} onValueChange={setStatusFilter}>
            <SelectTrigger className="w-[180px]">
              <SelectValue placeholder="Filter by status" />
            </SelectTrigger>
            <SelectContent>
              {allStatusFilters.map((s) => (
                <SelectItem key={s} value={s}>
                  {s === "all" ? "All Statuses" : formatLabel(s)}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <Select value={projectFilter} onValueChange={setProjectFilter}>
          <SelectTrigger className="w-[200px]">
            <SelectValue placeholder="Filter by project" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Projects</SelectItem>
            {projects.map((p) => (
              <SelectItem key={p.id} value={p.id}>
                {p.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <div className="relative ml-auto">
          <Search className="absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Search budgets..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-9 w-[240px]"
          />
        </div>
      </div>

      {/* Budget Table */}
      {error ? (
        <Card>
          <CardContent className="py-12">
            <p className="text-center text-sm text-destructive">{error}</p>
          </CardContent>
        </Card>
      ) : filteredBudgets.length === 0 ? (
        <Card>
          <CardContent className="py-12">
            <p className="text-center text-sm text-muted-foreground">
              No budget requests found.
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="rounded-lg border">
          {/* Column Headers */}
          <div className="grid grid-cols-12 items-center gap-4 border-b bg-muted/40 px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
            <div className="col-span-4 min-w-0">Budget Request</div>
            <div className="col-span-2 min-w-0">Project</div>
            <div className="col-span-1 hidden sm:block">Status</div>
            <div className="col-span-1 text-right">Amount</div>
            <div className="col-span-2 hidden lg:block text-center">Agency</div>
            <div className="col-span-1 hidden lg:block text-center">Client</div>
            <div className="col-span-1 text-center" />
          </div>

          {/* Rows */}
          <div className="divide-y">
            {filteredBudgets.map((budget) => (
              <Link
                key={budget.id}
                href={`/budgets/${budget.id}`}
                className="grid grid-cols-12 items-center gap-4 px-4 py-3 transition-colors hover:bg-muted/50"
              >
                {/* Title */}
                <div className="col-span-4 min-w-0">
                  <span className="text-sm font-medium truncate block">
                    {budget.title}
                  </span>
                  <p className="mt-0.5 truncate text-xs text-muted-foreground">
                    {budget.description}
                  </p>
                </div>

                {/* Project */}
                <div className="col-span-2 min-w-0">
                  <span className="text-xs truncate block text-muted-foreground">
                    {budget.projectName}
                  </span>
                </div>

                {/* Status */}
                <div className="col-span-1 hidden sm:block">
                  <Badge
                    variant="secondary"
                    className={`${budgetStatusColors[budget.status]} text-[10px]`}
                  >
                    {formatLabel(budget.status)}
                  </Badge>
                </div>

                {/* Amount */}
                <div className="col-span-1 text-right text-sm font-medium tabular-nums">
                  {formatCurrency(budget.totalAmount)}
                </div>

                {/* Agency Approval */}
                <div className="col-span-2 hidden lg:flex items-center justify-center gap-1 text-xs">
                  {budget.agencyApprovedByName ? (
                    <span className="flex items-center gap-1 text-status-completed-foreground">
                      <CheckCircle2 className="h-3 w-3" />
                      <span className="truncate">{budget.agencyApprovedByName}</span>
                    </span>
                  ) : (
                    <span className="flex items-center gap-1 text-muted-foreground/50">
                      <Clock className="h-3 w-3" />
                      Pending
                    </span>
                  )}
                </div>

                {/* Client Approval */}
                <div className="col-span-1 hidden lg:flex items-center justify-center gap-1 text-xs">
                  {budget.clientApprovedByName ? (
                    <span className="flex items-center gap-1 text-status-completed-foreground">
                      <CheckCircle2 className="h-3 w-3" />
                    </span>
                  ) : (
                    <span className="flex items-center gap-1 text-muted-foreground/50">
                      <Clock className="h-3 w-3" />
                    </span>
                  )}
                </div>

                {/* Action */}
                <div className="col-span-1 flex items-center justify-center">
                  <ArrowRight className="h-4 w-4 text-muted-foreground" />
                </div>
              </Link>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
