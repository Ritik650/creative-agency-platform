"use client";

import { useEffect, useState, use } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import {
  getClientAction,
  updateClientAction,
  deleteClientAction,
  type Client,
} from "@/actions/clients";
import {
  getUserByIdAction,
  createUserAction,
  listUsersAction,
  type User,
} from "@/actions/users";
import { Building2, Trash2, Save, Link2, Unlink, UserPlus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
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
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem,
} from "@/components/ui/select";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
  DialogClose,
} from "@/components/ui/dialog";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

type UserLinkMode = "none" | "existing" | "new";

export default function ClientDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { user, isLoading } = useAuth();
  const router = useRouter();

  const [client, setClient] = useState<Client | null>(null);
  const [linkedUser, setLinkedUser] = useState<User | null>(null);
  const [dataLoading, setDataLoading] = useState(true);

  const [name, setName] = useState("");
  const [industry, setIndustry] = useState("");
  const [contactName, setContactName] = useState("");
  const [contactEmail, setContactEmail] = useState("");
  const [contactPhone, setContactPhone] = useState("");
  const [address, setAddress] = useState("");
  const [status, setStatus] = useState("");

  const [isSaving, setIsSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [saveSuccess, setSaveSuccess] = useState(false);

  const [showLinkUser, setShowLinkUser] = useState(false);
  const [userLinkMode, setUserLinkMode] = useState<UserLinkMode>("existing");
  const [selectedUserId, setSelectedUserId] = useState("");
  const [newUserName, setNewUserName] = useState("");
  const [newUserEmail, setNewUserEmail] = useState("");
  const [newUserPassword, setNewUserPassword] = useState("");
  const [isLinkingUser, setIsLinkingUser] = useState(false);
  const [linkUserError, setLinkUserError] = useState<string | null>(null);

  const [existingClientUsers, setExistingClientUsers] = useState<User[]>([]);
  const [usersLoading, setUsersLoading] = useState(false);

  const [isDeleting, setIsDeleting] = useState(false);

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
      const result = await getClientAction(id);
      if (result.success && result.client) {
        const c = result.client;
        setClient(c);
        setName(c.name);
        setIndustry(c.industry);
        setContactName(c.contactName);
        setContactEmail(c.contactEmail);
        setContactPhone(c.contactPhone);
        setAddress(c.address);
        setStatus(c.status);

        if (c.userId) {
          const userResult = await getUserByIdAction(c.userId);
          if (userResult.success && userResult.user) {
            setLinkedUser(userResult.user);
          }
        }
      }
      setDataLoading(false);
    }
    fetchData();
  }, [id]);

  useEffect(() => {
    if (showLinkUser && userLinkMode === "existing" && existingClientUsers.length === 0) {
      setUsersLoading(true);
      listUsersAction({ role: "client" }).then((result) => {
        if (result.success && result.items) {
          setExistingClientUsers(result.items);
        }
        setUsersLoading(false);
      });
    }
  }, [showLinkUser, userLinkMode]);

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

  if (!client) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Client not found.</p>
      </div>
    );
  }

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setIsSaving(true);
    setSaveError(null);
    setSaveSuccess(false);

    const result = await updateClientAction(id, {
      name: name.trim(),
      industry: industry.trim(),
      contactName: contactName.trim(),
      contactEmail: contactEmail.trim(),
      contactPhone: contactPhone.trim(),
      address: address.trim(),
      status,
    });

    if (result.success) {
      setClient(result.client ?? null);
      setSaveSuccess(true);
    } else {
      setSaveError(result.error || "Failed to update client.");
    }
    setIsSaving(false);
  }

  async function handleLinkUser() {
    setIsLinkingUser(true);
    setLinkUserError(null);

    try {
      let userId: string | null = null;

      if (userLinkMode === "existing") {
        if (!selectedUserId) {
          setLinkUserError("Please select a user.");
          setIsLinkingUser(false);
          return;
        }
        userId = selectedUserId;
      } else if (userLinkMode === "new") {
        if (!newUserName.trim() || !newUserEmail.trim() || !newUserPassword) {
          setLinkUserError("Please fill in all user fields.");
          setIsLinkingUser(false);
          return;
        }
        const userResult = await createUserAction({
          email: newUserEmail.trim(),
          password: newUserPassword,
          name: newUserName.trim(),
          role: "client",
        });

        if (!userResult.success) {
          setLinkUserError(userResult.error || "Failed to create user.");
          setIsLinkingUser(false);
          return;
        }
        userId = userResult.user?.id ?? null;
        setLinkedUser(userResult.user ?? null);
      }

      const linkResult = await updateClientAction(id, { userId });

      if (linkResult.success) {
        if (userLinkMode === "existing" && userId) {
          const userResult = await getUserByIdAction(userId);
          if (userResult.success && userResult.user) {
            setLinkedUser(userResult.user);
          }
        }
        setClient(linkResult.client ?? null);
        setShowLinkUser(false);
        setSelectedUserId("");
        setNewUserName("");
        setNewUserEmail("");
        setNewUserPassword("");
      } else {
        setLinkUserError(linkResult.error || "Failed to link user.");
      }
    } catch {
      setLinkUserError("An unexpected error occurred.");
    }
    setIsLinkingUser(false);
  }

  async function handleUnlinkUser() {
    if (!linkedUser) return;
    const result = await updateClientAction(id, { userId: null });
    if (result.success) {
      setLinkedUser(null);
      setClient(result.client ?? null);
    }
  }

  async function handleDelete() {
    setIsDeleting(true);
    const result = await deleteClientAction(id);
    if (result.success) {
      router.push("/clients");
    } else {
      alert(result.error || "Failed to delete client.");
    }
    setIsDeleting(false);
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
            <BreadcrumbPage>{client.name}</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Building2 className="h-6 w-6" />
          <h1 className="text-2xl font-semibold">{client.name}</h1>
          <Badge variant={status === "active" ? "default" : "secondary"}>
            {status}
          </Badge>
        </div>
        <Dialog>
          <DialogTrigger asChild>
            <Button variant="destructive" size="sm" disabled={isDeleting}>
              <Trash2 className="h-4 w-4 mr-1" />
              Delete
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Delete Client</DialogTitle>
              <DialogDescription>
                Are you sure you want to delete &ldquo;{client.name}&rdquo;? This action cannot be undone. Clients with active projects cannot be deleted.
              </DialogDescription>
            </DialogHeader>
            <DialogFooter>
              <DialogClose asChild>
                <Button variant="outline" disabled={isDeleting}>Cancel</Button>
              </DialogClose>
              <Button variant="destructive" onClick={handleDelete} disabled={isDeleting}>
                {isDeleting ? "Deleting..." : "Delete"}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>

      <Separator />

      <form onSubmit={handleSave}>
        <Card className="max-w-2xl">
          <CardHeader>
            <CardTitle className="text-lg">Client Details</CardTitle>
            <CardDescription>Update the client company information.</CardDescription>
          </CardHeader>
          <CardContent>
            <FieldSet>
              <FieldGroup>
                <div className="flex gap-4">
                  <Field className="flex-1">
                    <FieldLabel htmlFor="name">Client Name</FieldLabel>
                    <Input id="name" value={name} onChange={(e) => setName(e.target.value)} />
                  </Field>
                  <Field className="flex-1">
                    <FieldLabel htmlFor="industry">Industry</FieldLabel>
                    <Input id="industry" value={industry} onChange={(e) => setIndustry(e.target.value)} />
                  </Field>
                </div>

                <Separator />

                <div className="flex gap-4">
                  <Field className="flex-1">
                    <FieldLabel htmlFor="contactName">Contact Name</FieldLabel>
                    <Input id="contactName" value={contactName} onChange={(e) => setContactName(e.target.value)} />
                  </Field>
                  <Field className="flex-1">
                    <FieldLabel htmlFor="contactPhone">Contact Phone</FieldLabel>
                    <Input id="contactPhone" value={contactPhone} onChange={(e) => setContactPhone(e.target.value)} />
                  </Field>
                </div>
                <Field>
                  <FieldLabel htmlFor="contactEmail">Contact Email</FieldLabel>
                  <Input id="contactEmail" type="email" value={contactEmail} onChange={(e) => setContactEmail(e.target.value)} />
                </Field>
                <Field>
                  <FieldLabel htmlFor="address">Address</FieldLabel>
                  <Input id="address" value={address} onChange={(e) => setAddress(e.target.value)} />
                </Field>

                <Field>
                  <FieldLabel htmlFor="status">Status</FieldLabel>
                  <Select value={status} onValueChange={setStatus}>
                    <SelectTrigger id="status">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="active">Active</SelectItem>
                      <SelectItem value="inactive">Inactive</SelectItem>
                    </SelectContent>
                  </Select>
                </Field>
              </FieldGroup>
            </FieldSet>
          </CardContent>
          {saveError && (
            <div className="mx-6 mb-4 p-3 border border-red-500 bg-red-50 text-red-900 rounded text-sm">
              {saveError}
            </div>
          )}
          {saveSuccess && (
            <div className="mx-6 mb-4 p-3 border border-green-500 bg-green-50 text-green-900 rounded text-sm">
              Client updated successfully.
            </div>
          )}
          <CardFooter className="flex justify-end gap-3">
            <Button type="submit" disabled={isSaving}>
              <Save className="h-4 w-4 mr-1" />
              {isSaving ? "Saving..." : "Save Changes"}
            </Button>
          </CardFooter>
        </Card>
      </form>

      <Card className="max-w-2xl">
        <CardHeader>
          <CardTitle className="text-lg">Linked User Account</CardTitle>
          <CardDescription>
            Manage the login account associated with this client. Only users with the &ldquo;client&rdquo; role can be linked.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {linkedUser ? (
            <div className="space-y-4">
              <div className="rounded-md border">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Name</TableHead>
                      <TableHead>Email</TableHead>
                      <TableHead>Role</TableHead>
                      <TableHead className="w-[80px]">Action</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    <TableRow>
                      <TableCell className="font-medium">{linkedUser.name}</TableCell>
                      <TableCell>{linkedUser.email}</TableCell>
                      <TableCell>
                        <Badge variant="secondary">Client</Badge>
                      </TableCell>
                      <TableCell>
                        <Button variant="ghost" size="sm" onClick={handleUnlinkUser}>
                          <Unlink className="h-4 w-4 mr-1" />
                          Unlink
                        </Button>
                      </TableCell>
                    </TableRow>
                  </TableBody>
                </Table>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              <p className="text-sm text-muted-foreground">
                No user account is linked to this client. Link an existing client user or create a new one to allow client portal access.
              </p>

              {!showLinkUser ? (
                <Button variant="outline" onClick={() => setShowLinkUser(true)}>
                  <Link2 className="h-4 w-4 mr-1" />
                  Link / Create User
                </Button>
              ) : (
                <div className="space-y-4 rounded-md border p-4">
                  <div className="flex items-center justify-between">
                    <p className="text-sm font-medium">Link User Account</p>
                    <Button variant="ghost" size="sm" onClick={() => { setShowLinkUser(false); setLinkUserError(null); }}>
                      Cancel
                    </Button>
                  </div>

                  <Field>
                    <FieldLabel htmlFor="userLinkMode">Link Method</FieldLabel>
                    <Select value={userLinkMode} onValueChange={(v) => setUserLinkMode(v as UserLinkMode)}>
                      <SelectTrigger id="userLinkMode">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="existing">Link existing user</SelectItem>
                        <SelectItem value="new">Create new user</SelectItem>
                      </SelectContent>
                    </Select>
                  </Field>

                  {userLinkMode === "existing" && (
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
                    </Field>
                  )}

                  {userLinkMode === "new" && (
                    <>
                      <Field>
                        <FieldLabel htmlFor="newUserName">Name</FieldLabel>
                        <Input
                          id="newUserName"
                          placeholder="e.g. Jane Smith"
                          value={newUserName}
                          onChange={(e) => setNewUserName(e.target.value)}
                        />
                      </Field>
                      <Field>
                        <FieldLabel htmlFor="newUserEmail">Email</FieldLabel>
                        <Input
                          id="newUserEmail"
                          type="email"
                          placeholder="e.g. jane@acme.com"
                          value={newUserEmail}
                          onChange={(e) => setNewUserEmail(e.target.value)}
                        />
                      </Field>
                      <Field>
                        <FieldLabel htmlFor="newUserPassword">Password</FieldLabel>
                        <Input
                          id="newUserPassword"
                          type="password"
                          placeholder="Min 4 characters"
                          value={newUserPassword}
                          onChange={(e) => setNewUserPassword(e.target.value)}
                        />
                      </Field>
                    </>
                  )}

                  {linkUserError && (
                    <p className="text-sm text-red-600">{linkUserError}</p>
                  )}
                  <Button onClick={handleLinkUser} disabled={isLinkingUser}>
                    {isLinkingUser ? "Linking..." : "Link User"}
                  </Button>
                </div>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {client.projects && client.projects.length > 0 && (
        <Card className="max-w-2xl">
          <CardHeader>
            <CardTitle className="text-lg">Projects</CardTitle>
            <CardDescription>Projects associated with this client.</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="rounded-md border">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Name</TableHead>
                    <TableHead>Status</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {client.projects.map((p) => (
                    <TableRow
                      key={p.id}
                      className="cursor-pointer"
                      onClick={() => router.push(`/projects/${p.id}`)}
                    >
                      <TableCell className="font-medium">{p.name}</TableCell>
                      <TableCell>
                        <Badge variant="secondary">{p.status}</Badge>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
