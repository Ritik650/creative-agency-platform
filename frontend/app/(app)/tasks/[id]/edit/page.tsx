"use client";

import { useState, useEffect, Suspense } from "react";
import { useParams, useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { canEditTask, canDeleteTask } from "@/lib/permissions";
import { getTaskDetailAction, updateTaskAction, deleteTaskAction, type ApiTaskDetail } from "@/actions/tasks";
import {
  listUserProjectsAction,
  getProjectMilestonesAction,
  getProjectAssignableUsersAction,
  type Project,
  type ProjectMilestoneItem,
  type AssignableUser,
} from "@/actions/projects";
import { getTeamMembersAction, type TeamMember } from "@/actions/users";
import Link from "next/link";

import {
  Breadcrumb,
  BreadcrumbList,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbSeparator,
  BreadcrumbPage,
} from "@/components/ui/breadcrumb";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  CardFooter,
} from "@/components/ui/card";
import {
  Field,
  FieldGroup,
  FieldSet,
  FieldLabel,
  FieldDescription,
  FieldError,
} from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem,
} from "@/components/ui/select";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { Label } from "@/components/ui/label";
import { Alert, AlertTitle, AlertDescription } from "@/components/ui/alert";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from "@/components/ui/dialog";
import { Trash2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Checkbox } from "@/components/ui/checkbox";
import {
  Combobox,
  ComboboxInput,
  ComboboxContent,
  ComboboxList,
  ComboboxItem,
  ComboboxChips,
  ComboboxChip,
  ComboboxChipsInput,
  ComboboxEmpty,
  useComboboxAnchor,
} from "@/components/ui/combobox";

type TaskStatus = "todo" | "in_progress" | "in_review" | "done" | "blocked";
type TaskPriority = "low" | "medium" | "high" | "urgent";

const statuses: TaskStatus[] = ["todo", "in_progress", "in_review", "done", "blocked"];
const priorities: TaskPriority[] = ["low", "medium", "high", "urgent"];

