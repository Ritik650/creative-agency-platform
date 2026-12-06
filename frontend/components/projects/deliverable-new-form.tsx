"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { canCreateDeliverable } from "@/lib/permissions";
import {
  getProjectByIdAction,
  getProjectMilestonesAction,
  getProjectTasksAction,
  createDeliverableAction,
} from "@/actions/projects";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Combobox,
  ComboboxInput,
  ComboboxContent,
  ComboboxList,
  ComboboxItem,
  ComboboxEmpty,
} from "@/components/ui/combobox";
import { ArrowLeft, Search } from "lucide-react";

// =========================
// Local Types
// =========================

interface Milestone {
  id: string;
  projectId: string;
  title: string;
  description: string;
  dueDate: string;
  status: string;
  order: number;
  totalTasks: number;
  completedTasks: number;
}

interface Task {
  id: string;
  projectId: string;
  milestoneId: string;
  milestoneTitle: string;
  title: string;
  description: string | null;
  assignedTo: string;
  assignedToName: string;
  status: string;
  priority: string;
  estimatedHours: number | null;
  loggedHours: number | null;
  dueDate: string | null;
  tags: string[];
}

interface ProjectInfo {
  projectId: string;
  name: string;
  description: string | null;
  status: string;
  priority: string;
}

// =========================
// Component
// =========================

