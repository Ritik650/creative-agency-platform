"use client";

import { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import Link from "next/link";
import { getProjectByIdAction } from "@/actions/projects";
import { createBriefAction } from "@/actions/briefs";
import type { BriefDraftResult } from "@/actions/ai";
import { BriefAssistant } from "@/components/ai/brief-assistant";
import { labelList } from "@/components/ai/brief-labels";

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
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";

// ─── Local Types ──────────────────────────────────────────────

interface Project {
  id: string;
  name: string;
  clientId: string;
  projectManagerId: string;
}

// ─── Helpers ──────────────────────────────────────────────────

function canCreateBrief(role: string): boolean {
  return ["agency_owner", "ops_admin", "project_manager"].includes(role);
}

export default function NewBriefPage() {
  const params = useParams();
  const router = useRouter();
  const { user, isLoading } = useAuth();

  const projectId = params.id as string;

  const [project, setProject] = useState<Project | null>(null);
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
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState("");
  const [aiApplied, setAiApplied] = useState<BriefDraftResult | null>(null);

  useEffect(() => {
    async function loadData() {
      setLoading(true);
      const result = await getProjectByIdAction(projectId);
      if (result.success && result.project) {
        setProject({
          id: result.project.projectId,
          name: result.project.name,
          clientId: result.project.client?.id ?? "",
          projectManagerId: result.project.projectManager?.id ?? "",
        });
      } else {
        setProject(null);
      }
      setLoading(false);
    }
    if (projectId) {
      loadData();
    }
  }, [projectId]);

  useEffect(() => {
    if (!isLoading && !user) {
      router.push("/auth/signin");
    }
  }, [user, isLoading, router]);

  useEffect(() => {
    if (project) {
      document.title = `New Brief — ${project.name} | Project Manager`;
    }
  }, [project]);

  if (isLoading || loading || !user) {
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
          <Link href="/projects">Back to Projects</Link>
        </Button>
      </div>
    );
  }

  if (!canCreateBrief(user.role)) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-muted-foreground">You do not have permission to create briefs.</p>
        <Button asChild variant="outline">
          <Link href={`/projects/${projectId}`}>Back to Project</Link>
        </Button>
      </div>
    );
  }

  function applyDraft(result: BriefDraftResult) {
    const d = result.draft;
    setContent(d.content);
    setObjectives(d.objectives);
    setTargetAudience(d.target_audience);
    setDeliverables(d.deliverables.join("\n"));
    setBrandGuidelines(d.brand_guidelines);
    setMessaging(d.messaging);
    setChannels(d.channels.join("\n"));
    setSpecialInstructions(d.special_instructions);
    setTimeline(d.timeline);
    setBudgetNotes(d.budget_notes);
    setAiApplied(result);
    setErrors({});
  }

  function validate(): Record<string, string> {
    const errs: Record<string, string> = {};
    if (!content.trim()) errs.content = "Brief content is required.";
    if (!objectives.trim()) errs.objectives = "Objectives are required.";
    if (!targetAudience.trim()) errs.targetAudience = "Target audience is required.";
    return errs;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!user) return;
    const errs = validate();
    setErrors(errs);
    if (Object.keys(errs).length > 0) return;

    setIsSubmitting(true);

    const result = await createBriefAction(projectId, {
      content: content.trim(),
      objectives: objectives.trim(),
      targetAudience: targetAudience.trim(),
      deliverables: deliverables.split("\n").map((d) => d.trim()).filter(Boolean),
      brandGuidelines: brandGuidelines.trim(),
      messaging: messaging.trim(),
      channels: channels.split("\n").map((c) => c.trim()).filter(Boolean),
      specialInstructions: specialInstructions.trim(),
      timeline: timeline.trim(),
      budgetNotes: budgetNotes.trim(),
      changeNote: aiApplied ? "Initial brief created (drafted with AI assistant, reviewed)" : "Initial brief created",
    });

    setIsSubmitting(false);

    if (result.success && result.brief) {
      router.push(`/projects/${projectId}/brief/${result.brief.id}`);
    } else {
      setSubmitError(result.error ?? "Failed to create brief");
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
            <BreadcrumbPage>New Brief</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      <BriefAssistant projectId={projectId} onApply={applyDraft} />

      <form onSubmit={handleSubmit}>
        <Card className="max-w-3xl">
          <CardHeader>
            <CardTitle className="text-xl">Create Brief</CardTitle>
            <CardDescription>
              Start a new project brief for {project.name}. It will be saved as a draft.
            </CardDescription>
          </CardHeader>

          <CardContent>
            {aiApplied && (
              <Alert className="mb-6" data-testid="ai-applied-notice">
                <AlertTitle>Filled from the AI draft</AlertTitle>
                <AlertDescription>
                  Edit anything that is wrong before you create the brief.
                  {aiApplied.unverified_fields.length > 0 &&
                    ` Check especially: ${labelList(aiApplied.unverified_fields)}.`}
                </AlertDescription>
              </Alert>
            )}
            {submitError && (
              <Alert variant="destructive" className="mb-6">
                <AlertTitle>Could not create the brief</AlertTitle>
                <AlertDescription>{submitError}</AlertDescription>
              </Alert>
            )}
            <FieldSet>
              <FieldGroup>
                {/* Content */}
                <Field>
                  <FieldLabel htmlFor="content">Brief Content</FieldLabel>
                  <Textarea
                    id="content"
                    placeholder="Overview of the project brief..."
                    value={content}
                    onChange={(e) => setContent(e.target.value)}
                    rows={4}
                  />
                  <FieldError
                    errors={errors.content ? [{ message: errors.content }] : undefined}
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
                    errors={errors.objectives ? [{ message: errors.objectives }] : undefined}
                  />
                </Field>

                {/* Target Audience */}
                <Field>
                  <FieldLabel htmlFor="targetAudience">Target Audience</FieldLabel>
                  <Textarea
                    id="targetAudience"
                    placeholder="Who is the target audience..."
                    value={targetAudience}
                    onChange={(e) => setTargetAudience(e.target.value)}
                    rows={3}
                  />
                  <FieldError
                    errors={errors.targetAudience ? [{ message: errors.targetAudience }] : undefined}
                  />
                </Field>

                {/* Deliverables */}
                <Field>
                  <FieldLabel htmlFor="deliverables">Deliverables</FieldLabel>
                  <FieldDescription>One deliverable per line.</FieldDescription>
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
                  <FieldLabel htmlFor="brandGuidelines">Brand Guidelines</FieldLabel>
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
                  <FieldLabel htmlFor="specialInstructions">Special Instructions</FieldLabel>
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
              {isSubmitting ? "Creating..." : "Create Brief"}
            </Button>
          </CardFooter>
        </Card>
      </form>
    </div>
  );
}