function formatLabel(str: string): string {
  return str
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

function EditTaskForm() {
  const { user, isLoading } = useAuth();
  const router = useRouter();
  const params = useParams();
  const taskId = params.id as string;

  const [task, setTask] = useState<ApiTaskDetail | null>(null);
  const [isFetching, setIsFetching] = useState(true);
  const [fetchError, setFetchError] = useState<string | null>(null);
  const [fetchStatus, setFetchStatus] = useState<number | null>(null);

  const [projects, setProjects] = useState<Project[]>([]);
  const [milestones, setMilestones] = useState<ProjectMilestoneItem[]>([]);
  const [assignableUsers, setAssignableUsers] = useState<AssignableUser[]>([]);
  const [teamCapacity, setTeamCapacity] = useState<TeamMember[]>([]);

  const [isLoadingProjects, setIsLoadingProjects] = useState(true);
  const [isLoadingMilestones, setIsLoadingMilestones] = useState(false);
  const [isLoadingAssignees, setIsLoadingAssignees] = useState(false);

  const [projectId, setProjectId] = useState("");
  const [milestoneId, setMilestoneId] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [assignedTo, setAssignedTo] = useState("");
  const [status, setStatus] = useState<TaskStatus>("todo");
  const [priority, setPriority] = useState<TaskPriority>("medium");
  const [estimatedHours, setEstimatedHours] = useState("");
  const [dueDate, setDueDate] = useState("");
  const [tags, setTags] = useState<string[]>([]);
  const [tagInput, setTagInput] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showDeleteDialog, setShowDeleteDialog] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [addToProject, setAddToProject] = useState(false);

  const tagAnchorRef = useComboboxAnchor();

  async function handleDelete() {
    setIsDeleting(true);
    setDeleteError(null);
    const result = await deleteTaskAction(taskId);
    if (result.success) {
      router.push("/tasks");
    } else {
      setDeleteError(result.error ?? "Failed to delete task");
      setIsDeleting(false);
    }
  }

  useEffect(() => {
    if (!user) return;
    setIsFetching(true);
    getTaskDetailAction(taskId).then((result) => {
      if (result.success && result.task) {
        const t = result.task;
        setTask(t);
        setProjectId(t.projectId);
        setMilestoneId(t.milestoneId);
        setTitle(t.title);
        setDescription(t.description ?? "");
        setAssignedTo(t.assignedTo);
        setStatus(t.status as TaskStatus);
        setPriority(t.priority as TaskPriority);
        setEstimatedHours(String(t.estimatedHours ?? 0));
        setDueDate(t.dueDate ?? "");
        setTags([...t.tags]);
      } else {
        setFetchError(result.error ?? "Failed to load task");
        setFetchStatus(result.status ?? null);
      }
      setIsFetching(false);
    });
  }, [user, taskId]);

  useEffect(() => {
    if (!user) return;
    setIsLoadingProjects(true);
    listUserProjectsAction().then((result) => {
      if (result.success && result.projects) {
        setProjects(result.projects);
      }
      setIsLoadingProjects(false);
    });
  }, [user]);

  useEffect(() => {
    if (!user) return;
    if (user.role === "agency_owner" || user.role === "ops_admin") {
      getTeamMembersAction().then((result) => {
        if (result.success && result.members) {
          setTeamCapacity(result.members);
        }
      });
    }
  }, [user]);

  const [initialProjectId, setInitialProjectId] = useState<string | null>(null);
  useEffect(() => {
    if (task && initialProjectId === null) {
      setInitialProjectId(task.projectId);
      return;
    }
    if (task && initialProjectId !== null && projectId !== task.projectId) {
      setMilestoneId("");
      setAssignedTo("");
    }
  }, [projectId, task, initialProjectId]);

  useEffect(() => {
    if (!projectId) {
      setMilestones([]);
      setAssignableUsers([]);
      return;
    }
    setIsLoadingMilestones(true);
    getProjectMilestonesAction(projectId).then((result) => {
      if (result.success && result.milestones) {
        setMilestones(result.milestones);
      }
      setIsLoadingMilestones(false);
    });

    setIsLoadingAssignees(true);
    getProjectAssignableUsersAction(projectId).then((result) => {
      if (result.success && result.users) {
        setAssignableUsers(result.users);
      }
      setIsLoadingAssignees(false);
    });
  }, [projectId]);

  if (isLoading || !user) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  if (!canEditTask(user.role)) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">You do not have permission to edit tasks.</p>
      </div>
    );
  }

  if (isFetching) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading task...</p>
      </div>
    );
  }

  if (fetchError || !task) {
    const is404 = fetchStatus === 404;
    const is403 = fetchStatus === 403;
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-muted-foreground">
          {is404 ? "Task not found." : is403 ? "You don't have access to this task." : fetchError ?? "Task not found."}
        </p>
        <Button asChild variant="outline">
          <Link href="/tasks">Back to Tasks</Link>
        </Button>
      </div>
    );
  }

  const selectedProject = projects.find((p) => p.id === projectId);
  const projectMilestones = milestones
    .filter((m) => m.projectId === projectId)
    .sort((a, b) => a.order - b.order);

  const selectedAssignee = assignableUsers.find((u) => u.id === assignedTo);
  const currentTaskHours = task && assignedTo === task.assignedTo ? (task.estimatedHours ?? 0) : 0;
  const currentAssignedHours = selectedAssignee ? selectedAssignee.totalAssignedHours - currentTaskHours : 0;
  const assigneeCapacity = selectedAssignee?.weeklyCapacity ?? 0;
  const projectedHours = estimatedHours ? currentAssignedHours + Number(estimatedHours) : 0;
  const showCapacityWarning = assignedTo && estimatedHours && Number(estimatedHours) > 0 && projectedHours > assigneeCapacity;

  function validate(): Record<string, string> {
    const errs: Record<string, string> = {};
    if (!projectId) errs.projectId = "Please select a project.";
    if (!milestoneId) errs.milestoneId = "Please select a milestone.";
    if (!title.trim()) errs.title = "Task title is required.";
    if (!assignedTo) errs.assignedTo = "Please assign this task.";
    if (!estimatedHours || Number(estimatedHours) <= 0)
      errs.estimatedHours = "Estimated hours must be positive.";
    if (!dueDate) errs.dueDate = "Due date is required.";
    return errs;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const errs = validate();
    setErrors(errs);
    if (Object.keys(errs).length > 0) return;

    setIsSubmitting(true);
    setSubmitError(null);

    const result = await updateTaskAction(taskId, {
      title: title.trim(),
      description: description.trim(),
      assignedTo,
      status,
      priority,
      estimatedHours: Number(estimatedHours),
      dueDate,
      tags,
      addToProject,
    });

    if (!result.success) {
      setSubmitError(result.error ?? "Failed to update task");
      setIsSubmitting(false);
      return;
    }

    router.push(`/tasks/${taskId}`);
  }

  function addTag(tag: string) {
    const trimmed = tag.trim().toLowerCase();
    if (trimmed && !tags.includes(trimmed)) {
      setTags([...tags, trimmed]);
    }
    setTagInput("");
  }

  function removeTag(tag: string) {
    setTags(tags.filter((t) => t !== tag));
  }

  return (
    <div className="flex flex-col gap-6 p-6">
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbLink asChild>
              <Link href="/tasks">Tasks</Link>
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbLink asChild>
              <Link href={`/tasks/${taskId}`}>{task.title}</Link>
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage>Edit</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      <div className="flex flex-col gap-6 lg:flex-row">
        <div className="flex-1 flex flex-col gap-4">
        <form onSubmit={handleSubmit}>
        <Card className="max-w-2xl">
          <CardHeader>
            <CardTitle className="text-xl">Edit Task</CardTitle>
            <CardDescription>Update the task details below.</CardDescription>
          </CardHeader>

          <CardContent>
            <FieldSet>
              <FieldGroup>
                <Field>
                  <FieldLabel htmlFor="project">Project</FieldLabel>
                  <Select value={projectId} onValueChange={setProjectId} disabled={isLoadingProjects}>
                    <SelectTrigger id="project">
                      <SelectValue placeholder={isLoadingProjects ? "Loading projects..." : "Select a project"} />
                    </SelectTrigger>
                    <SelectContent>
                      {projects.map((p) => (
                        <SelectItem key={p.id} value={p.id}>
                          {p.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <FieldError
                    errors={
                      errors.projectId
                        ? [{ message: errors.projectId }]
                        : undefined
                    }
                  />
                </Field>

                <Field>
                  <FieldLabel htmlFor="milestone">Milestone</FieldLabel>
                  <Select
                    value={milestoneId}
                    onValueChange={setMilestoneId}
                    disabled={!projectId || isLoadingMilestones}
                  >
                    <SelectTrigger id="milestone">
                      <SelectValue
                        placeholder={
                          !projectId
                            ? "Select a project first"
                            : isLoadingMilestones
                            ? "Loading milestones..."
                            : "Select a milestone"
                        }
                      />
                    </SelectTrigger>
                    <SelectContent>
                      {projectMilestones.map((m) => (
                        <SelectItem key={m.id} value={m.id}>
                          {m.title}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <FieldError
                    errors={
                      errors.milestoneId
                        ? [{ message: errors.milestoneId }]
                        : undefined
                    }
                  />
                </Field>

                <Separator />

                <Field>
                  <FieldLabel htmlFor="title">Task Title</FieldLabel>
                  <Input
                    id="title"
                    placeholder="e.g. Wireframe Design"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                  />
                  <FieldError
                    errors={
                      errors.title ? [{ message: errors.title }] : undefined
                    }
                  />
                </Field>

                <Field>
                  <FieldLabel htmlFor="description">Description</FieldLabel>
                  <Textarea
                    id="description"
                    placeholder="Describe the task in detail..."
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    rows={4}
                  />
                </Field>

                <Field>
                  <FieldLabel htmlFor="assignee">Assign To</FieldLabel>
                  <Select
                    value={assignedTo}
                    onValueChange={setAssignedTo}
                    disabled={!projectId || isLoadingAssignees}
                  >
                    <SelectTrigger id="assignee">
                      <SelectValue
                        placeholder={
                          !projectId
                            ? "Select a project first"
                            : isLoadingAssignees
                            ? "Loading users..."
                            : "Select a team member"
                        }
                      />
                    </SelectTrigger>
                    <SelectContent>
                      {assignableUsers.map((a) => (
                        <SelectItem key={a.id} value={a.id}>
                          {a.name} — {a.totalAssignedHours}h/{a.weeklyCapacity}h{a.isOverloaded ? " (!)" : ""}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <FieldError
                    errors={
                      errors.assignedTo
                        ? [{ message: errors.assignedTo }]
                        : undefined
                    }
                  />
                  {showCapacityWarning && (
                    <Alert variant="destructive" className="mt-2">
                      <AlertTitle>Capacity Warning</AlertTitle>
                      <AlertDescription>
                        This would assign {projectedHours}h to {selectedAssignee?.name}, exceeding their {assigneeCapacity}h weekly capacity by {projectedHours - assigneeCapacity}h.
                      </AlertDescription>
                    </Alert>
                  )}
                  {assignedTo && selectedProject && !assignableUsers.some(u => u.id === assignedTo) && (
                    <label className="mt-2 flex items-center gap-2 text-sm">
                      <Checkbox
                        checked={addToProject}
                        onCheckedChange={(checked) => setAddToProject(!!checked)}
                      />
                      Add this person to the project team
                    </label>
                  )}
                </Field>

                <Separator />

                <Field>
                  <FieldLabel>Priority</FieldLabel>
                  <RadioGroup
                    value={priority}
                    onValueChange={(v) => setPriority(v as TaskPriority)}
                    className="flex flex-wrap gap-4"
                  >
                    {priorities.map((p) => (
                      <div key={p} className="flex items-center gap-2">
                        <RadioGroupItem value={p} id={`priority-${p}`} />
                        <Label htmlFor={`priority-${p}`}>
                          {formatLabel(p)}
                        </Label>
                      </div>
                    ))}
                  </RadioGroup>
                </Field>

                <Field>
                  <FieldLabel htmlFor="status">Status</FieldLabel>
                  <Select
                    value={status}
                    onValueChange={(v) => setStatus(v as TaskStatus)}
                  >
                    <SelectTrigger id="status">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {statuses.map((s) => (
                        <SelectItem key={s} value={s}>
                          {formatLabel(s)}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </Field>

                <div className="flex gap-4">
                  <Field className="flex-1">
                    <FieldLabel htmlFor="estimatedHours">
                      Estimated Hours
                    </FieldLabel>
                    <Input
                      id="estimatedHours"
                      type="number"
                      min="0"
                      step="0.5"
                      placeholder="e.g. 16"
                      value={estimatedHours}
                      onChange={(e) => setEstimatedHours(e.target.value)}
                    />
                    <FieldError
                      errors={
                        errors.estimatedHours
                          ? [{ message: errors.estimatedHours }]
                          : undefined
                      }
                    />
                  </Field>
                  <Field className="flex-1">
                    <FieldLabel htmlFor="dueDate">Due Date</FieldLabel>
                    <Input
                      id="dueDate"
                      type="date"
                      value={dueDate}
                      onChange={(e) => setDueDate(e.target.value)}
                    />
                    <FieldError
                      errors={
                        errors.dueDate
                          ? [{ message: errors.dueDate }]
                          : undefined
                      }
                    />
                  </Field>
                </div>

                <Separator />

                <Field>
                  <FieldLabel>Tags</FieldLabel>
                  <FieldDescription>
                    Add tags to categorize the task. Type a tag and press Enter.
                  </FieldDescription>
                  <Combobox>
                    <ComboboxChips ref={tagAnchorRef}>
                      {tags.map((tag) => (
                        <ComboboxChip
                          key={tag}
                          onRemove={() => removeTag(tag)}
                        >
                          {tag}
                        </ComboboxChip>
                      ))}
                      <ComboboxChipsInput
                        placeholder={
                          tags.length === 0
                            ? "Type a tag and press Enter..."
                            : "Add more tags..."
                        }
                        value={tagInput}
                        onChange={(e) => setTagInput(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === "Enter") {
                            e.preventDefault();
                            addTag(tagInput);
                          }
                        }}
                      />
                    </ComboboxChips>
                    <ComboboxContent anchor={tagAnchorRef}>
                      <ComboboxInput placeholder="Search or add tags..." />
                      <ComboboxList>
                        <ComboboxEmpty>
                          {tagInput.trim()
                            ? `Add "${tagInput.trim().toLowerCase()}"`
                            : "Type to add a tag"}
                        </ComboboxEmpty>
                        {tagInput.trim() && (
                          <ComboboxItem
                            value={tagInput.trim().toLowerCase()}
                            onClick={() => addTag(tagInput)}
                          >
                            Add &quot;{tagInput.trim().toLowerCase()}&quot;
                          </ComboboxItem>
                        )}
                      </ComboboxList>
                    </ComboboxContent>
                  </Combobox>
                </Field>
              </FieldGroup>
            </FieldSet>
          </CardContent>

          <CardFooter className="flex flex-col gap-3">
            {submitError && (
              <Alert variant="destructive" className="w-full">
                <AlertTitle>Error</AlertTitle>
                <AlertDescription>{submitError}</AlertDescription>
              </Alert>
            )}
            <div className="flex justify-between w-full">
              {canDeleteTask(user.role) ? (
                <Button
                  type="button"
                  variant="outline"
                  className="text-destructive hover:bg-destructive/10"
                  onClick={() => setShowDeleteDialog(true)}
                  disabled={isSubmitting}
                >
                  <Trash2 className="mr-1 size-3.5" />
                  Delete
                </Button>
              ) : (
                <span />
              )}
              <div className="flex gap-3">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => router.push(`/tasks/${taskId}`)}
                  disabled={isSubmitting}
                >
                  Cancel
                </Button>
                <Button type="submit" disabled={isSubmitting}>
                  {isSubmitting ? "Saving..." : "Save Changes"}
                </Button>
              </div>
            </div>
          </CardFooter>
        </Card>
        </form>

        <Dialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Delete Task</DialogTitle>
              <DialogDescription>
                Are you sure you want to delete &quot;{task.title}&quot;? This action cannot be undone.
              </DialogDescription>
            </DialogHeader>
            {deleteError && (
              <p className="text-sm text-destructive">{deleteError}</p>
            )}
            <DialogFooter>
              <Button
                variant="outline"
                onClick={() => { setShowDeleteDialog(false); setDeleteError(null); }}
                disabled={isDeleting}
              >
                Cancel
              </Button>
              <Button
                variant="destructive"
                onClick={handleDelete}
                disabled={isDeleting}
              >
                {isDeleting ? "Deleting..." : "Delete Task"}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
        </div>

        {teamCapacity.length > 0 && (
          <Card className="w-full lg:w-80 h-fit">
            <CardHeader>
              <CardTitle className="text-base">Team Workload</CardTitle>
              <CardDescription>All team member workloads</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {teamCapacity.map((tc) => {
                  const barColor = tc.utilizationPercent > 100 ? "bg-red-500" : tc.utilizationPercent >= 80 ? "bg-yellow-500" : "bg-green-500";
                  return (
                    <div key={tc.id} className="space-y-1.5">
                      <div className="text-sm">
                        <span className="font-medium">{tc.name}</span>
                        {tc.jobTitle && (
                          <Badge variant="secondary" className="text-[10px] px-1.5 py-0 ml-1.5">
                            {tc.jobTitle}
                          </Badge>
                        )}
                      </div>
                      <div className="h-2 w-full rounded-full bg-muted overflow-hidden">
                        <div className={`h-full rounded-full transition-all ${barColor}`} style={{ width: `${Math.min(tc.utilizationPercent, 100)}%` }} />
                      </div>
                      <p className="text-xs text-muted-foreground tabular-nums">
                        {tc.assignedHours}h / {tc.weeklyCapacity}h ({tc.utilizationPercent}%)
                      </p>
                    </div>
                  );
                })}
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}

export default function EditTaskPage() {
  return (
    <Suspense
      fallback={
        <div className="flex flex-1 items-center justify-center">
          <p className="text-muted-foreground">Loading...</p>
        </div>
      }
    >
      <EditTaskForm />
    </Suspense>
  );
}
