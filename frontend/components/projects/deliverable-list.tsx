"use client";

import { Badge } from "@/components/ui/badge";

export type DeliverableStatus =
  | "in_progress"
  | "in_review"
  | "approved"
  | "revision_requested";

export type VersionApprovalStatus = "pending" | "approved";

export interface DeliverableVersion {
  version: string;
  uploadedBy: string;
  uploadedAt: string;
  note: string;
  fileUrl: string;
  agencyApprovalStatus: VersionApprovalStatus;
  agencyApprovedBy?: string;
  agencyApprovedAt?: string;
  clientApprovalStatus: VersionApprovalStatus;
  clientApprovedBy?: string;
  clientApprovedAt?: string;
}

export interface Deliverable {
  id: string;
  projectId: string;
  milestoneId: string;
  taskId: string;
  title: string;
  description: string;
  assignedTo: string;
  status: DeliverableStatus;
  currentVersion: string;
  versions: DeliverableVersion[];
  approvedBy?: string;
  approvedAt?: string;
}
import {
  Download,
  User,
  Calendar,
  CheckCircle2,
} from "lucide-react";
import Link from "next/link";

function formatDateTime(dateStr: string) {
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

export function DeliverableList({
  deliverables,
  projectId,
  action,
}: {
  deliverables: (Deliverable & { assignedToName?: string; approvedByName?: string })[];
  projectId: string;
  action?: React.ReactNode;
}) {
  if (deliverables.length === 0) {
    return (
      <div className="flex flex-col items-center gap-3 py-6">
        <p className="text-sm text-muted-foreground">
          No deliverables for this project yet.
        </p>
        {action}
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center justify-between">
        <span className="text-sm text-muted-foreground">
          {deliverables.length} deliverable{deliverables.length !== 1 && "s"}
        </span>
        {action}
      </div>
      {/* Table */}
      <div className="rounded-lg border">
        {/* Column Headers */}
        <div className="grid grid-cols-12 items-center gap-4 border-b bg-muted/40 px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
          <div className="col-span-4 min-w-0">Deliverable</div>
          <div className="col-span-1 text-center hidden sm:block">Version</div>
          <div className="col-span-2 hidden md:block">Assigned To</div>
          <div className="col-span-2 hidden lg:block">Approved By</div>
          <div className="col-span-2 hidden lg:block">Upload Date</div>
          <div className="col-span-1 text-right">File</div>
        </div>

        {/* Rows */}
        <div className="divide-y">
          {deliverables.map((dlv) => {
            const currentVer = dlv.versions.find(
              (v) => v.version === dlv.currentVersion
            );
            const latestVer = [...dlv.versions].sort(
              (a, b) => parseFloat(b.version) - parseFloat(a.version)
            )[0];
            const assigneeName = dlv.assignedToName ?? "Unknown";
            const approverName = dlv.approvedByName ?? undefined;
            const ext = currentVer?.fileUrl.split(".").pop()?.toUpperCase() ?? "FILE";

            // Determine status of the latest version
            const latestFullyApproved =
              latestVer &&
              latestVer.agencyApprovalStatus === "approved" &&
              latestVer.clientApprovalStatus === "approved";
            const latestIsCurrent =
              latestVer && latestVer.version === dlv.currentVersion;
            const latestIsDraft =
              latestVer && !latestFullyApproved;
            const latestIsCurrentApproved =
              latestFullyApproved && latestIsCurrent;

            return (
              <div
                key={dlv.id}
                className="grid grid-cols-12 items-center gap-4 px-4 py-3 transition-colors hover:bg-muted/40"
              >
                {/* All columns except file — clickable link to deliverable */}
                <Link
                  href={`/projects/${projectId}/deliverables/${dlv.id}`}
                  className="col-span-11 grid grid-cols-11 items-center gap-4 hover:opacity-80"
                >
                  {/* Title + description */}
                  <div className="col-span-4 min-w-0">
                    <span className="text-sm font-medium truncate block">
                      {dlv.title}
                    </span>
                    <p className="mt-0.5 truncate text-xs text-muted-foreground">
                      {dlv.description}
                    </p>
                  </div>

                  {/* Current Version */}
                  <div className="col-span-1 text-center hidden sm:block">
                    {latestVer ? (
                      <div className="flex items-center justify-center gap-1">
                        <Badge
                          variant={latestIsCurrentApproved ? "default" : "outline"}
                          className="text-[10px] font-mono"
                        >
                          v{latestVer.version}
                        </Badge>
                        {latestIsCurrentApproved && (
                          <Badge variant="secondary" className="text-[10px]">
                            Current
                          </Badge>
                        )}
                        {latestIsDraft && (
                          <Badge
                            variant="secondary"
                            className="text-[10px] bg-status-draft text-status-draft-foreground"
                          >
                            Draft
                          </Badge>
                        )}
                      </div>
                    ) : (
                      <Badge variant="outline" className="text-[10px]">
                        —
                      </Badge>
                    )}
                  </div>

                  {/* Assigned To */}
                  <div className="col-span-2 hidden md:flex items-center gap-1.5 text-xs text-muted-foreground min-w-0">
                    <User className="size-3.5 shrink-0" />
                    <span className="truncate">
                      {assigneeName}
                    </span>
                  </div>

                  {/* Approved By */}
                  <div className="col-span-2 hidden lg:flex items-center gap-1.5 text-xs min-w-0">
                    {approverName ? (
                      <>
                        <CheckCircle2 className="size-3.5 shrink-0 text-status-completed-foreground" />
                        <span className="truncate font-medium">
                          {approverName}
                        </span>
                      </>
                    ) : (
                      <span className="text-muted-foreground/50">—</span>
                    )}
                  </div>

                  {/* Upload Date */}
                  <div className="col-span-2 hidden lg:flex items-center gap-1.5 text-xs text-muted-foreground">
                    <Calendar className="size-3.5 shrink-0" />
                    <span className="tabular-nums">
                      {currentVer ? formatDateTime(currentVer.uploadedAt) : "—"}
                    </span>
                  </div>
                </Link>

                {/* Download — separate link to file */}
                <div className="col-span-1 text-right">
                  {currentVer && (
                    <a
                      href={currentVer.fileUrl}
                      download
                      className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium text-primary hover:bg-primary/10 transition-colors"
                    >
                      <Download className="size-3" />
                      {ext}
                    </a>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
