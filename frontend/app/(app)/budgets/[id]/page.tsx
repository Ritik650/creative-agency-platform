"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { canManageExpenses } from "@/lib/permissions";
import {
  formatCurrency,
  formatLabel,
  budgetStatusColors,
  expenseStatusColors,
} from "@/lib/utils";
import {
  getBudgetDetailAction,
  approveBudgetAction,
  rejectBudgetAction,
  type BudgetStatus,
  type BudgetDetail,
} from "@/actions/budgets";
import { getProjectExpensesAction } from "@/actions/projects";
import {
  createExpenseAction,
  verifyExpenseAction,
  disputeExpenseAction,
  type Expense,
  type ExpenseCategory,
  type ExpenseStatus,
} from "@/actions/expenses";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import { DatePicker } from "@/components/ui/date-picker";
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem,
} from "@/components/ui/select";
import {
  ArrowLeft,
  CheckCircle2,
  XCircle,
  Clock,
  User,
  Briefcase,
} from "lucide-react";

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function BudgetDetailPage() {
  const params = useParams();
  const router = useRouter();
  const { user, isLoading: authLoading } = useAuth();
  const [budget, setBudget] = useState<BudgetDetail | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [approvalNotes, setApprovalNotes] = useState("");
  const [actionLoading, setActionLoading] = useState(false);

  const [expenseList, setExpenseList] = useState<Expense[]>([]);
  const [showExpenseForm, setShowExpenseForm] = useState(false);
  const [expenseTitle, setExpenseTitle] = useState("");
  const [expenseCategory, setExpenseCategory] = useState<ExpenseCategory>("other");
  const [expenseAmount, setExpenseAmount] = useState("");
  const [expenseDate, setExpenseDate] = useState("");
  const [expenseNotes, setExpenseNotes] = useState("");

  const loadBudget = useCallback(async () => {
    const id = params.id as string;
    setIsLoading(true);
    setError(null);

    const result = await getBudgetDetailAction(id);
    if (result.success && result.budget) {
      setBudget(result.budget);
      
      if (result.budget.projectId) {
        const expenseResult = await getProjectExpensesAction(result.budget.projectId);
        if (expenseResult.success && expenseResult.expenses) {
          setExpenseList(expenseResult.expenses);
        }
      }
    } else {
      setError(result.error || "Failed to load budget");
    }
    setIsLoading(false);
  }, [params.id]);

  useEffect(() => {
    if (!authLoading && !user) {
      router.push("/auth/signin");
    }
  }, [user, authLoading, router]);

  useEffect(() => {
    if (user && params.id) {
      loadBudget();
    }
  }, [user, params.id, loadBudget]);

  if (authLoading || !user || isLoading) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  if (error || !budget) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-muted-foreground">{error || "Budget request not found."}</p>
        <Button asChild variant="outline">
          <Link href="/budgets">
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Budgets
          </Link>
        </Button>
      </div>
    );
  }

  const userIsAgency = user.role === "agency_owner" || user.role === "ops_admin";
  const userIsClient = user.role === "client";
  const alreadyAgencyApproved = !!budget.agencyApprovedBy;
  const alreadyClientApproved = !!budget.clientApprovedBy;
  const isRejected = budget.status === "rejected";
  const isFullyApproved = budget.status === "approved";

  const canAgencyAct = userIsAgency && !alreadyAgencyApproved && !isRejected && !isFullyApproved;
  const canClientAct = userIsClient && !alreadyClientApproved && !isRejected && !isFullyApproved;

  async function handleApprove() {
    if (!user || !budget) return;
    setActionLoading(true);
    const result = await approveBudgetAction(budget.id, approvalNotes || undefined);
    if (result.success) {
      await loadBudget();
    }
    setApprovalNotes("");
    setActionLoading(false);
  }

  async function handleReject() {
    if (!user || !budget) return;
    setActionLoading(true);
    const result = await rejectBudgetAction(budget.id, approvalNotes || "Rejected");
    if (result.success) {
      await loadBudget();
    }
    setApprovalNotes("");
    setActionLoading(false);
  }

  async function handleAddExpense() {
    if (!user || !budget) return;
    if (!expenseTitle.trim() || !expenseAmount || !expenseDate) return;

    const result = await createExpenseAction({
      projectId: budget.projectId,
      title: expenseTitle.trim(),
      category: expenseCategory,
      amount: Number(expenseAmount),
      date: expenseDate,
      notes: expenseNotes.trim() || undefined,
    });

    if (result.success) {
      await loadBudget();
    }

    setExpenseTitle("");
    setExpenseCategory("other");
    setExpenseAmount("");
    setExpenseDate("");
    setExpenseNotes("");
    setShowExpenseForm(false);
  }

  async function handleVerifyExpense(id: string) {
    const result = await verifyExpenseAction(id);
    if (result.success) {
      await loadBudget();
    }
  }

  async function handleDisputeExpense(id: string) {
    const result = await disputeExpenseAction(id);
    if (result.success) {
      await loadBudget();
    }
  }

  const expenseCategories: ExpenseCategory[] = [
    "design", "development", "production", "strategy",
    "materials", "software", "travel", "other",
  ];

  return (
    <div className="flex flex-col gap-6 p-6">
      {/* Header */}
      <div className="flex flex-col gap-4">
        <Button asChild variant="ghost" size="sm" className="w-fit -ml-2">
          <Link href="/budgets">
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Budgets
          </Link>
        </Button>

        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1">
            <h1 className="text-2xl font-semibold">{budget.title}</h1>
            <p className="text-sm text-muted-foreground max-w-2xl">
              {budget.description}
            </p>
          </div>
          <div className="flex gap-2 items-center">
            <Badge
              variant="secondary"
              className={budgetStatusColors[budget.status]}
            >
              {formatLabel(budget.status)}
            </Badge>
          </div>
        </div>
      </div>

      <Separator />

      {/* Info Row */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="py-0 px-4">
            <CardDescription>Project</CardDescription>
          </CardHeader>
          <CardContent className="py-0 px-4">
            <p className="text-sm font-medium">{budget.projectName ?? "Unknown"}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="py-0 px-4">
            <CardDescription>Requested By</CardDescription>
          </CardHeader>
          <CardContent className="py-0 px-4">
            <p className="text-sm font-medium">{budget.requestedByName ?? "Unknown"}</p>
            <p className="text-xs text-muted-foreground">{formatDate(budget.submittedAt)}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="py-0 px-4">
            <CardDescription>Total Amount</CardDescription>
          </CardHeader>
          <CardContent className="py-0 px-4">
            <p className="text-2xl font-bold tabular-nums">{formatCurrency(budget.totalAmount)}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="py-0 px-4">
            <CardDescription>Line Items</CardDescription>
          </CardHeader>
          <CardContent className="py-0 px-4">
            <p className="text-2xl font-bold">{budget.lineItems.length}</p>
          </CardContent>
        </Card>
      </div>

      {/* Dual Approval Section */}
      <div className="grid gap-4 sm:grid-cols-2">
        {/* Agency Approval */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              <Briefcase className="h-4 w-4" />
              Agency Approval
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {budget.agencyApprovedBy ? (
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-status-completed-foreground" />
                <div>
                  <p className="text-sm font-medium">{budget.agencyApprovedByName}</p>
                  <p className="text-xs text-muted-foreground">
                    Approved on {budget.agencyApprovedAt && formatDate(budget.agencyApprovedAt)}
                  </p>
                </div>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <Clock className="h-4 w-4 text-priority-medium" />
                <p className="text-sm text-muted-foreground">Awaiting agency approval</p>
              </div>
            )}

            {canAgencyAct && (
              <div className="space-y-2 pt-2 border-t">
                <Label htmlFor="agency-notes" className="text-xs">Notes (optional)</Label>
                <Textarea
                  id="agency-notes"
                  placeholder="Add notes for your decision..."
                  value={approvalNotes}
                  onChange={(e) => setApprovalNotes(e.target.value)}
                  rows={2}
                  className="text-sm"
                />
                <div className="flex gap-2">
                  <Button
                    size="sm"
                    onClick={handleApprove}
                    disabled={actionLoading}
                  >
                    <CheckCircle2 className="mr-1 h-3 w-3" />
                    Approve
                  </Button>
                  <Button
                    size="sm"
                    variant="destructive"
                    onClick={handleReject}
                    disabled={actionLoading}
                  >
                    <XCircle className="mr-1 h-3 w-3" />
                    Reject
                  </Button>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Client Approval */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              <User className="h-4 w-4" />
              Client Approval
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {budget.clientApprovedBy ? (
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-status-completed-foreground" />
                <div>
                  <p className="text-sm font-medium">{budget.clientApprovedByName}</p>
                  <p className="text-xs text-muted-foreground">
                    Approved on {budget.clientApprovedAt && formatDate(budget.clientApprovedAt)}
                  </p>
                </div>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <Clock className="h-4 w-4 text-priority-medium" />
                <p className="text-sm text-muted-foreground">Awaiting client approval</p>
              </div>
            )}

            {canClientAct && (
              <div className="space-y-2 pt-2 border-t">
                <Label htmlFor="client-notes" className="text-xs">Notes (optional)</Label>
                <Textarea
                  id="client-notes"
                  placeholder="Add notes for your decision..."
                  value={approvalNotes}
                  onChange={(e) => setApprovalNotes(e.target.value)}
                  rows={2}
                  className="text-sm"
                />
                <div className="flex gap-2">
                  <Button
                    size="sm"
                    onClick={handleApprove}
                    disabled={actionLoading}
                  >
                    <CheckCircle2 className="mr-1 h-3 w-3" />
                    Approve
                  </Button>
                  <Button
                    size="sm"
                    variant="destructive"
                    onClick={handleReject}
                    disabled={actionLoading}
                  >
                    <XCircle className="mr-1 h-3 w-3" />
                    Reject
                  </Button>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {isFullyApproved && (
        <div className="rounded-lg border border-status-completed/30 bg-status-completed/10 p-4">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="h-5 w-5 text-status-completed-foreground" />
            <p className="text-sm font-medium">
              This budget has been fully approved by both the agency and the client.
            </p>
          </div>
        </div>
      )}

      {isRejected && (
        <div className="rounded-lg border border-status-cancelled/30 bg-status-cancelled/10 p-4">
          <div className="flex items-center gap-2">
            <XCircle className="h-5 w-5 text-status-cancelled-foreground" />
            <p className="text-sm font-medium">
              This budget has been rejected.
            </p>
          </div>
        </div>
      )}

      {/* Notes */}
      {budget.notes && (
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-base">Notes</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm italic text-muted-foreground">
              &ldquo;{budget.notes}&rdquo;
            </p>
          </CardContent>
        </Card>
      )}

      {/* Expenses Section */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-3">
          <div>
            <CardTitle className="text-base">Expenses</CardTitle>
            <CardDescription>
              {expenseList.length} expense{expenseList.length !== 1 && "s"} recorded for this project
            </CardDescription>
          </div>
          {canManageExpenses(user.role) && (
            <Button size="sm" onClick={() => setShowExpenseForm((v) => !v)}>
              {showExpenseForm ? "Cancel" : "New Expense"}
            </Button>
          )}
        </CardHeader>
        <CardContent className="space-y-4">
          {showExpenseForm && canManageExpenses(user.role) && (
            <div className="rounded-lg border bg-muted/30 p-4 space-y-3">
              <p className="text-sm font-medium">Add Expense</p>
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1">
                  <Label className="text-xs">Title</Label>
                  <Input
                    placeholder="e.g. Figma License"
                    value={expenseTitle}
                    onChange={(e) => setExpenseTitle(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-xs">Category</Label>
                  <Select value={expenseCategory} onValueChange={(v) => setExpenseCategory(v as ExpenseCategory)}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {expenseCategories.map((c) => (
                        <SelectItem key={c} value={c}>
                          {formatLabel(c)}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-1">
                  <Label className="text-xs">Amount (₹)</Label>
                  <Input
                    type="number"
                    min="0"
                    step="100"
                    placeholder="e.g. 15000"
                    value={expenseAmount}
                    onChange={(e) => setExpenseAmount(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-xs">Date</Label>
                  <DatePicker
                    value={expenseDate}
                    onChange={setExpenseDate}
                    placeholder="Select date"
                  />
                </div>
              </div>
              <div className="space-y-1">
                <Label className="text-xs">Notes (optional)</Label>
                <Textarea
                  placeholder="Any additional context..."
                  value={expenseNotes}
                  onChange={(e) => setExpenseNotes(e.target.value)}
                  rows={2}
                  className="text-sm"
                />
              </div>
              <Button
                size="sm"
                onClick={handleAddExpense}
                disabled={!expenseTitle.trim() || !expenseAmount || !expenseDate}
              >
                Add Expense
              </Button>
            </div>
          )}

          {expenseList.length === 0 ? (
            <p className="text-sm text-muted-foreground">No expenses recorded yet.</p>
          ) : (
            <div className="rounded-lg border divide-y">
              {expenseList.map((exp) => {
                return (
                  <div key={exp.id} className="flex items-start gap-3 px-4 py-3">
                    <div className="min-w-0 flex-1 space-y-0.5">
                      <div className="flex items-center gap-2 flex-wrap">
                        <p className="text-sm font-medium">{exp.title}</p>
                        <Badge
                          variant="secondary"
                          className={`text-[10px] ${expenseStatusColors[exp.status]}`}
                        >
                          {formatLabel(exp.status)}
                        </Badge>
                        <span className="rounded bg-muted px-2 py-0.5 text-[11px] font-medium text-muted-foreground capitalize">
                          {exp.category}
                        </span>
                      </div>
                      <p className="text-xs text-muted-foreground">
                        {exp.recordedByName ?? "Unknown"} &middot; {exp.date}
                        {exp.notes && <span> &middot; {exp.notes}</span>}
                      </p>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <p className="text-sm font-semibold tabular-nums">{formatCurrency(exp.amount)}</p>
                      {canManageExpenses(user.role) && exp.status === "submitted" && (
                        <>
                          <Button size="sm" variant="outline" onClick={() => handleVerifyExpense(exp.id)}>
                            Verify
                          </Button>
                          <Button size="sm" variant="destructive" onClick={() => handleDisputeExpense(exp.id)}>
                            Dispute
                          </Button>
                        </>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Line Items Table */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Line Items</CardTitle>
          <CardDescription>
            {budget.lineItems.length} item{budget.lineItems.length !== 1 && "s"} totaling {formatCurrency(budget.totalAmount)}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="rounded-lg border">
            <div className="grid grid-cols-12 items-center gap-3 border-b bg-muted/40 px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
              <div className="col-span-4">Description</div>
              <div className="col-span-2">Category</div>
              <div className="col-span-1 text-center">Qty</div>
              <div className="col-span-2 text-right">Unit Cost</div>
              <div className="col-span-3 text-right">Total</div>
            </div>
            <div className="divide-y">
              {budget.lineItems.map((item) => (
                <div
                  key={item.id}
                  className="grid grid-cols-12 items-center gap-3 px-4 py-3 text-sm"
                >
                  <div className="col-span-4 text-sm">
                    {item.description}
                  </div>
                  <div className="col-span-2">
                    <span className="rounded bg-muted px-2 py-0.5 text-[11px] font-medium text-muted-foreground capitalize">
                      {item.category}
                    </span>
                  </div>
                  <div className="col-span-1 text-center text-xs text-muted-foreground tabular-nums">
                    {item.quantity}
                  </div>
                  <div className="col-span-2 text-right text-xs tabular-nums text-muted-foreground">
                    {formatCurrency(item.unitCost)}
                  </div>
                  <div className="col-span-3 text-right text-sm font-medium tabular-nums">
                    {formatCurrency(item.total)}
                  </div>
                </div>
              ))}
            </div>
            <div className="border-t border-border">
              <div className="grid grid-cols-12 items-center gap-3 px-4 py-3 bg-muted/40 rounded-b-lg text-sm font-semibold tabular-nums">
                <div className="col-span-4" />
                <div className="col-span-2 text-xs text-muted-foreground font-medium uppercase">Totals</div>
                <div className="col-span-1 text-center text-xs">
                  {budget.lineItems.reduce((sum, li) => sum + li.quantity, 0)}
                </div>
                <div className="col-span-2 text-right text-xs text-muted-foreground">—</div>
                <div className="col-span-3 text-right">
                  {formatCurrency(budget.totalAmount)}
                </div>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
