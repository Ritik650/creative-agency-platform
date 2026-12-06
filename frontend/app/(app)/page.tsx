import Link from "next/link";
import { redirect } from "next/navigation";
import { getCurrentUser } from "@/actions/auth";
import { canCreateTask, canCreateMilestone, canCreateProject } from "@/lib/permissions";
import {
  formatCurrency,
  formatLabel,
  projectStatusColors,
  taskStatusColors,
  priorityColors,
  milestoneStatusColors,
} from "@/lib/utils";
import { listUserProjectsAction, type Project } from "@/actions/projects";
import { listTasksAction, type ApiTask } from "@/actions/tasks";
import { listMilestonesAction, type ApiMilestone } from "@/actions/milestones";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Separator } from "@/components/ui/separator";

type UserRole = "agency_owner" | "ops_admin" | "project_manager" | "team_member" | "client";

function getGreeting(): string {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 18) return "Good afternoon";
  return "Good evening";
}

function getRoleSubtitle(role: UserRole): string {
  switch (role) {
    case "agency_owner":
    case "ops_admin":
      return "Here's what's happening across your agency";
    case "project_manager":
      return "Here's your project overview";
    case "team_member":
      return "Here are your assigned tasks";
    case "client":
      return "Here's an overview of your projects";
    default:
      return "Here's your dashboard";
  }
}

function computeProjectProgress(projectId: string, tasks: ApiTask[]): number {
  const projectTasks = tasks.filter((t) => t.projectId === projectId);
  if (projectTasks.length === 0) return 0;
  const done = projectTasks.filter((t) => t.status === "done").length;
  return Math.round((done / projectTasks.length) * 100);
}

