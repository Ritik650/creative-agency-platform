"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";

type UserRole =
  | "agency_owner"
  | "ops_admin"
  | "project_manager"
  | "team_member"
  | "client";

import {
  getTeamMemberByIdAction,
  getMemberTasksAction,
  getMemberProjectsAction,
  type TeamMemberDetail,
  type MemberTask,
  type MemberProjectItem,
} from "@/actions/users";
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
import {
  Breadcrumb,
  BreadcrumbList,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbSeparator,
  BreadcrumbPage,
} from "@/components/ui/breadcrumb";
import {
  ArrowLeft,
  Edit,
  Mail,
  Clock,
  Briefcase,
  CheckCircle2,
  Circle,
  CircleDot,
  AlertCircle,
} from "lucide-react";

const roleLabels: Record<UserRole, string> = {
  agency_owner: "Agency Owner",
  ops_admin: "Ops Admin",
  project_manager: "Project Manager",
  team_member: "Team Member",
  client: "Client",
};

function formatDate(dateStr: string | null) {
  if (!dateStr) return "—";
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

const statusIcons: Record<string, React.ReactNode> = {
  todo: <Circle className="h-4 w-4 text-muted-foreground" />,
  in_progress: <CircleDot className="h-4 w-4 text-blue-500" />,
  in_review: <AlertCircle className="h-4 w-4 text-yellow-500" />,
  done: <CheckCircle2 className="h-4 w-4 text-green-500" />,
  blocked: <AlertCircle className="h-4 w-4 text-red-500" />,
};

const priorityColors: Record<string, string> = {
  urgent: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200",
  high: "bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200",
  medium: "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200",
  low: "bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-200",
};

export default function MemberDetailPage() {
  const params = useParams();
  const router = useRouter();
  const { user, isLoading } = useAuth();
  const [member, setMember] = useState<TeamMemberDetail | null>(null);
  const [tasks, setTasks] = useState<MemberTask[]>([]);
  const [projects, setProjects] = useState<MemberProjectItem[]>([]);
  const [dataLoading, setDataLoading] = useState(true);

  useEffect(() => {
    if (!isLoading && !user) {
      router.push("/auth/signin");
    }
    if (!isLoading && user && user.role !== "agency_owner" && user.role !== "ops_admin") {
      router.push("/");
    }
  }, [user, isLoading, router]);

  useEffect(() => {
    async function fetchData() {
      const memberId = params.id as string;
      const [memberResult, tasksResult, projectsResult] = await Promise.all([
        getTeamMemberByIdAction(memberId),
        getMemberTasksAction(memberId),
        getMemberProjectsAction(memberId),
      ]);

      if (memberResult.success && memberResult.member) {
        setMember(memberResult.member);
      }
      if (tasksResult.success && tasksResult.tasks) {
        setTasks(tasksResult.tasks);
      }
      if (projectsResult.success && projectsResult.projects) {
        setProjects(projectsResult.projects);
      }
      setDataLoading(false);
    }
    fetchData();
  }, [params.id]);

  if (isLoading || dataLoading || !user) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  if (user.role !== "agency_owner" && user.role !== "ops_admin") {
    return null;
  }

  if (!member) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-muted-foreground">Team member not found.</p>
        <Button asChild variant="outline">
          <Link href="/team">
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Team
          </Link>
        </Button>
      </div>
    );
  }

  const taskSummary = member.taskSummary;
  const capacity = member.capacity;
  const util = capacity.utilizationPercent;
  const barColor =
    util > 100 ? "bg-red-500" : util >= 80 ? "bg-yellow-500" : "bg-green-500";
  const textColor =
    util > 100 ? "text-red-600" : util >= 80 ? "text-yellow-600" : "text-green-600";

  return (
    <div className="flex flex-col gap-6 p-6">
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbLink asChild>
              <Link href="/team">Team</Link>
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage>{member.name}</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      {/* Header */}
      <div className="flex flex-col gap-4">
        <div className="flex items-center justify-between">
          <Button asChild variant="ghost" size="sm" className="w-fit -ml-2">
            <Link href="/team">
              <ArrowLeft className="mr-2 h-4 w-4" />
              Back to Team
            </Link>
          </Button>
          <Button asChild variant="outline" size="sm">
            <Link href={`/team/member/${member.id}/edit`}>
              <Edit className="mr-2 h-4 w-4" />
              Edit
            </Link>
          </Button>
        </div>

        <div className="flex flex-wrap items-start gap-4">
          <div className="space-y-1">
            <h1 className="text-2xl font-semibold">{member.name}</h1>
            <div className="flex items-center gap-3 text-sm text-muted-foreground">
              <span className="flex items-center gap-1">
                <Mail className="h-3.5 w-3.5" />
                {member.email}
              </span>
              {member.jobTitle && (
                <span className="flex items-center gap-1">
                  <Briefcase className="h-3.5 w-3.5" />
                  {member.jobTitle}
                </span>
              )}
            </div>
            <div className="flex items-center gap-2 pt-1">
              <Badge variant="secondary">{roleLabels[member.role as UserRole]}</Badge>
              <span className="flex items-center gap-1 text-xs text-muted-foreground">
                <Clock className="h-3 w-3" />
                {member.weeklyCapacity}h/week capacity
              </span>
            </div>
          </div>
        </div>
      </div>

      <Separator />

      {/* Tabs */}
      <Tabs defaultValue="overview" className="flex flex-col gap-4">
        <TabsList>
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="tasks">
            Tasks ({tasks.length})
          </TabsTrigger>
          <TabsTrigger value="projects">
            Projects ({projects.length})
          </TabsTrigger>
        </TabsList>

        {/* Overview Tab */}
        <TabsContent value="overview" className="space-y-6">
          {/* Capacity */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-base">Capacity Utilization</CardTitle>
              <CardDescription>
                Total workload across all projects
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-2">
              <div className="flex items-center justify-between text-sm">
                <span className="text-muted-foreground">Assigned hours</span>
                <span className={`font-medium tabular-nums ${textColor}`}>
                  {capacity.assignedHours}h / {capacity.capacity}h ({util}%)
                </span>
              </div>
              <div className="h-1.5 w-full rounded-full bg-muted overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all ${barColor}`}
                  style={{ width: `${Math.min(util, 100)}%` }}
                />
              </div>
              {capacity.isOverloaded && (
                <p className="text-xs text-red-600 font-medium">
                  This member is overloaded by {capacity.assignedHours - capacity.capacity}h.
                </p>
              )}
            </CardContent>
          </Card>

          {/* Task Summary */}
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Card className="gap-2">
              <CardHeader className="py-0 px-4">
                <CardDescription>Todo</CardDescription>
              </CardHeader>
              <CardContent className="py-0 px-4">
                <p className="text-2xl font-semibold">{taskSummary.todo}</p>
              </CardContent>
            </Card>
            <Card className="gap-2">
              <CardHeader className="py-0 px-4">
                <CardDescription>In Progress</CardDescription>
              </CardHeader>
              <CardContent className="py-0 px-4">
                <p className="text-2xl font-semibold text-primary">{taskSummary.inProgress + taskSummary.inReview}</p>
                <p className="text-xs text-muted-foreground">
                  {taskSummary.blocked} blocked
                </p>
              </CardContent>
            </Card>
            <Card className="gap-2">
              <CardHeader className="py-0 px-4">
                <CardDescription>Done</CardDescription>
              </CardHeader>
              <CardContent className="py-0 px-4">
                <p className="text-2xl font-semibold">{taskSummary.done}</p>
                <p className="text-xs text-muted-foreground">
                  {taskSummary.total > 0
                    ? `${Math.round((taskSummary.done / taskSummary.total) * 100)}% of total`
                    : "No tasks"}
                </p>
              </CardContent>
            </Card>
            <Card className="gap-2">
              <CardHeader className="py-0 px-4">
                <CardDescription>Total Tasks</CardDescription>
              </CardHeader>
              <CardContent className="py-0 px-4">
                <p className="text-2xl font-semibold tabular-nums">{taskSummary.total}</p>
                <p className="text-xs text-muted-foreground">
                  {taskSummary.estimatedHours}h estimated
                </p>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {/* Tasks Tab */}
        <TabsContent value="tasks" className="space-y-4">
          {tasks.length === 0 ? (
            <Card>
              <CardContent className="py-8">
                <p className="text-center text-sm text-muted-foreground">
                  No tasks assigned.
                </p>
              </CardContent>
            </Card>
          ) : (
            <div className="grid gap-3">
              {tasks.map((task) => (
                <Link key={task.id} href={`/projects/${task.projectId}`}>
                  <Card className="cursor-pointer transition-colors hover:bg-accent/50">
                    <CardContent className="py-3 px-4 flex items-center gap-3">
                      <div className="shrink-0">
                        {statusIcons[task.status]}
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium truncate">{task.title}</p>
                        <div className="flex items-center gap-2 mt-0.5">
                          <Badge
                            variant="secondary"
                            className={`text-[10px] px-1.5 py-0 ${priorityColors[task.priority] || ""}`}
                          >
                            {task.priority}
                          </Badge>
                          {task.dueDate && (
                            <span className="text-xs text-muted-foreground">
                              Due {formatDate(task.dueDate)}
                            </span>
                          )}
                          <span className="text-xs text-muted-foreground tabular-nums">
                            {task.estimatedHours}h est
                          </span>
                        </div>
                      </div>
                      <Badge variant="secondary" className="text-[10px] px-1.5 py-0 shrink-0">
                        {task.status.replace(/_/g, " ")}
                      </Badge>
                    </CardContent>
                  </Card>
                </Link>
              ))}
            </div>
          )}
        </TabsContent>

        {/* Projects Tab */}
        <TabsContent value="projects" className="space-y-4">
          {projects.length === 0 ? (
            <Card>
              <CardContent className="py-8">
                <p className="text-center text-sm text-muted-foreground">
                  Not assigned to any projects.
                </p>
              </CardContent>
            </Card>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {projects.map((project) => (
                <Link key={project.id} href={`/projects/${project.id}`}>
                  <Card className="cursor-pointer transition-colors hover:bg-accent/50 h-full">
                    <CardHeader className="pb-2">
                      <div className="flex items-start justify-between">
                        <CardTitle className="text-base">{project.name}</CardTitle>
                        <Badge variant="secondary" className="text-[10px] px-1.5 py-0">
                          {project.role === "pm" ? "PM" : "Member"}
                        </Badge>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge
                          variant="secondary"
                          className={`text-[10px] px-1.5 py-0 ${
                            project.status === "in_progress"
                              ? "bg-status-in-progress text-status-in-progress-foreground"
                              : project.status === "review"
                                ? "bg-status-review text-status-review-foreground"
                                : project.status === "planning"
                                  ? "bg-status-backlog text-status-backlog-foreground"
                                  : project.status === "completed"
                                    ? "bg-status-completed text-status-completed-foreground"
                                    : project.status === "on_hold"
                                      ? "bg-status-hold text-status-hold-foreground"
                                      : "bg-status-cancelled text-status-cancelled-foreground"
                          }`}
                        >
                          {project.status.replace(/_/g, " ")}
                        </Badge>
                      </div>
                    </CardHeader>
                    <CardContent className="space-y-1">
                      <p className="text-xs text-muted-foreground">
                        {formatDate(project.startDate)} — {formatDate(project.endDate)}
                      </p>
                      {project.taskCount > 0 && (
                        <p className="text-xs text-muted-foreground">
                          {project.doneTaskCount}/{project.taskCount} tasks completed
                        </p>
                      )}
                    </CardContent>
                  </Card>
                </Link>
              ))}
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
