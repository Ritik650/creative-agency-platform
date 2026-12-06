"use client";

import { useState, useMemo } from "react";
import {
  formatLabel,
  taskStatusColors,
  priorityColors,
} from "@/lib/utils";

export type TaskStatus =
  | "todo"
  | "in_progress"
  | "in_review"
  | "done"
  | "blocked";

export type TaskPriority = "low" | "medium" | "high" | "urgent";

export interface Task {
  id: string;
  projectId: string;
  milestoneId: string;
  title: string;
  description: string;
  assignedTo: string;
  assignedToName?: string;
  status: TaskStatus;
  priority: TaskPriority;
  estimatedHours: number;
  loggedHours: number;
  dueDate: string;
  completedAt?: string | null;
  tags: string[];
}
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
  CheckCircle2,
  Circle,
  CircleDot,
  AlertCircle,
  ChevronRight,
  User,
  Calendar,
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
  todo: <Circle className="size-4 text-muted-foreground" />,
  in_progress: <CircleDot className="size-4 text-priority-medium" />,
  in_review: <AlertCircle className="size-4 text-status-review-foreground" />,
  done: <CheckCircle2 className="size-4 text-status-completed-foreground" />,
  blocked: <AlertCircle className="size-4 text-status-blocked-foreground" />,
};

const statuses: (TaskStatus | "all")[] = [
  "all",
  "todo",
  "in_progress",
  "in_review",
  "done",
  "blocked",
];

const priorities: (TaskPriority | "all")[] = [
  "all",
  "urgent",
  "high",
  "medium",
  "low",
];