export default async function DashboardPage() {
  const user = await getCurrentUser();

  if (!user) {
    redirect("/auth/signin");
  }

  const userRole = user.role as UserRole;

  const [projectsResult, tasksResult, milestonesResult] = await Promise.all([
    listUserProjectsAction(),
    listTasksAction(),
    listMilestonesAction(),
  ]);

  if (!projectsResult.success) {
    return (
      <div className="flex flex-col gap-6 p-6">
        <h1 className="text-2xl font-semibold">Error Loading Dashboard</h1>
        <p className="text-sm text-muted-foreground">{projectsResult.error ?? "Failed to load projects"}</p>
      </div>
    );
  }

  const userProjects: Project[] = projectsResult.projects ?? [];
  const relevantTasks: ApiTask[] = tasksResult.success ? (tasksResult.tasks ?? []) : [];
  const milestones: ApiMilestone[] = milestonesResult.success ? (milestonesResult.milestones ?? []) : [];

  const upcomingMilestones = milestones
    .filter((m) => m.status !== "completed")
    .sort((a, b) => new Date(a.dueDate).getTime() - new Date(b.dueDate).getTime());

  const totalProjects = userProjects.length;
  const activeTasks = relevantTasks.filter((t) => t.status !== "done").length;
  const now = new Date();
  const thirtyDaysFromNow = new Date(now.getTime() + 30 * 24 * 60 * 60 * 1000);
  const upcomingMilestoneCount = upcomingMilestones.filter((m) => {
    const due = new Date(m.dueDate);
    return due <= thirtyDaysFromNow;
  }).length;
  const showBudget =
    userRole === "agency_owner" ||
    userRole === "ops_admin" ||
    userRole === "project_manager";
  const totalBudget = userProjects.reduce(
    (sum, p) => sum + (p.totalBudget ?? 0),
    0
  );

  const activeProjects = userProjects
    .filter((p) => p.status !== "completed" && p.status !== "cancelled")
    .slice(0, 5);

  const priorityOrder: Record<string, number> = {
    urgent: 0,
    high: 1,
    medium: 2,
    low: 3,
  };
  const displayTasks = relevantTasks
    .filter((t) => t.status !== "done")
    .sort((a, b) => {
      const dateDiff =
        new Date(a.dueDate ?? "").getTime() - new Date(b.dueDate ?? "").getTime();
      if (dateDiff !== 0) return dateDiff;
      return (priorityOrder[a.priority] ?? 4) - (priorityOrder[b.priority] ?? 4);
    })
    .slice(0, 6);

  const displayMilestones = upcomingMilestones.slice(0, 5);

  const formatDate = (dateStr: string) => {
    const d = new Date(dateStr);
    return d.toLocaleDateString("en-IN", {
      month: "short",
      day: "numeric",
    });
  };

  return (
    <div className="flex flex-col gap-6 p-6">
      <div>
        <h1 className="text-2xl font-semibold">
          {getGreeting()}, {user.name}
        </h1>
        <p className="text-sm text-muted-foreground">
          {getRoleSubtitle(userRole)}
        </p>
      </div>

      <Separator />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Total Projects
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{totalProjects}</p>
            <p className="text-xs text-muted-foreground">
              {userProjects.filter((p) => p.status === "in_progress").length}{" "}
              currently active
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Active Tasks
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{activeTasks}</p>
            <p className="text-xs text-muted-foreground">
              {relevantTasks.filter((t) => t.status === "in_progress").length}{" "}
              in progress
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Upcoming Milestones
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{upcomingMilestoneCount}</p>
            <p className="text-xs text-muted-foreground">
              due within 30 days
            </p>
          </CardContent>
        </Card>

        {showBudget ? (
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                Total Budget
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-2xl font-bold">
                {formatCurrency(totalBudget)}
              </p>
              <p className="text-xs text-muted-foreground">
                across {totalProjects} projects
              </p>
            </CardContent>
          </Card>
        ) : (
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                Assigned Projects
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-2xl font-bold">{totalProjects}</p>
              <p className="text-xs text-muted-foreground">
                projects you contribute to
              </p>
            </CardContent>
          </Card>
        )}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="flex flex-col gap-6">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="text-base">Active Projects</CardTitle>
              <Button variant="ghost" size="sm" asChild>
                <Link href="/projects">View all</Link>
              </Button>
            </CardHeader>
            <CardContent>
              {activeProjects.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  No active projects.
                </p>
              ) : (
                <div className="flex flex-col gap-4">
                  {activeProjects.map((project) => {
                    const progress = computeProjectProgress(project.id, relevantTasks);
                    return (
                      <Link
                        key={project.id}
                        href={`/projects/${project.id}`}
                        className="rounded-md border p-3 transition-colors hover:bg-muted/50"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0">
                            <p className="text-sm font-medium truncate">
                              {project.name}
                            </p>
                            <p className="text-xs text-muted-foreground">
                              {project.clientName ?? "Unknown client"}
                            </p>
                          </div>
                          <div className="flex shrink-0 items-center gap-2">
                            <Badge
                              variant="secondary"
                              className={`${priorityColors[project.priority]} text-[10px]`}
                            >
                              {formatLabel(project.priority)}
                            </Badge>
                            <Badge
                              variant="secondary"
                              className={projectStatusColors[project.status]}
                            >
                              {formatLabel(project.status)}
                            </Badge>
                          </div>
                        </div>
                        <div className="mt-2 flex items-center gap-2">
                          <Progress value={progress} className="h-1.5" />
                          <span className="text-xs text-muted-foreground w-8 text-right">
                            {progress}%
                          </span>
                        </div>
                      </Link>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="text-base">
                {userRole === "team_member" ? "My Tasks" : "Recent Tasks"}
              </CardTitle>
              <Button variant="ghost" size="sm" asChild>
                <Link href="/tasks">View all</Link>
              </Button>
            </CardHeader>
            <CardContent>
              {displayTasks.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  No pending tasks.
                </p>
              ) : (
                <div className="flex flex-col gap-3">
                  {displayTasks.map((task) => {
                    return (
                      <Link
                        key={task.id}
                        href={`/tasks/${task.id}`}
                        className="rounded-md border p-3 transition-colors hover:bg-muted/50"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <p className="text-sm font-medium truncate">
                            {task.title}
                          </p>
                          <div className="flex shrink-0 items-center gap-1.5">
                            <Badge
                              variant="secondary"
                              className={`${priorityColors[task.priority]} text-[10px]`}
                            >
                              {formatLabel(task.priority)}
                            </Badge>
                            <Badge
                              variant="secondary"
                              className={taskStatusColors[task.status]}
                            >
                              {formatLabel(task.status)}
                            </Badge>
                          </div>
                        </div>
                        <div className="mt-1 flex items-center justify-between text-xs text-muted-foreground">
                          <span>{task.projectName ?? "Unknown project"}</span>
                          <span>Due {task.dueDate ? formatDate(task.dueDate) : "N/A"}</span>
                        </div>
                      </Link>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        <div className="flex flex-col gap-6">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="text-base">Upcoming Milestones</CardTitle>
              <Button variant="ghost" size="sm" asChild>
                <Link href="/milestones">View all</Link>
              </Button>
            </CardHeader>
            <CardContent>
              {displayMilestones.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  No upcoming milestones.
                </p>
              ) : (
                <div className="flex flex-col gap-3">
                  {displayMilestones.map((milestone) => {
                    return (
                      <Link
                        key={milestone.id}
                        href={`/milestones/${milestone.id}`}
                        className="rounded-md border p-3 transition-colors hover:bg-muted/50"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <p className="text-sm font-medium truncate">
                            {milestone.title}
                          </p>
                          <Badge
                            variant="secondary"
                            className={
                              milestoneStatusColors[milestone.status]
                            }
                          >
                            {formatLabel(milestone.status)}
                          </Badge>
                        </div>
                        <div className="mt-1 flex items-center justify-between text-xs text-muted-foreground">
                          <span>{milestone.projectName ?? "Unknown project"}</span>
                          <span>Due {formatDate(milestone.dueDate)}</span>
                        </div>
                      </Link>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Quick Actions</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-wrap gap-2">
              {canCreateProject(userRole) && (
                <Button variant="outline" asChild>
                  <Link href="/projects/new">New Project</Link>
                </Button>
              )}
              {canCreateTask(userRole) && (
                <Button variant="outline" asChild>
                  <Link href="/tasks/new">New Task</Link>
                </Button>
              )}
              {canCreateMilestone(userRole) && (
                <Button variant="outline" asChild>
                  <Link href="/milestones/new">New Milestone</Link>
                </Button>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