export function DeliverableNewForm() {
  const params = useParams();
  const router = useRouter();
  const { user, isLoading } = useAuth();

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [milestoneId, setMilestoneId] = useState("");
  const [taskId, setTaskId] = useState<string | null>(null);
  const [taskSearch, setTaskSearch] = useState("");

  const [project, setProject] = useState<ProjectInfo | null>(null);
  const [milestones, setMilestones] = useState<Milestone[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [dataLoading, setDataLoading] = useState(true);
  const [dataError, setDataError] = useState<string | null>(null);

  const projectId = params.id as string;

  useEffect(() => {
    if (!isLoading && !user) {
      router.push("/auth/signin");
    }
  }, [user, isLoading, router]);

  // Fetch project, milestones, and tasks from API
  useEffect(() => {
    if (!projectId || !user) return;

    async function fetchData() {
      setDataLoading(true);
      setDataError(null);

      const [projectRes, milestonesRes, tasksRes] = await Promise.all([
        getProjectByIdAction(projectId),
        getProjectMilestonesAction(projectId),
        getProjectTasksAction(projectId),
      ]);

      if (!projectRes.success || !projectRes.project) {
        setDataError(projectRes.error || "Failed to load project");
        setDataLoading(false);
        return;
      }

      if (!milestonesRes.success) {
        setDataError(milestonesRes.error || "Failed to load milestones");
        setDataLoading(false);
        return;
      }

      if (!tasksRes.success) {
        setDataError(tasksRes.error || "Failed to load tasks");
        setDataLoading(false);
        return;
      }

      setProject({
        projectId: projectRes.project.projectId,
        name: projectRes.project.name,
        description: projectRes.project.description,
        status: projectRes.project.status,
        priority: projectRes.project.priority,
      });
      setMilestones((milestonesRes.milestones || []) as Milestone[]);
      setTasks((tasksRes.tasks || []) as Task[]);
      setDataLoading(false);
    }

    fetchData();
  }, [projectId, user]);

  useEffect(() => {
    if (project) {
      document.title = `New Deliverable — ${project.name} | Project Manager`;
    }
  }, [project]);

  if (isLoading || !user) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  if (!canCreateDeliverable(user.role)) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">
          You do not have permission to create deliverables.
        </p>
      </div>
    );
  }

  if (dataLoading) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading project data...</p>
      </div>
    );
  }

  if (dataError) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-muted-foreground">{dataError}</p>
        <Button asChild variant="outline">
          <Link href="/projects">
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Projects
          </Link>
        </Button>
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

  const selectedTask = taskId ? tasks.find((t) => t.id === taskId) : undefined;
  const assignedTo = selectedTask?.assignedTo ?? "";

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !milestoneId || !taskId || !assignedTo) return;

    setIsSubmitting(true);
    setSubmitError(null);

    const result = await createDeliverableAction(projectId, {
      title: title.trim(),
      description: description.trim(),
      milestoneId,
      taskId,
    });

    setIsSubmitting(false);

    if (!result.success) {
      setSubmitError(result.error || "Failed to create deliverable");
      return;
    }

    router.push(`/projects/${projectId}#deliverables`);
  };

  const filteredTasks = taskSearch
    ? tasks.filter((t) =>
        t.title.toLowerCase().includes(taskSearch.toLowerCase())
      )
    : tasks;

  return (
    <div className="flex flex-col gap-6 p-6 max-w-2xl">
      <Button asChild variant="ghost" size="sm" className="w-fit -ml-2">
        <Link href={`/projects/${projectId}`}>
          <ArrowLeft className="mr-2 h-4 w-4" />
          Back to {project.name}
        </Link>
      </Button>

      <div>
        <h1 className="text-2xl font-semibold">New Deliverable</h1>
        <p className="text-sm text-muted-foreground">
          Create a new deliverable for {project.name}
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Deliverable Details</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="text-sm font-medium">Title</label>
              <Input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Deliverable title"
                className="mt-1"
                required
              />
            </div>

            <div>
              <label className="text-sm font-medium">Description</label>
              <Textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Describe the deliverable"
                className="mt-1"
                rows={3}
              />
            </div>

            <div>
              <label className="text-sm font-medium">Task</label>
              <Combobox
                value={taskId}
                onValueChange={(val) => {
                  setTaskId(val);
                  const task = val ? tasks.find((t) => t.id === val) : undefined;
                  if (task) {
                    setMilestoneId(task.milestoneId);
                    setTaskSearch("");
                  }
                }}
              >
                <div className="relative mt-1">
                  <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 size-4 text-muted-foreground pointer-events-none" />
                  <ComboboxInput
                    placeholder="Search and select a task..."
                    className="pl-9"
                    value={taskSearch}
                    onChange={(e) => setTaskSearch(e.target.value)}
                  />
                </div>
                <ComboboxContent align="start">
                  <ComboboxList>
                    <ComboboxEmpty>No tasks found.</ComboboxEmpty>
                    {filteredTasks.map((t) => {
                      const milestone = milestones.find(
                        (m) => m.id === t.milestoneId
                      );
                      return (
                        <ComboboxItem key={t.id} value={t.id}>
                          <div className="flex flex-col min-w-0">
                            <span className="text-sm truncate">{t.title}</span>
                            <span className="text-[11px] text-muted-foreground truncate">
                              {milestone?.title}
                              {t.assignedToName
                                ? ` · ${t.assignedToName}`
                                : ""}
                            </span>
                          </div>
                        </ComboboxItem>
                      );
                    })}
                  </ComboboxList>
                </ComboboxContent>
              </Combobox>
            </div>

            <div>
              <label className="text-sm font-medium">Milestone</label>
              <Input
                value={
                  milestoneId
                    ? milestones.find((m) => m.id === milestoneId)?.title ?? ""
                    : ""
                }
                className="mt-1 bg-muted"
                disabled
                placeholder="Auto-populated from task"
              />
            </div>

            <div>
              <label className="text-sm font-medium">Assigned To</label>
              <Input
                value={selectedTask?.assignedToName ?? ""}
                className="mt-1 bg-muted"
                disabled
                placeholder="Auto-populated from task"
              />
            </div>

            {submitError && (
              <p className="text-sm text-destructive">{submitError}</p>
            )}

            <div className="flex gap-2 pt-2">
              <Button
                type="submit"
                disabled={!taskId || !title.trim() || isSubmitting}
              >
                {isSubmitting ? "Creating..." : "Create Deliverable"}
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => router.push(`/projects/${projectId}`)}
              >
                Cancel
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}