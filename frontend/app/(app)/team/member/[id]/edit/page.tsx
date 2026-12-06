"use client";

import { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { getUserByIdAction, updateUserAction, type User } from "@/actions/users";

type UserRole =
  | "agency_owner"
  | "ops_admin"
  | "project_manager"
  | "team_member"
  | "client";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  CardFooter,
} from "@/components/ui/card";
import { Field, FieldGroup, FieldSet, FieldLabel, FieldError } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem,
} from "@/components/ui/select";
import {
  Breadcrumb,
  BreadcrumbList,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbSeparator,
  BreadcrumbPage,
} from "@/components/ui/breadcrumb";
import { ArrowLeft } from "lucide-react";

const roles: UserRole[] = [
  "agency_owner",
  "ops_admin",
  "project_manager",
  "team_member",
  "client",
];

function formatLabel(str: string): string {
  return str
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

export default function EditMemberPage() {
  const params = useParams();
  const router = useRouter();
  const { user, isLoading: authLoading } = useAuth();

  const [member, setMember] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<UserRole>("team_member");
  const [jobTitle, setJobTitle] = useState("");
  const [weeklyCapacity, setWeeklyCapacity] = useState("48");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Check authorization
  useEffect(() => {
    if (!authLoading && !user) {
      router.push("/auth/signin");
    }
    if (!authLoading && user && user.role !== "agency_owner" && user.role !== "ops_admin") {
      router.push("/");
    }
  }, [user, authLoading, router]);

  // Fetch member data
  useEffect(() => {
    async function fetchMember() {
      if (!params.id) return;
      setLoading(true);
      setError(null);

      const result = await getUserByIdAction(params.id as string);
      if (result.success && result.user) {
        setMember(result.user);
        setName(result.user.name);
        setEmail(result.user.email);
        setRole(result.user.role as UserRole);
        setJobTitle(result.user.job_title || "");
        setWeeklyCapacity(result.user.weekly_capacity?.toString() || "48");
      } else {
        setError(result.error || "Failed to load member");
      }
      setLoading(false);
    }

    if (user && (user.role === "agency_owner" || user.role === "ops_admin")) {
      fetchMember();
    }
  }, [params.id, user]);

  if (authLoading || !user) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  if (user.role !== "agency_owner" && user.role !== "ops_admin") {
    return null;
  }

  if (loading) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading member data...</p>
      </div>
    );
  }

  if (error || !member) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4">
        <p className="text-muted-foreground">{error || "Team member not found."}</p>
        <Button asChild variant="outline">
          <Link href="/team">
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Team
          </Link>
        </Button>
      </div>
    );
  }

  function validate(): Record<string, string> {
    const errs: Record<string, string> = {};
    if (!name.trim()) errs.name = "Name is required.";
    if (!email.trim()) errs.email = "Email is required.";
    if (!weeklyCapacity || Number(weeklyCapacity) <= 0)
      errs.weeklyCapacity = "Weekly capacity must be a positive number.";
    return errs;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!member) return;
    const errs = validate();
    setErrors(errs);
    if (Object.keys(errs).length > 0) return;

    setIsSubmitting(true);

    try {
      const result = await updateUserAction(member.id, {
        name: name.trim(),
        email: email.trim(),
        role,
        job_title: jobTitle.trim() || null,
        weekly_capacity: Number(weeklyCapacity),
      });

      if (result.success) {
        router.push(`/team/member/${member.id}`);
      } else {
        setErrors({ submit: result.error || "Failed to update member" });
      }
    } catch (err) {
      setErrors({ submit: "An unexpected error occurred" });
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="flex flex-col gap-6 p-6">
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbLink asChild>
              <Link href="/team">Team</Link>
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbLink asChild>
              <Link href={`/team/member/${member.id}`}>{member.name}</Link>
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage>Edit</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      <form onSubmit={handleSubmit}>
        <Card className="max-w-2xl">
          <CardHeader>
            <CardTitle className="text-xl">Edit Team Member</CardTitle>
            <CardDescription>
              Update the details for {member.name}.
            </CardDescription>
          </CardHeader>

          <CardContent>
            <FieldSet>
              <FieldGroup>
                {/* Name */}
                <Field>
                  <FieldLabel htmlFor="name">Name</FieldLabel>
                  <Input
                    id="name"
                    placeholder="Full name"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                  />
                  <FieldError
                    errors={errors.name ? [{ message: errors.name }] : undefined}
                  />
                </Field>

                {/* Email */}
                <Field>
                  <FieldLabel htmlFor="email">Email</FieldLabel>
                  <Input
                    id="email"
                    type="email"
                    placeholder="email@example.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                  />
                  <FieldError
                    errors={errors.email ? [{ message: errors.email }] : undefined}
                  />
                </Field>

                {/* Role */}
                <Field>
                  <FieldLabel htmlFor="role">Role</FieldLabel>
                  <Select
                    value={role}
                    onValueChange={(v) => setRole(v as UserRole)}
                  >
                    <SelectTrigger id="role">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {roles.map((r) => (
                        <SelectItem key={r} value={r}>
                          {formatLabel(r)}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </Field>

                {/* Job Title */}
                <Field>
                  <FieldLabel htmlFor="jobTitle">Job Title</FieldLabel>
                  <Input
                    id="jobTitle"
                    placeholder="e.g. Designer, Developer"
                    value={jobTitle}
                    onChange={(e) => setJobTitle(e.target.value)}
                  />
                </Field>

                {/* Weekly Capacity */}
                <Field>
                  <FieldLabel htmlFor="weeklyCapacity">
                    Weekly Capacity (hours)
                  </FieldLabel>
                  <Input
                    id="weeklyCapacity"
                    type="number"
                    min="1"
                    placeholder="e.g. 48"
                    value={weeklyCapacity}
                    onChange={(e) => setWeeklyCapacity(e.target.value)}
                  />
                  <FieldError
                    errors={
                      errors.weeklyCapacity
                        ? [{ message: errors.weeklyCapacity }]
                        : undefined
                    }
                  />
                </Field>

                {/* Submit Error */}
                {errors.submit && (
                  <div className="rounded-md bg-destructive/15 p-3 text-sm text-destructive">
                    {errors.submit}
                  </div>
                )}
              </FieldGroup>
            </FieldSet>
          </CardContent>

          <CardFooter className="flex justify-end gap-3">
            <Button
              type="button"
              variant="outline"
              onClick={() => router.push(`/team/member/${member.id}`)}
              disabled={isSubmitting}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting ? "Saving..." : "Save Changes"}
            </Button>
          </CardFooter>
        </Card>
      </form>
    </div>
  );
}
