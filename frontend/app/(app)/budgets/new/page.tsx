"use client";

import { useState, useEffect, Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { formatCurrency } from "@/lib/utils";
import { createBudgetAction, type CreateBudgetResult } from "@/actions/budgets";
import { listUserProjectsAction, type Project } from "@/actions/projects";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Field, FieldGroup, FieldSet, FieldLabel, FieldError } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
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
import { Plus, Trash2, DollarSign } from "lucide-react";

const categories = [
  "design",
  "development",
  "production",
  "strategy",
  "materials",
  "software",
  "other",
] as const;

type Category = (typeof categories)[number];

type LineItemInput = {
  description: string;
  category: Category;
  quantity: string;
  unitCost: string;
};

function formatLabel(str: string): string {
  return str
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

function NewBudgetForm() {
  const { user, isLoading } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();
  const preselectedProjectId = searchParams.get("projectId") || "";

  const [projectId, setProjectId] = useState(preselectedProjectId);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [lineItems, setLineItems] = useState<LineItemInput[]>([
    { description: "", category: "design", quantity: "1", unitCost: "" },
  ]);
  const [notes, setNotes] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [loading, setLoading] = useState(true);
  const [projects, setProjects] = useState<Project[]>([]);
  const [createError, setCreateError] = useState<string | null>(null);

  useEffect(() => {
    async function fetchData() {
      const result = await listUserProjectsAction();
      if (result.success && result.projects) {
        setProjects(result.projects);
      }
      setLoading(false);
    }
    fetchData();
  }, []);

  useEffect(() => {
    if (!isLoading && !user) {
      router.push("/auth/signin");
    }
  }, [user, isLoading, router]);

  if (isLoading || loading) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  if (!user) {
    return null;
  }

  const canCreate = user.role === "agency_owner" || user.role === "ops_admin" || user.role === "project_manager";

  if (!canCreate) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4 p-6">
        <DollarSign className="h-12 w-12 text-muted-foreground" />
        <h1 className="text-xl font-semibold">Access Denied</h1>
        <p className="text-sm text-muted-foreground">
          Only agency owners, ops admins, and project managers can create budget requests.
        </p>
        <Button asChild variant="outline">
          <Link href="/budgets">Back to Budgets</Link>
        </Button>
      </div>
    );
  }

  function updateLineItem(index: number, field: keyof LineItemInput, value: string) {
    setLineItems((prev) =>
      prev.map((item, i) => (i === index ? { ...item, [field]: value } : item))
    );
  }

  function addLineItem() {
    setLineItems((prev) => [
      ...prev,
      { description: "", category: "design", quantity: "1", unitCost: "" },
    ]);
  }

  function removeLineItem(index: number) {
    if (lineItems.length <= 1) return;
    setLineItems((prev) => prev.filter((_, i) => i !== index));
  }

  function computeLineTotal(item: LineItemInput): number {
    const qty = Number(item.quantity) || 0;
    const cost = Number(item.unitCost) || 0;
    return qty * cost;
  }

  const grandTotal = lineItems.reduce((sum, item) => sum + computeLineTotal(item), 0);

  function validate(): Record<string, string> {
    const errs: Record<string, string> = {};
    if (!projectId) errs.projectId = "Please select a project.";
    if (!title.trim()) errs.title = "Budget title is required.";
    if (!description.trim()) errs.description = "Description is required.";

    const hasValidItem = lineItems.some(
      (li) => li.description.trim() && Number(li.unitCost) > 0
    );
    if (!hasValidItem) {
      errs.lineItems = "At least one line item with description and cost is required.";
    }

    lineItems.forEach((li, i) => {
      if (li.description.trim() && (!li.unitCost || Number(li.unitCost) <= 0)) {
        errs[`lineItems.${i}.unitCost`] = "Unit cost must be positive.";
      }
    });

    return errs;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!user) return;
    const errs = validate();
    setErrors(errs);
    if (Object.keys(errs).length > 0) return;

    setIsSubmitting(true);
    setCreateError(null);

    const validLineItems = lineItems
      .filter((li) => li.description.trim() && Number(li.unitCost) > 0)
      .map((li) => ({
        description: li.description.trim(),
        category: li.category,
        quantity: Number(li.quantity) || 1,
        unitCost: Number(li.unitCost),
      }));

    const result = await createBudgetAction({
      projectId,
      title: title.trim(),
      description: description.trim(),
      lineItems: validLineItems,
      notes: notes.trim() || undefined,
    });

    if (result.success) {
      await new Promise((r) => setTimeout(r, 300));
      router.push("/budgets");
    } else {
      setCreateError(result.error || "Failed to create budget request");
      setIsSubmitting(false);
    }
  }

  return (
    <div className="flex flex-col gap-6 p-6">
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbLink asChild>
              <Link href="/budgets">Budgets</Link>
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage>New Budget Request</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      <form onSubmit={handleSubmit}>
        <Card className="max-w-3xl">
          <CardHeader>
            <CardTitle className="text-xl">Create Budget Request</CardTitle>
            <CardDescription>
              Submit a new budget request for client and agency approval.
            </CardDescription>
          </CardHeader>

          <CardContent>
            <FieldSet>
              <FieldGroup>
                <Field>
                  <FieldLabel htmlFor="project">Project</FieldLabel>
                  <Select value={projectId} onValueChange={setProjectId}>
                    <SelectTrigger id="project">
                      <SelectValue placeholder="Select a project" />
                    </SelectTrigger>
                    <SelectContent>
                      {projects.map((p) => (
                        <SelectItem key={p.id} value={p.id}>
                          {p.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <FieldError
                    errors={
                      errors.projectId
                        ? [{ message: errors.projectId }]
                        : undefined
                    }
                  />
                </Field>

                <Field>
                  <FieldLabel htmlFor="title">Budget Title</FieldLabel>
                  <Input
                    id="title"
                    placeholder="e.g. Initial Project Budget"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                  />
                  <FieldError
                    errors={
                      errors.title
                        ? [{ message: errors.title }]
                        : undefined
                    }
                  />
                </Field>

                <Field>
                  <FieldLabel htmlFor="description">Description</FieldLabel>
                  <Textarea
                    id="description"
                    placeholder="Describe what this budget covers..."
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    rows={3}
                  />
                  <FieldError
                    errors={
                      errors.description
                        ? [{ message: errors.description }]
                        : undefined
                    }
                  />
                </Field>

                <Separator />

                <div>
                  <div className="flex items-center justify-between mb-3">
                    <FieldLabel className="text-base">Line Items</FieldLabel>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={addLineItem}
                    >
                      <Plus className="mr-1 h-3 w-3" />
                      Add Item
                    </Button>
                  </div>

                  {errors.lineItems && (
                    <p className="text-sm text-destructive mb-3">
                      {errors.lineItems}
                    </p>
                  )}

                  <div className="space-y-3">
                    {lineItems.map((item, index) => (
                      <div
                        key={index}
                        className="rounded-lg border p-3 space-y-3"
                      >
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-medium text-muted-foreground">
                            Item {index + 1}
                          </span>
                          {lineItems.length > 1 && (
                            <Button
                              type="button"
                              variant="ghost"
                              size="sm"
                              className="h-6 px-2 text-destructive"
                              onClick={() => removeLineItem(index)}
                            >
                              <Trash2 className="h-3 w-3" />
                            </Button>
                          )}
                        </div>

                        <div className="grid gap-3 sm:grid-cols-2">
                          <Field>
                            <FieldLabel
                              htmlFor={`li-desc-${index}`}
                              className="text-xs"
                            >
                              Description
                            </FieldLabel>
                            <Input
                              id={`li-desc-${index}`}
                              placeholder="e.g. UI Design"
                              value={item.description}
                              onChange={(e) =>
                                updateLineItem(index, "description", e.target.value)
                              }
                              className="h-8 text-sm"
                            />
                          </Field>

                          <Field>
                            <FieldLabel
                              htmlFor={`li-cat-${index}`}
                              className="text-xs"
                            >
                              Category
                            </FieldLabel>
                            <Select
                              value={item.category}
                              onValueChange={(v) =>
                                updateLineItem(index, "category", v as Category)
                              }
                            >
                              <SelectTrigger id={`li-cat-${index}`} className="h-8">
                                <SelectValue />
                              </SelectTrigger>
                              <SelectContent>
                                {categories.map((cat) => (
                                  <SelectItem key={cat} value={cat}>
                                    {formatLabel(cat)}
                                  </SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          </Field>
                        </div>

                        <div className="grid gap-3 sm:grid-cols-3">
                          <Field>
                            <FieldLabel
                              htmlFor={`li-qty-${index}`}
                              className="text-xs"
                            >
                              Quantity
                            </FieldLabel>
                            <Input
                              id={`li-qty-${index}`}
                              type="number"
                              min="1"
                              placeholder="1"
                              value={item.quantity}
                              onChange={(e) =>
                                updateLineItem(index, "quantity", e.target.value)
                              }
                              className="h-8 text-sm"
                            />
                          </Field>

                          <Field>
                            <FieldLabel
                              htmlFor={`li-cost-${index}`}
                              className="text-xs"
                            >
                              Unit Cost (INR)
                            </FieldLabel>
                            <Input
                              id={`li-cost-${index}`}
                              type="number"
                              min="0"
                              placeholder="0"
                              value={item.unitCost}
                              onChange={(e) =>
                                updateLineItem(index, "unitCost", e.target.value)
                              }
                              className="h-8 text-sm"
                            />
                            {errors[`lineItems.${index}.unitCost`] && (
                              <p className="text-xs text-destructive">
                                {errors[`lineItems.${index}.unitCost`]}
                              </p>
                            )}
                          </Field>

                          <Field>
                            <FieldLabel className="text-xs">Total</FieldLabel>
                            <div className="h-8 flex items-center text-sm font-medium tabular-nums px-3">
                              {formatCurrency(computeLineTotal(item))}
                            </div>
                          </Field>
                        </div>
                      </div>
                    ))}
                  </div>

                  <div className="mt-4 flex items-center justify-end gap-4 rounded-lg border bg-muted/40 px-4 py-3">
                    <span className="text-sm font-semibold">Grand Total</span>
                    <span className="text-lg font-bold tabular-nums">
                      {formatCurrency(grandTotal)}
                    </span>
                  </div>
                </div>

                <Separator />

                <Field>
                  <FieldLabel htmlFor="notes">Additional Notes</FieldLabel>
                  <Textarea
                    id="notes"
                    placeholder="Any additional context or notes..."
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    rows={2}
                  />
                </Field>
              </FieldGroup>
            </FieldSet>
          </CardContent>

          {createError && (
            <div className="px-6 py-3 text-sm text-destructive">
              {createError}
            </div>
          )}

          <CardFooter className="flex justify-end gap-3">
            <Button
              type="button"
              variant="outline"
              onClick={() => router.push("/budgets")}
              disabled={isSubmitting}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting ? "Submitting..." : "Submit Budget Request"}
            </Button>
          </CardFooter>
        </Card>
      </form>
    </div>
  );
}

export default function NewBudgetPage() {
  return (
    <Suspense
      fallback={
        <div className="flex flex-1 items-center justify-center">
          <p className="text-muted-foreground">Loading...</p>
        </div>
      }
    >
      <NewBudgetForm />
    </Suspense>
  );
}
