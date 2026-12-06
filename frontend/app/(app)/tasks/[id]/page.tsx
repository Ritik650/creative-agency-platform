"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { canCreateTimesheet, canEditTask, canDeleteTask } from "@/lib/permissions";
import { formatLabel, taskStatusColors, priorityColors } from "@/lib/utils";
import {
  getTaskDetailAction,
  updateTaskAction,
  deleteTaskAction,
  getTaskCommentsAction,
  addTaskCommentAction,
  getTaskActivityAction,
  getTaskDeliverablesAction,
  getMilestoneTasksAction,
  type ApiTaskDetail,
  type ApiTaskTimesheetEntry,
  type ApiTaskComment,
  type ApiTaskActivity,
  type ApiTaskDeliverable,
  type ApiDeliverableVersion,
  type ApiMilestoneTasksData,
} from "@/actions/tasks";
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem,
} from "@/components/ui/select";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { Progress } from "@/components/ui/progress";
import { Textarea } from "@/components/ui/textarea";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  ArrowLeft,
  User,
  Calendar,
  Clock,
  FolderKanban,
  Flag,
  MessageSquare,
  Send,
  Reply,
  Download,
  PlusCircle,
  Trash2,
} from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from "@/components/ui/dialog";

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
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

function getCompletedAgo(completedAt: string): string {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const completed = new Date(completedAt);
  completed.setHours(0, 0, 0, 0);
  const diff = Math.floor((today.getTime() - completed.getTime()) / 86400000);
  if (diff === 0) return "Completed today";
  if (diff === 1) return "Completed yesterday";
  return `Completed ${diff} days ago`;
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

function formatDateTime(dateStr: string) {
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

function CommentThread({
  comment,
  allComments,
  depth = 0,
  replyTo,
  setReplyTo,
  replyText,
  setReplyText,
  onReply,
}: {
  comment: { id: string; userName: string; content: string; createdAt: string; parentId?: string | null };
  allComments: { id: string; userName: string; content: string; createdAt: string; parentId?: string | null }[];
  depth?: number;
  replyTo: string | null;
  setReplyTo: (id: string | null) => void;
  replyText: string;
  setReplyText: (text: string) => void;
  onReply: (parentId: string, content: string) => void;
}) {
  const children = allComments.filter((c) => c.parentId === comment.id);

  return (
    <div className={depth > 0 ? "ml-4" : ""}>
      <div className="rounded-lg border bg-background p-3 space-y-1.5">
        <div className="flex items-center justify-between">
          <span className="text-sm font-medium">{comment.userName}</span>
          <span className="text-[10px] text-muted-foreground">
            {formatDateTime(comment.createdAt)}
          </span>
        </div>
        <p className="text-sm text-muted-foreground">{comment.content}</p>
        <button
          onClick={() => {
            setReplyTo(replyTo === comment.id ? null : comment.id);
            setReplyText("");
          }}
          className="flex items-center gap-1 text-[11px] text-muted-foreground hover:text-foreground transition-colors"
        >
          <Reply className="size-3" />
          Reply
        </button>
      </div>

      {replyTo === comment.id && (
        <div className="ml-4 mt-2 space-y-2">
          <Textarea
            placeholder={`Reply to ${comment.userName}...`}
            value={replyText}
            onChange={(e) => setReplyText(e.target.value)}
            className="min-h-[60px] text-sm resize-none"
          />
          <div className="flex gap-2">
            <Button
              size="sm"
              disabled={!replyText.trim()}
              onClick={() => {
                onReply(comment.id, replyText);
                setReplyTo(null);
                setReplyText("");
              }}
            >
              <Send className="size-3 mr-1" /> Reply
            </Button>
            <Button size="sm" variant="ghost" onClick={() => { setReplyTo(null); setReplyText(""); }}>
              Cancel
            </Button>
          </div>
        </div>
      )}

      {children.length > 0 && (
        <div className="mt-2 space-y-2">
          {children.map((child) => (
            <CommentThread
              key={child.id}
              comment={child}
              allComments={allComments}
              depth={depth + 1}
              replyTo={replyTo}
              setReplyTo={setReplyTo}
              replyText={replyText}
              setReplyText={setReplyText}
              onReply={onReply}
            />
          ))}
        </div>
      )}
    </div>
  );
}

export default function TaskDetailPage() {
  const params = useParams();
  const router = useRouter();
  const { user, isLoading } = useAuth();
  const [newComment, setNewComment] = useState("");
  const [replyTo, setReplyTo] = useState<string | null>(null);
  const [replyText, setReplyText] = useState("");

  const [task, setTask] = useState<ApiTaskDetail | null>(null);
  const [fetchError, setFetchError] = useState<string | null>(null);
  const [fetchStatus, setFetchStatus] = useState<number | null>(null);
  const [isFetching, setIsFetching] = useState(true);

  // API data states
  const [comments, setComments] = useState<ApiTaskComment[]>([]);
  const [activity, setActivity] = useState<ApiTaskActivity[]>([]);
  const [deliverables, setDeliverables] = useState<ApiTaskDeliverable[]>([]);
  const [milestoneData, setMilestoneData] = useState<ApiMilestoneTasksData | null>(null);
  const [isLoadingComments, setIsLoadingComments] = useState(true);
  const [isLoadingActivity, setIsLoadingActivity] = useState(true);
  const [isLoadingDeliverables, setIsLoadingDeliverables] = useState(true);
  const [isLoadingMilestone, setIsLoadingMilestone] = useState(true);

  // Log hours form state
  const [showLogForm, setShowLogForm] = useState(false);
  const [logDate, setLogDate] = useState("");
  const [logHours, setLogHours] = useState("");
  const [logDescription, setLogDescription] = useState("");
  const [logBillable, setLogBillable] = useState(true);
  const [extraEntries, setExtraEntries] = useState<ApiTaskTimesheetEntry[]>([]);
  const [isUpdatingStatus, setIsUpdatingStatus] = useState(false);
  const [showDeleteDialog, setShowDeleteDialog] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  async function handleDelete() {
    if (!task) return;
    setIsDeleting(true);
    setDeleteError(null);
    const result = await deleteTaskAction(task.id);
    if (result.success) {
      router.push("/tasks");
    } else {
      setDeleteError(result.error ?? "Failed to delete task");
      setIsDeleting(false);
    }
  }

  async function handleStatusChange(newStatus: string) {
    if (!task) return;
    setIsUpdatingStatus(true);
    const result = await updateTaskAction(task.id, { status: newStatus });
    if (result.success) {
      setTask({ ...task, status: newStatus });
    }
    setIsUpdatingStatus(false);
  }

  useEffect(() => {
    if (!isLoading && !user) {
      router.push("/auth/signin");
    }
  }, [user, isLoading, router]);

  useEffect(() => {
    if (!user) return;
    const taskId = params.id as string;
    setIsFetching(true);
    getTaskDetailAction(taskId).then((result) => {
      if (result.success && result.task) {
        setTask(result.task);
        document.title = `${result.task.title} | Project Manager`;
      } else {
        setFetchError(result.error ?? "Failed to load task");
        setFetchStatus(result.status ?? null);
      }
      setIsFetching(false);
    });
  }, [user, params.id]);

  useEffect(() => {
    if (!task) return;
    const taskId = task.id;

    setIsLoadingComments(true);
    getTaskCommentsAction(taskId).then((result) => {
      if (result.success && result.comments) {
        setComments(result.comments);
      }
      setIsLoadingComments(false);
    });

    setIsLoadingActivity(true);
    getTaskActivityAction(taskId).then((result) => {
      if (result.success && result.activities) {
        setActivity(result.activities);
      }
      setIsLoadingActivity(false);
    });

    setIsLoadingDeliverables(true);
    getTaskDeliverablesAction(taskId).then((result) => {
      if (result.success && result.deliverables) {
        setDeliverables(result.deliverables);
      }
      setIsLoadingDeliverables(false);
    });

    setIsLoadingMilestone(true);
    getMilestoneTasksAction(taskId).then((result) => {
      if (result.success && result.data) {
        setMilestoneData(result.data);
      }
      setIsLoadingMilestone(false);
    });
  }, [task]);

  async function handleAddComment(parentId: string | null, content: string) {
    if (!task) return;
    const result = await addTaskCommentAction(task.id, { content, parentId: parentId || undefined });
    if (result.success && result.comment) {
      setComments((prev) => [...prev, result.comment!]);
    }
  }

  async function handleAddNewComment() {
    if (!task || !newComment.trim()) return;
    const result = await addTaskCommentAction(task.id, { content: newComment.trim() });
    if (result.success && result.comment) {
      setComments((prev) => [...prev, result.comment!]);
      setNewComment("");
    }
  }

  if (isLoading || !user) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  if (isFetching) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading task...</p>
      </div>
    );
  }

  if (fetchError || !task) {
    const is404 = fetchStatus === 404;
    const is403 = fetchStatus === 403;
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-muted-foreground">
          {is404 ? "Task not found." : is403 ? "You don't have access to this task." : fetchError ?? "Task not found."}
        </p>
        <Button asChild variant="outline">
          <Link href="/tasks">
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Tasks
          </Link>
        </Button>
      </div>
    );
  }

  // Data derived from API
  const project = task.project;
  const milestone = task.milestone;
  const assignee = task.assignee;
  const pm = project.projectManager;

  const taskCompletionPercent =
    task.status === "done" ? 100
    : task.status === "in_review" ? 80
    : task.status === "in_progress" ? 50
    : 0;

  // Milestone completion from API
  const milestoneCompletion = milestoneData?.completionPercent ?? 0;

  // Timesheet entries from API + any locally added entries
  const timeEntries = [...task.timesheetEntries, ...extraEntries];
  const totalLoggedHours = timeEntries.reduce((s, e) => s + e.hours, 0);
  const hoursPercent = (task.estimatedHours ?? 0) > 0
    ? Math.min(Math.round((totalLoggedHours / (task.estimatedHours ?? 1)) * 100), 100)
    : 0;

  // API data for additional sections
  const rootComments = comments.filter((c) => !c.parentId);
  const sortedDeliverables = [...deliverables].sort((a, b) => {
    const aDate = a.versions[a.versions.length - 1]?.uploadedAt ?? "";
    const bDate = b.versions[b.versions.length - 1]?.uploadedAt ?? "";
    return new Date(bDate).getTime() - new Date(aDate).getTime();
  });

  return (
    <div className="flex gap-6 p-6 min-h-0">
      {/* Left Content */}
      <div className="flex-1 min-w-0 space-y-6">
        {/* Header */}
        <div className="flex flex-col gap-4">
          <Button asChild variant="ghost" size="sm" className="w-fit -ml-2">
            <Link href={`/projects/${task.projectId}`}>
              <ArrowLeft className="mr-2 h-4 w-4" />
              Back to {project.name}
            </Link>
          </Button>

          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="space-y-1">
              <h1 className="text-2xl font-semibold">{task.title}</h1>
              <p className="text-sm text-muted-foreground max-w-2xl">
                {task.description}
              </p>
            </div>
            <div className="flex gap-2 items-center">
              {canEditTask(user.role) ? (
                <Select
                  value={task.status}
                  onValueChange={handleStatusChange}
                  disabled={isUpdatingStatus}
                >
                  <SelectTrigger className={`h-7 w-auto text-xs font-medium px-2 border-0 ${taskStatusColors[task.status as keyof typeof taskStatusColors]}`}>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {(["todo", "in_progress", "in_review", "done", "blocked"] as const).map((s) => (
                      <SelectItem key={s} value={s} className="text-xs">
                        {formatLabel(s)}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              ) : (
                <Badge
                  variant="secondary"
                  className={taskStatusColors[task.status as keyof typeof taskStatusColors]}
                >
                  {formatLabel(task.status)}
                </Badge>
              )}
              <Badge
                variant="secondary"
                className={priorityColors[task.priority as keyof typeof priorityColors]}
              >
                <Flag className="mr-1 size-3" />
                {formatLabel(task.priority)}
              </Badge>
              {canEditTask(user.role) && (
                <Button asChild variant="outline" size="sm">
                  <Link href={`/tasks/${task.id}/edit`}>
                    Edit
                  </Link>
                </Button>
              )}
              {canDeleteTask(user.role) && (
                <Button
                  variant="outline"
                  size="sm"
                  className="text-destructive hover:bg-destructive/10"
                  onClick={() => setShowDeleteDialog(true)}
                >
                  <Trash2 className="mr-1 size-3.5" />
                  Delete
                </Button>
              )}
            </div>
          </div>
        </div>

        {/* Delete confirmation dialog */}
        <Dialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Delete Task</DialogTitle>
              <DialogDescription>
                Are you sure you want to delete &quot;{task.title}&quot;? This action cannot be undone.
              </DialogDescription>
            </DialogHeader>
            {deleteError && (
              <p className="text-sm text-destructive">{deleteError}</p>
            )}
            <DialogFooter>
              <Button
                variant="outline"
                onClick={() => { setShowDeleteDialog(false); setDeleteError(null); }}
                disabled={isDeleting}
              >
                Cancel
              </Button>
              <Button
                variant="destructive"
                onClick={handleDelete}
                disabled={isDeleting}
              >
                {isDeleting ? "Deleting..." : "Delete Task"}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        <Separator />

        {/* Details Grid */}
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Card className="gap-2">
            <CardHeader className="py-0 px-4">
              <CardDescription className="flex items-center gap-1.5">
                <User className="size-3.5" />
                Assignee
              </CardDescription>
            </CardHeader>
            <CardContent className="py-0 px-4">
              <p className="text-sm font-medium">{assignee.name}</p>
              {pm && (
                <p className="text-xs text-muted-foreground">
                  Assigned by {pm.name}
                </p>
              )}
            </CardContent>
          </Card>

          <Card className="gap-2">
            <CardHeader className="py-0 px-4">
              <CardDescription className="flex items-center gap-1.5">
                <Calendar className="size-3.5" />
                Due Date
              </CardDescription>
            </CardHeader>
            <CardContent className="py-0 px-4">
              <p className="text-sm font-medium tabular-nums">
                {task.dueDate ? formatDate(task.dueDate) : "—"}
              </p>
              {task.dueDate && (task.status !== "done" ? (() => {
                const days = getDaysLeft(task.dueDate!);
                return (
                  <p className={`text-xs ${days.className}`}>
                    {days.text}
                  </p>
                );
              })() : task.completedAt && (
                <p className="text-xs text-status-completed-foreground">
                  {getCompletedAgo(task.completedAt)}
                </p>
              ))}
            </CardContent>
          </Card>

          <Card className="gap-2">
            <CardHeader className="py-0 px-4">
              <CardDescription className="flex items-center gap-1.5">
                <Clock className="size-3.5" />
                Hours
              </CardDescription>
            </CardHeader>
            <CardContent className="py-0 px-4 space-y-1.5">
              <p className="text-sm font-medium tabular-nums">
                {totalLoggedHours} / {task.estimatedHours ?? 0}h
              </p>
              <Progress value={hoursPercent} className="h-1.5" />
              <p className="text-[10px] text-muted-foreground tabular-nums">
                {hoursPercent}% logged
              </p>
            </CardContent>
          </Card>

          <Link
            href={`/projects/${project.id}`}
            className="rounded-xl"
          >
            <Card className="h-full gap-2 cursor-pointer transition-shadow hover:shadow-md">
              <CardHeader className="py-0 px-4">
                <CardDescription className="flex items-center gap-1.5">
                  <FolderKanban className="size-3.5" />
                  Project
                </CardDescription>
              </CardHeader>
              <CardContent className="py-0 px-4">
                <p className="text-sm font-medium hover:underline">
                  {project.name}
                </p>
                <p className="text-xs text-muted-foreground">
                  {milestone.title}
                </p>
              </CardContent>
            </Card>
          </Link>
        </div>

        {/* Tabs */}
        <Tabs defaultValue="overview" className="flex flex-col gap-4">
          <TabsList>
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="time">Time Entries ({timeEntries.length})</TabsTrigger>
            <TabsTrigger value="activity">Activity ({activity.length})</TabsTrigger>
            <TabsTrigger value="deliverables">Deliverables ({sortedDeliverables.length})</TabsTrigger>
          </TabsList>

          {/* Overview Tab */}
          <TabsContent value="overview" className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-2">
              {/* Progress */}
              <Card className="gap-2">
                <CardHeader className="py-0 px-4">
                  <CardDescription>Task Completion</CardDescription>
                </CardHeader>
                <CardContent className="py-0 px-4 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium">{taskCompletionPercent}%</span>
                    <span className="text-xs text-muted-foreground">{formatLabel(task.status)}</span>
                  </div>
                  <Progress value={taskCompletionPercent} className="h-2" />
                </CardContent>
              </Card>

              {/* Due Status */}
              <Card className="gap-2">
                <CardHeader className="py-0 px-4">
                  <CardDescription>Due Status</CardDescription>
                </CardHeader>
                <CardContent className="py-0 px-4">
                  <p className="text-sm font-medium">
                    {task.dueDate ? formatDate(task.dueDate) : "—"}
                  </p>
                  {task.dueDate && (task.status !== "done" ? (
                    <p className={`text-xs ${getDaysLeft(task.dueDate!).className}`}>{getDaysLeft(task.dueDate!).text}</p>
                  ) : task.completedAt && (
                    <p className="text-xs text-status-completed-foreground">{getCompletedAgo(task.completedAt)}</p>
                  ))}
                </CardContent>
              </Card>

              {/* Assignee */}
              <Card className="gap-2">
                <CardHeader className="py-0 px-4">
                  <CardDescription>Assignee</CardDescription>
                </CardHeader>
                <CardContent className="py-0 px-4">
                  <p className="text-sm font-medium">{assignee.name}</p>
                  {assignee.jobTitle && (
                    <p className="text-xs text-muted-foreground">{assignee.jobTitle}</p>
                  )}
                </CardContent>
              </Card>

              {/* Milestone */}
              <Card className="gap-2">
                <CardHeader className="py-0 px-4">
                  <CardDescription>Milestone</CardDescription>
                </CardHeader>
                <CardContent className="py-0 px-4 space-y-1.5">
                  <p className="text-sm font-medium">{milestone.title}</p>
                  <p className="text-xs text-muted-foreground capitalize">{formatLabel(milestone.status)}</p>
                  {milestoneData && milestoneData.totalCount > 0 && (
                    <div className="space-y-1">
                      <div className="flex items-center justify-between text-xs">
                        <span className="text-muted-foreground">
                          {milestoneData.completedCount}/{milestoneData.totalCount} tasks done
                        </span>
                        <span className="font-medium">{milestoneData.completionPercent}%</span>
                      </div>
                      <Progress value={milestoneData.completionPercent} className="h-1.5" />
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>

            {/* Tags */}
            {task.tags.length > 0 && (
              <div className="flex flex-wrap items-center gap-2 text-sm">
                <span className="text-muted-foreground">Tags:</span>
                {task.tags.map((tag) => (
                  <Badge key={tag} variant="outline" className="text-xs font-normal">{tag}</Badge>
                ))}
              </div>
            )}

            {/* Quick Stats */}
            <div className="grid gap-3 grid-cols-3">
              <div className="rounded-lg border p-3 text-center">
                <p className="text-xl font-semibold">{totalLoggedHours}h</p>
                <p className="text-[10px] text-muted-foreground uppercase tracking-wide">Total Logged</p>
              </div>
              <div className="rounded-lg border p-3 text-center">
                <p className="text-xl font-semibold">{comments.length}</p>
                <p className="text-[10px] text-muted-foreground uppercase tracking-wide">Comments</p>
              </div>
              <div className="rounded-lg border p-3 text-center">
                <p className="text-xl font-semibold">{sortedDeliverables.length}</p>
                <p className="text-[10px] text-muted-foreground uppercase tracking-wide">Deliverables</p>
              </div>
            </div>

            {/* Recent Activity */}
            {activity.length > 0 && (
              <div className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Recent Activity</p>
                {activity.slice(0, 3).map((act) => (
                  <div key={act.id} className="flex items-start gap-3 rounded-lg px-3 py-2 text-sm hover:bg-muted/50">
                    <div className="flex-1 min-w-0">
                      <p><span className="font-medium">{act.userName}</span> <span className="text-muted-foreground">{act.description}</span></p>
                    </div>
                    <span className="text-xs text-muted-foreground shrink-0">{timeAgo(act.timestamp)}</span>
                  </div>
                ))}
              </div>
            )}
          </TabsContent>

          {/* Time Entries Tab */}
          <TabsContent value="time" className="space-y-4">
            {/* Progress summary */}
            <div className="rounded-lg border p-4 space-y-2">
              <div className="flex items-center justify-between text-sm">
                <span className="font-medium">
                  {totalLoggedHours}h logged of {task.estimatedHours ?? 0}h estimated
                </span>
                <span className="text-muted-foreground tabular-nums">{hoursPercent}%</span>
              </div>
              <Progress value={hoursPercent} className="h-2" />
            </div>

            {/* Log Hours button / form */}
            {canCreateTimesheet(user.role) && (
              !showLogForm ? (
                <div className="flex gap-2">
                  <Button size="sm" onClick={() => setShowLogForm(true)}>
                    <PlusCircle className="mr-2 h-4 w-4" />
                    Log Hours
                  </Button>
                  <Button size="sm" variant="outline" asChild>
                    <Link href={`/timesheets/new?taskId=${task.id}&projectId=${task.projectId}`}>
                      Timesheet Entry
                    </Link>
                  </Button>
                </div>
              ) : (
              <div className="rounded-lg border bg-muted/30 p-4 space-y-3">
                <p className="text-sm font-medium">Log Hours</p>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="space-y-1">
                    <Label className="text-xs">Date</Label>
                    <Input
                      type="date"
                      value={logDate}
                      onChange={(e) => setLogDate(e.target.value)}
                    />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs">Hours</Label>
                    <Input
                      type="number"
                      min="0.5"
                      step="0.5"
                      placeholder="e.g. 4"
                      value={logHours}
                      onChange={(e) => setLogHours(e.target.value)}
                    />
                  </div>
                </div>
                <div className="space-y-1">
                  <Label className="text-xs">Description</Label>
                  <Input
                    placeholder="What did you work on?"
                    value={logDescription}
                    onChange={(e) => setLogDescription(e.target.value)}
                  />
                </div>
                <div className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    id="billable"
                    checked={logBillable}
                    onChange={(e) => setLogBillable(e.target.checked)}
                    className="h-4 w-4 rounded border-input accent-primary"
                  />
                  <Label htmlFor="billable" className="text-sm cursor-pointer">Billable</Label>
                </div>
                <div className="flex gap-2">
                  <Button
                    size="sm"
                    disabled={!logDate || !logHours || Number(logHours) <= 0 || !logDescription.trim()}
                    onClick={() => {
                      if (!task) return;
                      const newEntry: ApiTaskTimesheetEntry = {
                        id: `tse_local_${Date.now()}`,
                        date: logDate,
                        hours: Number(logHours),
                        description: logDescription.trim(),
                        status: "draft",
                      };
                      setExtraEntries((prev) => [...prev, newEntry]);
                      setLogDate("");
                      setLogHours("");
                      setLogDescription("");
                      setLogBillable(true);
                      setShowLogForm(false);
                    }}
                  >
                    Save Entry
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      setShowLogForm(false);
                      setLogDate("");
                      setLogHours("");
                      setLogDescription("");
                      setLogBillable(true);
                    }}
                  >
                    Cancel
                  </Button>
                </div>
              </div>
            )
            )}

            {/* Entries list */}
            {timeEntries.length === 0 ? (
              <p className="text-sm text-muted-foreground">No time entries yet.</p>
            ) : (
              <div className="rounded-lg border">
                <div className="grid grid-cols-12 items-center gap-4 border-b bg-muted/40 px-4 py-2 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
                  <div className="col-span-3">Date</div>
                  <div className="col-span-2 text-right">Hours</div>
                  <div className="col-span-5">Description</div>
                  <div className="col-span-2">Status</div>
                </div>
                <div className="divide-y">
                  {timeEntries.map((entry) => (
                    <div key={entry.id} className="grid grid-cols-12 items-center gap-4 px-4 py-2.5 text-sm">
                      <div className="col-span-3 tabular-nums text-xs text-muted-foreground">{formatDate(entry.date)}</div>
                      <div className="col-span-2 text-right text-xs font-medium tabular-nums">{entry.hours}h</div>
                      <div className="col-span-5 text-xs text-muted-foreground truncate">{entry.description}</div>
                      <div className="col-span-2">
                        <span className={`inline-block rounded-md px-2 py-0.5 text-[11px] font-medium ${
                          entry.status === "approved" ? "bg-status-completed/15 text-status-completed-foreground"
                          : entry.status === "submitted" ? "bg-status-review/15 text-status-review-foreground"
                          : entry.status === "rejected" ? "bg-destructive/15 text-destructive"
                          : "bg-muted text-muted-foreground"
                        }`}>{formatLabel(entry.status)}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </TabsContent>

          {/* Activity Tab */}
          <TabsContent value="activity">
            {activity.length === 0 ? (
              <p className="text-sm text-muted-foreground py-4">No activity for this task yet.</p>
            ) : (
              <div className="space-y-1">
                {activity.map((act) => (
                  <div key={act.id} className="flex items-start gap-3 rounded-lg px-3 py-2 text-sm hover:bg-muted/50">
                    <div className="flex-1 min-w-0">
                      <p><span className="font-medium">{act.userName}</span> <span className="text-muted-foreground">{act.description}</span></p>
                    </div>
                    <span className="text-xs text-muted-foreground shrink-0 tabular-nums">{timeAgo(act.timestamp)}</span>
                  </div>
                ))}
              </div>
            )}
          </TabsContent>

          {/* Deliverables Tab */}
          <TabsContent value="deliverables">
            {sortedDeliverables.length === 0 ? (
              <p className="text-sm text-muted-foreground py-4">No deliverables linked to this task.</p>
            ) : (
              <div className="flex flex-col gap-3">
                {sortedDeliverables.map((dlv) => (
                  <div key={dlv.id} className="rounded-lg border p-4 space-y-3">
                    <div className="flex items-start justify-between gap-2">
                      <div className="space-y-0.5">
                        <p className="text-sm font-medium">{dlv.title}</p>
                        <p className="text-xs text-muted-foreground">{dlv.description}</p>
                      </div>
                      <span className={`shrink-0 inline-block rounded-md px-2 py-0.5 text-[11px] font-medium ${
                        dlv.status === "approved" ? "bg-status-completed/15 text-status-completed-foreground"
                        : dlv.status === "in_review" ? "bg-status-review/15 text-status-review-foreground"
                        : dlv.status === "revision_requested" ? "bg-destructive/15 text-destructive"
                        : "bg-muted text-muted-foreground"
                      }`}>{formatLabel(dlv.status)}</span>
                    </div>
                    <div className="flex flex-wrap gap-2 text-xs text-muted-foreground">
                      <span>Assigned to <span className="font-medium text-foreground">{dlv.assignedToName}</span></span>
                      {dlv.approvedByName && <span>· Approved by <span className="font-medium text-foreground">{dlv.approvedByName}</span></span>}
                    </div>
                    <div className="space-y-1.5">
                      <p className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">Versions ({dlv.versions.length})</p>
                      <div className="space-y-1">
                        {[...dlv.versions].sort((a, b) => new Date(b.uploadedAt).getTime() - new Date(a.uploadedAt).getTime()).map((ver) => {
                          const isCurrent = ver.version === dlv.currentVersion;
                          const isFullyApproved = ver.agencyApprovalStatus === "approved" && ver.clientApprovalStatus === "approved";
                          const isSuperseded = !isCurrent && isFullyApproved;
                          const isDraft = !isCurrent && !isFullyApproved;
                          return (
                            <div key={ver.version} className={`flex items-center gap-3 rounded-md px-3 py-2 ${isCurrent ? "bg-primary/5 border border-primary/20" : isSuperseded ? "bg-muted/20 opacity-60" : "bg-muted/40"}`}>
                              <Badge variant={isCurrent ? "default" : "outline"} className={`shrink-0 text-[10px] font-mono ${isSuperseded ? "line-through text-muted-foreground" : ""}`}>v{ver.version}</Badge>
                              <div className="flex-1 min-w-0">
                                <div className="flex items-center gap-1.5">
                                  <p className={`text-xs truncate ${isSuperseded ? "text-muted-foreground" : ""}`}>{ver.note}</p>
                                  {isCurrent && <span className="shrink-0 text-[9px] font-medium uppercase text-primary bg-primary/10 px-1 py-0.5 rounded">Current</span>}
                                  {isSuperseded && <span className="shrink-0 text-[9px] font-medium uppercase text-muted-foreground bg-muted px-1 py-0.5 rounded">Superseded</span>}
                                  {isDraft && <span className="shrink-0 text-[9px] font-medium uppercase text-status-draft-foreground bg-status-draft px-1 py-0.5 rounded">Draft</span>}
                                </div>
                                <p className="text-[10px] text-muted-foreground">{ver.uploadedByName} · {formatDateTime(ver.uploadedAt)}</p>
                              </div>
                              <a
                                href={ver.fileUrl}
                                download
                                className={`shrink-0 inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium transition-colors ${isSuperseded ? "text-muted-foreground hover:bg-muted" : "text-primary hover:bg-primary/10"}`}
                              >
                                <Download className="size-3" />
                                {ver.fileUrl.split(".").pop()?.toUpperCase()}
                              </a>
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </TabsContent>
        </Tabs>
      </div>

      {/* Right Sidebar — Comments */}
      <div className="w-[380px] shrink-0 hidden xl:flex flex-col gap-3 sticky top-6 self-start max-h-[calc(100vh-4.5rem)]">
        <div className="flex items-center gap-2 text-sm font-semibold">
          <MessageSquare className="size-4 text-muted-foreground" />
          Comments
          <span className="text-xs font-normal text-muted-foreground tabular-nums">
            ({comments.length})
          </span>
        </div>

        {/* Comments List */}
        <div className="flex-1 overflow-y-auto space-y-3 min-h-0 rounded-lg border bg-muted/20 p-3">
          {isLoadingComments ? (
            <p className="text-sm text-muted-foreground text-center py-4">Loading comments...</p>
          ) : comments.length === 0 ? (
            <p className="text-sm text-muted-foreground text-center py-4">
              No comments yet. Start the conversation!
            </p>
          ) : (
            rootComments.map((comment) => (
              <CommentThread
                key={comment.id}
                comment={comment}
                allComments={comments}
                replyTo={replyTo}
                setReplyTo={setReplyTo}
                replyText={replyText}
                setReplyText={setReplyText}
                onReply={(parentId, content) => handleAddComment(parentId, content)}
              />
            ))
          )}
        </div>

        {/* New Comment Input */}
        <div className="space-y-2 rounded-lg border bg-background p-3">
          <Textarea
            placeholder="Write a comment..."
            value={newComment}
            onChange={(e) => setNewComment(e.target.value)}
            className="min-h-[70px] text-sm resize-none"
          />
          <div className="flex justify-end">
            <Button
              size="sm"
              disabled={!newComment.trim()}
              onClick={handleAddNewComment}
            >
              <Send className="size-3 mr-1" />
              Comment
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
