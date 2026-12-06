"use client";

import { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import {
  updateProjectAction,
  getProjectOverviewStatsAction,
  type UpdateProjectRequest,
} from "@/actions/projects";
import { listClientsAction, type Client } from "@/actions/clients";
import { listUsersAction } from "@/actions/users";
import Link from "next/link";

type ProjectStatus =
  | "planning"
  | "in_progress"
  | "review"
  | "on_hold"
  | "completed"
  | "cancelled";

type ProjectPriority = "low" | "medium" | "high" | "urgent";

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
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem,
} from "@/components/ui/select";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import {
  Badge,
} from "@/components/ui/badge";
import { XIcon } from "lucide-react";

const statuses: ProjectStatus[] = [
  "planning",
  "in_progress",
  "review",
  "on_hold",
  "completed",
  "cancelled",
];
const priorities: ProjectPriority[] = ["low", "medium", "high", "urgent"];
const currencies = ["INR", "USD", "EUR"];

function formatLabel(str: string): string {
  return str
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

interface EditUser {
  id: string;
  name: string;
  email: string;
  role: string;
  job_title: string | null;
}

export default function EditProjectPage() {
  const params = useParams();
  const { user, isLoading } = useAuth();
  const router = useRouter();
  const projectId = params.id as string;

  const [isFetching, setIsFetching] = useState(true);
  const [fetchError, setFetchError] = useState<string | null>(null);
  const [fetchStatus, setFetchStatus] = useState<number | null>(null);

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [clientId, setClientId] = useState("");
  const [projectManagerId, setProjectManagerId] = useState("");
  const [teamMemberIds, setTeamMemberIds] = useState<string[]>([]);
  const [status, setStatus] = useState<ProjectStatus>("planning");
  const [priority, setPriority] = useState<ProjectPriority>("medium");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [totalBudget, setTotalBudget] = useState("");
  const [currency, setCurrency] = useState("INR");
  const [tags, setTags] = useState<string[]>([]);
  const [tagInput, setTagInput] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [mounted, setMounted] = useState(false);
  const [clients, setClients] = useState<Client[]>([]);
  const [projectManagers, setProjectManagers] = useState<EditUser[]>([]);
  const [teamMembers, setTeamMembers] = useState<EditUser[]>([]);

  useEffect(() => {
    setMounted(true);
  }, []);

  // Fetch clients and users for dropdowns
  useEffect(() => {
    if (!user) return;
    listClientsAction().then((result) => {
      if (result.success && result.clients) {
        setClients(result.clients);
      }
    });
    listUsersAction({ role: "project_manager" }).then((result) => {
      if (result.success && result.items) {
        setProjectManagers(result.items as EditUser[]);
      }
    });
    listUsersAction({ role: "team_member" }).then((result) => {
      if (result.success && result.items) {
        setTeamMembers(result.items as EditUser[]);
      }
    });
  }, [user]);

  // Fetch project data from API
  useEffect(() => {
    if (!user) return;
    setIsFetching(true);
    getProjectOverviewStatsAction(projectId).then((result) => {
      if (result.success && result.data) {
        const p = result.data;
        setName(p.name);
        setDescription(p.description ?? "");
        setClientId(p.client?.id ?? "");
        setProjectManagerId(p.projectManager?.id ?? "");
        setTeamMemberIds(p.teamMembers.map((m) => m.id));
        setStatus(p.status as ProjectStatus);
        setPriority(p.priority as ProjectPriority);
        setStartDate(p.startDate ?? "");
        setEndDate(p.endDate ?? "");
        setTotalBudget(String(p.totalBudget ?? ""));
        setCurrency(p.currency ?? "INR");
        setTags([...p.tags]);
      } else {
        setFetchError(result.error ?? "Failed to load project");
      }
      setIsFetching(false);
    });
  }, [user, projectId]);

  if (isLoading || !mounted || isFetching) {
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

  if (fetchError) {
    const is404 = fetchStatus === 404;
    const is403 = fetchStatus === 403;
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-muted-foreground">
          {is404
            ? "Project not found."
            : is403
              ? "You don't have access to this project."
              : fetchError ?? "Project not found."}
        </p>
        <Button asChild variant="outline">
          <Link href="/projects">Back to Projects</Link>
        </Button>
      </div>
    );
  }

  const canEdit =
    user.role === "agency_owner" ||
    user.role === "ops_admin" ||
    user.role === "project_manager";

  if (!canEdit) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">
          You do not have permission to edit projects.
        </p>
      </div>
    );
  }

  function validate(): Record<string, string> {
    const errs: Record<string, string> = {};
    if (!name.trim()) errs.name = "Project name is required.";
    if (!clientId) errs.clientId = "Please select a client.";
    if (!projectManagerId)
      errs.projectManagerId = "Please select a project manager.";
    if (!startDate) errs.startDate = "Start date is required.";
    if (!endDate) errs.endDate = "End date is required.";
    if (startDate && endDate && endDate < startDate)
      errs.endDate = "End date must be after start date.";
    if (!totalBudget || Number(totalBudget) <= 0)
      errs.totalBudget = "Budget must be a positive number.";
    return errs;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const errs = validate();
    setErrors(errs);
    if (Object.keys(errs).length > 0) return;

    setIsSubmitting(true);
    setSubmitError(null);

    const data: UpdateProjectRequest = {
      name: name.trim(),
      description: description.trim(),
      clientId,
      projectManagerId,
      teamMemberIds,
      status,
      priority,
      startDate,
      endDate,
      totalBudget: Number(totalBudget),
      currency,
      tags,
    };

    const result = await updateProjectAction(projectId, data);

    if (!result.success) {
      setSubmitError(result.error ?? "Failed to update project");
      setIsSubmitting(false);
      return;
    }

    router.push(`/projects/${projectId}`);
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

  function toggleTeamMember(userId: string) {
    setTeamMemberIds((prev) =>
      prev.includes(userId)
        ? prev.filter((id) => id !== userId)
        : [...prev, userId]
    );
  }

  function getUserName(userId: string): string {
    return (
      projectManagers.find((u) => u.id === userId)?.name ??
      teamMembers.find((u) => u.id === userId)?.name ??
      userId
    );
  }

  return (
    <div className="flex flex-col gap-6 p-6">
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbLink asChild>
              <Link href="/projects">Projects</Link>
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbLink asChild>
              <Link href={`/projects/${projectId}`}>{name}</Link>
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage>Edit</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      <form onSubmit={handleSubmit}>
        <Card className="max-w-2xl">
          <CardHeader>
            <CardTitle className="text-xl">Edit Project</CardTitle>
            <CardDescription>
              Update the project details below.
            </CardDescription>
          </CardHeader>

          <CardContent>
            <FieldSet>
              <FieldGroup>
                {/* Project Name */}
                <Field>
                  <FieldLabel htmlFor="name">Project Name</FieldLabel>
                  <Input
                    id="name"
                    placeholder="e.g. NovaTech Dashboard Redesign"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                  />
                  <FieldError
                    errors={
                      errors.name ? [{ message: errors.name }] : undefined
                    }
                  />
                </Field>

                {/* Description */}
                <Field>
                  <FieldLabel htmlFor="description">Description</FieldLabel>
                  <Textarea
                    id="description"
                    placeholder="Briefly describe the project scope and objectives..."
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    rows={4}
                  />
                </Field>

                <Separator />

                {/* Client */}
                <Field>
                  <FieldLabel htmlFor="client">Client</FieldLabel>
                  <Select value={clientId} onValueChange={setClientId}>
                    <SelectTrigger id="client">
                      <SelectValue placeholder="Select a client" />
                    </SelectTrigger>
                    <SelectContent>
                      {clients.map((c) => (
                        <SelectItem key={c.id} value={c.id}>
                          {c.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <FieldError
                    errors={
                      errors.clientId
                        ? [{ message: errors.clientId }]
                        : undefined
                    }
                  />
                </Field>

                {/* Project Manager */}
                <Field>
                  <FieldLabel htmlFor="pm">Project Manager</FieldLabel>
                  <Select
                    value={projectManagerId}
                    onValueChange={setProjectManagerId}
                  >
                    <SelectTrigger id="pm">
                      <SelectValue placeholder="Select a project manager" />
                    </SelectTrigger>
                    <SelectContent>
                      {projectManagers.map((pm) => (
                        <SelectItem key={pm.id} value={pm.id}>
                          {pm.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <FieldError
                    errors={
                      errors.projectManagerId
                        ? [{ message: errors.projectManagerId }]
                        : undefined
                    }
                  />
                </Field>

                {/* Team Members */}
                <Field>
                  <FieldLabel>Team Members</FieldLabel>
                  <FieldDescription>
                    Select team members to assign to this project.
                  </FieldDescription>
                  {teamMemberIds.length > 0 && (
                    <div className="flex flex-wrap gap-1.5">
                      {teamMemberIds.map((id) => (
                        <Badge
                          key={id}
                          variant="secondary"
                          className="gap-1 pr-1"
                        >
                          {getUserName(id)}
                          <button
                            type="button"
                            onClick={() => toggleTeamMember(id)}
                            className="ml-0.5 rounded-sm opacity-50 hover:opacity-100"
                          >
                            <XIcon className="size-3" />
                          </button>
                        </Badge>
                      ))}
                    </div>
                  )}
                  <Select
                    value=""
                    onValueChange={(v) => toggleTeamMember(v)}
                  >
                    <SelectTrigger id="teamMembers">
                      <SelectValue placeholder="Add team members..." />
                    </SelectTrigger>
                    <SelectContent>
                      {teamMembers.map((m) => (
                        <SelectItem key={m.id} value={m.id}>
                          {m.name}
                          {teamMemberIds.includes(m.id) && " (selected)"}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </Field>

                <Separator />

                {/* Priority */}
                <Field>
                  <FieldLabel>Priority</FieldLabel>
                  <RadioGroup
                    value={priority}
                    onValueChange={(v) => setPriority(v as ProjectPriority)}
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

                {/* Status */}
                <Field>
                  <FieldLabel htmlFor="status">Status</FieldLabel>
                  <Select
                    value={status}
                    onValueChange={(v) => setStatus(v as ProjectStatus)}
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

                {/* Budget + Currency */}
                <div className="flex gap-4">
                  <Field className="flex-1">
                    <FieldLabel htmlFor="budget">Budget</FieldLabel>
                    <Input
                      id="budget"
                      type="number"
                      min="0"
                      step="1000"
                      placeholder="e.g. 3750000"
                      value={totalBudget}
                      onChange={(e) => setTotalBudget(e.target.value)}
                    />
                    <FieldError
                      errors={
                        errors.totalBudget
                          ? [{ message: errors.totalBudget }]
                          : undefined
                      }
                    />
                  </Field>
                  <Field className="w-32">
                    <FieldLabel htmlFor="currency">Currency</FieldLabel>
                    <Select value={currency} onValueChange={setCurrency}>
                      <SelectTrigger id="currency">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {currencies.map((c) => (
                          <SelectItem key={c} value={c}>
                            {c}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </Field>
                </div>

                {/* Dates */}
                <div className="flex gap-4">
                  <Field className="flex-1">
                    <FieldLabel htmlFor="startDate">Start Date</FieldLabel>
                    <Input
                      id="startDate"
                      type="date"
                      value={startDate}
                      onChange={(e) => setStartDate(e.target.value)}
                    />
                    <FieldError
                      errors={
                        errors.startDate
                          ? [{ message: errors.startDate }]
                          : undefined
                      }
                    />
                  </Field>
                  <Field className="flex-1">
                    <FieldLabel htmlFor="endDate">End Date</FieldLabel>
                    <Input
                      id="endDate"
                      type="date"
                      value={endDate}
                      onChange={(e) => setEndDate(e.target.value)}
                    />
                    <FieldError
                      errors={
                        errors.endDate
                          ? [{ message: errors.endDate }]
                          : undefined
                      }
                    />
                  </Field>
                </div>

                <Separator />

                {/* Tags */}
                <Field>
                  <FieldLabel>Tags</FieldLabel>
                  <FieldDescription>
                    Add tags to categorize the project. Type a tag and press
                    Enter.
                  </FieldDescription>
                  {tags.length > 0 && (
                    <div className="flex flex-wrap gap-1.5">
                      {tags.map((tag) => (
                        <Badge
                          key={tag}
                          variant="secondary"
                          className="gap-1 pr-1"
                        >
                          {tag}
                          <button
                            type="button"
                            onClick={() => removeTag(tag)}
                            className="ml-0.5 rounded-sm opacity-50 hover:opacity-100"
                          >
                            <XIcon className="size-3" />
                          </button>
                        </Badge>
                      ))}
                    </div>
                  )}
                  <Input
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
                </Field>

                {submitError && (
                  <p className="text-sm text-destructive">{submitError}</p>
                )}
              </FieldGroup>
            </FieldSet>
          </CardContent>

          <CardFooter className="flex justify-end gap-3">
            <Button
              type="button"
              variant="outline"
              onClick={() => router.push(`/projects/${projectId}`)}
              disabled={isSubmitting}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting ? "Saving..." : "Save Changes"}
            </Button>
          </CardFooter>
        </Card>
      </form>
    </div>
  );
}
