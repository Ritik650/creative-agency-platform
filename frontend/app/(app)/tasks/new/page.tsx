"use client";

import { useState, useEffect, useMemo, Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { canCreateTask } from "@/lib/permissions";
import { createTaskAction } from "@/actions/tasks";
import { listUserProjectsAction, getProjectMilestonesAction, getProjectBriefAction, getProjectByIdAction } from "@/actions/projects";
import { getTeamMembersAction } from "@/actions/users";

type TaskStatus = "todo" | "in_progress" | "in_review" | "done" | "blocked";
type TaskPriority = "low" | "medium" | "high" | "urgent";

interface Project {
  id: string;
  name: string;
}

interface Milestone {
  id: string;
  title: string;
  order: number;
}

interface ProjectDetails {
  id: string;
  name: string;
  projectManager: { id: string } | null;
  teamMembers: { id: string }[];
}

interface Assignee {
  id: string;
  name: string;
  role: string;
  jobTitle: string | null;
  weeklyCapacity: number;
  assignedHours: number;
  utilizationPercent: number;
}

interface TeamMemberCapacity {
  id: string;
  name: string;
  role: string;
  jobTitle: string | null;
  assignedHours: number;
  weeklyCapacity: number;
  utilizationPercent: number;
}
import Link from "next/link";

import {
  Breadcrumb,
  BreadcrumbList,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbSeparator,
  BreadcrumbPage,
} from "@/components/ui/breadcrumb";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/card";
import { Field, FieldGroup, FieldSet, FieldLabel, FieldDescription, FieldError } from "@/components/ui/field";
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
import {
  RadioGroup,
  RadioGroupItem,
} from "@/components/ui/radio-group";
import { Label } from "@/components/ui/label";
import { Alert, AlertTitle, AlertDescription } from "@/components/ui/alert";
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

const statuses: TaskStatus[] = ["todo", "in_progress", "in_review", "done", "blocked"];
const priorities: TaskPriority[] = ["low", "medium", "high", "urgent"];

function formatLabel(str: string): string {
  return str
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

function NewTaskForm() {
  const { user, isLoading } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();
  const preselectedProjectId = searchParams.get("projectId") || "";

  const [projectId, setProjectId] = useState(preselectedProjectId);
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
  const [confirmOverload, setConfirmOverload] = useState(false);
  const [addToProject, setAddToProject] = useState(false);

  const [projects, setProjects] = useState<Project[]>([]);
  const [projectMilestones, setProjectMilestones] = useState<Milestone[]>([]);
  const [projectBrief, setProjectBrief] = useState<{ status: string } | null>(null);
  const [projectDetails, setProjectDetails] = useState<ProjectDetails | null>(null);
  const [teamMembers, setTeamMembers] = useState<TeamMemberCapacity[]>([]);
  const [isLoadingProjects, setIsLoadingProjects] = useState(true);
  const [isLoadingProjectData, setIsLoadingProjectData] = useState(false);

  const tagAnchorRef = useComboboxAnchor();

  useEffect(() => {
    listUserProjectsAction().then((result) => {
      if (result.success && result.projects) {
        setProjects(result.projects);
      }
      setIsLoadingProjects(false);
    });
  }, []);

  useEffect(() => {
    getTeamMembersAction().then((result) => {
      if (result.success && result.members) {
        setTeamMembers(
          result.members.map((m) => ({
            id: m.id,
            name: m.name,
            role: m.role,
            jobTitle: m.jobTitle,
            assignedHours: m.assignedHours,
            weeklyCapacity: m.weeklyCapacity,
            utilizationPercent: m.utilizationPercent,
          }))
        );
      }
    });
  }, []);

  useEffect(() => {
    if (!projectId) {
      setProjectMilestones([]);
      setProjectBrief(null);
      setProjectDetails(null);
      return;
    }

    setIsLoadingProjectData(true);

    Promise.all([
      getProjectMilestonesAction(projectId),
      getProjectBriefAction(projectId),
      getProjectByIdAction(projectId),
    ]).then(([milestonesResult, briefResult, projectResult]) => {
      if (milestonesResult.success && milestonesResult.milestones) {
        setProjectMilestones(
          milestonesResult.milestones.map((m) => ({
            id: m.id,
            title: m.title,
            order: m.order,
          }))
        );
      }
      if (briefResult.success) {
        setProjectBrief(briefResult.brief ? { status: briefResult.brief.status } : null);
      }
      if (projectResult.success && projectResult.project) {
        setProjectDetails({
          id: projectResult.project.projectId,
          name: projectResult.project.name,
          projectManager: projectResult.project.projectManager,
          teamMembers: projectResult.project.teamMembers,
        });
      }
      setIsLoadingProjectData(false);
    });
  }, [projectId]);

  useEffect(() => {
    setMilestoneId("");
    setAssignedTo("");
  }, [projectId]);

  useEffect(() => {
    setConfirmOverload(false);
  }, [assignedTo, estimatedHours]);

  const briefApproved = projectBrief?.status === "approved";
  const briefBlocked = projectId && !briefApproved;

  const availableAssignees: Assignee[] = useMemo(() => {
    const assignees = teamMembers.map((m) => ({
      id: m.id,
      name: m.name,
      role: m.role,
      jobTitle: m.jobTitle,
      weeklyCapacity: m.weeklyCapacity,
      assignedHours: m.assignedHours,
      utilizationPercent: m.utilizationPercent,
    }));

    if (!projectId || !projectDetails) {
      return assignees;
    }

    const teamIds = new Set(projectDetails.teamMembers.map((t) => t.id));
    const pmId = projectDetails.projectManager?.id;

    return assignees.sort((a, b) => {
      const aInProject = teamIds.has(a.id) || a.id === pmId;
      const bInProject = teamIds.has(b.id) || b.id === pmId;
      if (aInProject && !bInProject) return -1;
      if (!aInProject && bInProject) return 1;
      return 0;
    });
  }, [projectId, projectDetails, teamMembers]);

  const selectedAssigneeCapacity = useMemo(() => {
    if (!assignedTo) return null;
    const member = teamMembers.find((m) => m.id === assignedTo);
    if (!member) return null;
    return {
      assignedHours: member.assignedHours,
      capacity: member.weeklyCapacity,
      utilizationPercent: member.utilizationPercent,
    };
  }, [assignedTo, teamMembers]);

  if (isLoading) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  if (!user) {
    router.push("/auth/signin");
    return null;
  }

  // Permission check: Only agency_owner, ops_admin, and project_manager can create tasks
  if (!canCreateTask(user.role)) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">You do not have permission to create tasks.</p>
      </div>
    );
  }

  const currentAssignedHours = selectedAssigneeCapacity?.assignedHours ?? 0;
  const assigneeCapacity = selectedAssigneeCapacity?.capacity ?? 0;
  const projectedHours = estimatedHours ? currentAssignedHours + Number(estimatedHours) : 0;
  const showCapacityWarning = assignedTo && estimatedHours && Number(estimatedHours) > 0 && projectedHours > assigneeCapacity;

  const assigneeInProjectTeam =
    projectDetails?.teamMembers.some((t) => t.id === assignedTo) || projectDetails?.projectManager?.id === assignedTo;

  function validate(): Record<string, string> {
    const errs: Record<string, string> = {};
    if (!projectId) errs.projectId = "Please select a project.";
    if (!milestoneId) errs.milestoneId = "Please select a milestone.";
    if (!title.trim()) errs.title = "Task title is required.";
    if (!assignedTo) errs.assignedTo = "Please assign this task.";
    if (!estimatedHours || Number(estimatedHours) <= 0) errs.estimatedHours = "Estimated hours must be positive.";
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

    const result = await createTaskAction({
      projectId,
      milestoneId,
      title: title.trim(),
      description: description.trim() || null,
      assignedTo,
      status,
      priority,
      estimatedHours: estimatedHours ? Number(estimatedHours) : null,
      dueDate: dueDate || null,
      tags,
      addToProject,
    });

    if (!result.success) {
      setSubmitError(result.error ?? "Failed to create task");
      setIsSubmitting(false);
      return;
    }

    if (projectId) {
      router.push(`/projects/${projectId}`);
    } else {
      router.push("/tasks");
    }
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
            <BreadcrumbPage>New Task</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      <div className="flex flex-col gap-6 lg:flex-row">
        <form onSubmit={handleSubmit} className="flex-1">
          <Card className="max-w-2xl">
          <CardHeader>
            <CardTitle className="text-xl">Create New Task</CardTitle>
            <CardDescription>
              Add a new task to a project. Fill in the details below.
            </CardDescription>
          </CardHeader>

          <CardContent>
            <FieldSet>
              <FieldGroup>
                {/* Project */}
                <Field>
                  <FieldLabel htmlFor="project">Project</FieldLabel>
                  <Select value={projectId} onValueChange={setProjectId}>
                    <SelectTrigger id="project">
                      <SelectValue placeholder="Select a project" />
                    </SelectTrigger>
                    <SelectContent>
                      {projects.map((p) => (
                        <SelectItem key={p.id} value={p.id}>
                          {p.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <FieldError errors={errors.projectId ? [{ message: errors.projectId }] : undefined} />
                  {projectId && !projectBrief && (
                    <Alert variant="destructive" className="mt-2">
                      <AlertTitle>No Brief Found</AlertTitle>
                      <AlertDescription>
                        No project brief exists for this project. Create and get the project brief approved first before creating tasks.
                      </AlertDescription>
                    </Alert>
                  )}
                  {projectId && projectBrief && !briefApproved && (
                    <Alert variant="destructive" className="mt-2">
                      <AlertTitle>Brief Not Approved</AlertTitle>
                      <AlertDescription>
                        Cannot create tasks for this project — the project brief has not been approved yet. Current brief status: {projectBrief.status.replace(/_/g, " ")}.
                      </AlertDescription>
                    </Alert>
                  )}
                </Field>

                {/* Milestone */}
                <Field>
                  <FieldLabel htmlFor="milestone">Milestone</FieldLabel>
                  <Select
                    value={milestoneId}
                    onValueChange={setMilestoneId}
                    disabled={!projectId}
                  >
                    <SelectTrigger id="milestone">
                      <SelectValue placeholder={projectId ? "Select a milestone" : "Select a project first"} />
                    </SelectTrigger>
                    <SelectContent>
                      {projectMilestones.map((m) => (
                        <SelectItem key={m.id} value={m.id}>
                          {m.title}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <FieldError errors={errors.milestoneId ? [{ message: errors.milestoneId }] : undefined} />
                </Field>

                <Separator />

                {/* Title */}
                <Field>
                  <FieldLabel htmlFor="title">Task Title</FieldLabel>
                  <Input
                    id="title"
                    placeholder="e.g. Wireframe Design"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                  />
                  <FieldError errors={errors.title ? [{ message: errors.title }] : undefined} />
                </Field>

                {/* Description */}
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

                {/* Assignee */}
                <Field>
                  <FieldLabel htmlFor="assignee">Assign To</FieldLabel>
                  <Select
                    value={assignedTo}
                    onValueChange={setAssignedTo}
                    disabled={!projectId}
                  >
                    <SelectTrigger id="assignee">
                      <SelectValue placeholder={projectId ? "Select a team member" : "Select a project first"} />
                    </SelectTrigger>
                    <SelectContent>
                      {availableAssignees.map((a) => {
                        const utilPct = a.utilizationPercent;
                        const isOverloaded = utilPct > 100;
                        const isNearCapacity = utilPct >= 80 && utilPct <= 100;
                        const capacityColor = isOverloaded
                          ? "text-destructive"
                          : isNearCapacity
                            ? "text-yellow-600 dark:text-yellow-500"
                            : "text-muted-foreground";
                        return (
                          <SelectItem key={a.id} value={a.id}>
                            <span className="flex flex-1 items-center justify-between gap-2">
                              <span>{a.name}</span>
                              <span className={`text-xs ${capacityColor}`}>
                                {a.assignedHours}h / {a.weeklyCapacity}h
                                {isOverloaded && <span className="ml-1 font-medium">(!)</span>}
                              </span>
                            </span>
                          </SelectItem>
                        );
                      })}
                    </SelectContent>
                  </Select>
                  <FieldError errors={errors.assignedTo ? [{ message: errors.assignedTo }] : undefined} />
                  {assignedTo && selectedAssigneeCapacity && (
                    <FieldDescription className="mt-1">
                      Capacity: {selectedAssigneeCapacity.assignedHours}h / {selectedAssigneeCapacity.capacity}h
                      {showCapacityWarning
                        ? ` — This would bring total to ${projectedHours}h, exceeding capacity by ${projectedHours - assigneeCapacity}h.`
                        : ` — ${selectedAssigneeCapacity.capacity - (estimatedHours ? selectedAssigneeCapacity.assignedHours + Number(estimatedHours) : selectedAssigneeCapacity.assignedHours)}h remaining.`
                      }
                    </FieldDescription>
                  )}
                  {showCapacityWarning && (
                    <label className="mt-1 flex items-center gap-2 text-sm">
                      <Checkbox
                        checked={confirmOverload}
                        onCheckedChange={(checked) => setConfirmOverload(!!checked)}
                      />
                      I acknowledge this will overload the team member
                    </label>
                  )}
                  {assignedTo && projectDetails && !assigneeInProjectTeam && (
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

                {/* Priority */}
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
                        <Label htmlFor={`priority-${p}`}>{formatLabel(p)}</Label>
                      </div>
                    ))}
                  </RadioGroup>
                </Field>

                {/* Status */}
                <Field>
                  <FieldLabel htmlFor="status">Status</FieldLabel>
                  <Select value={status} onValueChange={(v) => setStatus(v as TaskStatus)}>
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

                {/* Estimated Hours + Due Date */}
                <div className="flex gap-4">
                  <Field className="flex-1">
                    <FieldLabel htmlFor="estimatedHours">Estimated Hours</FieldLabel>
                    <Input
                      id="estimatedHours"
                      type="number"
                      min="0"
                      step="0.5"
                      placeholder="e.g. 16"
                      value={estimatedHours}
                      onChange={(e) => setEstimatedHours(e.target.value)}
                    />
                    <FieldError errors={errors.estimatedHours ? [{ message: errors.estimatedHours }] : undefined} />
                  </Field>
                  <Field className="flex-1">
                    <FieldLabel htmlFor="dueDate">Due Date</FieldLabel>
                    <Input
                      id="dueDate"
                      type="date"
                      value={dueDate}
                      onChange={(e) => setDueDate(e.target.value)}
                    />
                    <FieldError errors={errors.dueDate ? [{ message: errors.dueDate }] : undefined} />
                  </Field>
                </div>

                <Separator />

                {/* Tags */}
                <Field>
                  <FieldLabel>Tags</FieldLabel>
                  <FieldDescription>
                    Add tags to categorize the task. Type a tag and press Enter.
                  </FieldDescription>
                  <Combobox>
                    <ComboboxChips ref={tagAnchorRef}>
                      {tags.map((tag) => (
                        <ComboboxChip key={tag}>
                          {tag}
                        </ComboboxChip>
                      ))}
                      <ComboboxChipsInput
                        placeholder={tags.length === 0 ? "Type a tag and press Enter..." : "Add more tags..."}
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

          {submitError && (
            <div className="px-6 pb-2">
              <Alert variant="destructive">
                <AlertTitle>Error</AlertTitle>
                <AlertDescription>{submitError}</AlertDescription>
              </Alert>
            </div>
          )}

          <CardFooter className="flex justify-end gap-3">
            <Button
              type="button"
              variant="outline"
              onClick={() => router.push(projectId ? `/projects/${projectId}` : "/tasks")}
              disabled={isSubmitting}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isSubmitting || !!briefBlocked || !!(showCapacityWarning && !confirmOverload)}>
              {isSubmitting ? "Creating..." : "Create Task"}
            </Button>
          </CardFooter>
          </Card>
        </form>

        {/* Team Workload Sidebar */}
        {teamMembers.length > 0 && (
          <Card className="w-full lg:w-80 h-fit">
            <CardHeader>
              <CardTitle className="text-base">Team Workload</CardTitle>
              <CardDescription>All team member workloads</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {teamMembers.map((member) => {
                  const barColor = member.utilizationPercent > 100 ? "bg-red-500" : member.utilizationPercent >= 80 ? "bg-yellow-500" : "bg-green-500";
                  return (
                    <div key={member.id} className="space-y-1.5">
                      <div className="text-sm">
                        <span className="font-medium">{member.name}</span>
                        {member.jobTitle && (
                          <Badge variant="secondary" className="text-[10px] px-1.5 py-0 ml-1.5">
                            {member.jobTitle}
                          </Badge>
                        )}
                      </div>
                      <div className="h-2 w-full rounded-full bg-muted overflow-hidden">
                        <div className={`h-full rounded-full transition-all ${barColor}`} style={{ width: `${Math.min(member.utilizationPercent, 100)}%` }} />
                      </div>
                      <p className="text-xs text-muted-foreground tabular-nums">
                        {member.assignedHours}h / {member.weeklyCapacity}h ({member.utilizationPercent}%)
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

export default function NewTaskPage() {
  return (
    <Suspense fallback={<div className="flex flex-1 items-center justify-center"><p className="text-muted-foreground">Loading...</p></div>}>
      <NewTaskForm />
    </Suspense>
  );
}
