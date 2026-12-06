"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { canEditMilestone } from "@/lib/permissions";
import { formatLabel, milestoneStatusColors } from "@/lib/utils";
import { getMilestoneDetailAction, type MilestoneDetail, type MilestoneTask } from "@/actions/milestones";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { Progress } from "@/components/ui/progress";
import {
  ArrowLeft,
  Calendar,
  FolderKanban,
  CheckCircle2,
  Circle,
  CircleDot,
  AlertCircle,
} from "lucide-react";

function formatDate(dateStr: string) {
  if (!dateStr) return "";
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

function getDaysLeft(dueDate: string): { text: string; className: string } {
  if (!dueDate) return { text: "", className: "" };
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const due = new Date(dueDate);
  due.setHours(0, 0, 0, 0);
  const diff = Math.ceil((due.getTime() - today.getTime()) / 86400000);
  if (diff < 0) return { text: `${Math.abs(diff)} days overdue`, className: "text-destructive" };
  if (diff === 0) return { text: "Due today", className: "text-amber-600" };
  if (diff === 1) return { text: "1 day left", className: "text-amber-600" };
  if (diff <= 7) return { text: `${diff} days left`, className: "text-amber-600" };
  return { text: `${diff} days left`, className: "text-muted-foreground" };
}

const taskStatusIcons: Record<string, React.ReactNode> = {
  todo: <Circle className="size-4 text-muted-foreground" />,
  in_progress: <CircleDot className="size-4 text-priority-medium" />,
  in_review: <AlertCircle className="size-4 text-status-review-foreground" />,
  done: <CheckCircle2 className="size-4 text-status-completed-foreground" />,
  blocked: <AlertCircle className="size-4 text-status-blocked-foreground" />,
};

export default function MilestoneDetailPage() {
  const params = useParams();
  const router = useRouter();
  const { user, isLoading: authLoading } = useAuth();
  const [milestone, setMilestone] = useState<MilestoneDetail | null>(null);
  const [fetchError, setFetchError] = useState<string | null>(null);
  const [isFetching, setIsFetching] = useState(false);

  useEffect(() => {
    if (!authLoading && !user) {
      router.push("/auth/signin");
    }
  }, [user, authLoading, router]);

  useEffect(() => {
    if (!user || !params.id) return;
    setIsFetching(true);
    getMilestoneDetailAction(params.id as string).then((result) => {
      if (result.success && result.milestone) {
        setMilestone(result.milestone);
      } else {
        setFetchError(result.error ?? "Failed to load milestone");
      }
      setIsFetching(false);
    });
  }, [user, params.id]);

  useEffect(() => {
    if (milestone) {
      document.title = `${milestone.title} | Project Manager`;
    }
  }, [milestone]);

  if (authLoading || !user) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  if (isFetching) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading milestone...</p>
      </div>
    );
  }

  if (fetchError) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-destructive">{fetchError}</p>
        <Button asChild variant="outline">
          <Link href="/milestones">
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Milestones
          </Link>
        </Button>
      </div>
    );
  }

  if (!milestone) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-muted-foreground">Milestone not found.</p>
        <Button asChild variant="outline">
          <Link href="/milestones">
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Milestones
          </Link>
        </Button>
      </div>
    );
  }

  const completionPercent =
    milestone.totalTasks > 0
      ? Math.round((milestone.completedTasks / milestone.totalTasks) * 100)
      : 0;
  const days = getDaysLeft(milestone.dueDate);

  return (
    <div className="flex flex-col gap-6 p-6">
      {/* Header */}
      <div className="flex flex-col gap-4">
        <Button asChild variant="ghost" size="sm" className="w-fit -ml-2">
          <Link href="/milestones">
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Milestones
          </Link>
        </Button>

        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1">
            <h1 className="text-2xl font-semibold">{milestone.title}</h1>
            <p className="text-sm text-muted-foreground max-w-2xl">
              {milestone.description}
            </p>
          </div>
          <div className="flex gap-2 items-center">
            <Badge
              variant="secondary"
              className={milestoneStatusColors[milestone.status]}
            >
              {formatLabel(milestone.status)}
            </Badge>
            {canEditMilestone(user.role) && (
              <Button asChild variant="outline" size="sm">
                <Link href={`/milestones/${milestone.id}/edit`}>
                  Edit
                </Link>
              </Button>
            )}
          </div>
        </div>
      </div>

      <Separator />

      {/* Stats Cards */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        <Link href={`/projects/${milestone.project.id}`} className="rounded-xl">
          <Card className="h-full gap-2 cursor-pointer transition-shadow hover:shadow-md">
            <CardHeader className="py-0 px-4">
              <CardDescription className="flex items-center gap-1.5">
                <FolderKanban className="size-3.5" />
                Project
              </CardDescription>
            </CardHeader>
            <CardContent className="py-0 px-4">
              <p className="text-sm font-medium hover:underline">
                {milestone.project.name}
              </p>
            </CardContent>
          </Card>
        </Link>

        <Card className="gap-2">
          <CardHeader className="py-0 px-4">
            <CardDescription className="flex items-center gap-1.5">
              <Calendar className="size-3.5" />
              Due Date
            </CardDescription>
          </CardHeader>
          <CardContent className="py-0 px-4">
            <p className="text-sm font-medium tabular-nums">
              {formatDate(milestone.dueDate)}
            </p>
            {milestone.status !== "completed" ? (
              <p className={`text-xs ${days.className}`}>{days.text}</p>
            ) : (
              <p className="text-xs text-status-completed-foreground">
                Completed
              </p>
            )}
          </CardContent>
        </Card>

        <Card className="gap-2">
          <CardHeader className="py-0 px-4">
            <CardDescription className="flex items-center gap-1.5">
              <CheckCircle2 className="size-3.5" />
              Task Progress
            </CardDescription>
          </CardHeader>
          <CardContent className="py-0 px-4 space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium">{completionPercent}%</span>
              <span className="text-xs text-muted-foreground tabular-nums">
                {milestone.completedTasks}/{milestone.totalTasks} tasks done
              </span>
            </div>
            <Progress value={completionPercent} className="h-2" />
          </CardContent>
        </Card>
      </div>

      {/* Task List */}
      <div className="space-y-3">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-muted-foreground">
          Tasks ({milestone.tasks.length})
        </h2>

        {milestone.tasks.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No tasks for this milestone yet.
          </p>
        ) : (
          <div className="rounded-lg border">
            <div className="grid grid-cols-14 items-center gap-4 border-b bg-muted/40 px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
              <div className="col-span-1" />
              <div className="col-span-6 min-w-0">Task</div>
              <div className="col-span-2 hidden sm:block">Assignee</div>
              <div className="col-span-2 hidden md:block">Status</div>
              <div className="col-span-2 hidden lg:block">Due Date</div>
              <div className="col-span-1" />
            </div>
            <div className="divide-y">
              {milestone.tasks.map((task) => {
                const taskDays = getDaysLeft(task.dueDate);
                const isDone = task.status === "done";
                const isBlocked = task.status === "blocked";

                return (
                  <Link
                    href={`/tasks/${task.id}`}
                    key={task.id}
                    className={`grid grid-cols-14 items-center gap-4 px-4 py-3 transition-colors hover:bg-muted/40 ${
                      isBlocked
                        ? "bg-status-blocked/10 hover:bg-status-blocked/15"
                        : ""
                    }`}
                  >
                    <div className="col-span-1 flex items-center justify-center">
                      {taskStatusIcons[task.status] || <Circle className="size-4 text-muted-foreground" />}
                    </div>
                    <div className="col-span-6 min-w-0">
                      <span
                        className={`text-sm font-medium ${
                          isBlocked
                            ? "text-status-blocked-foreground"
                            : isDone
                              ? "line-through text-muted-foreground"
                              : ""
                        }`}
                      >
                        {task.title}
                      </span>
                      <p className="mt-0.5 truncate text-xs text-muted-foreground">
                        {task.description}
                      </p>
                    </div>
                    <div className="col-span-2 hidden sm:block text-xs text-muted-foreground truncate">
                      {task.assignedToName}
                    </div>
                    <div className="col-span-2 hidden md:block">
                      <span
                        className={`inline-block rounded-md px-2 py-0.5 text-[11px] font-medium ${
                          task.status === "done"
                            ? "bg-status-completed/15 text-status-completed-foreground"
                            : task.status === "in_progress"
                              ? "bg-status-in-progress/15 text-status-in-progress-foreground"
                              : task.status === "in_review"
                                ? "bg-status-review/15 text-status-review-foreground"
                                : task.status === "blocked"
                                  ? "bg-status-blocked/15 text-status-blocked-foreground"
                                  : "bg-status-todo/15 text-status-todo-foreground"
                        }`}
                      >
                        {formatLabel(task.status)}
                      </span>
                    </div>
                    <div className="col-span-2 hidden lg:flex flex-col gap-0.5 text-xs text-muted-foreground">
                      <span className="tabular-nums">{formatDate(task.dueDate)}</span>
                      {task.status !== "done" && (
                        <span className={`text-[11px] ${taskDays.className}`}>
                          {taskDays.text}
                        </span>
                      )}
                    </div>
                    <div className="col-span-1" />
                  </Link>
                );
              })}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
