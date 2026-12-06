"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { createClientAction } from "@/actions/clients";
import { createUserAction, listUsersAction, type User } from "@/actions/users";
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
import { Separator } from "@/components/ui/separator";
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem,
} from "@/components/ui/select";

type UserLinkMode = "none" | "existing" | "new";

export default function NewClientPage() {
  const { user, isLoading } = useAuth();
  const router = useRouter();

  const [name, setName] = useState("");
  const [industry, setIndustry] = useState("");
  const [contactName, setContactName] = useState("");
  const [contactEmail, setContactEmail] = useState("");
  const [contactPhone, setContactPhone] = useState("");
  const [address, setAddress] = useState("");
  const [userLinkMode, setUserLinkMode] = useState<UserLinkMode>("none");
  const [selectedUserId, setSelectedUserId] = useState("");
  const [userEmail, setUserEmail] = useState("");
  const [userPassword, setUserPassword] = useState("");
  const [userName, setUserName] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);

  const [existingClientUsers, setExistingClientUsers] = useState<User[]>([]);
  const [usersLoading, setUsersLoading] = useState(false);

  useEffect(() => {
    if (userLinkMode === "existing" && existingClientUsers.length === 0) {
      setUsersLoading(true);
      listUsersAction({ role: "client" }).then((result) => {
        if (result.success && result.items) {
          setExistingClientUsers(result.items);
        }
        setUsersLoading(false);
      });
    }
  }, [userLinkMode]);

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
        <p className="text-muted-foreground">You do not have permission to create clients.</p>
      </div>
    );
  }

  function validate(): Record<string, string> {
    const errs: Record<string, string> = {};
    if (!name.trim()) errs.name = "Client name is required.";
    if (!industry.trim()) errs.industry = "Industry is required.";
    if (!contactName.trim()) errs.contactName = "Contact name is required.";
    if (!contactEmail.trim()) errs.contactEmail = "Contact email is required.";
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(contactEmail)) errs.contactEmail = "Invalid email format.";
    if (!contactPhone.trim()) errs.contactPhone = "Contact phone is required.";
    if (!address.trim()) errs.address = "Address is required.";
    if (userLinkMode === "existing" && !selectedUserId) errs.selectedUserId = "Please select a user.";
    if (userLinkMode === "new") {
      if (!userName.trim()) errs.userName = "User name is required.";
      if (!userEmail.trim()) errs.userEmail = "User email is required.";
      else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(userEmail)) errs.userEmail = "Invalid email format.";
      if (!userPassword) errs.userPassword = "Password is required.";
      else if (userPassword.length < 4) errs.userPassword = "Password must be at least 4 characters.";
    }
    return errs;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const errs = validate();
    setErrors(errs);
    if (Object.keys(errs).length > 0) return;

    setIsSubmitting(true);
    setCreateError(null);

    try {
      let userId: string | null = null;

      if (userLinkMode === "existing") {
        userId = selectedUserId;
      } else if (userLinkMode === "new") {
        const userResult = await createUserAction({
          email: userEmail.trim(),
          password: userPassword,
          name: userName.trim(),
          role: "client",
        });

        if (!userResult.success) {
          setCreateError(userResult.error || "Failed to create client user.");
          setIsSubmitting(false);
          return;
        }
        userId = userResult.user?.id ?? null;
      }

      const clientResult = await createClientAction({
        name: name.trim(),
        industry: industry.trim(),
        contactName: contactName.trim(),
        contactEmail: contactEmail.trim(),
        contactPhone: contactPhone.trim(),
        address: address.trim(),
        userId,
      });

      if (clientResult.success) {
        router.push("/clients");
      } else {
        setCreateError(clientResult.error || "Failed to create client.");
        setIsSubmitting(false);
      }
    } catch {
      setCreateError("An unexpected error occurred.");
      setIsSubmitting(false);
    }
  }

  return (
    <div className="flex flex-col gap-6 p-6">
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbLink asChild>
              <Link href="/clients">Clients</Link>
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage>New Client</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      <form onSubmit={handleSubmit}>
        <Card className="max-w-2xl">
          <CardHeader>
            <CardTitle className="text-xl">Create New Client</CardTitle>
            <CardDescription>
              Fill in the details below to add a new client company.
            </CardDescription>
          </CardHeader>

          <CardContent>
            <FieldSet>
              <FieldGroup>
                <Field>
                  <FieldLabel htmlFor="name">Client Name</FieldLabel>
                  <Input
                    id="name"
                    placeholder="e.g. Acme Corp"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                  />
                  <FieldError errors={errors.name ? [{ message: errors.name }] : undefined} />
                </Field>

                <Field>
                  <FieldLabel htmlFor="industry">Industry</FieldLabel>
                  <Input
                    id="industry"
                    placeholder="e.g. Technology"
                    value={industry}
                    onChange={(e) => setIndustry(e.target.value)}
                  />
                  <FieldError errors={errors.industry ? [{ message: errors.industry }] : undefined} />
                </Field>

                <Separator />

                <Field>
                  <FieldLabel htmlFor="contactName">Contact Name</FieldLabel>
                  <Input
                    id="contactName"
                    placeholder="e.g. Jane Smith"
                    value={contactName}
                    onChange={(e) => setContactName(e.target.value)}
                  />
                  <FieldError errors={errors.contactName ? [{ message: errors.contactName }] : undefined} />
                </Field>

                <div className="flex gap-4">
                  <Field className="flex-1">
                    <FieldLabel htmlFor="contactEmail">Contact Email</FieldLabel>
                    <Input
                      id="contactEmail"
                      type="email"
                      placeholder="e.g. jane@acme.com"
                      value={contactEmail}
                      onChange={(e) => setContactEmail(e.target.value)}
                    />
                    <FieldError errors={errors.contactEmail ? [{ message: errors.contactEmail }] : undefined} />
                  </Field>
                  <Field className="flex-1">
                    <FieldLabel htmlFor="contactPhone">Contact Phone</FieldLabel>
                    <Input
                      id="contactPhone"
                      placeholder="e.g. +1 555-0123"
                      value={contactPhone}
                      onChange={(e) => setContactPhone(e.target.value)}
                    />
                    <FieldError errors={errors.contactPhone ? [{ message: errors.contactPhone }] : undefined} />
                  </Field>
                </div>

                <Field>
                  <FieldLabel htmlFor="address">Address</FieldLabel>
                  <Input
                    id="address"
                    placeholder="e.g. 123 Main St, City, Country"
                    value={address}
                    onChange={(e) => setAddress(e.target.value)}
                  />
                  <FieldError errors={errors.address ? [{ message: errors.address }] : undefined} />
                </Field>

                <Separator />

                <Field>
                  <FieldLabel htmlFor="userLinkMode">Link Client User</FieldLabel>
                  <Select value={userLinkMode} onValueChange={(v) => setUserLinkMode(v as UserLinkMode)}>
                    <SelectTrigger id="userLinkMode">
                      <SelectValue placeholder="No user account" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="none">No user account</SelectItem>
                      <SelectItem value="existing">Link existing user</SelectItem>
                      <SelectItem value="new">Create new user</SelectItem>
                    </SelectContent>
                  </Select>
                </Field>

                {userLinkMode === "existing" && (
                  <>
                    <Field>
                      <FieldLabel htmlFor="existingUser">Select Client User</FieldLabel>
                      {usersLoading ? (
                        <p className="text-sm text-muted-foreground">Loading users...</p>
                      ) : existingClientUsers.length === 0 ? (
                        <p className="text-sm text-muted-foreground">No client users found. Create a new one instead.</p>
                      ) : (
                        <Select value={selectedUserId} onValueChange={setSelectedUserId}>
                          <SelectTrigger id="existingUser">
                            <SelectValue placeholder="Select a client user" />
                          </SelectTrigger>
                          <SelectContent>
                            {existingClientUsers.map((u) => (
                              <SelectItem key={u.id} value={u.id}>
                                {u.name} ({u.email})
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      )}
                      <FieldError errors={errors.selectedUserId ? [{ message: errors.selectedUserId }] : undefined} />
                    </Field>
                  </>
                )}

                {userLinkMode === "new" && (
                  <>
                    <Field>
                      <FieldLabel htmlFor="userName">User Name</FieldLabel>
                      <Input
                        id="userName"
                        placeholder="e.g. Jane Smith"
                        value={userName}
                        onChange={(e) => setUserName(e.target.value)}
                      />
                      <FieldError errors={errors.userName ? [{ message: errors.userName }] : undefined} />
                    </Field>
                    <Field>
                      <FieldLabel htmlFor="userEmail">User Email</FieldLabel>
                      <Input
                        id="userEmail"
                        type="email"
                        placeholder="e.g. jane@acme.com"
                        value={userEmail}
                        onChange={(e) => setUserEmail(e.target.value)}
                      />
                      <FieldError errors={errors.userEmail ? [{ message: errors.userEmail }] : undefined} />
                    </Field>
                    <Field>
                      <FieldLabel htmlFor="userPassword">Password</FieldLabel>
                      <Input
                        id="userPassword"
                        type="password"
                        placeholder="Min 4 characters"
                        value={userPassword}
                        onChange={(e) => setUserPassword(e.target.value)}
                      />
                      <FieldError errors={errors.userPassword ? [{ message: errors.userPassword }] : undefined} />
                    </Field>
                  </>
                )}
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
              onClick={() => router.push("/clients")}
              disabled={isSubmitting}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting ? "Creating..." : "Create Client"}
            </Button>
          </CardFooter>
        </Card>
      </form>
    </div>
  );
}
