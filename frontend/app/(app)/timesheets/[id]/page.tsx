"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { formatLabel, timesheetStatusColors } from "@/lib/utils";
import {
  getTimesheetDetailAction,
  submitTimesheetAction,
  approveTimesheetAction,
  rejectTimesheetAction,
} from "@/actions/timesheets";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  ArrowLeft,
  Clock,
  User,
  FolderKanban,
  CheckSquare,
  Send,
  CheckCircle,
  XCircle,
} from "lucide-react";

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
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

interface TimesheetDetail {
  id: string;
  userId: string;
  userName: string;
  taskId: string;
  taskTitle: string;
  projectId: string;
  projectName: string;
  date: string;
  hours: number;
  description: string;
  billable: boolean;
  status: string;
  approvedBy: string | null;
  approvedByName: string | null;
  submittedAt: string | null;
  rejectedReason: string | null;
}

export default function TimesheetDetailPage() {
  const params = useParams();
  const router = useRouter();
  const { user, isLoading } = useAuth();
  const [rejectReason, setRejectReason] = useState("");
  const [showRejectForm, setShowRejectForm] = useState(false);
  const [entry, setEntry] = useState<TimesheetDetail | null>(null);
  const [isLoadingData, setIsLoadingData] = useState(true);
  const [fetchError, setFetchError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (!isLoading && !user) {
      router.push("/auth/signin");
    }
  }, [user, isLoading, router]);

  useEffect(() => {
    if (!user || !params.id) return;

    async function fetchEntry() {
      setIsLoadingData(true);
      setFetchError(null);
      const result = await getTimesheetDetailAction(params.id as string);
      if (result.success && result.timesheet) {
        setEntry(result.timesheet);
      } else {
        setFetchError(result.error || "Failed to load timesheet");
      }
      setIsLoadingData(false);
    }

    fetchEntry();
  }, [user, params.id]);

  useEffect(() => {
    if (entry) {
      document.title = `Timesheet Entry | Project Manager`;
    }
  }, [entry]);

  if (isLoading || !user) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  if (isLoadingData) {
    return (
      <div className="flex flex-1 items-center justify-center p-6">
        <p className="text-muted-foreground">Loading timesheet...</p>
      </div>
    );
  }

  if (fetchError || !entry) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-muted-foreground">{fetchError || "Timesheet entry not found."}</p>
        <Button asChild variant="outline">
          <Link href="/timesheets">
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Timesheets
          </Link>
        </Button>
      </div>
    );
  }

  const isOwner = user.id === entry.userId;
  const canApprove =
    user.role === "agency_owner" ||
    user.role === "ops_admin" ||
    (user.role === "project_manager" && !isOwner);

  async function handleSubmit() {
    if (!entry) return;
    setIsSubmitting(true);
    const result = await submitTimesheetAction(entry.id);
    if (result.success && result.timesheet) {
      setEntry({ ...entry, status: result.timesheet.status, submittedAt: result.timesheet.submittedAt });
    } else {
      alert(result.error || "Failed to submit timesheet");
    }
    setIsSubmitting(false);
  }

  async function handleApprove() {
    if (!entry) return;
    setIsSubmitting(true);
    const result = await approveTimesheetAction(entry.id);
    if (result.success && result.timesheet) {
      setEntry({
        ...entry,
        status: result.timesheet!.status,
        approvedBy: result.timesheet!.approvedBy,
      });
      const detailResult = await getTimesheetDetailAction(entry.id);
      if (detailResult.success && detailResult.timesheet) {
        setEntry(detailResult.timesheet);
      }
    } else {
      alert(result.error || "Failed to approve timesheet");
    }
    setIsSubmitting(false);
  }

  async function handleReject() {
    if (!entry || !rejectReason.trim()) return;
    setIsSubmitting(true);
    const result = await rejectTimesheetAction(entry.id, rejectReason.trim());
    if (result.success && result.timesheet) {
      setShowRejectForm(false);
      setRejectReason("");
      const detailResult = await getTimesheetDetailAction(entry.id);
      if (detailResult.success && detailResult.timesheet) {
        setEntry(detailResult.timesheet);
      }
    } else {
      alert(result.error || "Failed to reject timesheet");
    }
    setIsSubmitting(false);
  }

  return (
    <div className="flex flex-col gap-6 p-6 max-w-2xl">
      <Button asChild variant="ghost" size="sm" className="w-fit -ml-2">
        <Link href="/timesheets">
          <ArrowLeft className="mr-2 h-4 w-4" />
          Back to Timesheets
        </Link>
      </Button>

      <div className="space-y-1">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-semibold">Timesheet Entry</h1>
          <Badge
            variant="secondary"
            className={`text-xs ${timesheetStatusColors[entry.status as keyof typeof timesheetStatusColors] || ""}`}
          >
            {formatLabel(entry.status)}
          </Badge>
        </div>
        <p className="text-sm text-muted-foreground">
          {formatDate(entry.date)} &middot; {entry.hours}h
        </p>
      </div>

      <Separator />

      <div className="grid gap-4 sm:grid-cols-2">
        <Card className="gap-2">
          <CardHeader className="py-0 px-4">
            <CardDescription className="flex items-center gap-1.5">
              <User className="size-3.5" />
              Logged By
            </CardDescription>
          </CardHeader>
          <CardContent className="py-0 px-4">
            <p className="text-sm font-medium">{entry.userName}</p>
          </CardContent>
        </Card>

        <Card className="gap-2">
          <CardHeader className="py-0 px-4">
            <CardDescription className="flex items-center gap-1.5">
              <Clock className="size-3.5" />
              Hours
            </CardDescription>
          </CardHeader>
          <CardContent className="py-0 px-4">
            <p className="text-2xl font-semibold tabular-nums">{entry.hours}h</p>
            <p className="text-xs text-muted-foreground">
              {entry.billable ? "Billable" : "Non-billable"}
            </p>
          </CardContent>
        </Card>

        <Card className="gap-2">
          <CardHeader className="py-0 px-4">
            <CardDescription className="flex items-center gap-1.5">
              <FolderKanban className="size-3.5" />
              Project
            </CardDescription>
          </CardHeader>
          <CardContent className="py-0 px-4">
            <p className="text-sm font-medium">{entry.projectName}</p>
          </CardContent>
        </Card>

        <Card className="gap-2">
          <CardHeader className="py-0 px-4">
            <CardDescription className="flex items-center gap-1.5">
              <CheckSquare className="size-3.5" />
              Task
            </CardDescription>
          </CardHeader>
          <CardContent className="py-0 px-4">
            <p className="text-sm font-medium">{entry.taskTitle}</p>
          </CardContent>
        </Card>
      </div>

      <Card className="gap-2">
        <CardHeader className="py-0 px-4">
          <CardDescription>Description</CardDescription>
        </CardHeader>
        <CardContent className="py-0 px-4">
          <p className="text-sm">{entry.description}</p>
        </CardContent>
      </Card>

      {(entry.status === "approved" || entry.status === "rejected") && entry.approvedByName && (
        <Card className="gap-2">
          <CardHeader className="py-0 px-4">
            <CardDescription>
              {entry.status === "approved" ? "Approved By" : "Rejected By"}
            </CardDescription>
          </CardHeader>
          <CardContent className="py-0 px-4 space-y-1">
            <p className="text-sm font-medium">{entry.approvedByName}</p>
            {entry.submittedAt && (
              <p className="text-xs text-muted-foreground">
                Submitted: {formatDateTime(entry.submittedAt)}
              </p>
            )}
            {entry.status === "rejected" && entry.rejectedReason && (
              <div className="mt-2 rounded-md bg-destructive/10 px-3 py-2">
                <p className="text-xs font-medium text-destructive">Rejection Reason</p>
                <p className="text-sm text-destructive/80">{entry.rejectedReason}</p>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {entry.status === "submitted" && entry.submittedAt && (
        <p className="text-xs text-muted-foreground">
          Submitted on {formatDateTime(entry.submittedAt)}
        </p>
      )}

      <div className="flex flex-wrap gap-3">
        {entry.status === "draft" && isOwner && (
          <Button onClick={handleSubmit} disabled={isSubmitting}>
            <Send className="mr-2 h-4 w-4" />
            {isSubmitting ? "Submitting..." : "Submit for Approval"}
          </Button>
        )}

        {entry.status === "submitted" && canApprove && (
          <>
            <Button onClick={handleApprove} disabled={isSubmitting}>
              <CheckCircle className="mr-2 h-4 w-4" />
              Approve
            </Button>
            {!showRejectForm ? (
              <Button
                variant="outline"
                className="text-destructive hover:text-destructive"
                onClick={() => setShowRejectForm(true)}
                disabled={isSubmitting}
              >
                <XCircle className="mr-2 h-4 w-4" />
                Reject
              </Button>
            ) : (
              <div className="flex items-center gap-2">
                <div className="space-y-1">
                  <Label className="text-xs">Reason</Label>
                  <Input
                    placeholder="Reason for rejection..."
                    value={rejectReason}
                    onChange={(e) => setRejectReason(e.target.value)}
                    className="w-64"
                  />
                </div>
                <Button
                  variant="destructive"
                  disabled={!rejectReason.trim() || isSubmitting}
                  onClick={handleReject}
                  className="mt-4"
                >
                  Confirm Reject
                </Button>
                <Button
                  variant="ghost"
                  onClick={() => {
                    setShowRejectForm(false);
                    setRejectReason("");
                  }}
                  className="mt-4"
                  disabled={isSubmitting}
                >
                  Cancel
                </Button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
