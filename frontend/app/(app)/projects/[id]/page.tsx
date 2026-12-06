"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { canCreateDeliverable, canCreateTask, canCreateMilestone, canCreateBrief, canCreateBudget, canManageExpenses } from "@/lib/permissions";
import {
  formatCurrency,
  formatLabel,
  projectStatusColors,
  priorityColors,
} from "@/lib/utils";
import { getProjectOverviewStatsAction, getProjectTasksAction, getProjectTeamCapacityAction, getProjectMilestonesAction, getProjectTimesheetsAction, getProjectDeliverablesAction, getProjectActivityAction, getProjectExpensesAction, getProjectBudgetsAction, getProjectBriefAction, type ProjectOverviewStats, type TeamCapacityMember, type ProjectMilestoneItem, type ApiTimesheetEntry, type ApiTimesheetSummary, type ApiDeliverable, type ApiActivityLogEntry, type ProjectExpenseItem, type ProjectBudgetItem, type ApiBrief, type OverviewTeamMemberInfo, type OverviewClientInfo } from "@/actions/projects";
import { BriefDetail } from "@/components/projects/brief-detail";
import { TaskList } from "@/components/projects/task-list";
import { MilestoneList } from "@/components/projects/milestone-list";
import { BudgetList } from "@/components/projects/budget-list";
import { ExpenseList } from "@/components/projects/expense-list";
import { DeliverableList } from "@/components/projects/deliverable-list";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Separator } from "@/components/ui/separator";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem,
} from "@/components/ui/select";
import { DatePicker } from "@/components/ui/date-picker";
import {
  Users,
  ArrowLeft,
  Lock,
  ArrowRight,
  LayoutGrid,
  Palette,
  Code,
  PenLine,
  Film,
  ShieldCheck,
  User,
  PlusCircle,
  Clock,
} from "lucide-react";
import { Progress } from "@/components/ui/progress";
import Link from "next/link";

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

function timeAgo(dateStr: string) {
  const diff = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  const days = Math.floor(hrs / 24);
  if (days < 7) return `${days}d ago`;
  return formatDate(dateStr);
}

function getRoleCategory(jobTitle?: string | null): string {
  if (!jobTitle) return "Other";
  const title = jobTitle.toLowerCase();
  if (title.includes("design") || title.includes("ux") || title.includes("ui")) return "Design";
  if (title.includes("develop") || title.includes("frontend") || title.includes("backend") || title.includes("fullstack")) return "Development";
  if (title.includes("copy") || title.includes("content") || title.includes("strateg") || title.includes("writer")) return "Content & Strategy";
  if (title.includes("anima") || title.includes("video") || title.includes("photograph") || title.includes("product")) return "Production";
  if (title.includes("qa") || title.includes("test")) return "Quality Assurance";
  return "Other";
}

type TaskStatus = "todo" | "in_progress" | "in_review" | "done" | "blocked";
type TaskPriority = "low" | "medium" | "high" | "urgent";

interface Task {
  id: string;
  projectId: string;
  milestoneId: string;
  title: string;
  description: string;
  assignedTo: string;
  status: TaskStatus;
  priority: TaskPriority;
  estimatedHours: number;
  loggedHours: number;
  dueDate: string;
  tags: string[];
}

type BudgetLineItemCategory = "design" | "development" | "production" | "strategy" | "materials" | "software" | "other";
type BudgetStatus = "draft" | "pending" | "agency_approved" | "client_approved" | "approved" | "rejected" | "revised";

interface BudgetLineItem {
  id: string;
  description: string;
  category: BudgetLineItemCategory;
  quantity: number;
  unitCost: number;
  total: number;
}

interface BudgetRequest {
  id: string;
  projectId: string;
  title: string;
  description: string;
  requestedBy: string;
  status: BudgetStatus;
  lineItems: BudgetLineItem[];
  totalAmount: number;
  submittedAt: string;
  agencyApprovedBy?: string;
  agencyApprovedAt?: string;
  clientApprovedBy?: string;
  clientApprovedAt?: string;
  notes?: string;
}

type ExpenseCategory = "design" | "development" | "production" | "strategy" | "materials" | "software" | "travel" | "other";

interface DeliverableVersion {
  version: string;
  uploadedBy: string;
  uploadedAt: string;
  note: string;
  fileUrl: string;
  agencyApprovalStatus: "pending" | "approved";
  agencyApprovedBy?: string;
  agencyApprovedAt?: string;
  clientApprovalStatus: "pending" | "approved";
  clientApprovedBy?: string;
  clientApprovedAt?: string;
}

