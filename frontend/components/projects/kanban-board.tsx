"use client";

import { useState, useMemo, useCallback } from "react";
import {
  DndContext,
  DragOverlay,
  PointerSensor,
  useSensor,
  useSensors,
  type DragEndEvent,
  type DragStartEvent,
} from "@dnd-kit/core";
import { KanbanColumn } from "./kanban-column";
import { KanbanTaskCard } from "./kanban-task-card";
import { updateTaskAction } from "@/actions/tasks";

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

const columns: { id: TaskStatus; label: string; color: string }[] = [
  { id: "todo", label: "To Do", color: "bg-status-todo" },
  { id: "in_progress", label: "In Progress", color: "bg-status-in-progress" },
  { id: "in_review", label: "In Review", color: "bg-status-review" },
  { id: "done", label: "Done", color: "bg-status-completed" },
  { id: "blocked", label: "Blocked", color: "bg-status-blocked" },
];

const priorityOrder: Record<string, number> = {
  urgent: 0,
  high: 1,
  medium: 2,
  low: 3,
};

function sortTasks(taskA: Task, taskB: Task): number {
  const pDiff = priorityOrder[taskA.priority] - priorityOrder[taskB.priority];
  if (pDiff !== 0) return pDiff;
  return new Date(taskA.dueDate).getTime() - new Date(taskB.dueDate).getTime();
}

export function KanbanBoard({
  tasks: initialTasks,
  projectId,
}: {
  tasks: Task[];
  projectId: string;
}) {
  const [tasks, setTasks] = useState<Task[]>(initialTasks);
  const [activeTask, setActiveTask] = useState<Task | null>(null);

  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: { distance: 8 },
    })
  );

  const tasksByStatus = useMemo(() => {
    const grouped: Record<TaskStatus, Task[]> = {
      todo: [],
      in_progress: [],
      in_review: [],
      done: [],
      blocked: [],
    };
    for (const task of tasks) {
      grouped[task.status]?.push(task);
    }
    for (const key of Object.keys(grouped)) {
      grouped[key as TaskStatus].sort(sortTasks);
    }
    return grouped;
  }, [tasks]);

  const handleDragStart = useCallback((event: DragStartEvent) => {
    const task = event.active.data.current?.task as Task | undefined;
    if (task) setActiveTask(task);
  }, []);

  const handleDragEnd = useCallback(
    async (event: DragEndEvent) => {
      const { active, over } = event;
      setActiveTask(null);

      if (!over) return;

      const taskId = active.id as string;
      const overId = over.id as string;

      // Determine the target status — could be a column or another task
      let targetStatus: TaskStatus | null = null;

      if (columns.some((c) => c.id === overId)) {
        targetStatus = overId as TaskStatus;
      } else {
        const overTask = tasks.find((t) => t.id === overId);
        if (overTask) targetStatus = overTask.status;
      }

      if (!targetStatus) return;

      // Get the current task to check if status actually changed
      const currentTask = tasks.find((t) => t.id === taskId);
      if (!currentTask || currentTask.status === targetStatus) return;

      // Optimistically update local state
      setTasks((prev) =>
        prev.map((t) =>
          t.id === taskId ? { ...t, status: targetStatus! } : t
        )
      );

      // Persist the change to the backend
      const result = await updateTaskAction(taskId, { status: targetStatus });

      if (!result.success) {
        // Revert the local state if the API call failed
        setTasks((prev) =>
          prev.map((t) =>
            t.id === taskId ? { ...t, status: currentTask.status } : t
          )
        );
        console.error("Failed to update task status:", result.error);
      }
    },
    [tasks]
  );

  const handleDragCancel = useCallback(() => {
    setActiveTask(null);
  }, []);

  return (
    <DndContext
      sensors={sensors}
      onDragStart={handleDragStart}
      onDragEnd={handleDragEnd}
      onDragCancel={handleDragCancel}
    >
      <div className="flex gap-4 overflow-x-auto pb-4">
        {columns.map((col) => (
          <KanbanColumn
            key={col.id}
            id={col.id}
            label={col.label}
            tasks={tasksByStatus[col.id]}
            color={col.color}
          />
        ))}
      </div>

      <DragOverlay>
        {activeTask ? (
          <div className="w-[260px] rotate-3 opacity-90">
            <KanbanTaskCard task={activeTask} />
          </div>
        ) : null}
      </DragOverlay>
    </DndContext>
  );
}
