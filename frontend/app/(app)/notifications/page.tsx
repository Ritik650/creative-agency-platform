"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { 
  getUnreadCountAction, 
  getNotificationsAction, 
  markNotificationReadAction,
  markAllNotificationsReadAction,
  deleteNotificationAction,
  type Notification 
} from "@/actions/notifications";
import Link from "next/link";

const notificationTypeLabels: Record<string, string> = {
  milestone_deadline: "Milestone Deadline",
  budget_threshold: "Budget Threshold",
  timesheet_pending: "Timesheet Pending",
  task_assigned: "Task Assigned",
  brief_pending_approval: "Brief Pending Approval",
  expense_recorded: "Expense Recorded",
  deliverable_submitted: "Deliverable Submitted",
  overload_warning: "Overload Warning",
};

import {
  Breadcrumb,
  BreadcrumbList,
  BreadcrumbItem,
  BreadcrumbPage,
} from "@/components/ui/breadcrumb";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem,
} from "@/components/ui/select";
import { X, Check, CheckCheck } from "lucide-react";

const notificationTypes: { value: string; label: string }[] = [
  { value: "all", label: "All Types" },
  ...Object.entries(notificationTypeLabels).map(([value, label]) => ({
    value,
    label,
  })),
];

const statusFilters = [
  { value: "all", label: "All" },
  { value: "unread", label: "Unread" },
  { value: "read", label: "Read" },
];

function timeAgo(dateStr: string): string {
  const now = new Date();
  const date = new Date(dateStr);
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMins / 60);
  const diffDays = Math.floor(diffHours / 24);

  if (diffMins < 1) return "just now";
  if (diffMins < 60) return `${diffMins}m ago`;
  if (diffHours < 24) return `${diffHours}h ago`;
  if (diffDays === 1) return "yesterday";
  if (diffDays < 7) return `${diffDays}d ago`;
  return date.toLocaleDateString();
}

