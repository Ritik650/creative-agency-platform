"use client";

import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth";
import { getProjectTasksAction } from "@/actions/projects";

// =========================
// Local Types
// =========================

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
import { getProjectByIdAction } from "@/actions/projects";
import { KanbanBoard } from "@/components/projects/kanban-board";
import { Button } from "@/components/ui/button";
import { ArrowLeft, LayoutGrid } from "lucide-react";
import Link from "next/link";

export default function KanbanPage() {
  const params = useParams();
  const router = useRouter();
  const { user, isLoading } = useAuth();
  const [tasks, setTasks] = useState<Task[]>([]);
  const [project, setProject] = useState<{
    id: string;
    name: string;
  } | null>(null);
  const [isProjectLoading, setIsProjectLoading] = useState(true);

  useEffect(() => {
    if (!isLoading && !user) {
      router.push("/auth/signin");
    }
  }, [user, isLoading, router]);

  useEffect(() => {
    async function fetchProject() {
      if (!params.id) return;
      const result = await getProjectByIdAction(params.id as string);
      if (result.success && result.project) {
        setProject({
          id: result.project.projectId,
          name: result.project.name,
        });
      }
      setIsProjectLoading(false);
    }
    fetchProject();
  }, [params.id]);

  useEffect(() => {
    async function fetchTasks() {
      if (!params.id) return;
      const result = await getProjectTasksAction(params.id as string);
      if (result.success && result.tasks) {
        setTasks(result.tasks.map((t) => ({
          id: t.id,
          projectId: t.projectId,
          milestoneId: t.milestoneId,
          title: t.title,
          description: t.description ?? "",
          assignedTo: t.assignedTo,
          status: t.status as TaskStatus,
          priority: t.priority as TaskPriority,
          estimatedHours: t.estimatedHours ?? 0,
          loggedHours: t.loggedHours ?? 0,
          dueDate: t.dueDate ?? "",
          tags: t.tags,
        })));
      }
    }
    fetchTasks();
  }, [params.id]);

  useEffect(() => {
    if (project) {
      document.title = `${project.name} - Kanban | Project Manager`;
    }
  }, [project]);

  if (isLoading || !user || isProjectLoading) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  if (!project) {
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

  return (
    <div className="flex flex-col gap-6 p-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Button asChild variant="ghost" size="sm" className="-ml-2">
            <Link href={`/projects/${project.id}`}>
              <ArrowLeft className="mr-2 h-4 w-4" />
              Back
            </Link>
          </Button>
          <div className="flex items-center gap-2">
            <LayoutGrid className="h-5 w-5 text-muted-foreground" />
            <h1 className="text-xl font-semibold">{project.name}</h1>
            <span className="text-sm text-muted-foreground">- Kanban Board</span>
          </div>
        </div>
      </div>

      {/* Kanban Board */}
      <KanbanBoard tasks={tasks} projectId={project.id} />
    </div>
  );
}
