"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { canCreateTask } from "@/lib/permissions";
import { listTasksAction, type ApiTask } from "@/actions/tasks";
import { AllTasksList } from "@/components/tasks/all-tasks-list";
import { Separator } from "@/components/ui/separator";
import { Button } from "@/components/ui/button";
import Link from "next/link";

export type TaskStatus =
  | "todo"
  | "in_progress"
  | "in_review"
  | "done"
  | "blocked";

export type TaskPriority = "low" | "medium" | "high" | "urgent";

export interface Task {
  id: string;
  projectId: string;
  projectName: string;
  milestoneId: string;
  milestoneTitle: string;
  title: string;
  description: string;
  assignedTo: string;
  assignedToName: string;
  status: TaskStatus;
  priority: TaskPriority;
  estimatedHours: number;
  loggedHours: number;
  dueDate: string;
  completedAt: string | null;
  tags: string[];
  isOverdue: boolean;
}

function toTask(apiTask: ApiTask): Task {
  return {
    id: apiTask.id,
    projectId: apiTask.projectId,
    projectName: apiTask.projectName,
    milestoneId: apiTask.milestoneId,
    milestoneTitle: apiTask.milestoneTitle,
    title: apiTask.title,
    description: apiTask.description ?? "",
    assignedTo: apiTask.assignedTo,
    assignedToName: apiTask.assignedToName,
    status: apiTask.status as Task["status"],
    priority: apiTask.priority as Task["priority"],
    estimatedHours: apiTask.estimatedHours ?? 0,
    loggedHours: apiTask.loggedHours ?? 0,
    dueDate: apiTask.dueDate ?? "",
    completedAt: apiTask.completedAt,
    tags: apiTask.tags,
    isOverdue: apiTask.isOverdue,
  };
}

export default function TasksPage() {
  const { user, isLoading } = useAuth();
  const router = useRouter();
  const [tasks, setTasks] = useState<Task[]>([]);
  const [fetchError, setFetchError] = useState<string | null>(null);
  const [isFetching, setIsFetching] = useState(false);

  useEffect(() => {
    if (!isLoading && !user) {
      router.push("/auth/signin");
    }
  }, [user, isLoading, router]);

  useEffect(() => {
    if (!user) return;
    setIsFetching(true);
    listTasksAction().then((result) => {
      if (result.success && result.tasks) {
        setTasks(result.tasks.map(toTask));
      } else {
        setFetchError(result.error ?? "Failed to load tasks");
      }
      setIsFetching(false);
    });
  }, [user]);

  if (isLoading || !user) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6 p-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Tasks</h1>
          <p className="text-sm text-muted-foreground">
            {user.role === "agency_owner" || user.role === "ops_admin"
              ? "All tasks across the agency."
              : user.role === "project_manager"
                ? "Tasks from your managed projects."
                : user.role === "team_member"
                  ? "Tasks assigned to you."
                  : "Tasks from your client projects."}
          </p>
        </div>
        {canCreateTask(user.role) && (
          <Button asChild>
            <Link href="/tasks/new">New Task</Link>
          </Button>
        )}
      </div>

      <Separator />

      {isFetching ? (
        <p className="text-sm text-muted-foreground">Loading tasks...</p>
      ) : fetchError ? (
        <p className="text-sm text-destructive">{fetchError}</p>
      ) : tasks.length === 0 ? (
        <p className="text-sm text-muted-foreground">No tasks found.</p>
      ) : (
        <AllTasksList tasks={tasks} />
      )}
    </div>
  );
}
