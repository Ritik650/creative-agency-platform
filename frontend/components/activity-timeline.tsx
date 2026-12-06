"use client";

import type { ApiActivityLogEntry } from "@/actions/projects";
import {
  CheckCircle2,
  XCircle,
  MessageSquare,
  FileText,
  Upload,
  RotateCcw,
  Clock,
  UserPlus,
  Calendar,
  FolderOpen,
  ListChecks,
  CalendarClock,
} from "lucide-react";

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

function timeAgo(dateStr: string) {
  const diff = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  const days = Math.floor(hrs / 24);
  if (days < 7) return `${days}d ago`;
  return formatDate(dateStr);
}

const typeIcons: Record<string, React.ElementType> = {
  project_created: FolderOpen,
  milestone_completed: CheckCircle2,
  task_status_changed: ListChecks,
  comment_added: MessageSquare,
  budget_submitted: FileText,
  budget_approved: CheckCircle2,
  budget_rejected: XCircle,
  deliverable_submitted: Upload,
  deliverable_approved: CheckCircle2,
  revision_requested: RotateCcw,
  timesheet_submitted: Clock,
  member_added: UserPlus,
  file_uploaded: Upload,
  meeting_scheduled: Calendar,
  deadline_changed: CalendarClock,
};

const typeColors: Record<string, string> = {
  project_created: "bg-primary text-primary-foreground",
  milestone_completed: "bg-status-completed text-status-completed-foreground",
  task_status_changed: "bg-muted-foreground text-background",
  comment_added: "bg-muted-foreground text-background",
  budget_submitted: "bg-status-pending text-status-pending-foreground",
  budget_approved: "bg-status-completed text-status-completed-foreground",
  budget_rejected: "bg-status-cancelled text-status-cancelled-foreground",
  deliverable_submitted: "bg-status-pending text-status-pending-foreground",
  deliverable_approved: "bg-status-completed text-status-completed-foreground",
  revision_requested: "bg-status-blocked text-status-blocked-foreground",
  timesheet_submitted: "bg-muted-foreground text-background",
  member_added: "bg-primary text-primary-foreground",
  file_uploaded: "bg-muted-foreground text-background",
  deadline_changed: "bg-status-blocked text-status-blocked-foreground",
};

function MetadataChips({ metadata }: { metadata: Record<string, string> }) {
  const chips: string[] = [];
  if (metadata.taskTitle) chips.push(metadata.taskTitle);
  if (metadata.milestoneTitle) chips.push(metadata.milestoneTitle);
  if (metadata.version) chips.push(`v${metadata.version}`);
  if (chips.length === 0) return null;
  return (
    <>
      {chips.map((chip) => (
        <span
          key={chip}
          className="ml-1 inline-block rounded bg-muted px-1.5 py-0.5 text-[11px] font-medium text-muted-foreground"
        >
          {chip}
        </span>
      ))}
    </>
  );
}

export function ActivityTimeline({ activity }: { activity: ApiActivityLogEntry[] }) {
  if (activity.length === 0) {
    return (
      <p className="text-sm text-muted-foreground">No activity yet.</p>
    );
  }

  return (
    <div>
      {activity.map((entry, index) => {
        const userName = "userName" in entry ? entry.userName : undefined;
        const Icon = typeIcons[entry.type] ?? FileText;
        const iconColor = typeColors[entry.type] ?? "bg-muted text-muted-foreground";
        const isFirst = index === 0;
        const isLast = index === activity.length - 1;

        return (
          <div key={entry.id} className="flex gap-2.5">
            {/* Icon column with connecting lines */}
            <div className="flex flex-col items-center">
              {!isFirst && <div className="w-px flex-1 bg-border" />}
              <div
                className={`flex h-7 w-7 shrink-0 items-center justify-center rounded ${iconColor}`}
              >
                <Icon className="h-3.5 w-3.5" />
              </div>
              {!isLast && <div className="w-px flex-1 bg-border" />}
            </div>

            {/* Content */}
            <div className="flex min-w-0 flex-1 items-start justify-between gap-3 py-2.5">
              <div className="min-w-0 text-sm leading-snug">
                <span className="font-medium">{userName ?? "Unknown"}</span>{" "}
                <span className="text-muted-foreground">{entry.description}</span>
                {entry.metadata && <MetadataChips metadata={entry.metadata} />}
              </div>
              <span className="shrink-0 text-xs text-muted-foreground whitespace-nowrap pt-0.5">
                {timeAgo(entry.timestamp)}
              </span>
            </div>
          </div>
        );
      })}
    </div>
  );
}