function formatDateTime(dateStr: string): string {
  const date = new Date(dateStr);
  return date.toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function getDateGroup(dateStr: string): "today" | "yesterday" | "older" {
  const now = new Date();
  const date = new Date(dateStr);
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const notifDate = new Date(date.getFullYear(), date.getMonth(), date.getDate());
  const diffDays = Math.floor((today.getTime() - notifDate.getTime()) / (1000 * 60 * 60 * 24));

  if (diffDays === 0) return "today";
  if (diffDays === 1) return "yesterday";
  return "older";
}

function NotificationRow({
  notification,
  onToggleRead,
  onDelete,
}: {
  notification: Notification;
  onToggleRead: (id: string) => void;
  onDelete: (id: string) => void;
}) {
  const severityColors: Record<string, string> = {
    info: "bg-blue-500",
    warning: "bg-yellow-500",
    urgent: "bg-red-500",
  };

  const content = (
    <div
      className={`flex items-center gap-2.5 rounded-md border px-3 py-2 transition-colors ${
        notification.read ? "bg-background" : "bg-muted/40"
      }`}
    >
      {/* Severity dot */}
      <div className={`h-2 w-2 shrink-0 rounded-full ${severityColors[notification.severity]}`} />

      {/* Content */}
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <p className={`text-sm truncate ${notification.read ? "font-normal" : "font-semibold"}`}>
            {notification.title}
          </p>
          <Badge variant="outline" className="shrink-0 text-[10px] px-1 py-0 h-4">
            {notificationTypeLabels[notification.type as keyof typeof notificationTypeLabels] || notification.type}
          </Badge>
        </div>
        <p className="text-xs text-muted-foreground truncate">
          {notification.message}
        </p>
      </div>

      {/* Timestamp */}
      <div className="shrink-0 text-right">
        <p className="text-[11px] text-muted-foreground">{timeAgo(notification.createdAt)}</p>
        <p className="text-[10px] text-muted-foreground/70">{formatDateTime(notification.createdAt)}</p>
      </div>

      {/* Actions */}
      <div className="flex shrink-0 items-center gap-0.5">
        <Button
          variant="ghost"
          size="sm"
          className="h-6 w-6 p-0"
          onClick={(e) => {
            e.preventDefault();
            e.stopPropagation();
            onToggleRead(notification.id);
          }}
          title={notification.read ? "Mark as unread" : "Mark as read"}
        >
          {notification.read ? <Check className="h-3 w-3" /> : <CheckCheck className="h-3 w-3" />}
        </Button>
        <Button
          variant="ghost"
          size="sm"
          className="h-6 w-6 p-0 text-muted-foreground hover:text-destructive"
          onClick={(e) => {
            e.preventDefault();
            e.stopPropagation();
            onDelete(notification.id);
          }}
          title="Delete"
        >
          <X className="h-3 w-3" />
        </Button>
      </div>
    </div>
  );

  if (notification.link) {
    return (
      <Link href={notification.link} className="block">
        {content}
      </Link>
    );
  }

  return content;
}

export default function NotificationsPage() {
  const { user } = useAuth();
  const router = useRouter();
  const [typeFilter, setTypeFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [mounted, setMounted] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setMounted(true);
  }, []);

  useEffect(() => {
    if (mounted && !user) {
      router.push("/auth/signin");
    }
  }, [mounted, user, router]);

  useEffect(() => {
    async function fetchData() {
      if (mounted && user) {
        setLoading(true);
        const [unreadResult, notificationsResult] = await Promise.all([
          getUnreadCountAction(),
          getNotificationsAction(),
        ]);
        
        if (unreadResult.success && unreadResult.data) {
          setUnreadCount(unreadResult.data.unreadCount);
        }
        
        if (notificationsResult.success && notificationsResult.notifications) {
          setNotifications(notificationsResult.notifications);
        }
        
        setLoading(false);
      }
    }
    fetchData();
  }, [mounted, user]);

  if (!user) {
    return null;
  }

  // Apply filters
  const filtered = notifications.filter((n) => {
    if (typeFilter !== "all" && n.type !== typeFilter) return false;
    if (statusFilter === "unread" && n.read) return false;
    if (statusFilter === "read" && !n.read) return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      if (!n.title.toLowerCase().includes(q) && !n.message.toLowerCase().includes(q)) {
        return false;
      }
    }
    return true;
  });

  // Group by date
  const groups: { label: string; key: string; notifications: Notification[] }[] = [
    { label: "Today", key: "today", notifications: [] },
    { label: "Yesterday", key: "yesterday", notifications: [] },
    { label: "Older", key: "older", notifications: [] },
  ];

  filtered.forEach((n) => {
    const group = getDateGroup(n.createdAt);
    const g = groups.find((g) => g.key === group);
    if (g) g.notifications.push(n);
  });

  async function handleToggleRead(id: string) {
    const notification = notifications.find((n) => n.id === id);
    if (!notification) return;

    const newReadStatus = !notification.read;
    const result = await markNotificationReadAction(id, newReadStatus);
    
    if (result.success) {
      setNotifications((prev) =>
        prev.map((n) => (n.id === id ? { ...n, read: newReadStatus } : n))
      );
      setUnreadCount((prev) => (newReadStatus ? prev - 1 : prev + 1));
    }
  }

  async function handleDelete(id: string) {
    const notification = notifications.find((n) => n.id === id);
    const result = await deleteNotificationAction(id);
    
    if (result.success) {
      if (notification && !notification.read) {
        setUnreadCount((prev) => prev - 1);
      }
      setNotifications((prev) => prev.filter((n) => n.id !== id));
    }
  }

  async function handleMarkAllRead() {
    const result = await markAllNotificationsReadAction();
    
    if (result.success) {
      setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
      setUnreadCount(0);
    }
  }

  if (loading) {
    return (
      <div className="flex flex-col gap-6 p-6">
        <Breadcrumb>
          <BreadcrumbList>
            <BreadcrumbItem>
              <BreadcrumbPage>Notifications</BreadcrumbPage>
            </BreadcrumbItem>
          </BreadcrumbList>
        </Breadcrumb>
        <div className="py-12 text-center">
          <p className="text-muted-foreground">Loading notifications...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6 p-6">
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbPage>Notifications</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Notifications</h1>
          {unreadCount > 0 && (
            <p className="text-sm text-muted-foreground">{unreadCount} unread</p>
          )}
        </div>
        {unreadCount > 0 && (
          <Button variant="outline" size="sm" onClick={handleMarkAllRead}>
            <CheckCheck className="mr-2 h-4 w-4" />
            Mark all as read
          </Button>
        )}
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3">
        <Select value={typeFilter} onValueChange={setTypeFilter}>
          <SelectTrigger className="w-[200px]">
            <SelectValue placeholder="Filter by type" />
          </SelectTrigger>
          <SelectContent>
            {notificationTypes.map((t) => (
              <SelectItem key={t.value} value={t.value}>
                {t.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select value={statusFilter} onValueChange={setStatusFilter}>
          <SelectTrigger className="w-[140px]">
            <SelectValue placeholder="Filter by status" />
          </SelectTrigger>
          <SelectContent>
            {statusFilters.map((s) => (
              <SelectItem key={s.value} value={s.value}>
                {s.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Input
          placeholder="Search notifications..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="max-w-xs"
        />
      </div>

      {/* Notification List */}
      <div className="space-y-4">
        {groups.map((group) =>
          group.notifications.length > 0 ? (
            <div key={group.key}>
              <h2 className="mb-2 text-xs font-medium text-muted-foreground uppercase tracking-wider">
                {group.label}
              </h2>
              <div className="space-y-1">
                {group.notifications.map((n) => (
                  <NotificationRow
                    key={n.id}
                    notification={n}
                    onToggleRead={handleToggleRead}
                    onDelete={handleDelete}
                  />
                ))}
              </div>
            </div>
          ) : null
        )}

        {filtered.length === 0 && (
          <div className="py-12 text-center">
            <p className="text-muted-foreground">No notifications match your filters.</p>
          </div>
        )}
      </div>
    </div>
  );
}