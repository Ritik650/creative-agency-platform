"use client";

import { useDroppable } from "@dnd-kit/core";
import { KanbanTaskCard } from "./kanban-task-card";
import { cn } from "@/lib/utils";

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

interface KanbanColumnProps {
  id: string;
  label: string;
  tasks: Task[];
  color: string;
}

const columnBorders: Record<string, string> = {
  todo: "border-t-status-todo",
  in_progress: "border-t-status-in-progress",
  in_review: "border-t-status-review",
  done: "border-t-status-completed",
  blocked: "border-t-status-blocked",
};

export function KanbanColumn({ id, label, tasks, color }: KanbanColumnProps) {
  const { setNodeRef, isOver } = useDroppable({ id });

  return (
    <div
      className={cn(
        "flex min-w-[280px] max-w-[320px] flex-1 flex-col rounded-lg border bg-muted/30 border-t-4",
        columnBorders[id],
        isOver && "ring-2 ring-primary/30 bg-muted/50"
      )}
    >
      {/* Header */}
      <div className="flex items-center justify-between px-3 py-2.5">
        <div className="flex items-center gap-2">
          <div className={cn("size-2.5 rounded-full", color)} />
          <span className="text-sm font-semibold">{label}</span>
        </div>
        <span className="flex h-5 w-5 items-center justify-center rounded-full bg-muted text-[11px] font-medium tabular-nums">
          {tasks.length}
        </span>
      </div>

      {/* Task cards */}
      <div
        ref={setNodeRef}
        className="flex-1 space-y-2 overflow-y-auto px-2 pb-2"
        style={{ maxHeight: "calc(100vh - 220px)" }}
      >
        {tasks.length === 0 ? (
          <div className="flex h-20 items-center justify-center rounded-lg border border-dashed text-xs text-muted-foreground">
            No tasks
          </div>
        ) : (
          tasks.map((task) => <KanbanTaskCard key={task.id} task={task} />)
        )}
      </div>
    </div>
  );
}
