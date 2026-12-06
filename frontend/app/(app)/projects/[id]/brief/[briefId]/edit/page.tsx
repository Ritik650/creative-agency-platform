"use client";

import { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { formatLabel } from "@/lib/utils";
import Link from "next/link";
import { getProjectByIdAction, getProjectBriefAction, type ApiBrief, type ApiBriefVersion } from "@/actions/projects";
import { updateBriefAction } from "@/actions/briefs";

type Project = { id: string; name: string; clientId: string; projectManagerId: string };
type Brief = ApiBrief;
type BriefVersion = ApiBriefVersion;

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
import { Lock, ArrowLeft } from "lucide-react";

// ─── Helpers ──────────────────────────────────────────────────

function canEditBrief(role: string): boolean {
  return ["agency_owner", "ops_admin", "project_manager"].includes(role);
}

export default function EditBriefPage() {
  const params = useParams();
  const router = useRouter();
  const { user, isLoading } = useAuth();

  const projectId = params.id as string;
  const briefId = params.briefId as string;

  const [project, setProject] = useState<Project | null>(null);
  const [brief, setBrief] = useState<Brief | null>(null);
  const [loading, setLoading] = useState(true);

  const [content, setContent] = useState("");
  const [objectives, setObjectives] = useState("");
  const [targetAudience, setTargetAudience] = useState("");
  const [deliverables, setDeliverables] = useState("");
  const [brandGuidelines, setBrandGuidelines] = useState("");
  const [messaging, setMessaging] = useState("");
  const [channels, setChannels] = useState("");
  const [specialInstructions, setSpecialInstructions] = useState("");
  const [timeline, setTimeline] = useState("");
  const [budgetNotes, setBudgetNotes] = useState("");
  const [changeNote, setChangeNote] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    async function loadData() {
      setLoading(true);
      const [projectResult, briefResult] = await Promise.all([
        getProjectByIdAction(projectId),
        getProjectBriefAction(projectId),
      ]);
      if (projectResult.success && projectResult.project) {
        setProject({
          id: projectResult.project.projectId,
          name: projectResult.project.name,
          clientId: projectResult.project.client?.id ?? "",
          projectManagerId: projectResult.project.projectManager?.id ?? "",
        });
      } else {
        setProject(null);
      }
      if (briefResult.success) {
        setBrief(briefResult.brief ?? null);
      } else {
        setBrief(null);
      }
      setLoading(false);
    }
    if (projectId) {
      loadData();
    }
  }, [projectId]);

  useEffect(() => {
    if (brief) {
      const version = brief.versions.find(
        (v: BriefVersion) => v.version === brief.currentVersion
      );
      if (version) {
        setContent(version.content);
        setObjectives(version.objectives);
        setTargetAudience(version.targetAudience);
        setDeliverables(version.deliverables.join("\n"));
        setBrandGuidelines(version.brandGuidelines);
        setMessaging(version.messaging);
        setChannels(version.channels.join("\n"));
        setSpecialInstructions(version.specialInstructions);
        setTimeline(version.timeline);
        setBudgetNotes(version.budgetNotes);
        setChangeNote("");
      }
    }
  }, [brief]);

  useEffect(() => {
    if (project && brief) {
      document.title = `Edit Brief — ${project.name} | Project Manager`;
    }
  }, [project, brief]);

  if (isLoading || loading) {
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

  if (!project) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-muted-foreground">Project not found.</p>
        <Button asChild variant="outline">
          <Link href="/projects">Back to Projects</Link>
        </Button>
      </div>
    );
  }

  if (!brief) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-muted-foreground">Brief not found.</p>
        <Button asChild variant="outline">
          <Link href={`/projects/${projectId}`}>Back to Project</Link>
        </Button>
      </div>
    );
  }

  if (!canEditBrief(user.role)) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-muted-foreground">You do not have permission to edit briefs.</p>
        <Button asChild variant="outline">
          <Link href={`/projects/${projectId}/brief/${briefId}`}>Back to Brief</Link>
        </Button>
      </div>
    );
  }

  const isApproved = brief.status === "approved";

  if (isApproved) {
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
                <Link href={`/projects/${projectId}`}>{project.name}</Link>
              </BreadcrumbLink>
            </BreadcrumbItem>
            <BreadcrumbSeparator />
            <BreadcrumbItem>
              <BreadcrumbLink asChild>
                <Link href={`/projects/${projectId}/brief/${briefId}`}>
                  Brief
                </Link>
              </BreadcrumbLink>
            </BreadcrumbItem>
            <BreadcrumbSeparator />
            <BreadcrumbItem>
              <BreadcrumbPage>Edit</BreadcrumbPage>
            </BreadcrumbItem>
          </BreadcrumbList>
        </Breadcrumb>

        <div className="flex flex-1 flex-col items-center justify-center gap-4">
          <div className="flex items-start gap-3 rounded-lg border border-status-completed/30 bg-status-completed/10 p-6 max-w-lg">
            <Lock className="mt-0.5 h-5 w-5 shrink-0 text-status-completed-foreground" />
            <div>
              <p className="text-sm font-medium">Brief is approved and locked.</p>
              <p className="mt-1 text-sm text-muted-foreground">
                This brief has been approved and cannot be edited. All scope and
                tasks are based on this version. To make changes, a formal
                revision must be requested.
              </p>
            </div>
          </div>
          <Button asChild variant="outline">
            <Link href={`/projects/${projectId}/brief/${briefId}`}>
              <ArrowLeft className="mr-2 h-4 w-4" />
              Back to Brief
            </Link>
          </Button>
        </div>
      </div>
    );
  }

  function validate(): Record<string, string> {
    const errs: Record<string, string> = {};
    if (!content.trim()) errs.content = "Brief content is required.";
    if (!objectives.trim()) errs.objectives = "Objectives are required.";
    if (!targetAudience.trim())
      errs.targetAudience = "Target audience is required.";
    if (!changeNote.trim()) errs.changeNote = "A change note is required.";
    return errs;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const errs = validate();
    setErrors(errs);
    if (Object.keys(errs).length > 0) return;

    setIsSubmitting(true);

    const result = await updateBriefAction(projectId, briefId, {
      content: content.trim(),
      objectives: objectives.trim(),
      targetAudience: targetAudience.trim(),
      deliverables: deliverables
        .split("\n")
        .map((d) => d.trim())
        .filter(Boolean),
      brandGuidelines: brandGuidelines.trim(),
      messaging: messaging.trim(),
      channels: channels
        .split("\n")
        .map((c) => c.trim())
        .filter(Boolean),
      specialInstructions: specialInstructions.trim(),
      timeline: timeline.trim(),
      budgetNotes: budgetNotes.trim(),
      changeNote: changeNote.trim(),
    });

    setIsSubmitting(false);

    if (result.success) {
      router.push(`/projects/${projectId}/brief/${briefId}`);
    }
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
              <Link href={`/projects/${projectId}`}>{project.name}</Link>
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbLink asChild>
              <Link href={`/projects/${projectId}/brief/${briefId}`}>
                Brief
              </Link>
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage>Edit</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      {brief.status === "pending_approval" && (
        <div className="rounded-lg border border-status-pending/30 bg-status-pending/10 p-3 text-sm">
          <span className="font-medium">Note:</span> This brief is currently
          pending approval. Editing will keep it in pending_approval status.
        </div>
      )}

      {brief.status === "revision_requested" && (
        <div className="rounded-lg border border-status-blocked/30 bg-status-blocked/10 p-3 text-sm">
          <span className="font-medium">Revision requested:</span> Update the
          brief content and resubmit for approval.
        </div>
      )}

      <form onSubmit={handleSubmit}>
        <Card className="max-w-3xl">
          <CardHeader>
            <CardTitle className="text-xl">
              Edit Brief{" "}
              <span className="font-mono text-lg text-muted-foreground">
                v{brief.currentVersion}
              </span>
            </CardTitle>
            <CardDescription>
              Update the brief content for {project.name}.
            </CardDescription>
          </CardHeader>

          <CardContent>
            <FieldSet>
              <FieldGroup>
                {/* Content */}
                <Field>
                  <FieldLabel htmlFor="content">Brief Content</FieldLabel>
                  <Textarea
                    id="content"
                    placeholder="Overview of the brief..."
                    value={content}
                    onChange={(e) => setContent(e.target.value)}
                    rows={4}
                  />
                  <FieldError
                    errors={
                      errors.content
                        ? [{ message: errors.content }]
                        : undefined
                    }
                  />
                </Field>

                {/* Objectives */}
                <Field>
                  <FieldLabel htmlFor="objectives">Objectives</FieldLabel>
                  <Textarea
                    id="objectives"
                    placeholder="What are the main goals..."
                    value={objectives}
                    onChange={(e) => setObjectives(e.target.value)}
                    rows={3}
                  />
                  <FieldError
                    errors={
                      errors.objectives
                        ? [{ message: errors.objectives }]
                        : undefined
                    }
                  />
                </Field>

                {/* Target Audience */}
                <Field>
                  <FieldLabel htmlFor="targetAudience">
                    Target Audience
                  </FieldLabel>
                  <Textarea
                    id="targetAudience"
                    placeholder="Who is the target audience..."
                    value={targetAudience}
                    onChange={(e) => setTargetAudience(e.target.value)}
                    rows={3}
                  />
                  <FieldError
                    errors={
                      errors.targetAudience
                        ? [{ message: errors.targetAudience }]
                        : undefined
                    }
                  />
                </Field>

                {/* Deliverables */}
                <Field>
                  <FieldLabel htmlFor="deliverables">Deliverables</FieldLabel>
                  <FieldDescription>
                    One deliverable per line.
                  </FieldDescription>
                  <Textarea
                    id="deliverables"
                    placeholder={"UI/UX design system\nWireframes\nPrototype"}
                    value={deliverables}
                    onChange={(e) => setDeliverables(e.target.value)}
                    rows={4}
                  />
                </Field>

                <Separator />

                {/* Brand Guidelines */}
                <Field>
                  <FieldLabel htmlFor="brandGuidelines">
                    Brand Guidelines
                  </FieldLabel>
                  <Textarea
                    id="brandGuidelines"
                    placeholder="Brand colors, typography, style..."
                    value={brandGuidelines}
                    onChange={(e) => setBrandGuidelines(e.target.value)}
                    rows={3}
                  />
                </Field>

                {/* Messaging */}
                <Field>
                  <FieldLabel htmlFor="messaging">Messaging</FieldLabel>
                  <Textarea
                    id="messaging"
                    placeholder="Key messages and tone..."
                    value={messaging}
                    onChange={(e) => setMessaging(e.target.value)}
                    rows={3}
                  />
                </Field>

                {/* Channels */}
                <Field>
                  <FieldLabel htmlFor="channels">Channels</FieldLabel>
                  <FieldDescription>One channel per line.</FieldDescription>
                  <Textarea
                    id="channels"
                    placeholder={"Instagram\nYouTube\nEmail"}
                    value={channels}
                    onChange={(e) => setChannels(e.target.value)}
                    rows={3}
                  />
                </Field>

                <Separator />

                {/* Special Instructions */}
                <Field>
                  <FieldLabel htmlFor="specialInstructions">
                    Special Instructions
                  </FieldLabel>
                  <Textarea
                    id="specialInstructions"
                    placeholder="Any special requirements..."
                    value={specialInstructions}
                    onChange={(e) => setSpecialInstructions(e.target.value)}
                    rows={3}
                  />
                </Field>

                {/* Timeline */}
                <Field>
                  <FieldLabel htmlFor="timeline">Timeline</FieldLabel>
                  <Textarea
                    id="timeline"
                    placeholder="Timeline notes..."
                    value={timeline}
                    onChange={(e) => setTimeline(e.target.value)}
                    rows={3}
                  />
                </Field>

                {/* Budget Notes */}
                <Field>
                  <FieldLabel htmlFor="budgetNotes">Budget Notes</FieldLabel>
                  <Textarea
                    id="budgetNotes"
                    placeholder="Budget breakdown and notes..."
                    value={budgetNotes}
                    onChange={(e) => setBudgetNotes(e.target.value)}
                    rows={3}
                  />
                </Field>

                <Separator />

                {/* Change Note */}
                <Field>
                  <FieldLabel htmlFor="changeNote">Change Note</FieldLabel>
                  <FieldDescription>
                    Describe what changed in this version.
                  </FieldDescription>
                  <Input
                    id="changeNote"
                    placeholder="e.g. Updated deliverables and timeline..."
                    value={changeNote}
                    onChange={(e) => setChangeNote(e.target.value)}
                  />
                  <FieldError
                    errors={
                      errors.changeNote
                        ? [{ message: errors.changeNote }]
                        : undefined
                    }
                  />
                </Field>
              </FieldGroup>
            </FieldSet>
          </CardContent>

          <CardFooter className="flex justify-end gap-3">
            <Button
              type="button"
              variant="outline"
              onClick={() =>
                router.push(`/projects/${projectId}/brief/${briefId}`)
              }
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