"use client";

import { useState, useMemo } from "react";
import {
  formatLabel,
  milestoneStatusColors,
} from "@/lib/utils";
import type { ProjectMilestoneItem } from "@/actions/projects";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import Link from "next/link";
import {
  Circle,
  CircleDot,
  CheckCircle2,
  AlertCircle,
  ChevronRight,
  Calendar,
  ListFilter,
  X,
} from "lucide-react";

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

const statusIcons: Record<string, React.ReactNode> = {
  pending: <Circle className="size-4 text-muted-foreground" />,
  in_progress: <CircleDot className="size-4 text-priority-medium" />,
  completed: <CheckCircle2 className="size-4 text-status-completed-foreground" />,
  overdue: <AlertCircle className="size-4 text-status-blocked-foreground" />,
};

const statuses: ("all" | string)[] = [
  "all",
  "pending",
  "in_progress",
  "completed",
  "overdue",
];

export function MilestoneList({ milestones, action }: { milestones: ProjectMilestoneItem[]; action?: React.ReactNode }) {
  const [statusFilter, setStatusFilter] = useState<string>("all");

  const filteredMilestones = useMemo(() => {
    return milestones.filter((m) => {
      if (statusFilter !== "all" && m.status !== statusFilter) return false;
      return true;
    });
  }, [milestones, statusFilter]);

  if (milestones.length === 0) {
    return (
      <p className="py-6 text-center text-sm text-muted-foreground">
        No milestones yet.
      </p>
    );
  }

  return (
    <div className="flex flex-col gap-3">
      {/* Filters */}
      <div className="flex flex-wrap items-center gap-2">
        <ListFilter className="size-4 text-muted-foreground" />

        <Select value={statusFilter} onValueChange={setStatusFilter}>
          <SelectTrigger size="sm" className="w-[140px]">
            <SelectValue placeholder="Status" />
          </SelectTrigger>
          <SelectContent>
            {statuses.map((s) => (
              <SelectItem key={s} value={s}>
                {s === "all" ? "All Statuses" : formatLabel(s)}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        {statusFilter !== "all" && (
          <Button
            variant="ghost"
            size="sm"
            className="h-7 px-2 text-muted-foreground"
            onClick={() => setStatusFilter("all")}
          >
            <X className="size-3" />
            Clear
          </Button>
        )}

        {action && <span className="ml-auto">{action}</span>}

        <span className="text-xs text-muted-foreground tabular-nums">
          {filteredMilestones.length} of {milestones.length} milestones
        </span>
      </div>

      {/* Table */}
      <div className="rounded-lg border">
        {/* Column Headers */}
        <div className="grid grid-cols-14 items-center gap-4 border-b bg-muted/40 px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
          <div className="col-span-1" />
          <div className="col-span-8 min-w-0">Milestone</div>
          <div className="col-span-2 hidden sm:block">Status</div>
          <div className="col-span-2 hidden md:block">Due Date</div>
          <div className="col-span-1" />
        </div>

        {/* Milestone Rows */}
        {filteredMilestones.length === 0 ? (
          <div className="py-8 text-center text-sm text-muted-foreground">
            No milestones match the current filter.
          </div>
        ) : (
          <div className="divide-y">
            {filteredMilestones.map((ms) => {
              const msTotal = ms.totalTasks;
              const msCompleted = ms.completedTasks;
              const isCompleted = ms.status === "completed";
              const isOverdue = ms.status === "overdue";

              return (
                <Link
                  href={`/milestones/${ms.id}`}
                  key={ms.id}
                  className={`grid grid-cols-14 items-center gap-4 px-4 py-3 transition-colors hover:bg-muted/40 ${
                    isOverdue
                      ? "bg-status-blocked/10 hover:bg-status-blocked/15"
                      : ""
                  }`}
                >
                  {/* Status icon */}
                  <div className="col-span-1 flex items-center justify-center">
                    {statusIcons[ms.status]}
                  </div>

                  {/* Title + description + task progress */}
                  <div className="col-span-8 min-w-0">
                    <span
                      className={`text-sm font-medium ${
                        isCompleted
                          ? "line-through text-muted-foreground"
                          : ""
                      }`}
                    >
                      {ms.title}
                    </span>
                    <p className="mt-0.5 truncate text-xs text-muted-foreground">
                      {ms.description}
                    </p>
                    <div className="mt-1 flex items-center gap-3 text-xs text-muted-foreground">
                      <span>
                        {msCompleted}/{msTotal} tasks done
                      </span>
                      {msTotal > 0 && (
                        <>
                          <span className="font-medium text-foreground tabular-nums">
                            {Math.round((msCompleted / msTotal) * 100)}%
                          </span>
                          <div className="flex-1 max-w-[120px] h-1.5 rounded-full bg-muted overflow-hidden">
                            <div
                              className="h-full rounded-full bg-primary transition-all"
                              style={{
                                width: `${(msCompleted / msTotal) * 100}%`,
                              }}
                            />
                          </div>
                        </>
                      )}
                    </div>
                  </div>

                  {/* Status */}
                  <div className="col-span-2 hidden sm:block">
                    <span
                      className={`inline-block rounded-md px-2 py-0.5 text-[11px] font-medium ${milestoneStatusColors[ms.status]}`}
                    >
                      {formatLabel(ms.status)}
                    </span>
                  </div>

                  {/* Due date */}
                  <div className="col-span-2 hidden md:flex items-center gap-1.5 text-xs text-muted-foreground">
                    <Calendar className="size-3.5 shrink-0" />
                    <span className="tabular-nums">{formatDate(ms.dueDate)}</span>
                  </div>

                  {/* Chevron */}
                  <div className="col-span-1 flex items-center justify-center">
                    <ChevronRight className="size-4 text-muted-foreground" />
                  </div>
                </Link>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
