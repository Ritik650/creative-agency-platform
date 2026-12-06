"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { listClientsAction, listProjectManagersAction, listTeamMembersAction, createProjectAction } from "@/actions/projects/create";
import type { Client, ProjectManager, TeamMember, ListClientsResult, ListProjectManagersResult, ListTeamMembersResult } from "@/actions/projects/create";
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
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/card";
import { Field, FieldGroup, FieldSet, FieldLabel, FieldDescription, FieldError } from "@/components/ui/field";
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
import {
  RadioGroup,
  RadioGroupItem,
} from "@/components/ui/radio-group";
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

const statuses: ProjectStatus[] = ["planning", "in_progress", "review", "on_hold", "completed", "cancelled"];
const priorities: ProjectPriority[] = ["low", "medium", "high", "urgent"];
const currencies = ["INR", "USD", "EUR"];

function formatLabel(str: string): string {
  return str
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

export default function NewProjectPage() {
  const { user, isLoading } = useAuth();
  const router = useRouter();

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
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [loading, setLoading] = useState(true);
  const [createError, setCreateError] = useState<string | null>(null);
  const [clientsData, setClientsData] = useState<ListClientsResult>({ success: false, clients: [], total: 0 });
  const [projectManagersData, setProjectManagersData] = useState<ListProjectManagersResult>({ success: false, projectManagers: [], total: 0 });
  const [teamMembersData, setTeamMembersData] = useState<ListTeamMembersResult>({ success: false, teamMembers: [], total: 0 });

  const teamAnchorRef = useComboboxAnchor();
  const tagAnchorRef = useComboboxAnchor();

  useEffect(() => {
    async function fetchData() {
      const [clientsResult, projectManagersResult, teamMembersResult] = await Promise.all([
        listClientsAction(),
        listProjectManagersAction(),
        listTeamMembersAction()
      ]);

      if (clientsResult.success && projectManagersResult.success && teamMembersResult.success) {
        setClientsData(clientsResult);
        setProjectManagersData(projectManagersResult);
        setTeamMembersData(teamMembersResult);
      }
      setLoading(false);
    }

    fetchData();
  }, []);

  function getUserName(userId: string): string {
    return teamMembersData.teamMembers?.find((u) => u.id === userId)?.name ?? userId;
  }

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

  const canCreate = user.role === "agency_owner" || user.role === "ops_admin" || user.role === "project_manager";

  if (!canCreate) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">You do not have permission to create projects.</p>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  if (!clientsData.success || !projectManagersData.success || !teamMembersData.success) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Failed to load data. Please try again.</p>
      </div>
    );
  }

  function validate(): Record<string, string> {
    const errs: Record<string, string> = {};
    if (!name.trim()) errs.name = "Project name is required.";
    if (!clientId) errs.clientId = "Please select a client.";
    if (!projectManagerId) errs.projectManagerId = "Please select a project manager.";
    if (!startDate) errs.startDate = "Start date is required.";
    if (!endDate) errs.endDate = "End date is required.";
    if (startDate && endDate && endDate < startDate) errs.endDate = "End date must be after start date.";
    if (!totalBudget || Number(totalBudget) <= 0) errs.totalBudget = "Budget must be a positive number.";
    return errs;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const errs = validate();
    setErrors(errs);
    if (Object.keys(errs).length > 0) return;

    setIsSubmitting(true);

    const result = await createProjectAction({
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
    });

    if (result.success) {
      // Simulate a brief delay then navigate
      await new Promise((r) => setTimeout(r, 300));
      router.push(`/projects/${result.project?.id}`);
    } else {
      setCreateError(result.error || "Failed to create project");
      setIsSubmitting(false);
      return;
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

  function toggleTeamMember(userId: string) {
    setTeamMemberIds((prev) =>
      prev.includes(userId) ? prev.filter((id) => id !== userId) : [...prev, userId]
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
            <BreadcrumbPage>New Project</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      <form onSubmit={handleSubmit}>
        <Card className="max-w-2xl">
          <CardHeader>
            <CardTitle className="text-xl">Create New Project</CardTitle>
            <CardDescription>
              Fill in the details below to set up a new project.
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
                  <FieldError errors={errors.name ? [{ message: errors.name }] : undefined} />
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
                      {clientsData.clients?.map((c) => (
                        <SelectItem key={c.id} value={c.id}>
                          {c.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <FieldError errors={errors.clientId ? [{ message: errors.clientId }] : undefined} />
                </Field>

                {/* Project Manager */}
                <Field>
                  <FieldLabel htmlFor="pm">Project Manager</FieldLabel>
                  <Select value={projectManagerId} onValueChange={setProjectManagerId}>
                    <SelectTrigger id="pm">
                      <SelectValue placeholder="Select a project manager" />
                    </SelectTrigger>
                    <SelectContent>
                      {projectManagersData.projectManagers?.map((pm) => (
                        <SelectItem key={pm.id} value={pm.id}>
                          {pm.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <FieldError errors={errors.projectManagerId ? [{ message: errors.projectManagerId }] : undefined} />
                </Field>

                {/* Team Members */}
                <Field>
                  <FieldLabel>Team Members</FieldLabel>
                  <FieldDescription>Select team members to assign to this project.</FieldDescription>
                  <Combobox>
                    <ComboboxChips ref={teamAnchorRef}>
                      {teamMemberIds.map((id) => (
                        <ComboboxChip key={id}>
                          {getUserName(id)}
                        </ComboboxChip>
                      ))}
                      <ComboboxChipsInput
                        placeholder={teamMemberIds.length === 0 ? "Search team members..." : ""}
                      />
                    </ComboboxChips>
                    <ComboboxContent anchor={teamAnchorRef}>
                      <ComboboxInput placeholder="Search team members..." />
                      <ComboboxList>
                        <ComboboxEmpty>No team members found.</ComboboxEmpty>
                        {teamMembersData.teamMembers?.map((m) => (
                          <ComboboxItem
                            key={m.id}
                            value={m.id}
                            onClick={() => toggleTeamMember(m.id)}
                          >
                            {m.name}
                            {teamMemberIds.includes(m.id) && " (selected)"}
                          </ComboboxItem>
                        ))}
                      </ComboboxList>
                    </ComboboxContent>
                  </Combobox>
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
                        <Label htmlFor={`priority-${p}`}>{formatLabel(p)}</Label>
                      </div>
                    ))}
                  </RadioGroup>
                </Field>

                {/* Status */}
                <Field>
                  <FieldLabel htmlFor="status">Status</FieldLabel>
                  <Select value={status} onValueChange={(v) => setStatus(v as ProjectStatus)}>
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
                    <FieldError errors={errors.totalBudget ? [{ message: errors.totalBudget }] : undefined} />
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
                    <FieldError errors={errors.startDate ? [{ message: errors.startDate }] : undefined} />
                  </Field>
                  <Field className="flex-1">
                    <FieldLabel htmlFor="endDate">End Date</FieldLabel>
                    <Input
                      id="endDate"
                      type="date"
                      value={endDate}
                      onChange={(e) => setEndDate(e.target.value)}
                    />
                    <FieldError errors={errors.endDate ? [{ message: errors.endDate }] : undefined} />
                  </Field>
                </div>

                <Separator />

                {/* Tags */}
                <Field>
                  <FieldLabel>Tags</FieldLabel>
                  <FieldDescription>
                    Add tags to categorize the project. Type a tag and press Enter.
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
                            Add &ldquo;{tagInput.trim().toLowerCase()}&rdquo;
                          </ComboboxItem>
                        )}
                      </ComboboxList>
                    </ComboboxContent>
                  </Combobox>
                </Field>
              </FieldGroup>
            </FieldSet>
          </CardContent>

          {createError && (
            <div className="mb-4 p-4 border border-red-500 bg-red-50 text-red-900 rounded">
              {createError}
            </div>
          )}

          <CardFooter className="flex justify-end gap-3">
            <Button
              type="button"
              variant="outline"
              onClick={() => router.push("/projects")}
              disabled={isSubmitting}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting ? "Creating..." : "Create Project"}
            </Button>
          </CardFooter>
        </Card>
      </form>
    </div>
  );
}
