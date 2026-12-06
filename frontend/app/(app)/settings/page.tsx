"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { listUsersAction, type User } from "@/actions/users";
import Link from "next/link";

type UserRole =
  | "agency_owner"
  | "ops_admin"
  | "project_manager"
  | "team_member"
  | "client";

import {
  Breadcrumb,
  BreadcrumbList,
  BreadcrumbItem,
  BreadcrumbPage,
} from "@/components/ui/breadcrumb";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Field, FieldGroup, FieldSet, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertTitle, AlertDescription } from "@/components/ui/alert";

function formatRole(role: UserRole): string {
  return role
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

export default function SettingsPage() {
  const { user, updatePassword } = useAuth();
  const router = useRouter();

  // Profile state (read-only)
  const [profile, setProfile] = useState<{
    name: string;
    email: string;
    jobTitle: string | null;
    weeklyCapacity: number;
  } | null>(null);
  const [profileLoading, setProfileLoading] = useState(true);

  // Users list state for admin section
  const [users, setUsers] = useState<User[]>([]);
  const [usersLoading, setUsersLoading] = useState(false);

  // Password form state
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [passwordMessage, setPasswordMessage] = useState("");
  const [passwordError, setPasswordError] = useState("");

  // Redirect to sign-in if not authenticated
  useEffect(() => {
    if (!user) {
      router.push("/auth/signin");
    }
  }, [user, router]);

  // Fetch profile data
  useEffect(() => {
    async function fetchProfile() {
      if (!user) return;
      setProfileLoading(true);
      try {
        const response = await fetch(
          `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/auth/profile`,
          {
            method: "GET",
            credentials: "include",
          }
        );
        if (response.ok) {
          const data = await response.json();
          setProfile({
            name: data.name,
            email: data.email,
            jobTitle: data.job_title,
            weeklyCapacity: data.weekly_capacity,
          });
        }
      } catch (error) {
        console.error("Failed to fetch profile:", error);
      } finally {
        setProfileLoading(false);
      }
    }
    fetchProfile();
  }, [user]);

  // Fetch users list for admin section
  useEffect(() => {
    async function fetchUsers() {
      if (!user) return;
      const isAdmin = user.role === "ops_admin" || user.role === "agency_owner";
      if (!isAdmin) return;

      setUsersLoading(true);
      try {
        const result = await listUsersAction({ page_size: 100 });
        if (result.success && result.items) {
          setUsers(result.items);
        }
      } catch (error) {
        console.error("Failed to fetch users:", error);
      } finally {
        setUsersLoading(false);
      }
    }
    fetchUsers();
  }, [user]);

  if (!user) {
    return null;
  }

  const isAdmin = user.role === "ops_admin" || user.role === "agency_owner";
  const isClient = user.role === "client";

  async function handleChangePassword(e: React.FormEvent) {
    e.preventDefault();
    setPasswordMessage("");
    setPasswordError("");

    if (!currentPassword || !newPassword || !confirmPassword) {
      setPasswordError("All password fields are required.");
      return;
    }

    if (newPassword.length < 6) {
      setPasswordError("New password must be at least 6 characters.");
      return;
    }

    if (newPassword !== confirmPassword) {
      setPasswordError("New passwords do not match.");
      return;
    }

    const result = await updatePassword(currentPassword, newPassword);
    if (result.success) {
      setPasswordMessage(result.message || "Password updated successfully.");
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
    } else {
      setPasswordError(result.error || "Failed to change password.");
    }
  }

  return (
    <div className="flex flex-col gap-6 p-6">
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbPage>Settings</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      <div className="max-w-2xl space-y-6">
        {/* Section 1: Profile (Read-only) */}
        <Card>
          <CardHeader>
            <CardTitle className="text-xl">Profile</CardTitle>
            <CardDescription>
              View your profile information. Contact an administrator to make changes.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {profileLoading ? (
              <p className="text-muted-foreground">Loading profile...</p>
            ) : profile ? (
              <FieldSet>
                <FieldGroup>
                  <Field>
                    <FieldLabel htmlFor="name">Name</FieldLabel>
                    <Input
                      id="name"
                      value={profile.name}
                      disabled
                    />
                  </Field>

                  <Field>
                    <FieldLabel htmlFor="email">Email</FieldLabel>
                    <Input
                      id="email"
                      value={profile.email}
                      disabled
                    />
                  </Field>

                  {!isClient && (
                    <Field>
                      <FieldLabel htmlFor="jobTitle">Job Title</FieldLabel>
                      <Input
                        id="jobTitle"
                        value={profile.jobTitle || ""}
                        disabled
                        placeholder="Not set"
                      />
                    </Field>
                  )}

                  {!isClient && (
                    <Field>
                      <FieldLabel htmlFor="capacity">Weekly Capacity (hours)</FieldLabel>
                      <Input
                        id="capacity"
                        type="number"
                        value={profile.weeklyCapacity}
                        disabled
                      />
                    </Field>
                  )}
                </FieldGroup>
              </FieldSet>
            ) : (
              <p className="text-muted-foreground">Failed to load profile.</p>
            )}
          </CardContent>
        </Card>

        {/* Section 2: Change Password */}
        <Card>
          <CardHeader>
            <CardTitle className="text-xl">Change Password</CardTitle>
            <CardDescription>Update your account password.</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleChangePassword}>
              <FieldSet>
                <FieldGroup>
                  <Field>
                    <FieldLabel htmlFor="currentPassword">Current Password</FieldLabel>
                    <Input
                      id="currentPassword"
                      type="password"
                      value={currentPassword}
                      onChange={(e) => setCurrentPassword(e.target.value)}
                    />
                  </Field>

                  <Field>
                    <FieldLabel htmlFor="newPassword">New Password</FieldLabel>
                    <Input
                      id="newPassword"
                      type="password"
                      value={newPassword}
                      onChange={(e) => setNewPassword(e.target.value)}
                    />
                  </Field>

                  <Field>
                    <FieldLabel htmlFor="confirmPassword">Confirm New Password</FieldLabel>
                    <Input
                      id="confirmPassword"
                      type="password"
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                    />
                  </Field>

                  {passwordError && (
                    <Alert variant="destructive">
                      <AlertDescription>{passwordError}</AlertDescription>
                    </Alert>
                  )}

                  {passwordMessage && (
                    <Alert>
                      <AlertTitle>Success</AlertTitle>
                      <AlertDescription>{passwordMessage}</AlertDescription>
                    </Alert>
                  )}
                </FieldGroup>
              </FieldSet>
              <div className="mt-4 flex justify-end">
                <Button type="submit">Update Password</Button>
              </div>
            </form>
          </CardContent>
        </Card>

        {/* Section 3: Admin - Manage Users */}
        {isAdmin && (
          <Card>
            <CardHeader>
              <CardTitle className="text-xl">Manage Users</CardTitle>
              <CardDescription>View and manage all agency users.</CardDescription>
            </CardHeader>
            <CardContent>
              {usersLoading ? (
                <p className="text-muted-foreground">Loading users...</p>
              ) : (
                <div className="space-y-3">
                  {users.map((u) => (
                    <div key={u.id} className="flex items-center justify-between rounded-lg border p-3">
                      <div className="flex flex-col">
                        <span className="font-medium">{u.name}</span>
                        <span className="text-sm text-muted-foreground">{u.email}</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge variant="secondary">{formatRole(u.role as UserRole)}</Badge>
                        <Button asChild variant="outline" size="sm">
                          <Link href={`/team/member/${u.id}/edit`}>Edit</Link>
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}
