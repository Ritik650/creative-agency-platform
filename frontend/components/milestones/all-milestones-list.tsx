"use client";

import { useState, useMemo } from "react";
import Link from "next/link";
import {
  formatLabel,
  milestoneStatusColors,
} from "@/lib/utils";
import type { ApiMilestone } from "@/actions/milestones";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import {
  Circle,
  CircleDot,
  CheckCircle2,
  AlertCircle,
  ChevronRight,
  Calendar,
  FolderKanban,
  ListFilter,
  X,
} from "lucide-react";

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
  });
}

function getDaysLeft(dueDate: string): { text: string; className: string } {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const due = new Date(dueDate);
  due.setHours(0, 0, 0, 0);
  const diff = Math.ceil((due.getTime() - today.getTime()) / 86400000);
  if (diff < 0) return { text: `${Math.abs(diff)} days overdue`, className: "text-destructive" };
  if (diff === 0) return { text: "Due today", className: "text-amber-600" };
  if (diff === 1) return { text: "1 day left", className: "text-amber-600" };
  if (diff <= 7) return { text: `${diff} days left`, className: "text-amber-600" };
  return { text: `${diff} days left`, className: "text-muted-foreground" };
}

const statusIcons: Record<string, React.ReactNode> = {
  pending: <Circle className="size-4 text-muted-foreground" />,
  in_progress: <CircleDot className="size-4 text-priority-medium" />,
  completed: <CheckCircle2 className="size-4 text-status-completed-foreground" />,
  overdue: <AlertCircle className="size-4 text-status-blocked-foreground" />,
};

const statuses: ("all" | ApiMilestone["status"])[] = [
  "all",
  "pending",
  "in_progress",
  "completed",
  "overdue",
];

export function AllMilestonesList({ milestones }: { milestones: ApiMilestone[] }) {
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [projectFilter, setProjectFilter] = useState<string>("all");

  const projects = useMemo(() => {
    const projectMap = new Map<string, string>();
    milestones.forEach((m) => {
      if (!projectMap.has(m.projectId)) {
        projectMap.set(m.projectId, m.projectName);
      }
    });
    return Array.from(projectMap.entries())
      .map(([id, name]) => ({ id, name }))
      .sort((a, b) => a.name.localeCompare(b.name));
  }, [milestones]);

  const filteredMilestones = useMemo(() => {
    return milestones.filter((m) => {
      if (statusFilter !== "all" && m.status !== statusFilter) return false;
      if (projectFilter !== "all" && m.projectId !== projectFilter) return false;
      return true;
    });
  }, [milestones, statusFilter, projectFilter]);

  const hasFilters = statusFilter !== "all" || projectFilter !== "all";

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

        <Select value={projectFilter} onValueChange={setProjectFilter}>
          <SelectTrigger size="sm" className="w-[180px]">
            <SelectValue placeholder="Project" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Projects</SelectItem>
            {projects.map((p) => (
              <SelectItem key={p.id} value={p.id}>
                {p.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        {hasFilters && (
          <Button
            variant="ghost"
            size="sm"
            className="h-7 px-2 text-muted-foreground"
            onClick={() => {
              setStatusFilter("all");
              setProjectFilter("all");
            }}
          >
            <X className="size-3" />
            Clear
          </Button>
        )}

        <span className="ml-auto text-xs text-muted-foreground tabular-nums">
          {filteredMilestones.length} of {milestones.length} milestones
        </span>
      </div>

      {/* Table */}
      <div className="rounded-lg border">
        {/* Column Headers */}
        <div className="grid grid-cols-14 items-center gap-4 border-b bg-muted/40 px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
          <div className="col-span-1" />
          <div className="col-span-5 min-w-0">Milestone</div>
          <div className="col-span-3 hidden lg:block min-w-0">Project</div>
          <div className="col-span-2 hidden sm:block">Status</div>
          <div className="col-span-2 hidden md:block">Due Date</div>
          <div className="col-span-1" />
        </div>

        {/* Milestone Rows */}
        {filteredMilestones.length === 0 ? (
          <div className="py-8 text-center text-sm text-muted-foreground">
            No milestones match the current filters.
          </div>
        ) : (
          <div className="divide-y">
            {filteredMilestones.map((ms) => {
              const msCompleted = ms.completedTasks;
              const msTasks = ms.totalTasks;
              const isCompleted = ms.status === "completed";
              const isOverdue = ms.status === "overdue";
              const days = getDaysLeft(ms.dueDate);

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
                  <div className="col-span-5 min-w-0">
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
                        {msCompleted}/{msTasks} tasks done
                      </span>
                      {msTasks > 0 && (
                        <>
                          <span className="font-medium text-foreground tabular-nums">
                            {Math.round((msCompleted / msTasks) * 100)}%
                          </span>
                          <div className="flex-1 max-w-[120px] h-1.5 rounded-full bg-muted overflow-hidden">
                            <div
                              className="h-full rounded-full bg-primary transition-all"
                              style={{
                                width: `${(msCompleted / msTasks) * 100}%`,
                              }}
                            />
                          </div>
                        </>
                      )}
                    </div>
                  </div>

                  {/* Project */}
                  <div className="col-span-3 hidden lg:flex items-center gap-1.5 text-xs text-muted-foreground min-w-0">
                    <FolderKanban className="size-3.5 shrink-0" />
                    <span className="truncate">
                      {ms.projectName}
                    </span>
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
                  <div className="col-span-2 hidden md:flex flex-col gap-0.5 text-xs text-muted-foreground">
                    <div className="flex items-center gap-1.5">
                      <Calendar className="size-3.5 shrink-0" />
                      <span className="tabular-nums">{formatDate(ms.dueDate)}</span>
                    </div>
                    {ms.status !== "completed" && (
                      <span className={`ml-5 text-[11px] ${days.className}`}>
                        {days.text}
                      </span>
                    )}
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