export function TaskList({ tasks, action }: { tasks: Task[]; action?: React.ReactNode }) {
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [priorityFilter, setPriorityFilter] = useState<string>("all");
  const [assigneeFilter, setAssigneeFilter] = useState<string>("all");

  // Build assignee list from tasks using assignedToName
  const assignees = useMemo(() => {
    const assigneeMap = new Map<string, { id: string; name: string }>();
    tasks.forEach((t) => {
      if (!assigneeMap.has(t.assignedTo)) {
        assigneeMap.set(t.assignedTo, {
          id: t.assignedTo,
          name: t.assignedToName ?? "Unassigned",
        });
      }
    });
    return Array.from(assigneeMap.values()).sort((a, b) =>
      a.name.localeCompare(b.name)
    );
  }, [tasks]);

  const filteredTasks = useMemo(() => {
    return tasks.filter((t) => {
      if (statusFilter !== "all" && t.status !== statusFilter) return false;
      if (priorityFilter !== "all" && t.priority !== priorityFilter) return false;
      if (assigneeFilter !== "all" && t.assignedTo !== assigneeFilter)
        return false;
      return true;
    });
  }, [tasks, statusFilter, priorityFilter, assigneeFilter]);

  const hasFilters =
    statusFilter !== "all" ||
    priorityFilter !== "all" ||
    assigneeFilter !== "all";

  if (tasks.length === 0) {
    return (
      <p className="py-6 text-center text-sm text-muted-foreground">
        No tasks yet.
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

        <Select value={priorityFilter} onValueChange={setPriorityFilter}>
          <SelectTrigger size="sm" className="w-[140px]">
            <SelectValue placeholder="Priority" />
          </SelectTrigger>
          <SelectContent>
            {priorities.map((p) => (
              <SelectItem key={p} value={p}>
                {p === "all" ? "All Priorities" : formatLabel(p)}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select value={assigneeFilter} onValueChange={setAssigneeFilter}>
          <SelectTrigger size="sm" className="w-[160px]">
            <SelectValue placeholder="Assignee" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Assignees</SelectItem>
            {assignees.map((a) => (
              <SelectItem key={a!.id} value={a!.id}>
                {a!.name}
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
              setPriorityFilter("all");
              setAssigneeFilter("all");
            }}
          >
            <X className="size-3" />
            Clear
          </Button>
        )}

        {action && <span className="ml-auto">{action}</span>}

        <span className="text-xs text-muted-foreground tabular-nums">
          {filteredTasks.length} of {tasks.length} tasks
        </span>
      </div>

      {/* Table */}
      <div className="rounded-lg border">
        {/* Column Headers */}
        <div className="grid grid-cols-14 items-center gap-4 border-b bg-muted/40 px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
          <div className="col-span-1" />
          <div className="col-span-5 min-w-0">Task</div>
          <div className="col-span-2 hidden lg:block">Assignee</div>
          <div className="col-span-1 hidden sm:block">Status</div>
          <div className="col-span-1 hidden md:block text-center">Priority</div>
          <div className="col-span-1 hidden md:block text-right">Completion</div>
          <div className="col-span-2 hidden md:block">Due Date</div>
          <div className="col-span-1" />
        </div>

        {/* Task Rows */}
        {filteredTasks.length === 0 ? (
          <div className="py-8 text-center text-sm text-muted-foreground">
            No tasks match the current filters.
          </div>
        ) : (
          <div className="divide-y">
            {filteredTasks.map((task) => {
              const isBlocked = task.status === "blocked";
              const isDone = task.status === "done";
              const assigneeName = task.assignedToName;

              return (
                <Link
                  href={`/tasks/${task.id}`}
                  key={task.id}
                  className={`grid grid-cols-14 items-center gap-4 px-4 py-3 transition-colors hover:bg-muted/40 ${
                    isBlocked
                      ? "bg-status-blocked/10 hover:bg-status-blocked/15"
                      : ""
                  }`}
                >
                  {/* Status icon */}
                  <div className="col-span-1 flex items-center justify-center">
                    {statusIcons[task.status]}
                  </div>

                  {/* Title + description */}
                  <div className="col-span-5 min-w-0">
                    <span
                      className={`text-sm font-medium ${
                        isBlocked
                          ? "text-status-blocked-foreground"
                          : isDone
                            ? "line-through text-muted-foreground"
                            : ""
                      }`}
                    >
                      {task.title}
                    </span>
                    <p className="mt-0.5 truncate text-xs text-muted-foreground">
                      {task.description}
                    </p>
                  </div>

                  {/* Assignee */}
                  <div className="col-span-2 hidden lg:flex items-center gap-1.5 text-xs text-muted-foreground min-w-0">
                    <User className="size-3.5 shrink-0" />
                    <span className="truncate">
                      {assigneeName ?? "Unassigned"}
                    </span>
                  </div>

                  {/* Status */}
                  <div className="col-span-1 hidden sm:block">
                    <span
                      className={`inline-block rounded-md px-2 py-0.5 text-[11px] font-medium ${taskStatusColors[task.status]}`}
                    >
                      {formatLabel(task.status)}
                    </span>
                  </div>

                  {/* Priority */}
                  <div className="col-span-1 hidden md:block text-center">
                    <span
                      className={`text-xs font-medium ${priorityColors[task.priority]}`}
                    >
                      {formatLabel(task.priority)}
                    </span>
                  </div>

                  {/* Completion */}
                  <div className="col-span-1 hidden md:flex items-center justify-end gap-2 text-xs">
                    {(() => {
                      const pct = task.status === "done" ? 100
                        : task.status === "in_review" ? 80
                        : task.status === "in_progress" ? 50
                        : task.status === "blocked" ? 0
                        : 0;
                      return (
                        <>
                          <span className="tabular-nums font-medium text-muted-foreground">{pct}%</span>
                          <div className="w-10 h-1.5 rounded-full bg-muted overflow-hidden">
                            <div className="h-full rounded-full bg-primary" style={{ width: `${pct}%` }} />
                          </div>
                        </>
                      );
                    })()}
                  </div>

                  {/* Due date */}
                  <div className="col-span-2 hidden md:flex flex-col gap-0.5 text-xs text-muted-foreground">
                    <div className="flex items-center gap-1.5">
                      <Calendar className="size-3.5 shrink-0" />
                      <span className="tabular-nums">
                        {formatDate(task.dueDate)}
                      </span>
                    </div>
                    {(() => {
                      const days = getDaysLeft(task.dueDate);
                      return (
                        <span className={`ml-5 text-[11px] ${days.className}`}>
                          {days.text}
                        </span>
                      );
                    })()}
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
