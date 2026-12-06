"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { canCreateMilestone } from "@/lib/permissions";
import { listMilestonesAction, type ApiMilestone } from "@/actions/milestones";
import { AllMilestonesList } from "@/components/milestones/all-milestones-list";
import { Separator } from "@/components/ui/separator";
import { Button } from "@/components/ui/button";
import Link from "next/link";

export default function MilestonesPage() {
  const { user, isLoading: authLoading } = useAuth();
  const router = useRouter();
  const [milestones, setMilestones] = useState<ApiMilestone[]>([]);
  const [fetchError, setFetchError] = useState<string | null>(null);
  const [isFetching, setIsFetching] = useState(false);

  useEffect(() => {
    if (!authLoading && !user) {
      router.push("/auth/signin");
    }
  }, [user, authLoading, router]);

  useEffect(() => {
    if (!user) return;
    setIsFetching(true);
    listMilestonesAction().then((result) => {
      if (result.success && result.milestones) {
        setMilestones(result.milestones);
      } else {
        setFetchError(result.error ?? "Failed to load milestones");
      }
      setIsFetching(false);
    });
  }, [user]);

  if (authLoading || !user) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6 p-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Milestones</h1>
          <p className="text-sm text-muted-foreground">
            {user.role === "agency_owner" || user.role === "ops_admin"
              ? "All milestones across the agency."
              : user.role === "project_manager"
                ? "Milestones from your managed projects."
                : user.role === "team_member"
                  ? "Milestones from projects you contribute to."
                  : "Milestones from your client projects."}
          </p>
        </div>
        {canCreateMilestone(user.role) && (
          <Button asChild>
            <Link href="/milestones/new">New Milestone</Link>
          </Button>
        )}
      </div>

      <Separator />

      {isFetching ? (
        <p className="text-sm text-muted-foreground">Loading milestones...</p>
      ) : fetchError ? (
        <p className="text-sm text-destructive">{fetchError}</p>
      ) : milestones.length === 0 ? (
        <p className="text-sm text-muted-foreground">No milestones found.</p>
      ) : (
        <AllMilestonesList milestones={milestones} />
      )}
    </div>
  );
}
