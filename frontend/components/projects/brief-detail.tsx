"use client";

import { useState, useEffect } from "react";
import { ActivityTimeline } from "@/components/activity-timeline";
import type { ApiActivityLogEntry } from "@/actions/projects";
import { getProjectActivityAction } from "@/actions/projects";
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
import { useAuth } from "@/lib/auth";
import { formatLabel } from "@/lib/utils";
import Link from "next/link";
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
  Pencil,
} from "lucide-react";

export type BriefStatus =
  | "draft"
  | "pending_approval"
  | "approved"
  | "revision_requested"
  | "rejected";

export type BriefAttachmentSource = "email" | "call" | "message" | "meeting" | "direct" | "other";
export type BriefAttachmentType = "document" | "image" | "audio" | "video" | "file";

export interface BriefAttachment {
  id: string;
  name: string;
  type: BriefAttachmentType;
  source: BriefAttachmentSource;
  url: string;
  uploadedBy: string;
  uploadedByName?: string;
  uploadedAt: string;
  note: string;
}

export interface BriefVersion {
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
  updatedByName?: string;
  updatedAt: string;
  changeNote: string;
}

export interface Brief {
  id: string;
  projectId: string;
  currentVersion: number;
  versions: BriefVersion[];
  status: BriefStatus;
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
}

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

function Section({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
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
          <span>{attachment.uploadedByName ?? "Unknown"}</span>
          <span>•</span>
          <span>{formatDate(attachment.uploadedAt)}</span>
        </div>
      </div>
    </div>
  );
}

function ApprovalInfo({ brief }: { brief: Brief }) {
  const submitterName = brief.submittedByName;
  const approverName = brief.approvedByName;

  if (!submitterName && !approverName) return null;

  return (
    <div className="grid gap-4 sm:grid-cols-2">
      {submitterName && brief.submittedAt && (
        <div className="rounded-lg border p-3 space-y-1">
          <div className="flex items-center gap-1.5 text-xs font-medium">
            <Send className="h-3.5 w-3.5 text-muted-foreground" />
            Submitted for Approval
          </div>
          <p className="text-sm font-medium">{submitterName}</p>
          <p className="text-xs text-muted-foreground">
            {formatDateTime(brief.submittedAt)}
          </p>
        </div>
      )}
      {approverName && brief.approvedAt && (
        <div className="rounded-lg border p-3 space-y-1">
          <div className="flex items-center gap-1.5 text-xs font-medium">
            <CheckCircle2 className="h-3.5 w-3.5 text-status-completed-foreground" />
            {brief.status === "approved" ? "Approved" : "Decision Made"}
          </div>
          <p className="text-sm font-medium">{approverName}</p>
          <p className="text-xs text-muted-foreground">
            {formatDateTime(brief.approvedAt)}
          </p>
        </div>
      )}
    </div>
  );
}

function DeadlineInfo({ brief }: { brief: Brief }) {
  if (!brief.approvalDeadline && !brief.reviewDeadline) return null;

  return (
    <div className="flex flex-wrap gap-4 text-xs text-muted-foreground">
      {brief.approvalDeadline && (
        <div className="flex items-center gap-1">
          <Clock className="h-3.5 w-3.5" />
          Submit by: <span className="font-medium text-foreground">{formatDate(brief.approvalDeadline)}</span>
        </div>
      )}
      {brief.reviewDeadline && (
        <div className="flex items-center gap-1">
          <Clock className="h-3.5 w-3.5" />
          Approve by: <span className="font-medium text-foreground">{formatDate(brief.reviewDeadline)}</span>
        </div>
      )}
    </div>
  );
}

function VersionHistory({ brief }: { brief: Brief }) {
  if (brief.versions.length <= 1) return null;

  return (
    <div className="space-y-3">
      <h3 className="text-sm font-semibold">Version History</h3>
      <div className="space-y-2">
        {[...brief.versions]
          .sort((a, b) => b.version - a.version)
          .map((ver) => {
            const updaterName = ver.updatedByName;
            const isCurrent = ver.version === brief.currentVersion;
            return (
              <Link
                key={ver.version}
                href={`/projects/${brief.projectId}/brief/${brief.id}?version=${ver.version}`}
                className={`flex items-start gap-3 rounded-lg border p-3 transition-colors hover:bg-muted/40 ${
                  isCurrent ? "bg-muted/50" : ""
                }`}
              >
                <Badge
                  variant="outline"
                  className="mt-0.5 shrink-0 text-[10px] font-mono"
                >
                  v{ver.version}
                </Badge>
                <div className="min-w-0 flex-1">
                  <p className="text-sm">{ver.changeNote}</p>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {updaterName ?? "Unknown"} • {formatDateTime(ver.updatedAt)}
                  </p>
                </div>
                {isCurrent && (
                  <Badge variant="secondary" className="shrink-0 text-[10px]">
                    Current
                  </Badge>
                )}
                {!isCurrent && (
                  <Badge variant="outline" className="shrink-0 text-[10px] text-muted-foreground">
                    Superseded
                  </Badge>
                )}
              </Link>
            );
          })}
      </div>
    </div>
  );
}

