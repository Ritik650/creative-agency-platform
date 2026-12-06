"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { createUserAction } from "@/actions/users";
import type { CreateUserResult } from "@/actions/users";
import Link from "next/link";

import {
  Breadcrumb,
  BreadcrumbList,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbSeparator,
  BreadcrumbPage,
} from "@/components/ui/breadcrumb";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/card";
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

const ROLES = [
  { value: "agency_owner", label: "Agency Owner" },
  { value: "ops_admin", label: "Ops Admin" },
  { value: "project_manager", label: "Project Manager" },
  { value: "team_member", label: "Team Member" },
  { value: "client", label: "Client" },
] as const;

function formatLabel(str: string): string {
  return str
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

export default function NewUserPage() {
  const { user, isLoading } = useAuth();
  const router = useRouter();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [name, setName] = useState("");
  const [role, setRole] = useState("");
  const [weeklyCapacity, setWeeklyCapacity] = useState("48");
  const [jobTitle, setJobTitle] = useState("");
  const [avatar, setAvatar] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);

  if (isLoading) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  if (!user) {
    router.push("/auth/signin");
    return null;
  }

  const canCreate = user.role === "agency_owner" || user.role === "ops_admin";

  if (!canCreate) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">You do not have permission to create users.</p>
      </div>
    );
  }

  function validate(): Record<string, string> {
    const errs: Record<string, string> = {};
    if (!name.trim()) errs.name = "Name is required.";
    if (!email.trim()) errs.email = "Email is required.";
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) errs.email = "Invalid email format.";
    if (!password) errs.password = "Password is required.";
    else if (password.length < 4) errs.password = "Password must be at least 4 characters.";
    if (password !== confirmPassword) errs.confirmPassword = "Passwords do not match.";
    if (!role) errs.role = "Role is required.";
    if (weeklyCapacity && Number(weeklyCapacity) <= 0) errs.weeklyCapacity = "Must be a positive number.";
    return errs;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const errs = validate();
    setErrors(errs);
    if (Object.keys(errs).length > 0) return;

    setIsSubmitting(true);
    setCreateError(null);

    const result: CreateUserResult = await createUserAction({
      email: email.trim(),
      password,
      name: name.trim(),
      role,
      weekly_capacity: weeklyCapacity ? Number(weeklyCapacity) : undefined,
      job_title: role === "team_member" && jobTitle.trim() ? jobTitle.trim() : null,
      avatar: avatar.trim() || null,
    });

    if (result.success) {
      router.push("/team");
    } else {
      setCreateError(result.error || "Failed to create user");
      setIsSubmitting(false);
    }
  }

  return (
    <div className="flex flex-col gap-6 p-6">
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbLink asChild>
              <Link href="/team">Teams</Link>
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage>New User</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      <form onSubmit={handleSubmit}>
        <Card className="max-w-2xl">
          <CardHeader>
            <CardTitle className="text-xl">Create New User</CardTitle>
            <CardDescription>
              Fill in the details below to add a new user to the system.
            </CardDescription>
          </CardHeader>

          <CardContent>
            <FieldSet>
              <FieldGroup>
                <Field>
                  <FieldLabel htmlFor="name">Name</FieldLabel>
                  <Input
                    id="name"
                    placeholder="e.g. John Doe"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                  />
                  <FieldError errors={errors.name ? [{ message: errors.name }] : undefined} />
                </Field>

                <Field>
                  <FieldLabel htmlFor="email">Email</FieldLabel>
                  <Input
                    id="email"
                    type="email"
                    placeholder="e.g. john@example.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                  />
                  <FieldError errors={errors.email ? [{ message: errors.email }] : undefined} />
                </Field>

                <div className="flex gap-4">
                  <Field className="flex-1">
                    <FieldLabel htmlFor="password">Password</FieldLabel>
                    <Input
                      id="password"
                      type="password"
                      placeholder="Min 4 characters"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                    />
                    <FieldError errors={errors.password ? [{ message: errors.password }] : undefined} />
                  </Field>
                  <Field className="flex-1">
                    <FieldLabel htmlFor="confirmPassword">Confirm Password</FieldLabel>
                    <Input
                      id="confirmPassword"
                      type="password"
                      placeholder="Re-enter password"
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                    />
                    <FieldError errors={errors.confirmPassword ? [{ message: errors.confirmPassword }] : undefined} />
                  </Field>
                </div>

                <Field>
                  <FieldLabel htmlFor="role">Role</FieldLabel>
                  <Select value={role} onValueChange={(v) => setRole(v)}>
                    <SelectTrigger id="role">
                      <SelectValue placeholder="Select a role" />
                    </SelectTrigger>
                    <SelectContent>
                      {ROLES.map((r) => (
                        <SelectItem key={r.value} value={r.value}>
                          {r.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <FieldError errors={errors.role ? [{ message: errors.role }] : undefined} />
                </Field>

                <div className="flex gap-4">
                  <Field className="flex-1">
                    <FieldLabel htmlFor="weeklyCapacity">Weekly Capacity (hours)</FieldLabel>
                    <Input
                      id="weeklyCapacity"
                      type="number"
                      min="1"
                      placeholder="48"
                      value={weeklyCapacity}
                      onChange={(e) => setWeeklyCapacity(e.target.value)}
                    />
                    <FieldError errors={errors.weeklyCapacity ? [{ message: errors.weeklyCapacity }] : undefined} />
                  </Field>
                  {role === "team_member" && (
                    <Field className="flex-1">
                      <FieldLabel htmlFor="jobTitle">Job Title</FieldLabel>
                      <Input
                        id="jobTitle"
                        placeholder="e.g. Frontend Developer"
                        value={jobTitle}
                        onChange={(e) => setJobTitle(e.target.value)}
                      />
                    </Field>
                  )}
                </div>

                <Field>
                  <FieldLabel htmlFor="avatar">Avatar URL</FieldLabel>
                  <Input
                    id="avatar"
                    placeholder="https://example.com/avatar.png"
                    value={avatar}
                    onChange={(e) => setAvatar(e.target.value)}
                  />
                </Field>
              </FieldGroup>
            </FieldSet>
          </CardContent>

          {createError && (
            <div className="mb-4 p-4 border border-red-500 bg-red-50 text-red-900 rounded">
              {createError}
            </div>
          )}

          <CardFooter className="flex justify-end gap-3">
            <Button
              type="button"
              variant="outline"
              onClick={() => router.push("/team")}
              disabled={isSubmitting}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting ? "Creating..." : "Create User"}
            </Button>
          </CardFooter>
        </Card>
      </form>
    </div>
  );
}
