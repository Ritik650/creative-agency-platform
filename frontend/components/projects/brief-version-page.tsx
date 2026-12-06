"use client";

import { useEffect, useState, useMemo } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { formatLabel } from "@/lib/utils";
import { getProjectByIdAction, getProjectBriefAction } from "@/actions/projects";
import { submitBriefForApprovalAction, approveBriefAction, rejectBriefAction, requestRevisionAction } from "@/actions/briefs-approval";

// ─── Local Types ──────────────────────────────────────────────

interface BriefAttachment {
  id: string;
  name: string;
  type: "document" | "image" | "audio" | "video" | "file";
  source: "email" | "call" | "message" | "meeting" | "direct" | "other";
  url: string;
  uploadedBy: string;
  uploadedByName: string;
  uploadedAt: string;
  note: string;
}

interface BriefVersion {
  id: string;
  briefId: string;
  version: number;
  content: string;
  objectives: string;
  targetAudience: string;
  deliverables: string[];
  brandGuidelines: string;
  messaging: string;
  channels: string[];
  specialInstructions: string;
  timeline: string;
  budgetNotes: string;
  attachments: BriefAttachment[];
  updatedBy: string;
  updatedByName: string;
  updatedAt: string;
  changeNote: string;
}

interface Brief {
  id: string;
  projectId: string;
  currentVersion: number;
  status: string;
  submittedBy?: string;
  submittedByName?: string;
  submittedAt?: string;
  approvedBy?: string;
  approvedByName?: string;
  approvedAt?: string;
  approvalDeadline?: string;
  reviewDeadline?: string;
  createdAt: string;
  updatedAt: string;
  versions: BriefVersion[];
}

interface Project {
  id: string;
  name: string;
  clientId: string;
  projectManagerId: string;
}

interface User {
  id: string;
  name: string;
  email: string;
  role: string;
}

// ─── UI Components ────────────────────────────────────────────

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import {
  Lock,
  CheckCircle2,
  XCircle,
  RotateCcw,
  FileText,
  Image as ImageIcon,
  Music,
  Video,
  File,
  Mail,
  Phone,
  MessageSquare,
  Users,
  Handshake,
  Send,
  Clock,
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  History,
  GitBranch,
  Pencil,
} from "lucide-react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

// ─── Constants ────────────────────────────────────────────────

const statusColors: Record<string, string> = {
  draft: "bg-status-draft text-status-draft-foreground",
  pending_approval: "bg-status-pending text-status-pending-foreground",
  approved: "bg-status-completed text-status-completed-foreground",
  revision_requested: "bg-status-blocked text-status-blocked-foreground",
  rejected: "bg-status-cancelled text-status-cancelled-foreground",
};

const attachmentTypeIcons: Record<string, typeof FileText> = {
  document: FileText,
  image: ImageIcon,
  audio: Music,
  video: Video,
  file: File,
};

const attachmentSourceIcons: Record<string, typeof Mail> = {
  email: Mail,
  call: Phone,
  message: MessageSquare,
  meeting: Users,
  direct: Handshake,
  other: File,
};

const attachmentSourceLabels: Record<string, string> = {
  email: "Email",
  call: "Call",
  message: "Message",
  meeting: "Meeting",
  direct: "Direct Upload",
  other: "Other",
};

// ─── Helpers ──────────────────────────────────────────────────

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

function formatDateTime(dateStr: string) {
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

// ─── Sub-components ───────────────────────────────────────────

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="space-y-2">
      <h3 className="text-sm font-semibold">{title}</h3>
      <div className="text-sm text-muted-foreground">{children}</div>
    </div>
  );
}

function AttachmentCard({ attachment }: { attachment: BriefAttachment }) {
  const TypeIcon = attachmentTypeIcons[attachment.type] ?? File;
  const SourceIcon = attachmentSourceIcons[attachment.source] ?? File;

  return (
    <div className="flex items-start gap-3 rounded-lg border p-3 transition-colors hover:bg-muted/40">
      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-muted">
        <TypeIcon className="h-4 w-4 text-muted-foreground" />
      </div>
      <div className="min-w-0 flex-1">
        <p className="text-sm font-medium truncate">{attachment.name}</p>
        <p className="mt-0.5 text-xs text-muted-foreground line-clamp-2">
          {attachment.note}
        </p>
        <div className="mt-1.5 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
          <span className="inline-flex items-center gap-1">
            <SourceIcon className="h-3 w-3" />
            {attachmentSourceLabels[attachment.source] ?? attachment.source}
          </span>
          <span>•</span>
          <span>{attachment.uploadedByName || "Unknown"}</span>
          <span>•</span>
          <span>{formatDate(attachment.uploadedAt)}</span>
        </div>
      </div>
    </div>
  );
}