function AttachmentsSection({
  attachments,
}: {
  attachments: BriefAttachment[];
}) {
  const grouped = attachments.reduce(
    (acc, att) => {
      if (!acc[att.source]) acc[att.source] = [];
      acc[att.source].push(att);
      return acc;
    },
    {} as Record<string, BriefAttachment[]>
  );

  const sourceOrder = [
    "email",
    "call",
    "message",
    "meeting",
    "direct",
    "other",
  ];
  const orderedSources = sourceOrder.filter((s) => grouped[s]);

  if (attachments.length === 0) {
    return (
      <p className="text-sm text-muted-foreground">
        No attachments in this version.
      </p>
    );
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
              <span className="text-muted-foreground/60">
                ({grouped[source].length})
              </span>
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

export function BriefDetail({ brief: initialBrief }: { brief: Brief }) {
  const { user } = useAuth();
  const [brief, setBrief] = useState<Brief>(initialBrief);
  const [apiActivities, setApiActivities] = useState<ApiActivityLogEntry[]>([]);

  const latestVersion = brief.versions.find(
    (v) => v.version === brief.currentVersion
  );
  const isApproved = brief.status === "approved";
  const isInternal = user?.role === "project_manager" || user?.role === "agency_owner" || user?.role === "ops_admin";
  const canEdit = isInternal && !isApproved;
  const canSubmit = isInternal && (brief.status === "draft" || brief.status === "revision_requested");
  const canActOnApproval = user?.role === "client" && brief.status === "pending_approval";

  // Fetch activity log from API
  useEffect(() => {
    async function fetchActivity() {
      const result = await getProjectActivityAction(brief.projectId);
      if (result.success && result.activities) {
        setApiActivities(result.activities);
      }
    }
    fetchActivity();
  }, [brief.projectId]);

  // Note: Brief action handlers (submit, approve, reject, request revision)
  // should be implemented as API server actions when the backend endpoints are available.
  // For now, these are placeholders that would need to be wired to POST/PUT endpoints.
  function handleSubmit() {
    // TODO: Call API endpoint to submit brief for approval
    console.log("Submit brief for approval - API not yet implemented");
  }

  function handleApprove() {
    // TODO: Call API endpoint to approve brief
    console.log("Approve brief - API not yet implemented");
  }

  function handleReject() {
    // TODO: Call API endpoint to reject brief
    console.log("Reject brief - API not yet implemented");
  }

  function handleRequestRevision() {
    // TODO: Call API endpoint to request revision
    console.log("Request revision - API not yet implemented");
  }

  const [approveOpen, setApproveOpen] = useState(false);
  const [rejectOpen, setRejectOpen] = useState(false);
  const [revisionOpen, setRevisionOpen] = useState(false);
  const [actionNote, setActionNote] = useState("");

  if (!latestVersion) {
    return (
      <p className="text-sm text-muted-foreground">
        No brief version found.
      </p>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <h2 className="text-lg font-semibold">Project Brief</h2>
            <Badge
              variant="secondary"
              className={`text-[10px] ${statusColors[brief.status]}`}
            >
              {formatLabel(brief.status)}
            </Badge>
            <Badge variant="outline" className="text-[10px] font-mono">
              v{latestVersion.version}
            </Badge>
            {isApproved && (
              <span className="flex items-center gap-1 text-xs text-muted-foreground">
                <Lock className="h-3 w-3" />
                Locked
              </span>
            )}
          </div>
          <DeadlineInfo brief={brief} />
        </div>
      </div>

      {/* Lock Banner */}
      {isApproved && (
        <div className="flex items-start gap-3 rounded-lg border border-status-completed/30 bg-status-completed/10 p-4">
          <Lock className="mt-0.5 h-5 w-5 shrink-0 text-status-completed-foreground" />
          <div>
            <p className="text-sm font-medium">
              Brief is approved and locked.
            </p>
            <p className="mt-0.5 text-sm text-muted-foreground">
              All scope and tasks are based on this version. To make changes, a
              formal revision must be requested.
            </p>
          </div>
        </div>
      )}

      {/* Revision Requested Banner */}
      {brief.status === "revision_requested" && (
        <div className="flex items-start gap-3 rounded-lg border border-status-blocked/30 bg-status-blocked/10 p-4">
          <RotateCcw className="mt-0.5 h-5 w-5 shrink-0 text-status-blocked-foreground" />
          <div>
            <p className="text-sm font-medium">Revision requested.</p>
            <p className="mt-0.5 text-sm text-muted-foreground">
              The client has requested changes. Please update the brief and
              resubmit for approval.
            </p>
          </div>
        </div>
      )}

      {/* Rejected Banner */}
      {brief.status === "rejected" && (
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

      {/* Pending Approval Banner */}
      {brief.status === "pending_approval" && (
        <div className="flex items-start gap-3 rounded-lg border border-status-pending/30 bg-status-pending/10 p-4">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-status-pending-foreground" />
          <div>
            <p className="text-sm font-medium">Awaiting client approval.</p>
            <p className="mt-0.5 text-sm text-muted-foreground">
              This brief has been submitted and is waiting for the client to
              review and approve.
            </p>
          </div>
        </div>
      )}

      {/* Content Sections */}
      <div className="grid gap-6 md:grid-cols-2">
        <Section title="Objectives">{latestVersion.objectives}</Section>
        <Section title="Target Audience">
          {latestVersion.targetAudience}
        </Section>
      </div>

      <Section title="Deliverables">
        <ul className="list-inside list-disc space-y-1">
          {latestVersion.deliverables.map((d, i) => (
            <li key={i} className="text-sm">
              {d}
            </li>
          ))}
        </ul>
      </Section>

      <div className="grid gap-6 md:grid-cols-2">
        <Section title="Brand Guidelines">
          {latestVersion.brandGuidelines}
        </Section>
        <Section title="Messaging">{latestVersion.messaging}</Section>
      </div>

      <Section title="Channels">
        <div className="flex flex-wrap gap-2">
          {latestVersion.channels.map((ch, i) => (
            <Badge key={i} variant="secondary">
              {ch}
            </Badge>
          ))}
        </div>
      </Section>

      <Section title="Special Instructions">
        {latestVersion.specialInstructions}
      </Section>

      <div className="grid gap-6 md:grid-cols-2">
        <Section title="Timeline Notes">{latestVersion.timeline}</Section>
        <Section title="Budget Notes">{latestVersion.budgetNotes}</Section>
      </div>

      <Separator />

      {/* Attachments */}
      <div className="space-y-3">
        <h3 className="text-sm font-semibold">Client Inputs &amp; Attachments</h3>
        <p className="text-xs text-muted-foreground">
          Source of truth for all client-provided materials.
        </p>
        <AttachmentsSection attachments={latestVersion.attachments} />
      </div>

      <Separator />

      {/* Approval Info */}
      <ApprovalInfo brief={brief} />

      {/* Conditional Actions */}
      <div className="flex flex-wrap gap-2">
        {canSubmit && (
          <Button onClick={handleSubmit}>
            <Send className="mr-2 h-4 w-4" />
            Submit for Approval
          </Button>
        )}
        {canEdit && (
          <Button asChild variant="outline">
            <Link href={`/projects/${brief.projectId}/brief/${brief.id}/edit`}>
              <Pencil className="mr-2 h-4 w-4" />
              Edit Brief
            </Link>
          </Button>
        )}
        {canActOnApproval && (
          <>
            <Button onClick={handleApprove}>
              <CheckCircle2 className="mr-2 h-4 w-4" />
              Approve
            </Button>
            <Button variant="outline" onClick={handleReject}>
              <XCircle className="mr-2 h-4 w-4" />
              Reject
            </Button>
            <Button variant="outline" onClick={handleRequestRevision}>
              <RotateCcw className="mr-2 h-4 w-4" />
              Request Revision
            </Button>
          </>
        )}
      </div>

      {/* Version History */}
      <Separator />
      <VersionHistory brief={brief} />

      {/* Activity Log */}
      {(() => {
        const briefActivityTypes: ApiActivityLogEntry["type"][] = [
          "project_created",
          "budget_submitted",
          "budget_approved",
          "budget_rejected",
          "revision_requested",
          "meeting_scheduled",
          "deadline_changed",
          "member_added",
        ];
        const briefActivity = apiActivities.filter((a) =>
          briefActivityTypes.includes(a.type)
        );
        if (briefActivity.length === 0) return null;
        return (
          <>
            <Separator />
            <div className="space-y-3">
              <h3 className="text-sm font-semibold">Activity</h3>
              <ActivityTimeline activity={briefActivity} />
            </div>
          </>
        );
      })()}
    </div>
  );
}
