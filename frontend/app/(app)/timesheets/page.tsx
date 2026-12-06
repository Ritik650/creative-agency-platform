"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { formatLabel, timesheetStatusColors } from "@/lib/utils";
import {
  getUserTimesheetsAction,
  getPendingApprovalsAction,
  submitTimesheetAction,
  approveTimesheetAction,
  rejectTimesheetAction,
  type ApiTimesheetEntry,
  type PendingApprovalEntry,
  type TimesheetStatus,
} from "@/actions/timesheets";
import { listUserProjectsAction, type Project } from "@/actions/projects";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem,
} from "@/components/ui/select";
import {
  PlusCircle,
  Clock,
  CheckCircle,
  XCircle,
  Send,
} from "lucide-react";

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export default function TimesheetsPage() {
  const router = useRouter();
  const { user, isLoading } = useAuth();
  const [filterProject, setFilterProject] = useState<string>("all");
  const [filterStatus, setFilterStatus] = useState<string>("all");
  const [rejectDialogEntryId, setRejectDialogEntryId] = useState<string | null>(null);
  const [rejectReason, setRejectReason] = useState("");
  const [userTimesheets, setUserTimesheets] = useState<ApiTimesheetEntry[]>([]);
  const [pendingApprovals, setPendingApprovals] = useState<PendingApprovalEntry[]>([]);
  const [userProjects, setUserProjects] = useState<Project[]>([]);
  const [isLoadingData, setIsLoadingData] = useState(true);
  const [fetchError, setFetchError] = useState<string | null>(null);
  const [actionLoading, setActionLoading] = useState<string | null>(null);

  useEffect(() => {
    if (!isLoading && !user) {
      router.push("/auth/signin");
    }
  }, [user, isLoading, router]);

  useEffect(() => {
    if (!user) return;

    async function fetchData() {
      setIsLoadingData(true);
      setFetchError(null);

      const [timesheetsRes, approvalsRes, projectsRes] = await Promise.all([
        getUserTimesheetsAction(
          filterProject !== "all" ? filterProject : undefined,
          filterStatus !== "all" ? (filterStatus as TimesheetStatus) : undefined
        ),
        Promise.resolve(
          user?.role === "agency_owner" ||
            user?.role === "ops_admin" ||
            user?.role === "project_manager"
            ? getPendingApprovalsAction()
            : { success: true, entries: [], total: 0 }
        ),
        listUserProjectsAction(),
      ]);

      if (timesheetsRes.success) {
        setUserTimesheets(timesheetsRes.entries ?? []);
      } else {
        setFetchError(timesheetsRes.error ?? "Failed to load timesheets");
      }

      if (approvalsRes.success) {
        setPendingApprovals(approvalsRes.entries ?? []);
      }

      if (projectsRes.success) {
        setUserProjects(projectsRes.projects ?? []);
      }

      setIsLoadingData(false);
    }

    fetchData();
  }, [user, filterProject, filterStatus]);

  if (isLoading || !user) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  const currentUser = user;
  const canApprove =
    currentUser.role === "agency_owner" ||
    currentUser.role === "ops_admin" ||
    currentUser.role === "project_manager";

  const sortedTimesheets = [...userTimesheets].sort(
    (a, b) => new Date(b.date).getTime() - new Date(a.date).getTime()
  );

  async function handleSubmitEntry(id: string) {
    setActionLoading(id);
    const result = await submitTimesheetAction(id);
    setActionLoading(null);

    if (result.success) {
      const timesheetsRes = await getUserTimesheetsAction(
        filterProject !== "all" ? filterProject : undefined,
        filterStatus !== "all" ? (filterStatus as TimesheetStatus) : undefined
      );
      if (timesheetsRes.success) {
        setUserTimesheets(timesheetsRes.entries ?? []);
      }
    } else {
      alert(result.error || "Failed to submit timesheet");
    }
  }

  async function handleApprove(id: string) {
    setActionLoading(id);
    const result = await approveTimesheetAction(id);
    setActionLoading(null);

    if (result.success) {
      const approvalsRes = await getPendingApprovalsAction();
      if (approvalsRes.success) {
        setPendingApprovals(approvalsRes.entries ?? []);
      }
    } else {
      alert(result.error || "Failed to approve timesheet");
    }
  }

  async function handleReject(id: string) {
    if (!rejectReason.trim()) return;
    setActionLoading(id);
    const result = await rejectTimesheetAction(id, rejectReason.trim());
    setActionLoading(null);

    if (result.success) {
      setRejectDialogEntryId(null);
      setRejectReason("");
      const approvalsRes = await getPendingApprovalsAction();
      if (approvalsRes.success) {
        setPendingApprovals(approvalsRes.entries ?? []);
      }
    } else {
      alert(result.error || "Failed to reject timesheet");
    }
  }

  return (
    <div className="flex flex-col gap-6 p-6">
      <div className="flex items-start justify-between">
        <div className="space-y-1">
          <h1 className="text-2xl font-semibold">Timesheets</h1>
          <p className="text-sm text-muted-foreground">
            Log and track your work hours
          </p>
        </div>
        <Button asChild size="sm" className="mt-1">
          <Link href="/timesheets/new">
            <PlusCircle className="mr-2 h-4 w-4" />
            New Entry
          </Link>
        </Button>
      </div>

      <Tabs defaultValue="my-timesheets" className="flex flex-col gap-4">
        <TabsList>
          <TabsTrigger value="my-timesheets">
            My Timesheets ({userTimesheets.length})
          </TabsTrigger>
          {canApprove && (
            <TabsTrigger value="pending-approval">
              Pending Approval ({pendingApprovals.length})
            </TabsTrigger>
          )}
        </TabsList>

        <TabsContent value="my-timesheets" className="space-y-4">
          <div className="flex flex-wrap gap-3">
            <div className="w-48 space-y-1">
              <Label className="text-xs">Project</Label>
              <Select value={filterProject} onValueChange={setFilterProject}>
                <SelectTrigger>
                  <SelectValue placeholder="All projects" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Projects</SelectItem>
                  {userProjects.map((p) => (
                    <SelectItem key={p.id} value={p.id}>
                      {p.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="w-40 space-y-1">
              <Label className="text-xs">Status</Label>
              <Select value={filterStatus} onValueChange={setFilterStatus}>
                <SelectTrigger>
                  <SelectValue placeholder="All statuses" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Statuses</SelectItem>
                  <SelectItem value="draft">Draft</SelectItem>
                  <SelectItem value="submitted">Submitted</SelectItem>
                  <SelectItem value="approved">Approved</SelectItem>
                  <SelectItem value="rejected">Rejected</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          {isLoadingData ? (
            <Card>
              <CardContent className="py-8 flex flex-col items-center gap-4">
                <p className="text-sm text-muted-foreground">Loading timesheets...</p>
              </CardContent>
            </Card>
          ) : fetchError ? (
            <Card>
              <CardContent className="py-8 flex flex-col items-center gap-4">
                <p className="text-sm text-destructive">{fetchError}</p>
              </CardContent>
            </Card>
          ) : sortedTimesheets.length === 0 ? (
            <Card>
              <CardContent className="py-8 flex flex-col items-center gap-4">
                <Clock className="size-8 text-muted-foreground" />
                <p className="text-sm text-muted-foreground">
                  No timesheet entries found.
                </p>
                <Button asChild size="sm">
                  <Link href="/timesheets/new">Log Your First Entry</Link>
                </Button>
              </CardContent>
            </Card>
          ) : (
            <div className="rounded-lg border">
              <div className="grid grid-cols-12 items-center gap-4 border-b bg-muted/40 px-4 py-2 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
                <div className="col-span-2">Date</div>
                <div className="col-span-3">Project</div>
                <div className="col-span-3">Task</div>
                <div className="col-span-1 text-right">Hours</div>
                <div className="col-span-1 text-center">Billable</div>
                <div className="col-span-2">Status</div>
              </div>
              <div className="divide-y">
                {sortedTimesheets.map((entry) => (
                  <Link
                    key={entry.id}
                    href={`/timesheets/${entry.id}`}
                    className="block"
                  >
                    <div className="grid grid-cols-12 items-center gap-4 px-4 py-3 text-sm hover:bg-muted/40 transition-colors cursor-pointer">
                      <div className="col-span-2 text-xs text-muted-foreground tabular-nums">
                        {formatDate(entry.date)}
                      </div>
                      <div className="col-span-3 text-xs font-medium truncate">
                        {entry.projectName}
                      </div>
                      <div className="col-span-3 text-xs text-muted-foreground truncate">
                        {entry.taskTitle}
                      </div>
                      <div className="col-span-1 text-right text-xs font-medium tabular-nums">
                        {entry.hours}h
                      </div>
                      <div className="col-span-1 text-center">
                        <span
                          className={`text-[10px] font-medium ${
                            entry.billable
                              ? "text-green-600 dark:text-green-400"
                              : "text-muted-foreground"
                          }`}
                        >
                          {entry.billable ? "Yes" : "No"}
                        </span>
                      </div>
                      <div className="col-span-2 flex items-center gap-2">
                        <Badge
                          variant="secondary"
                          className={`text-[11px] ${timesheetStatusColors[entry.status]}`}
                        >
                          {formatLabel(entry.status)}
                        </Badge>
                        {entry.status === "draft" && (
                          <Button
                            size="sm"
                            variant="outline"
                            className="h-6 text-[10px] px-2"
                            disabled={actionLoading === entry.id}
                            onClick={(e) => {
                              e.preventDefault();
                              handleSubmitEntry(entry.id);
                            }}
                          >
                            <Send className="mr-1 size-2.5" />
                            Submit
                          </Button>
                        )}
                      </div>
                    </div>
                  </Link>
                ))}
              </div>
            </div>
          )}
        </TabsContent>

        {canApprove && (
          <TabsContent value="pending-approval" className="space-y-4">
            {isLoadingData ? (
              <Card>
                <CardContent className="py-8 flex flex-col items-center gap-4">
                  <p className="text-sm text-muted-foreground">Loading pending approvals...</p>
                </CardContent>
              </Card>
            ) : pendingApprovals.length === 0 ? (
              <Card>
                <CardContent className="py-12 flex flex-col items-center gap-3">
                  <CheckCircle className="size-10 text-muted-foreground/50" />
                  <p className="text-sm font-medium text-muted-foreground">
                    All caught up!
                  </p>
                  <p className="text-xs text-muted-foreground">
                    No pending timesheets to review.
                  </p>
                </CardContent>
              </Card>
            ) : (
              <div className="rounded-lg border">
                <div className="grid grid-cols-12 items-center gap-4 border-b bg-muted/40 px-4 py-2 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
                  <div className="col-span-2">Submitted By</div>
                  <div className="col-span-2">Project</div>
                  <div className="col-span-2">Task</div>
                  <div className="col-span-2">Description</div>
                  <div className="col-span-1 text-right">Hours</div>
                  <div className="col-span-1 text-center">Billable</div>
                  <div className="col-span-2 text-right">Actions</div>
                </div>
                <div className="divide-y">
                  {pendingApprovals.map((entry) => (
                    <div
                      key={entry.id}
                      className="grid grid-cols-12 items-center gap-4 px-4 py-2.5 text-sm hover:bg-muted/30 transition-colors"
                    >
                      <div className="col-span-2">
                        <span className="text-xs font-medium truncate block">
                          {entry.userName}
                        </span>
                        <span className="text-[10px] text-muted-foreground">
                          {entry.userRole === "team_member"
                            ? entry.userJobTitle ?? "Team Member"
                            : formatLabel(entry.userRole)}
                        </span>
                      </div>
                      <div className="col-span-2 text-xs font-medium truncate">
                        {entry.projectName}
                      </div>
                      <div className="col-span-2 text-xs text-muted-foreground truncate">
                        {entry.taskTitle}
                      </div>
                      <div className="col-span-2 text-xs text-muted-foreground truncate">
                        {entry.description}
                      </div>
                      <div className="col-span-1 text-right text-xs font-medium tabular-nums">
                        {entry.hours}h
                      </div>
                      <div className="col-span-1 text-center">
                        <span
                          className={`text-[10px] font-medium ${
                            entry.billable
                              ? "text-green-600 dark:text-green-400"
                              : "text-muted-foreground"
                          }`}
                        >
                          {entry.billable ? "Yes" : "No"}
                        </span>
                      </div>
                      <div className="col-span-2 flex justify-end gap-1.5">
                        {rejectDialogEntryId === entry.id ? (
                          <>
                            <Input
                              placeholder="Reason..."
                              value={rejectReason}
                              onChange={(e) => setRejectReason(e.target.value)}
                              className="h-7 w-32 text-[11px]"
                              autoFocus
                            />
                            <Button
                              size="sm"
                              variant="destructive"
                              className="h-7 text-[11px]"
                              disabled={!rejectReason.trim() || actionLoading === entry.id}
                              onClick={() => handleReject(entry.id)}
                            >
                              Confirm
                            </Button>
                            <Button
                              size="sm"
                              variant="ghost"
                              className="h-7 text-[11px]"
                              onClick={() => {
                                setRejectDialogEntryId(null);
                                setRejectReason("");
                              }}
                            >
                              Cancel
                            </Button>
                          </>
                        ) : (
                          <>
                            <Button
                              size="sm"
                              variant="outline"
                              className="h-7 text-[11px]"
                              disabled={actionLoading === entry.id}
                              onClick={() => handleApprove(entry.id)}
                            >
                              <CheckCircle className="mr-1 size-3" />
                              Approve
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              className="h-7 text-[11px] text-destructive hover:text-destructive"
                              onClick={() => setRejectDialogEntryId(entry.id)}
                            >
                              <XCircle className="mr-1 size-3" />
                              Reject
                            </Button>
                            <Button
                              size="sm"
                              variant="ghost"
                              className="h-7 text-[11px]"
                              asChild
                            >
                              <Link href={`/timesheets/${entry.id}`}>Details</Link>
                            </Button>
                          </>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </TabsContent>
        )}
      </Tabs>
    </div>
  );
}
