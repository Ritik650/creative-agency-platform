"use client";

import { useDraggable } from "@dnd-kit/core";
import { getUserByIdAction } from "@/actions/users";
import { formatLabel, priorityColors } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Calendar, Clock, User } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

// =========================
// Local Types
// =========================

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
  status: TaskStatus;
  priority: TaskPriority;
  estimatedHours: number;
  loggedHours: number;
  dueDate: string;
  tags: string[];
}

export interface User {
  id: string;
  name: string;
  email: string;
  role: string;
  job_title: string | null;
  weekly_capacity: number;
  avatar: string | null;
}

// =========================
// Helper Functions
// =========================

function getDaysLeft(dueDate: string): { text: string; className: string } {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const due = new Date(dueDate);
  due.setHours(0, 0, 0, 0);
  const diff = Math.ceil((due.getTime() - today.getTime()) / 86400000);
  if (diff < 0)
    return { text: `${Math.abs(diff)}d overdue`, className: "text-destructive" };
  if (diff === 0) return { text: "Due today", className: "text-amber-600" };
  if (diff === 1) return { text: "1 day left", className: "text-amber-600" };
  if (diff <= 7) return { text: `${diff} days left`, className: "text-amber-600" };
  return { text: `${diff} days left`, className: "text-muted-foreground" };
}

function getCompletionPercent(task: Task): number {
  if (task.status === "done") return 100;
  if (task.status === "in_review") return 80;
  if (task.status === "in_progress") return 50;
  return 0;
}

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
  });
}

const priorityBadgeColors: Record<string, string> = {
  low: "bg-priority-low/10 text-priority-low",
  medium: "bg-priority-medium/10 text-priority-medium",
  high: "bg-priority-high/10 text-priority-high",
  urgent: "bg-priority-critical/10 text-priority-critical",
};

export function KanbanTaskCard({ task }: { task: Task }) {
  const { attributes, listeners, setNodeRef, transform, isDragging } =
    useDraggable({
      id: task.id,
      data: { task },
    });

  const [assignee, setAssignee] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    async function fetchAssignee() {
      if (!task.assignedTo) {
        setIsLoading(false);
        return;
      }
      const result = await getUserByIdAction(task.assignedTo);
      if (result.success && result.user) {
        setAssignee(result.user);
      }
      setIsLoading(false);
    }
    fetchAssignee();
  }, [task.assignedTo]);

  const daysLeft = getDaysLeft(task.dueDate);
  const pct = getCompletionPercent(task);

  const style: React.CSSProperties = transform
    ? {
        transform: `translate3d(${transform.x}px, ${transform.y}px, 0)`,
        opacity: isDragging ? 0.5 : 1,
      }
    : {};

  return (
    <div ref={setNodeRef} style={style} {...listeners} {...attributes}>
      <Link
        href={`/tasks/${task.id}`}
        onClick={(e) => e.stopPropagation()}
        className="block rounded-lg border bg-card p-3 transition-shadow hover:shadow-sm"
      >
        <div className="flex items-start justify-between gap-2">
          <p className="text-sm font-medium leading-snug line-clamp-2">
            {task.title}
          </p>
          <Badge
            variant="secondary"
            className={`shrink-0 text-[10px] ${priorityBadgeColors[task.priority]}`}
          >
            {formatLabel(task.priority)}
          </Badge>
        </div>

        <div className="mt-2 flex items-center gap-1.5 text-xs text-muted-foreground">
          <User className="size-3 shrink-0" />
          <span className="truncate">
            {isLoading ? "Loading..." : assignee?.name ?? "Unassigned"}
          </span>
        </div>

        <div className="mt-1.5 flex items-center gap-1.5 text-xs text-muted-foreground">
          <Calendar className="size-3 shrink-0" />
          <span className="tabular-nums">{formatDate(task.dueDate)}</span>
          <span className={`ml-auto text-[11px] ${daysLeft.className}`}>
            {daysLeft.text}
          </span>
        </div>

        <div className="mt-2 flex items-center gap-2">
          <div className="flex-1 h-1.5 rounded-full bg-muted overflow-hidden">
            <div
              className="h-full rounded-full bg-primary transition-all"
              style={{ width: `${pct}%` }}
            />
          </div>
          <span className="text-[10px] font-medium tabular-nums text-muted-foreground">
            {pct}%
          </span>
        </div>

        {task.estimatedHours > 0 && (
          <div className="mt-1.5 flex items-center gap-1 text-[11px] text-muted-foreground">
            <Clock className="size-3 shrink-0" />
            <span>
              {task.loggedHours}h / {task.estimatedHours}h
            </span>
          </div>
        )}
      </Link>
    </div>
  );
}
