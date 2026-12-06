"use client";

import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { createTimesheetAction, type CreateTimesheetRequest } from "@/actions/timesheets";
import { listUserProjectsAction, getProjectTasksAction, type Project, type ProjectTaskItem } from "@/actions/projects";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Checkbox } from "@/components/ui/checkbox";
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem,
} from "@/components/ui/select";
import { DatePicker } from "@/components/ui/date-picker";
import { ArrowLeft } from "lucide-react";
import { formatLabel } from "@/lib/utils";

function NewTimesheetForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { user, isLoading } = useAuth();

  const [projectId, setProjectId] = useState(
    searchParams.get("projectId") ?? ""
  );
  const [taskId, setTaskId] = useState(searchParams.get("taskId") ?? "");
  const [date, setDate] = useState("");
  const [hours, setHours] = useState("");
  const [description, setDescription] = useState("");
  const [billable, setBillable] = useState(true);
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  const [userProjects, setUserProjects] = useState<Project[]>([]);
  const [projectTasks, setProjectTasks] = useState<ProjectTaskItem[]>([]);
  const [isLoadingProjects, setIsLoadingProjects] = useState(true);
  const [isLoadingTasks, setIsLoadingTasks] = useState(false);

  useEffect(() => {
    if (!isLoading && !user) {
      router.push("/auth/signin");
    }
  }, [user, isLoading, router]);

  useEffect(() => {
    if (!user) return;

    async function fetchProjects() {
      setIsLoadingProjects(true);
      const result = await listUserProjectsAction();
      if (result.success && result.projects) {
        setUserProjects(result.projects);
      }
      setIsLoadingProjects(false);
    }

    fetchProjects();
  }, [user]);

  useEffect(() => {
    if (!projectId) {
      setProjectTasks([]);
      return;
    }

    async function fetchTasks() {
      setIsLoadingTasks(true);
      const result = await getProjectTasksAction(projectId);
      if (result.success && result.tasks) {
        setProjectTasks(result.tasks);
      } else {
        setProjectTasks([]);
      }
      setIsLoadingTasks(false);
    }

    fetchTasks();
    setTaskId("");
  }, [projectId]);

  if (isLoading || !user) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");

    if (!projectId) {
      setError("Please select a project.");
      return;
    }
    if (!taskId) {
      setError("Please select a task.");
      return;
    }
    if (!date) {
      setError("Please select a date.");
      return;
    }
    const hoursNum = Number(hours);
    if (isNaN(hoursNum) || hoursNum <= 0 || hoursNum > 24) {
      setError("Hours must be between 0.5 and 24.");
      return;
    }
    if (!description.trim()) {
      setError("Please enter a description.");
      return;
    }

    setIsSubmitting(true);

    const data: CreateTimesheetRequest = {
      projectId,
      taskId,
      date,
      hours: hoursNum,
      description: description.trim(),
      billable,
    };

    const result = await createTimesheetAction(data);

    if (result.success) {
      router.push("/timesheets");
    } else {
      setError(result.error || "Failed to create timesheet entry");
      setIsSubmitting(false);
    }
  }

  return (
    <div className="flex flex-col gap-6 p-6 max-w-2xl">
      <Button asChild variant="ghost" size="sm" className="w-fit -ml-2">
        <Link href="/timesheets">
          <ArrowLeft className="mr-2 h-4 w-4" />
          Back to Timesheets
        </Link>
      </Button>

      <Card>
        <CardHeader>
          <CardTitle>Log Time Entry</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-5">
            {error && (
              <div className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">
                {error}
              </div>
            )}

            <div className="space-y-1.5">
              <Label>Project *</Label>
              <Select
                value={projectId}
                onValueChange={(v) => {
                  setProjectId(v);
                  setTaskId("");
                }}
                disabled={isLoadingProjects}
              >
                <SelectTrigger>
                  <SelectValue placeholder={isLoadingProjects ? "Loading projects..." : "Select a project"} />
                </SelectTrigger>
                <SelectContent>
                  {userProjects.map((p) => (
                    <SelectItem key={p.id} value={p.id}>
                      {p.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-1.5">
              <Label>Task *</Label>
              <Select
                value={taskId}
                onValueChange={setTaskId}
                disabled={!projectId || isLoadingTasks}
              >
                <SelectTrigger>
                  <SelectValue
                    placeholder={
                      isLoadingTasks
                        ? "Loading tasks..."
                        : projectId
                          ? "Select a task"
                          : "Select a project first"
                    }
                  />
                </SelectTrigger>
                <SelectContent>
                  {projectTasks.map((t) => (
                    <SelectItem key={t.id} value={t.id}>
                      {t.title} ({formatLabel(t.status)})
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="grid gap-5 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label>Date *</Label>
                <DatePicker
                  value={date}
                  onChange={setDate}
                  placeholder="Select date"
                />
              </div>

              <div className="space-y-1.5">
                <Label>Hours *</Label>
                <Input
                  type="number"
                  min="0.5"
                  max="24"
                  step="0.5"
                  placeholder="e.g. 4"
                  value={hours}
                  onChange={(e) => setHours(e.target.value)}
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <Label>Description *</Label>
              <Textarea
                placeholder="What did you work on?"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                rows={3}
              />
            </div>

            <div className="flex items-center gap-2">
              <Checkbox
                id="billable"
                checked={billable}
                onCheckedChange={(checked) => setBillable(checked === true)}
              />
              <Label htmlFor="billable" className="cursor-pointer text-sm">
                Billable
              </Label>
            </div>

            <div className="flex gap-3 pt-2">
              <Button type="submit" disabled={isSubmitting}>
                {isSubmitting ? "Saving..." : "Save Entry"}
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => router.push("/timesheets")}
                disabled={isSubmitting}
              >
                Cancel
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}

export default function NewTimesheetPage() {
  return (
    <Suspense
      fallback={
        <div className="flex flex-1 items-center justify-center p-6">
          <p className="text-muted-foreground">Loading...</p>
        </div>
      }
    >
      <NewTimesheetForm />
    </Suspense>
  );
}