function AttachmentsSection({ attachments }: { attachments: BriefAttachment[] }) {
  const grouped = attachments.reduce(
    (acc, att) => {
      if (!acc[att.source]) acc[att.source] = [];
      acc[att.source].push(att);
      return acc;
    },
    {} as Record<string, BriefAttachment[]>
  );

  const sourceOrder = ["email", "call", "message", "meeting", "direct", "other"];
  const orderedSources = sourceOrder.filter((s) => grouped[s]);

  if (attachments.length === 0) {
    return <p className="text-sm text-muted-foreground">No attachments in this version.</p>;
  }

  return (
    <div className="space-y-4">
      {orderedSources.map((source) => {
        const SourceIcon = attachmentSourceIcons[source] ?? File;
        return (
          <div key={source} className="space-y-2">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
              <SourceIcon className="h-3.5 w-3.5" />
              {attachmentSourceLabels[source] ?? source}
              <span className="text-muted-foreground/60">({grouped[source].length})</span>
            </div>
            <div className="grid gap-2 sm:grid-cols-2">
              {grouped[source].map((att) => (
                <AttachmentCard key={att.id} attachment={att} />
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}

function VersionTimeline({
  brief,
  activeVersion,
  onSelectVersion,
}: {
  brief: Brief;
  activeVersion: number;
  onSelectVersion: (v: number) => void;
}) {
  const sorted = [...brief.versions].sort((a, b) => b.version - a.version);

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        <History className="h-4 w-4 text-muted-foreground" />
        <h3 className="text-sm font-semibold">Version Timeline</h3>
      </div>
      <div className="space-y-1">
        {sorted.map((ver) => {
          const isCurrent = ver.version === brief.currentVersion;
          const isViewing = ver.version === activeVersion;

          return (
            <button
              key={ver.version}
              onClick={() => onSelectVersion(ver.version)}
              className={`flex w-full items-start gap-3 rounded-lg border p-3 text-left transition-colors hover:bg-muted/40 ${
                isViewing ? "border-primary/40 bg-primary/5" : ""
              }`}
            >
              <Badge
                variant={isViewing ? "default" : "outline"}
                className="mt-0.5 shrink-0 text-[10px] font-mono"
              >
                v{ver.version}
              </Badge>
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <p className="text-sm font-medium">{ver.changeNote}</p>
                  {isCurrent && (
                    <Badge variant="secondary" className="shrink-0 text-[10px]">
                      Current
                    </Badge>
                  )}
                  {!isCurrent && brief.versions.length > 1 && (
                    <Badge
                      variant="outline"
                      className="shrink-0 text-[10px] text-muted-foreground"
                    >
                      Superseded
                    </Badge>
                  )}
                </div>
                <p className="mt-1 text-xs text-muted-foreground">
                  {ver.updatedByName || "Unknown"} &middot; {formatDateTime(ver.updatedAt)}
                </p>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}

function ApprovalTimeline({ brief }: { brief: Brief }) {
  if (!brief.submittedBy && !brief.approvedBy) return null;

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        <Clock className="h-4 w-4 text-muted-foreground" />
        <h3 className="text-sm font-semibold">Approval Timeline</h3>
      </div>
      <div className="relative ml-2 space-y-0 border-l-2 border-muted pl-6">
        {brief.createdAt && (
          <div className="relative pb-4">
            <div className="absolute -left-[31px] h-3 w-3 rounded-full border-2 border-muted bg-background" />
            <p className="text-sm font-medium">Brief created</p>
            <p className="text-xs text-muted-foreground">
              {formatDateTime(brief.createdAt)}
            </p>
          </div>
        )}
        {brief.submittedByName && brief.submittedAt && (
          <div className="relative pb-4">
            <div className="absolute -left-[31px] h-3 w-3 rounded-full border-2 border-primary bg-background" />
            <p className="text-sm font-medium">Submitted for approval</p>
            <p className="text-xs text-muted-foreground">
              {brief.submittedByName} &middot; {formatDateTime(brief.submittedAt)}
            </p>
          </div>
        )}
        {brief.approvalDeadline && (
          <div className="relative pb-4">
            <div className="absolute -left-[31px] h-3 w-3 rounded-full border-2 border-muted bg-background" />
            <p className="text-sm font-medium">Submit deadline</p>
            <p className="text-xs text-muted-foreground">
              {formatDate(brief.approvalDeadline)}
            </p>
          </div>
        )}
        {brief.reviewDeadline && (
          <div className="relative pb-4">
            <div className="absolute -left-[31px] h-3 w-3 rounded-full border-2 border-muted bg-background" />
            <p className="text-sm font-medium">Review deadline</p>
            <p className="text-xs text-muted-foreground">
              {formatDate(brief.reviewDeadline)}
            </p>
          </div>
        )}
        {brief.approvedByName && brief.approvedAt && (
          <div className="relative pb-4">
            <div
              className={`absolute -left-[31px] h-3 w-3 rounded-full border-2 bg-background ${
                brief.status === "approved"
                  ? "border-status-completed"
                  : brief.status === "rejected"
                  ? "border-status-cancelled"
                  : "border-primary"
              }`}
            />
            <p className="text-sm font-medium">
              {brief.status === "approved"
                ? "Approved"
                : brief.status === "rejected"
                ? "Rejected"
                : "Decision made"}
            </p>
            <p className="text-xs text-muted-foreground">
              {brief.approvedByName} &middot; {formatDateTime(brief.approvedAt)}
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

// ─── Main Component ───────────────────────────────────────────

export function BriefVersionPage() {
  const params = useParams();
  const router = useRouter();
  const searchParams = useSearchParams();
  const { user, isLoading } = useAuth();
  const [activeVersion, setActiveVersion] = useState<number | null>(null);
  const [approveOpen, setApproveOpen] = useState(false);
  const [rejectOpen, setRejectOpen] = useState(false);
  const [revisionOpen, setRevisionOpen] = useState(false);
  const [actionNote, setActionNote] = useState("");
  const [project, setProject] = useState<Project | null>(null);
  const [brief, setBrief] = useState<Brief | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isLoading && !user) {
      router.push("/auth/signin");
    }
  }, [user, isLoading, router]);

  const projectId = params.id as string;
  const briefId = params.briefId as string;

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
      if (briefResult.success && briefResult.brief) {
        // Cast the ApiBrief to Brief type
        setBrief(briefResult.brief as Brief);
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
      const versionParam = searchParams.get("version");
      const parsed = versionParam ? Number(versionParam) : NaN;
      const isValid = brief.versions.some((v) => v.version === parsed);
      setActiveVersion(isValid ? parsed : brief.currentVersion);
    }
  }, [brief, searchParams]);

  useEffect(() => {
    if (project && brief) {
      document.title = `Brief v${activeVersion ?? brief.currentVersion} — ${project.name} | Project Manager`;
    }
  }, [project, brief, activeVersion]);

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
          <Link href="/projects">
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Projects
          </Link>
        </Button>
      </div>
    );
  }

  if (!brief) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-muted-foreground">Brief not found for this project.</p>
        <Button asChild variant="outline">
          <Link href={`/projects/${projectId}`}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Project
          </Link>
        </Button>
      </div>
    );
  }

  const version = activeVersion
    ? brief.versions.find((v) => v.version === activeVersion)
    : brief.versions.find((v) => v.version === brief.currentVersion);

  if (!version) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-muted-foreground">Brief version not found.</p>
        <Button asChild variant="outline">
          <Link href={`/projects/${projectId}`}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Project
          </Link>
        </Button>
      </div>
    );
  }

  const isApproved = brief.status === "approved";
  const isSuperseded = activeVersion !== null && activeVersion !== brief.currentVersion;
  const isInternal = user.role === "project_manager" || user.role === "agency_owner" || user.role === "ops_admin";
  const canEdit = isInternal && !isApproved && !isSuperseded;
  const canSubmit = isInternal && (brief.status === "draft" || brief.status === "revision_requested") && !isSuperseded;
  const canActOnApproval = user.role === "client" && brief.status === "pending_approval" && !isSuperseded;

  async function handleSubmit() {
    const result = await submitBriefForApprovalAction(projectId, briefId);
    if (result.success && result.brief) {
      setBrief(result.brief as Brief);
    } else if (result.error) {
      alert(result.error);
    }
  }

  async function handleApprove() {
    const result = await approveBriefAction(projectId, briefId, actionNote);
    if (result.success && result.brief) {
      setBrief(result.brief as Brief);
    } else if (result.error) {
      alert(result.error);
    }
    setApproveOpen(false);
  }

  async function handleReject() {
    const result = await rejectBriefAction(projectId, briefId, actionNote);
    if (result.success && result.brief) {
      setBrief(result.brief as Brief);
    } else if (result.error) {
      alert(result.error);
    }
    setRejectOpen(false);
    setActionNote("");
  }

  async function handleRequestRevision() {
    const result = await requestRevisionAction(projectId, briefId, actionNote);
    if (result.success && result.brief) {
      setBrief(result.brief as Brief);
    } else if (result.error) {
      alert(result.error);
    }
    setRevisionOpen(false);
    setActionNote("");
  }

  return (
    <div className="flex flex-col gap-6 p-6">
      {/* Top nav */}
      <div className="flex flex-col gap-4">
        <Button asChild variant="ghost" size="sm" className="w-fit -ml-2">
          <Link href={`/projects/${projectId}`}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to {project.name}
          </Link>
        </Button>

        {/* Header */}
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-2">
            <div className="flex items-center gap-2 flex-wrap">
              <h1 className="text-2xl font-semibold">
                Project Brief
                <span className="ml-2 font-mono text-lg text-muted-foreground">
                  v{version.version}
                </span>
              </h1>
              <Badge variant="secondary" className={`text-[10px] ${statusColors[brief.status]}`}>
                {formatLabel(brief.status)}
              </Badge>
              {isApproved && (
                <span className="flex items-center gap-1 text-xs text-muted-foreground">
                  <Lock className="h-3 w-3" />
                  Locked
                </span>
              )}
              {isSuperseded && (
                <Badge
                  variant="outline"
                  className="text-[10px] border-amber-500/50 text-amber-600 bg-amber-50 dark:bg-amber-950/30"
                >
                  Superseded
                </Badge>
              )}
            </div>
            <div className="flex flex-wrap items-center gap-4 text-xs text-muted-foreground">
              <span className="flex items-center gap-1">
                <GitBranch className="h-3 w-3" />
                {brief.versions.length} version{brief.versions.length !== 1 && "s"}
              </span>
              {brief.approvalDeadline && (
                <span className="flex items-center gap-1">
                  <Clock className="h-3 w-3" />
                  Submit by: <span className="font-medium text-foreground">{formatDate(brief.approvalDeadline)}</span>
                </span>
              )}
              {brief.reviewDeadline && (
                <span className="flex items-center gap-1">
                  <Clock className="h-3 w-3" />
                  Approve by: <span className="font-medium text-foreground">{formatDate(brief.reviewDeadline)}</span>
                </span>
              )}
            </div>
          </div>
        </div>
      </div>

      <Separator />

      {/* Status Banners */}
      {isApproved && !isSuperseded && (
        <div className="flex items-start gap-3 rounded-lg border border-status-completed/30 bg-status-completed/10 p-4">
          <Lock className="mt-0.5 h-5 w-5 shrink-0 text-status-completed-foreground" />
          <div>
            <p className="text-sm font-medium">Brief is approved and locked.</p>
            <p className="mt-0.5 text-sm text-muted-foreground">
              All scope and tasks are based on this version. To make changes, a formal revision must be
              requested.
            </p>
          </div>
        </div>
      )}

      {isSuperseded && (
        <div className="flex items-start gap-3 rounded-lg border border-amber-500/30 bg-amber-50 dark:bg-amber-950/20 p-4">
          <History className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
          <div>
            <p className="text-sm font-medium">This version has been superseded.</p>
            <p className="mt-0.5 text-sm text-muted-foreground">
              Version {activeVersion} has been replaced by version {brief.currentVersion}. This is a
              historical record.
            </p>
            <Button
              variant="outline"
              size="sm"
              className="mt-2"
              onClick={() => setActiveVersion(brief.currentVersion)}
            >
              View Current Version (v{brief.currentVersion})
              <ArrowRight className="ml-2 h-3 w-3" />
            </Button>
          </div>
        </div>
      )}

      {brief.status === "pending_approval" && !isSuperseded && (
        <div className="flex items-start gap-3 rounded-lg border border-status-pending/30 bg-status-pending/10 p-4">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-status-pending-foreground" />
          <div>
            <p className="text-sm font-medium">Awaiting client approval.</p>
            <p className="mt-0.5 text-sm text-muted-foreground">
              This brief has been submitted and is waiting for the client to review and approve.
            </p>
          </div>
        </div>
      )}

      {brief.status === "revision_requested" && !isSuperseded && (
        <div className="flex items-start gap-3 rounded-lg border border-status-blocked/30 bg-status-blocked/10 p-4">
          <RotateCcw className="mt-0.5 h-5 w-5 shrink-0 text-status-blocked-foreground" />
          <div>
            <p className="text-sm font-medium">Revision requested.</p>
            <p className="mt-0.5 text-sm text-muted-foreground">
              The client has requested changes. Please update the brief and resubmit for approval.
            </p>
          </div>
        </div>
      )}

      {brief.status === "rejected" && !isSuperseded && (
        <div className="flex items-start gap-3 rounded-lg border border-status-cancelled/30 bg-status-cancelled/10 p-4">
          <XCircle className="mt-0.5 h-5 w-5 shrink-0 text-status-cancelled-foreground" />
          <div>
            <p className="text-sm font-medium">Brief was rejected.</p>
            <p className="mt-0.5 text-sm text-muted-foreground">
              The client has rejected this brief. Please revise and resubmit.
            </p>
          </div>
        </div>
      )}

      {brief.status === "draft" && !isSuperseded && (
        <div className="flex items-start gap-3 rounded-lg border border-status-draft/30 bg-status-draft/10 p-4">
          <FileText className="mt-0.5 h-5 w-5 shrink-0 text-status-draft-foreground" />
          <div>
            <p className="text-sm font-medium">Draft</p>
            <p className="mt-0.5 text-sm text-muted-foreground">
              This brief is still being prepared. It has not been submitted for client approval yet.
            </p>
          </div>
        </div>
      )}

      {/* Version info bar */}
      <div className="flex flex-wrap items-center gap-4 rounded-lg border bg-muted/30 p-3 text-sm">
        <div className="flex items-center gap-1.5">
          <span className="text-muted-foreground">Last updated by</span>
          <span className="font-medium">{version.updatedByName || "Unknown"}</span>
        </div>
        <span className="text-muted-foreground">&middot;</span>
        <div className="flex items-center gap-1.5">
          <span className="text-muted-foreground">on</span>
          <span className="font-medium">{formatDateTime(version.updatedAt)}</span>
        </div>
        <span className="text-muted-foreground">&middot;</span>
        <div className="flex items-center gap-1.5">
          <span className="text-muted-foreground">Change:</span>
          <span className="italic">{version.changeNote}</span>
        </div>
      </div>

      {/* Content: version selector + detail */}
      <Tabs
        value={String(activeVersion ?? brief.currentVersion)}
        onValueChange={(val) => setActiveVersion(Number(val))}
        className="flex flex-col gap-4"
      >
        <TabsList>
          {brief.versions
            .sort((a, b) => b.version - a.version)
            .map((v) => (
              <TabsTrigger key={v.version} value={String(v.version)} className="gap-1.5">
                v{v.version}
                {v.version === brief.currentVersion && (
                  <span className="text-[9px] text-muted-foreground">(current)</span>
                )}
                {v.version !== brief.currentVersion && (
                  <span className="text-[9px] text-muted-foreground/60">(superseded)</span>
                )}
              </TabsTrigger>
            ))}
        </TabsList>

        {brief.versions
          .sort((a, b) => b.version - a.version)
          .map((v) => {
            const vIsCurrent = v.version === brief.currentVersion;
            const vIsSuperseded = !vIsCurrent;

            return (
              <TabsContent key={v.version} value={String(v.version)} className="space-y-6">
                {/* Superseded notice on this tab */}
                {vIsSuperseded && (
                  <div className="rounded-lg border border-amber-500/30 bg-amber-50 dark:bg-amber-950/20 p-3 text-sm">
                    <span className="font-medium">Superseded</span> &mdash; This version has been
                    replaced by v{brief.currentVersion}. Content shown for historical reference.
                  </div>
                )}

                {/* Locked notice */}
                {isApproved && vIsCurrent && (
                  <div className="rounded-lg border border-status-completed/30 bg-status-completed/10 p-3 text-sm">
                    <Lock className="mr-1.5 inline h-3.5 w-3.5 text-status-completed-foreground" />
                    <span className="font-medium">Approved & Locked</span> &mdash; This is the
                    official approved brief. All scope, tasks, and deliverables are based on this version.
                  </div>
                )}

                {/* Content sections */}
                <div className="grid gap-6 md:grid-cols-2">
                  <Section title="Objectives">{v.objectives}</Section>
                  <Section title="Target Audience">{v.targetAudience}</Section>
                </div>

                <Section title="Deliverables">
                  <ul className="list-inside list-disc space-y-1">
                    {v.deliverables.map((d, i) => (
                      <li key={i} className="text-sm">
                        {d}
                      </li>
                    ))}
                  </ul>
                </Section>

                <div className="grid gap-6 md:grid-cols-2">
                  <Section title="Brand Guidelines">{v.brandGuidelines}</Section>
                  <Section title="Messaging">{v.messaging}</Section>
                </div>

                <Section title="Channels">
                  <div className="flex flex-wrap gap-2">
                    {v.channels.map((ch, i) => (
                      <Badge key={i} variant="secondary">
                        {ch}
                      </Badge>
                    ))}
                  </div>
                </Section>

                <Section title="Special Instructions">{v.specialInstructions}</Section>

                <div className="grid gap-6 md:grid-cols-2">
                  <Section title="Timeline Notes">{v.timeline}</Section>
                  <Section title="Budget Notes">{v.budgetNotes}</Section>
                </div>

                <Separator />

                {/* Attachments */}
                <div className="space-y-3">
                  <h3 className="text-sm font-semibold">Client Inputs & Attachments</h3>
                  <p className="text-xs text-muted-foreground">
                    Source of truth for all client-provided materials in this version.
                  </p>
                  <AttachmentsSection attachments={v.attachments} />
                </div>
              </TabsContent>
            );
          })}
      </Tabs>

      <Separator />

      {/* Approval Timeline */}
      <ApprovalTimeline brief={brief} />

      {/* Actions */}
      <div className="flex flex-wrap gap-2">
        {canSubmit && (
          <Button onClick={handleSubmit}>
            <Send className="mr-2 h-4 w-4" />
            Submit for Approval
          </Button>
        )}
        {canEdit && (
          <Button asChild variant="outline">
            <Link href={`/projects/${projectId}/brief/${briefId}/edit`}>
              <Pencil className="mr-2 h-4 w-4" />
              Edit Brief
            </Link>
          </Button>
        )}
        {canActOnApproval && (
          <>
            <Button onClick={() => setApproveOpen(true)}>
              <CheckCircle2 className="mr-2 h-4 w-4" />
              Approve
            </Button>
            <Button variant="outline" onClick={() => setRejectOpen(true)}>
              <XCircle className="mr-2 h-4 w-4" />
              Reject
            </Button>
            <Button variant="outline" onClick={() => setRevisionOpen(true)}>
              <RotateCcw className="mr-2 h-4 w-4" />
              Request Revision
            </Button>
          </>
        )}
      </div>

      {/* Approve Dialog */}
      <Dialog open={approveOpen} onOpenChange={setApproveOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Approve Brief</DialogTitle>
            <DialogDescription>
              Approve this brief as-is. The brief will be locked and used as the
              source of truth for all scope and deliverables.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-2">
            <label className="text-sm font-medium">Note (optional)</label>
            <Textarea
              placeholder="Add any comments about this approval..."
              value={actionNote}
              onChange={(e) => setActionNote(e.target.value)}
            />
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setApproveOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleApprove}>
              <CheckCircle2 className="mr-2 h-4 w-4" />
              Approve Brief
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Reject Dialog */}
      <Dialog open={rejectOpen} onOpenChange={setRejectOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Reject Brief</DialogTitle>
            <DialogDescription>
              Reject this brief entirely. The project manager will need to revise
              and resubmit a new version.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-2">
            <label className="text-sm font-medium">Reason for rejection *</label>
            <Textarea
              placeholder="Explain why this brief is being rejected..."
              value={actionNote}
              onChange={(e) => setActionNote(e.target.value)}
            />
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setRejectOpen(false)}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={handleReject}>
              <XCircle className="mr-2 h-4 w-4" />
              Reject Brief
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Request Revision Dialog */}
      <Dialog open={revisionOpen} onOpenChange={setRevisionOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Request Revision</DialogTitle>
            <DialogDescription>
              Request specific changes to this brief. The project manager will
              update and resubmit for approval.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-2">
            <label className="text-sm font-medium">Changes needed *</label>
            <Textarea
              placeholder="Describe what needs to be changed..."
              value={actionNote}
              onChange={(e) => setActionNote(e.target.value)}
              rows={4}
            />
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setRevisionOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleRequestRevision}>
              <RotateCcw className="mr-2 h-4 w-4" />
              Request Revision
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Separator />

      {/* Version Timeline Sidebar */}
      <VersionTimeline
        brief={brief}
        activeVersion={activeVersion ?? brief.currentVersion}
        onSelectVersion={(v) => setActiveVersion(v)}
      />
    </div>
  );
}