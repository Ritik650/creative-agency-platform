"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { getTeamMembersAction, type TeamMember } from "@/actions/users";

type UserRole =
  | "agency_owner"
  | "ops_admin"
  | "project_manager"
  | "team_member"
  | "client";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { Users, User as UserIcon } from "lucide-react";

const roleLabels: Record<UserRole, string> = {
  agency_owner: "Agency Owner",
  ops_admin: "Ops Admin",
  project_manager: "Project Manager",
  team_member: "Team Member",
  client: "Client",
};

const roleOrder: UserRole[] = [
  "agency_owner",
  "ops_admin",
  "project_manager",
  "team_member",
  "client",
];

export default function TeamPage() {
  const { user, isLoading } = useAuth();
  const router = useRouter();
  const [teamMembers, setTeamMembers] = useState<TeamMember[]>([]);
  const [dataLoading, setDataLoading] = useState(true);

  useEffect(() => {
    if (!isLoading && !user) {
      router.push("/auth/signin");
    }
    if (!isLoading && user && user.role !== "agency_owner" && user.role !== "ops_admin") {
      router.push("/");
    }
  }, [user, isLoading, router]);

  useEffect(() => {
    async function fetchData() {
      const result = await getTeamMembersAction();
      if (result.success && result.members) {
        setTeamMembers(result.members);
      }
      setDataLoading(false);
    }
    fetchData();
  }, []);

  if (isLoading || dataLoading || !user) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  if (user.role !== "agency_owner" && user.role !== "ops_admin") {
    return null;
  }

  // Group members by role
  const grouped: Partial<Record<UserRole, TeamMember[]>> = {};
  for (const role of roleOrder) {
    const members = teamMembers.filter((m) => m.role === role);
    if (members.length > 0) {
      grouped[role] = members;
    }
  }

  return (
    <div className="flex flex-col gap-6 p-6">
      <div className="flex items-center gap-3">
        <Users className="h-6 w-6" />
        <h1 className="text-2xl font-semibold">Team Members</h1>
      </div>

      <Separator />

      {roleOrder.map(
        (role) =>
          grouped[role] && (
            <div key={role} className="space-y-3">
              <div className="flex items-center gap-2">
                <UserIcon className="h-4 w-4 text-muted-foreground" />
                <h2 className="text-lg font-semibold">{roleLabels[role]}</h2>
                <Badge variant="secondary" className="text-[10px] px-1.5 py-0">
                  {grouped[role].length}
                </Badge>
              </div>

              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {grouped[role].map((member) => {
                  const util = member.utilizationPercent;
                  const barColor =
                    util > 100
                      ? "bg-red-500"
                      : util >= 80
                        ? "bg-yellow-500"
                        : "bg-green-500";

                  return (
                    <Link key={member.id} href={`/team/member/${member.id}`}>
                      <Card className="cursor-pointer transition-colors hover:bg-accent/50 h-full">
                        <CardHeader className="pb-2">
                          <CardTitle className="text-base flex items-center gap-2">
                            {member.name}
                            <Badge
                              variant="secondary"
                              className="text-[10px] px-1.5 py-0"
                            >
                              {roleLabels[member.role as UserRole]}
                            </Badge>
                          </CardTitle>
                          <p className="text-xs text-muted-foreground">
                            {member.email}
                          </p>
                          {member.jobTitle && (
                            <p className="text-xs text-muted-foreground">
                              {member.jobTitle}
                            </p>
                          )}
                        </CardHeader>
                        <CardContent className="space-y-2">
                          <div className="space-y-1">
                            <div className="flex items-center justify-between text-xs">
                              <span className="text-muted-foreground">
                                Capacity
                              </span>
                              <span className="font-medium tabular-nums">
                                {member.assignedHours}h / {member.weeklyCapacity}h
                                ({util}%)
                              </span>
                            </div>
                            <div className="h-1.5 w-full rounded-full bg-muted overflow-hidden">
                              <div
                                className={`h-full rounded-full transition-all ${barColor}`}
                                style={{
                                  width: `${Math.min(util, 100)}%`,
                                }}
                              />
                            </div>
                          </div>
                          <div className="flex items-center gap-3 text-xs text-muted-foreground pt-1">
                            <span>{member.taskCount} task{member.taskCount !== 1 && "s"}</span>
                            <span className="text-border">|</span>
                            <span>{member.projectCount} project{member.projectCount !== 1 && "s"}</span>
                          </div>
                        </CardContent>
                      </Card>
                    </Link>
                  );
                })}
              </div>
            </div>
          )
      )}
    </div>
  );
}
