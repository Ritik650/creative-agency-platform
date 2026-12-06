"use client";

import { useState, useEffect, Suspense } from "react";
import { useParams, useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { canEditMilestone } from "@/lib/permissions";
import {
  getMilestoneDetailAction,
  updateMilestoneAction,
  type MilestoneDetail,
  type MilestoneStatus,
} from "@/actions/milestones";
import { listUserProjectsAction, type Project } from "@/actions/projects";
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
  FieldError,
} from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem,
} from "@/components/ui/select";

const statuses: MilestoneStatus[] = [
  "pending",
  "in_progress",
  "completed",
  "overdue",
];

function formatLabel(str: string): string {
  return str
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

function EditMilestoneForm() {
  const { user, isLoading: authLoading } = useAuth();
  const router = useRouter();
  const params = useParams();
  const milestoneId = params.id as string;

  const [milestone, setMilestone] = useState<MilestoneDetail | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [isLoadingData, setIsLoadingData] = useState(true);
  const [fetchError, setFetchError] = useState<string | null>(null);

  const [projectId, setProjectId] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [dueDate, setDueDate] = useState("");
  const [status, setStatus] = useState<MilestoneStatus>("pending");
  const [order, setOrder] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    async function fetchData() {
      setIsLoadingData(true);

      const [milestoneResult, projectsResult] = await Promise.all([
        getMilestoneDetailAction(milestoneId),
        listUserProjectsAction(),
      ]);

      if (milestoneResult.success && milestoneResult.milestone) {
        const m = milestoneResult.milestone;
        setMilestone(m);
        setProjectId(m.projectId);
        setTitle(m.title);
        setDescription(m.description);
        setDueDate(m.dueDate);
        setStatus(m.status);
        setOrder(String(m.order));
      } else {
        setFetchError(milestoneResult.error || "Failed to load milestone");
      }

      if (projectsResult.success && projectsResult.projects) {
        setProjects(projectsResult.projects);
      }

      setIsLoadingData(false);
    }
    fetchData();
  }, [milestoneId]);

  if (authLoading || isLoadingData) {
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

  if (!canEditMilestone(user.role)) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">You do not have permission to edit milestones.</p>
      </div>
    );
  }

  if (fetchError) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-destructive">{fetchError}</p>
        <Button asChild variant="outline">
          <Link href="/milestones">Back to Milestones</Link>
        </Button>
      </div>
    );
  }

  if (!milestone) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-muted-foreground">Milestone not found.</p>
        <Button asChild variant="outline">
          <Link href="/milestones">Back to Milestones</Link>
        </Button>
      </div>
    );
  }

  function validate(): Record<string, string> {
    const errs: Record<string, string> = {};
    if (!projectId) errs.projectId = "Please select a project.";
    if (!title.trim()) errs.title = "Milestone title is required.";
    if (!dueDate) errs.dueDate = "Due date is required.";
    if (!order || Number(order) < 1)
      errs.order = "Order must be a positive number.";
    return errs;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const errs = validate();
    setErrors(errs);
    if (Object.keys(errs).length > 0) return;

    setIsSubmitting(true);

    const result = await updateMilestoneAction(milestoneId, {
      projectId,
      title: title.trim(),
      description: description.trim() || undefined,
      dueDate,
      status,
      order: Number(order),
    });

    if (!result.success) {
      setErrors({ submit: result.error || "Failed to update milestone" });
      setIsSubmitting(false);
      return;
    }

    router.push(`/milestones/${milestoneId}`);
  }

  return (
    <div className="flex flex-col gap-6 p-6">
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbLink asChild>
              <Link href="/milestones">Milestones</Link>
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbLink asChild>
              <Link href={`/milestones/${milestoneId}`}>
                {milestone.title}
              </Link>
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
            <CardTitle className="text-xl">Edit Milestone</CardTitle>
            <CardDescription>
              Update the milestone details below.
            </CardDescription>
          </CardHeader>

          <CardContent>
            <FieldSet>
              <FieldGroup>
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
                  <FieldError
                    errors={
                      errors.projectId
                        ? [{ message: errors.projectId }]
                        : undefined
                    }
                  />
                </Field>

                <Field>
                  <FieldLabel htmlFor="title">Milestone Title</FieldLabel>
                  <Input
                    id="title"
                    placeholder="e.g. Design & Prototyping"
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
                    placeholder="Describe what this milestone covers..."
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    rows={4}
                  />
                </Field>

                <Field>
                  <FieldLabel htmlFor="status">Status</FieldLabel>
                  <Select
                    value={status}
                    onValueChange={(v) => setStatus(v as MilestoneStatus)}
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
                  <Field className="w-32">
                    <FieldLabel htmlFor="order">Order</FieldLabel>
                    <Input
                      id="order"
                      type="number"
                      min="1"
                      placeholder="1"
                      value={order}
                      onChange={(e) => setOrder(e.target.value)}
                    />
                    <FieldError
                      errors={
                        errors.order
                          ? [{ message: errors.order }]
                          : undefined
                      }
                    />
                  </Field>
                </div>

                {errors.submit && (
                  <div className="text-sm text-destructive">
                    {errors.submit}
                  </div>
                )}
              </FieldGroup>
            </FieldSet>
          </CardContent>

          <CardFooter className="flex justify-end gap-3">
            <Button
              type="button"
              variant="outline"
              onClick={() => router.push(`/milestones/${milestoneId}`)}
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

export default function EditMilestonePage() {
  return (
    <Suspense
      fallback={
        <div className="flex flex-1 items-center justify-center">
          <p className="text-muted-foreground">Loading...</p>
        </div>
      }
    >
      <EditMilestoneForm />
    </Suspense>
  );
}