interface Deliverable {
  id: string;
  projectId: string;
  milestoneId: string;
  taskId: string;
  title: string;
  description: string;
  assignedTo: string;
  status: "in_progress" | "in_review" | "approved" | "revision_requested";
  currentVersion: string;
  versions: DeliverableVersion[];
  approvedBy?: string;
  approvedAt?: string;
}

export default function ProjectDetailPage() {
  const params = useParams();
  const router = useRouter();
  const { user, isLoading } = useAuth();

  const [overviewStats, setOverviewStats] = useState<ProjectOverviewStats | null>(null);
  const [projectTasks, setProjectTasks] = useState<Task[]>([]);
  const [teamCapacityMembers, setTeamCapacityMembers] = useState<TeamCapacityMember[]>([]);
  const [projectMilestones, setProjectMilestones] = useState<ProjectMilestoneItem[]>([]);
  const [milestoneStats, setMilestoneStats] = useState<{
    total: number;
    pending: number;
    inProgress: number;
    completed: number;
    overdue: number;
  } | null>(null);
  const [apiTimesheetEntries, setApiTimesheetEntries] = useState<ApiTimesheetEntry[]>([]);
  const [apiTimesheetSummary, setApiTimesheetSummary] = useState<ApiTimesheetSummary | null>(null);
  const [apiDeliverables, setApiDeliverables] = useState<ApiDeliverable[]>([]);
  const [apiActivities, setApiActivities] = useState<ApiActivityLogEntry[]>([]);
  const [projectExpenses, setProjectExpenses] = useState<ProjectExpenseItem[]>([]);
  const [projectBudgets, setProjectBudgets] = useState<ProjectBudgetItem[]>([]);
  const [projectBrief, setProjectBrief] = useState<ApiBrief | null>(null);

  useEffect(() => {
    if (!isLoading && !user) {
      router.push("/auth/signin");
    }
  }, [user, isLoading, router]);

  useEffect(() => {
    if (overviewStats) {
      document.title = `${overviewStats.name} | Project Manager`;
    }
  }, [overviewStats]);

  // Fetch overview stats from API (includes project header data)
  useEffect(() => {
    async function fetchOverviewStats() {
      if (!params.id) return;
      const result = await getProjectOverviewStatsAction(params.id as string);
      if (result.success && result.data) {
        setOverviewStats(result.data);
      }
    }
    fetchOverviewStats();
  }, [params.id]);

  // Fetch project tasks from API
  useEffect(() => {
    async function fetchProjectTasks() {
      if (!params.id) return;
      const result = await getProjectTasksAction(params.id as string);
      if (result.success && result.tasks) {
        setProjectTasks(result.tasks.map((t) => ({
          id: t.id,
          projectId: t.projectId,
          milestoneId: t.milestoneId,
          title: t.title,
          description: t.description ?? "",
          assignedTo: t.assignedTo,
          assignedToName: t.assignedToName,
          status: t.status as TaskStatus,
          priority: t.priority as TaskPriority,
          estimatedHours: t.estimatedHours ?? 0,
          loggedHours: t.loggedHours ?? 0,
          dueDate: t.dueDate ?? "",
          tags: t.tags,
        })));
      }
    }
    fetchProjectTasks();
  }, [params.id]);

  useEffect(() => {
    async function fetchTeamCapacity() {
      if (!params.id) return;
      const result = await getProjectTeamCapacityAction(params.id as string);
      if (result.success && result.members) {
        setTeamCapacityMembers(result.members);
      }
    }
    fetchTeamCapacity();
  }, [params.id]);

  useEffect(() => {
    async function fetchMilestones() {
      if (!params.id) return;
      const result = await getProjectMilestonesAction(params.id as string);
      if (result.success && result.milestones) {
        setProjectMilestones(result.milestones);
      }
      if (result.success && result.stats) {
        setMilestoneStats(result.stats);
      }
    }
    fetchMilestones();
  }, [params.id]);

  useEffect(() => {
    async function fetchTimesheets() {
      if (!params.id) return;
      const result = await getProjectTimesheetsAction(params.id as string);
      if (result.success) {
        if (result.entries) setApiTimesheetEntries(result.entries);
        if (result.summary) setApiTimesheetSummary(result.summary);
      }
    }
    fetchTimesheets();
  }, [params.id]);

  useEffect(() => {
    async function fetchDeliverables() {
      if (!params.id) return;
      const result = await getProjectDeliverablesAction(params.id as string);
      if (result.success && result.deliverables) {
        setApiDeliverables(result.deliverables);
      }
    }
    fetchDeliverables();
  }, [params.id]);

  useEffect(() => {
    async function fetchActivities() {
      if (!params.id) return;
      const result = await getProjectActivityAction(params.id as string);
      if (result.success && result.activities) {
        setApiActivities(result.activities);
      }
    }
    fetchActivities();
  }, [params.id]);

  useEffect(() => {
    async function fetchExpenses() {
      if (!params.id) return;
      const result = await getProjectExpensesAction(params.id as string);
      if (result.success && result.expenses) {
        setProjectExpenses(result.expenses);
      }
    }
    fetchExpenses();
  }, [params.id]);

  useEffect(() => {
    async function fetchBudgets() {
      if (!params.id) return;
      const result = await getProjectBudgetsAction(params.id as string);
      if (result.success && result.budgets) {
        setProjectBudgets(result.budgets);
      }
    }
    fetchBudgets();
  }, [params.id]);

  useEffect(() => {
    async function fetchBrief() {
      if (!params.id) return;
      const result = await getProjectBriefAction(params.id as string);
      if (result.success) {
        setProjectBrief(result.brief ?? null);
      }
    }
    fetchBrief();
  }, [params.id]);

  // Expense form state
  const [showExpenseForm, setShowExpenseForm] = useState(false);
  const [expenseTitle, setExpenseTitle] = useState("");
  const [expenseCategory, setExpenseCategory] = useState<ExpenseCategory>("other");
  const [expenseAmount, setExpenseAmount] = useState("");
  const [expenseDate, setExpenseDate] = useState("");
  const [expenseNotes, setExpenseNotes] = useState("");

  const expenseCategories: ExpenseCategory[] = [
    "design", "development", "production", "strategy",
    "materials", "software", "travel", "other",
  ];

  function handleAddExpense() {
    if (!user || !params.id) return;
    if (!expenseTitle.trim() || !expenseAmount || !expenseDate) return;
    // TODO: Wire to POST /api/projects/{id}/expenses endpoint when available
    // For now, clear the form. The expense will appear once a POST endpoint is added.
    setExpenseTitle("");
    setExpenseCategory("other");
    setExpenseAmount("");
    setExpenseDate("");
    setExpenseNotes("");
    setShowExpenseForm(false);
  }

  if (isLoading || !user) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  if (!overviewStats) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-muted-foreground">Project not found.</p>
        <Button asChild variant="outline">
          <Link href="/projects">
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Projects
          </Link>
        </Button>
      </div>
    );
  }

  // Derived variables from API data
  const projectName = overviewStats.name ?? "";
  const projectDescription = overviewStats.description ?? "";
  const projectStatus = overviewStats.status ?? "";
  const projectPriority = overviewStats.priority ?? "";
  const projectStartDate = overviewStats.startDate ?? "";
  const projectEndDate = overviewStats.endDate ?? "";
  const projectTotalBudget = overviewStats.totalBudget ?? 0;
  const projectCurrency = overviewStats.currency ?? "INR";
  const projectTags = overviewStats.tags ?? [];
  const projectId = overviewStats.projectId ?? "";

  const client: OverviewClientInfo | null = overviewStats.client;
  const pm = overviewStats.projectManager;
  const apiTeamMembers: OverviewTeamMemberInfo[] = overviewStats.teamMembers ?? [];

  const milestones = projectMilestones;
  const msStats = milestoneStats;
  const tasks = projectTasks;
  const budgets: BudgetRequest[] = projectBudgets.map((b) => ({
    id: b.id,
    projectId: b.projectId,
    title: b.title,
    description: b.description,
    requestedBy: b.requestedBy,
    requestedByName: b.requestedByName,
    status: b.status as BudgetRequest["status"],
    lineItems: b.lineItems.map((li) => ({
      id: li.id,
      description: li.description,
      category: li.category as BudgetLineItem["category"],
      quantity: li.quantity,
      unitCost: li.unitCost,
      total: li.total,
    })),
    totalAmount: b.totalAmount,
    submittedAt: b.submittedAt,
    agencyApprovedBy: b.agencyApprovedBy ?? undefined,
    agencyApprovedByName: b.agencyApprovedByName ?? undefined,
    agencyApprovedAt: b.agencyApprovedAt ?? undefined,
    clientApprovedBy: b.clientApprovedBy ?? undefined,
    clientApprovedByName: b.clientApprovedByName ?? undefined,
    clientApprovedAt: b.clientApprovedAt ?? undefined,
    notes: b.notes ?? undefined,
  }));
  const expenseItems = projectExpenses;
  const activity = apiActivities;
  const deliverableItems: (Deliverable & { assignedToName?: string; approvedByName?: string })[] = apiDeliverables.map((d) => ({
    id: d.id,
    projectId: d.projectId,
    milestoneId: d.milestoneId,
    taskId: d.taskId,
    title: d.title,
    description: d.description,
    assignedTo: d.assignedTo,
    assignedToName: d.assignedToName,
    status: d.status as "in_progress" | "in_review" | "approved" | "revision_requested",
    currentVersion: d.currentVersion,
    approvedBy: d.approvedBy ?? undefined,
    approvedByName: d.approvedByName ?? undefined,
    approvedAt: d.approvedAt ?? undefined,
    versions: d.versions.map((v) => ({
      version: v.version,
      uploadedBy: v.uploadedBy,
      uploadedAt: v.uploadedAt,
      note: v.note,
      fileUrl: v.fileUrl,
      agencyApprovalStatus: v.agencyApprovalStatus as "pending" | "approved",
      agencyApprovedBy: v.agencyApprovedBy ?? undefined,
      agencyApprovedAt: v.agencyApprovedAt ?? undefined,
      clientApprovalStatus: v.clientApprovalStatus as "pending" | "approved",
      clientApprovedBy: v.clientApprovedBy ?? undefined,
      clientApprovedAt: v.clientApprovedAt ?? undefined,
    })),
  }));
  const brief = projectBrief;

  const completedMilestones = msStats ? msStats.completed : milestones.filter(
    (m) => m.status === "completed"
  ).length;
  const completedTasks = overviewStats.tasks.done;
  const totalLoggedHours = overviewStats.time.logged;
  const totalEstimatedHours = overviewStats.time.estimated;

  return (
    <div className="flex flex-col gap-6 p-6">
      {/* Header */}
      <div className="flex flex-col gap-4">
        <Button asChild variant="ghost" size="sm" className="w-fit -ml-2">
          <Link href="/projects">
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Projects
          </Link>
        </Button>

        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1">
            <h1 className="text-2xl font-semibold">{projectName}</h1>
            <p className="text-sm text-muted-foreground max-w-2xl">
              {projectDescription}
            </p>
          </div>
          <div className="flex gap-2 items-center">
            <Badge
              variant="secondary"
              className={projectStatusColors[projectStatus]}
            >
              {formatLabel(projectStatus)}
            </Badge>
            <Badge
              variant="secondary"
              className={priorityColors[projectPriority]}
            >
              {formatLabel(projectPriority)}
            </Badge>
            <Button asChild variant="outline" size="sm">
              <Link href={`/projects/${projectId}/edit`}>
                Edit
              </Link>
            </Button>
          </div>
        </div>
      </div>

      <Separator />

      {/* Stats Row */}
      <div className={`grid gap-3 sm:grid-cols-2 ${user.role === "team_member" ? "lg:grid-cols-3" : "lg:grid-cols-4"}`}>
        <Card>
          <CardHeader className="py-0 px-4">
            <CardDescription>Client</CardDescription>
          </CardHeader>
          <CardContent className="py-0 px-4">
            <p className="text-sm font-medium">{client?.name ?? "Unknown"}</p>
            <p className="text-xs text-muted-foreground">
              {client?.industry}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="py-0 px-4">
            <CardDescription>Project Manager</CardDescription>
          </CardHeader>
          <CardContent className="py-0 px-4">
            <p className="text-sm font-medium">{pm?.name ?? "Unassigned"}</p>
            <p className="text-xs text-muted-foreground">{pm?.email}</p>
          </CardContent>
        </Card>
        {user.role !== "team_member" && (
          <Card>
            <CardHeader className="py-0 px-4">
              <CardDescription>Budget</CardDescription>
            </CardHeader>
            <CardContent className="py-0 px-4">
              <p className="text-sm font-medium">
                {formatCurrency(overviewStats.budget.total)}
              </p>
              <p className="text-xs text-muted-foreground">
                {formatCurrency(overviewStats.budget.spent)} spent
              </p>
            </CardContent>
          </Card>
        )}
        <Card>
          <CardHeader className="py-0 px-4">
            <CardDescription>Timeline</CardDescription>
          </CardHeader>
          <CardContent className="py-0 px-4">
            <p className="text-sm font-medium">
              {formatDate(projectStartDate)}
            </p>
            <p className="text-xs text-muted-foreground">
              to {formatDate(projectEndDate)}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Team */}
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <Users className="h-4 w-4 text-muted-foreground" />
        <span className="text-muted-foreground">Team:</span>
        {apiTeamMembers.map((member) => (
          <Badge key={member.id} variant="secondary">
            {member.name}
          </Badge>
        ))}
      </div>

      <Separator />

      {/* Tabs */}
      <Tabs defaultValue="brief" className="flex flex-col gap-4">
        <TabsList>
          <TabsTrigger value="brief">Brief</TabsTrigger>
          <TabsTrigger value="tasks">
            Tasks ({completedTasks}/{overviewStats.tasks.total})
          </TabsTrigger>
          <TabsTrigger value="milestones">
            Milestones ({completedMilestones}/{overviewStats.milestones.total})
          </TabsTrigger>
          {user.role !== "team_member" && (
            <TabsTrigger value="budget">Budget</TabsTrigger>
          )}
          {user.role !== "team_member" && (
            <TabsTrigger value="expenses">
              Expenses ({expenseItems.length})
            </TabsTrigger>
          )}
          <TabsTrigger value="activity">Activity ({apiActivities.length})</TabsTrigger>
          <TabsTrigger value="deliverables">
            Deliverables ({deliverableItems.length})
          </TabsTrigger>
          <TabsTrigger value="timesheets">
            <Clock className="mr-1 size-3" />
            Timesheets ({apiTimesheetEntries.length})
          </TabsTrigger>
          <TabsTrigger value="people">
            People ({overviewStats ? overviewStats.team.size : teamCapacityMembers.length})
          </TabsTrigger>
        </TabsList>

        {/* Brief Tab */}
        <TabsContent value="brief" className="space-y-4">
          {brief ? (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Badge variant="secondary" className={`text-[10px] ${brief.status === "approved" ? "bg-status-completed text-status-completed-foreground" : brief.status === "pending_approval" ? "bg-status-pending text-status-pending-foreground" : brief.status === "draft" ? "bg-status-draft text-status-draft-foreground" : brief.status === "revision_requested" ? "bg-status-blocked text-status-blocked-foreground" : "bg-status-cancelled text-status-cancelled-foreground"}`}>
                    {formatLabel(brief.status)}
                  </Badge>
                  <span className="text-sm text-muted-foreground">
                    {brief.versions.length} version{brief.versions.length !== 1 && "s"}
                    {brief.status === "approved" && (
                      <span className="ml-2 inline-flex items-center gap-1">
                        <Lock className="h-3 w-3" /> Locked
                      </span>
                    )}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  {brief.status === "pending_approval" && (
                    <Button asChild size="sm" variant="outline">
                      <Link href={`/projects/${projectId}/brief/new`}>
                        Request Revision
                      </Link>
                    </Button>
                  )}
                  {canCreateBrief(user.role) && (
                    <Button asChild size="sm" variant="outline">
                      <Link href={`/projects/${projectId}/brief/new`}>
                        New Brief
                      </Link>
                    </Button>
                  )}
                  <Button asChild size="sm">
                    <Link href={`/projects/${projectId}/brief/${brief.id}`}>
                      View Full Brief
                      <ArrowRight className="ml-2 h-3 w-3" />
                    </Link>
                  </Button>
                </div>
              </div>
              <BriefDetail brief={brief} />
            </div>
          ) : (
            <Card>
              <CardContent className="py-8 flex flex-col items-center gap-4">
                <p className="text-center text-sm text-muted-foreground">
                  No brief created yet for this project.
                </p>
                {canCreateBrief(user.role) && (
                  <Button asChild size="sm">
                    <Link href={`/projects/${projectId}/brief/new`}>
                      New Brief
                    </Link>
                  </Button>
                )}
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Tasks Tab */}
        <TabsContent value="tasks" className="space-y-4">
          <Card>
            <CardContent className="py-0 px-4 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium">
                  {completedTasks} of {(overviewStats ? overviewStats.tasks.total : tasks.length)} tasks completed
                </span>
                <span className="text-sm font-medium">
                  {overviewStats ? overviewStats.progress : Math.round((completedTasks / tasks.length) * 100)}%
                </span>
              </div>
              <Progress
                value={overviewStats ? overviewStats.progress : (completedTasks / tasks.length) * 100}
                className="h-2"
              />
            </CardContent>
          </Card>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Card className="gap-2">
              <CardHeader className="py-0 px-4">
                <CardDescription>Backlog</CardDescription>
              </CardHeader>
              <CardContent className="py-0 px-4">
                <p className="text-2xl font-semibold">
                  {overviewStats ? overviewStats.tasks.todo : tasks.filter((t) => t.status === "todo").length}
                </p>
                <p className="text-xs text-muted-foreground">
                  {overviewStats ? overviewStats.tasks.blocked : tasks.filter((t) => t.status === "blocked").length} blocked
                </p>
              </CardContent>
            </Card>
            <Card className="gap-2">
              <CardHeader className="py-0 px-4">
                <CardDescription>In Progress</CardDescription>
              </CardHeader>
              <CardContent className="py-0 px-4">
                <p className="text-2xl font-semibold text-primary">
                  {overviewStats ? overviewStats.tasks.inProgress : tasks.filter((t) => t.status === "in_progress").length}
                </p>
                <p className="text-xs text-muted-foreground">
                  {overviewStats ? overviewStats.tasks.inReview : tasks.filter((t) => t.status === "in_review").length} in review
                </p>
              </CardContent>
            </Card>
            <Card className="gap-2">
              <CardHeader className="py-0 px-4">
                <CardDescription>Done</CardDescription>
              </CardHeader>
              <CardContent className="py-0 px-4">
                <p className="text-2xl font-semibold">
                  {completedTasks}
                </p>
                <p className="text-xs text-muted-foreground">
                  {overviewStats ? overviewStats.progress : Math.round((completedTasks / tasks.length) * 100)}% of total
                </p>
              </CardContent>
            </Card>
            <Card className="gap-2">
              <CardHeader className="py-0 px-4">
                <CardDescription>Logged Hours</CardDescription>
              </CardHeader>
              <CardContent className="py-0 px-4">
                <p className="text-2xl font-semibold tabular-nums">
                  {totalLoggedHours}
                </p>
                <p className="text-xs text-muted-foreground tabular-nums">
                  of {totalEstimatedHours}h estimated
                </p>
              </CardContent>
            </Card>
          </div>
          <TaskList
            tasks={tasks}
            action={
              <div className="flex gap-2">
                {canCreateTask(user.role) && (
                  <Button asChild size="sm">
                    <Link href={`/tasks/new?projectId=${projectId}`}>
                      New Task
                    </Link>
                  </Button>
                )}
                <Button asChild variant="outline" size="sm">
                  <Link href={`/projects/${projectId}/tasks/kanban`}>
                    <LayoutGrid className="mr-2 h-4 w-4" />
                    Kanban View
                  </Link>
                </Button>
              </div>
            }
          />
        </TabsContent>

        {/* Milestones Tab */}
        <TabsContent value="milestones" className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Card className="gap-2">
              <CardHeader className="py-0 px-4">
                <CardDescription>Pending</CardDescription>
              </CardHeader>
              <CardContent className="py-0 px-4">
                <p className="text-2xl font-semibold">
                  {overviewStats ? overviewStats.milestones.pending : milestones.filter((m) => m.status === "pending").length}
                </p>
              </CardContent>
            </Card>
            <Card className="gap-2">
              <CardHeader className="py-0 px-4">
                <CardDescription>In Progress</CardDescription>
              </CardHeader>
              <CardContent className="py-0 px-4">
                <p className="text-2xl font-semibold text-primary">
                  {overviewStats ? overviewStats.milestones.inProgress : milestones.filter((m) => m.status === "in_progress").length}
                </p>
              </CardContent>
            </Card>
            <Card className="gap-2">
              <CardHeader className="py-0 px-4">
                <CardDescription>Completed</CardDescription>
              </CardHeader>
              <CardContent className="py-0 px-4">
                <p className="text-2xl font-semibold">
                  {completedMilestones}
                </p>
                <p className="text-xs text-muted-foreground">
                  {overviewStats && overviewStats.milestones.total > 0
                    ? Math.round((overviewStats.milestones.completed / overviewStats.milestones.total) * 100)
                    : milestones.length > 0
                      ? Math.round((milestones.filter((m) => m.status === "completed").length / milestones.length) * 100)
                      : 0
                  }
                  % of total
                </p>
              </CardContent>
            </Card>
            <Card className="gap-2">
              <CardHeader className="py-0 px-4">
                <CardDescription>Overdue</CardDescription>
              </CardHeader>
              <CardContent className="py-0 px-4">
                <p className="text-2xl font-semibold">
                  {milestones.filter((m) => m.status === "overdue").length}
                </p>
              </CardContent>
            </Card>
          </div>
          <MilestoneList
            milestones={milestones}
            action={
              canCreateMilestone(user.role) ? (
                <Button asChild size="sm">
                  <Link href={`/milestones/new?projectId=${projectId}`}>
                    New Milestone
                  </Link>
                </Button>
              ) : undefined
            }
          />
        </TabsContent>

        {/* Budget Tab */}
        <TabsContent value="budget" className="space-y-4">
          <BudgetList
            budgets={budgets}
            action={
              canCreateBudget(user.role) ? (
                <Button asChild size="sm">
                  <Link href={`/budgets/new?projectId=${projectId}`}>
                    New Budget
                  </Link>
                </Button>
              ) : undefined
            }
          />
        </TabsContent>

        {/* Expenses Tab */}
        <TabsContent value="expenses" className="space-y-4">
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

          <ExpenseList
            expenses={projectExpenses}
            action={
              canManageExpenses(user.role) ? (
                <Button size="sm" onClick={() => setShowExpenseForm((v) => !v)}>
                  <PlusCircle className="mr-2 h-4 w-4" />
                  {showExpenseForm ? "Cancel" : "Add Expense"}
                </Button>
              ) : undefined
            }
          />
        </TabsContent>

        {/* Activity Tab */}
        <TabsContent value="activity">
          {activity.length === 0 ? (
            <p className="text-sm text-muted-foreground py-4">No activity yet.</p>
          ) : (
            <div className="space-y-1">
              {activity.map((act) => {
                return (
                  <div key={act.id} className="flex items-start gap-3 rounded-lg px-3 py-2 text-sm hover:bg-muted/50">
                    <div className="flex-1 min-w-0">
                      <p><span className="font-medium">{act.userName}</span> <span className="text-muted-foreground">{act.description}</span></p>
                    </div>
                    <span className="text-xs text-muted-foreground shrink-0">{timeAgo(act.timestamp)}</span>
                  </div>
                );
              })}
            </div>
          )}
        </TabsContent>

        {/* Deliverables Tab */}
        <TabsContent value="deliverables" className="space-y-4">
          <DeliverableList
            deliverables={deliverableItems}
            projectId={projectId}
            action={
              canCreateDeliverable(user.role) ? (
                <Button asChild size="sm">
                  <Link href={`/projects/${projectId}/deliverables/new`}>
                    New Deliverable
                  </Link>
                </Button>
              ) : undefined
            }
          />
        </TabsContent>

        {/* People Tab */}
        <TabsContent value="people" className="space-y-6">
          {teamCapacityMembers.length === 0 ? (
            <Card>
              <CardContent className="py-8">
                <p className="text-center text-sm text-muted-foreground">
                  No team members have tasks assigned yet in this project.
                </p>
              </CardContent>
            </Card>
          ) : (
            (() => {
              const roleGroups: Record<string, typeof teamCapacityMembers> = {};
              for (const member of teamCapacityMembers) {
                const category = getRoleCategory(member.user.jobTitle);
                if (!roleGroups[category]) roleGroups[category] = [];
                roleGroups[category].push(member);
              }
              const groupIcons: Record<string, React.ReactNode> = {
                Design: <Palette className="h-4 w-4 text-muted-foreground" />,
                Development: <Code className="h-4 w-4 text-muted-foreground" />,
                "Content & Strategy": <PenLine className="h-4 w-4 text-muted-foreground" />,
                Production: <Film className="h-4 w-4 text-muted-foreground" />,
                "Quality Assurance": <ShieldCheck className="h-4 w-4 text-muted-foreground" />,
                Other: <User className="h-4 w-4 text-muted-foreground" />,
              };
              return Object.entries(roleGroups).map(([category, members]) => (
                <div key={category} className="space-y-3">
                  <div className="flex items-center gap-2">
                    {groupIcons[category]}
                    <h3 className="text-sm font-semibold">{category}</h3>
                    <Badge variant="secondary" className="text-[10px] px-1.5 py-0">{members.length}</Badge>
                  </div>
                  <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                    {members.map((member) => {
                      const barColor = member.utilizationPercent > 100 ? "bg-red-500" : member.utilizationPercent >= 80 ? "bg-yellow-500" : "bg-green-500";
                      const textColor = member.utilizationPercent > 100 ? "text-red-600" : member.utilizationPercent >= 80 ? "text-yellow-600" : "text-green-600";
                      return (
                        <Card key={member.user.id} className="gap-3">
                          <CardHeader className="pb-2">
                            <div className="flex items-start justify-between">
                              <div className="space-y-1">
                                <CardTitle className="text-base flex items-center gap-2">
                                  {member.user.name}
                                  {member.isOverloaded && (
                                    <Badge variant="destructive" className="text-[10px] px-1.5 py-0">
                                      Overloaded
                                    </Badge>
                                  )}
                                </CardTitle>
                                <div className="flex items-center gap-2">
                                  {member.user.jobTitle && (
                                    <Badge variant="secondary" className="text-[10px]">
                                      {member.user.jobTitle}
                                    </Badge>
                                  )}
                                  <span className="text-xs text-muted-foreground">{member.user.email}</span>
                                </div>
                              </div>
                            </div>
                          </CardHeader>
                          <CardContent className="space-y-3">
                            {/* Capacity bar */}
                            <div className="space-y-1">
                              <div className="flex items-center justify-between text-sm">
                                <span className="text-muted-foreground">This project</span>
                                <span className={`font-medium tabular-nums ${textColor}`}>
                                  {member.assignedHours}h / {member.capacity}h ({member.utilizationPercent}%)
                                </span>
                              </div>
                              <div className="h-2 w-full rounded-full bg-muted overflow-hidden">
                                <div className={`h-full rounded-full transition-all ${barColor}`} style={{ width: `${Math.min(member.utilizationPercent, 100)}%` }} />
                              </div>
                            </div>

                            {/* Other projects */}
                            {member.otherProjects.length > 0 && (
                              <div className="space-y-1.5 pt-1 border-t">
                                <p className="text-xs font-medium text-muted-foreground">Also working on</p>
                                <div className="flex flex-wrap gap-1.5">
                                  {member.otherProjects.map((op) => (
                                    <Link key={op.id} href={`/projects/${op.id}`}>
                                      <Badge variant="outline" className="text-xs cursor-pointer hover:bg-accent">
                                        {op.name}
                                      </Badge>
                                    </Link>
                                  ))}
                                </div>
                              </div>
                            )}
                          </CardContent>
                        </Card>
                      );
                    })}
                  </div>
                </div>
              ));
            })()
          )}
        </TabsContent>

        {/* Timesheets Tab */}
        <TabsContent value="timesheets" className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-3">
            <Card className="gap-2">
              <CardHeader className="py-0 px-4">
                <CardDescription>Total Hours</CardDescription>
              </CardHeader>
              <CardContent className="py-0 px-4">
                <p className="text-2xl font-semibold tabular-nums">{apiTimesheetSummary?.total ?? overviewStats?.time?.logged ?? 0}h</p>
              </CardContent>
            </Card>
            <Card className="gap-2">
              <CardHeader className="py-0 px-4">
                <CardDescription>Billable</CardDescription>
              </CardHeader>
              <CardContent className="py-0 px-4">
                <p className="text-2xl font-semibold tabular-nums text-green-600 dark:text-green-400">{apiTimesheetSummary?.billable ?? overviewStats?.time?.billable ?? 0}h</p>
              </CardContent>
            </Card>
            <Card className="gap-2">
              <CardHeader className="py-0 px-4">
                <CardDescription>Non-Billable</CardDescription>
              </CardHeader>
              <CardContent className="py-0 px-4">
                <p className="text-2xl font-semibold tabular-nums text-muted-foreground">{apiTimesheetSummary?.nonBillable ?? overviewStats?.time?.nonBillable ?? 0}h</p>
              </CardContent>
            </Card>
          </div>

          <div className="flex justify-end">
            <Button asChild size="sm">
              <Link href={`/timesheets/new?projectId=${projectId}`}>
                <PlusCircle className="mr-2 h-4 w-4" />
                Log Time
              </Link>
            </Button>
          </div>

          {apiTimesheetEntries.length === 0 ? (
            <Card>
              <CardContent className="py-8">
                <p className="text-center text-sm text-muted-foreground">
                  No timesheet entries for this project yet.
                </p>
              </CardContent>
            </Card>
          ) : (
            <div className="rounded-lg border">
              <div className="grid grid-cols-12 items-center gap-4 border-b bg-muted/40 px-4 py-2 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
                <div className="col-span-2">Date</div>
                <div className="col-span-2">User</div>
                <div className="col-span-2">Task</div>
                <div className="col-span-1 text-right">Hours</div>
                <div className="col-span-1 text-center">Billable</div>
                <div className="col-span-2">Status</div>
                <div className="col-span-2">Description</div>
              </div>
              <div className="divide-y">
                {apiTimesheetEntries
                  .map((entry: ApiTimesheetEntry) => {
                    return (
                      <Link key={entry.id} href={`/timesheets/${entry.id}`} className="block">
                        <div className="grid grid-cols-12 items-center gap-4 px-4 py-2.5 text-sm hover:bg-muted/40 transition-colors">
                          <div className="col-span-2 text-xs text-muted-foreground tabular-nums">{formatDate(entry.date)}</div>
                          <div className="col-span-2 text-xs font-medium truncate">{entry.userName}</div>
                          <div className="col-span-2 text-xs text-muted-foreground truncate">{entry.taskTitle}</div>
                          <div className="col-span-1 text-right text-xs font-medium tabular-nums">{entry.hours}h</div>
                          <div className="col-span-1 text-center">
                            <span className={`text-[10px] font-medium ${entry.billable ? "text-green-600 dark:text-green-400" : "text-muted-foreground"}`}>
                              {entry.billable ? "Yes" : "No"}
                            </span>
                          </div>
                          <div className="col-span-2">
                            <span className={`inline-block rounded-md px-2 py-0.5 text-[11px] font-medium ${
                              entry.status === "approved" ? "bg-status-completed/15 text-status-completed-foreground"
                              : entry.status === "submitted" ? "bg-status-review/15 text-status-review-foreground"
                              : entry.status === "rejected" ? "bg-destructive/15 text-destructive"
                              : "bg-muted text-muted-foreground"
                            }`}>{formatLabel(entry.status)}</span>
                          </div>
                          <div className="col-span-2 text-xs text-muted-foreground truncate">{entry.description}</div>
                        </div>
                      </Link>
                    );
                  })}
              </div>
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
