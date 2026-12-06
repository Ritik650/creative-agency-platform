"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { formatCurrency, formatLabel, projectStatusColors, priorityColors } from "@/lib/utils";
import { listUserProjectsAction, type Project } from "@/actions/projects";
import { listClientsAction, type Client } from "@/actions/clients";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { Calendar } from "@/components/ui/calendar";
import { Search, X, CalendarDays } from "lucide-react";
import { type DateRange } from "react-day-picker";

type ProjectStatus = "planning" | "in_progress" | "review" | "on_hold" | "completed" | "cancelled";
type ProjectPriority = "low" | "medium" | "high" | "urgent";

const statusTabs: { value: string; label: string; statuses: ProjectStatus[] }[] = [
  { value: "all", label: "All", statuses: ["planning", "in_progress", "review", "on_hold", "completed", "cancelled"] },
  { value: "in_progress", label: "Active", statuses: ["in_progress"] },
  { value: "review", label: "In Review", statuses: ["review"] },
  { value: "planning", label: "Planning", statuses: ["planning"] },
  { value: "on_hold", label: "On Hold", statuses: ["on_hold"] },
  { value: "completed", label: "Completed", statuses: ["completed"] },
];

const PRIORITY_OPTIONS: ProjectPriority[] = ["low", "medium", "high", "urgent"];

export default function ProjectsPage() {
  const { user, isLoading } = useAuth();
  const router = useRouter();

  const [search, setSearch] = useState("");
  const [clientFilter, setClientFilter] = useState("all");
  const [priorityFilter, setPriorityFilter] = useState("all");
  const [dateRange, setDateRange] = useState<DateRange | undefined>(undefined);
  const [clientsData, setClientsData] = useState<Client[]>([]);
  const [clientsLoading, setClientsLoading] = useState(true);

  // Projects state
  const [userProjects, setUserProjects] = useState<Project[]>([]);
  const [projectsLoading, setProjectsLoading] = useState(true);
  const [projectsError, setProjectsError] = useState<string | null>(null);

  useEffect(() => {
    if (!isLoading && !user) {
      router.push("/auth/signin");
    }
  }, [user, isLoading, router]);

  // Fetch clients from API
  useEffect(() => {
    async function fetchClients() {
      setClientsLoading(true);
      const result = await listClientsAction();
      if (result.success && result.clients) {
        setClientsData(result.clients);
      }
      setClientsLoading(false);
    }
    fetchClients();
  }, []);

  // Fetch projects from API with filters
  useEffect(() => {
    async function fetchProjects() {
      setProjectsLoading(true);
      setProjectsError(null);

      // Convert frontend filter values to API params
      const statusParam = statusTabs.find(t => t.value === "all")
        ? undefined 
        : statusTabs.find(t => t.statuses.length === 1)?.statuses[0];
      
      // For status filter, we need to determine if a specific status tab is selected
      // For now, fetch all and filter client-side for status tabs
      const result = await listUserProjectsAction(
        search || undefined,
        clientFilter !== "all" ? clientFilter : undefined,
        undefined, // status - currently handled client-side by tabs
        priorityFilter !== "all" ? priorityFilter : undefined,
        dateRange?.from?.toISOString().slice(0, 10),
        dateRange?.to?.toISOString().slice(0, 10),
        1,
        100
      );

      if (result.success && result.projects) {
        setUserProjects(result.projects);
      } else if (result.error) {
        setProjectsError(result.error);
      }
      setProjectsLoading(false);
    }
    
    // Debounce the fetch to avoid too many requests while typing
    const timeoutId = setTimeout(fetchProjects, 300);
    return () => clearTimeout(timeoutId);
  }, [search, clientFilter, priorityFilter, dateRange]);

  if (isLoading || !user) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  const hasActiveFilters = search || clientFilter !== "all" || priorityFilter !== "all" || dateRange?.from || dateRange?.to;

  const clearFilters = () => {
    setSearch("");
    setClientFilter("all");
    setPriorityFilter("all");
    setDateRange(undefined);
  };

  // Filter projects by status for each tab (client-side filtering for status tabs)
  const getProjectsByStatus = (statuses: ProjectStatus[]) => {
    return userProjects.filter((p) => statuses.includes(p.status as ProjectStatus));
  };

  const getCount = (statuses: ProjectStatus[]) =>
    getProjectsByStatus(statuses).length;

  return (
    <div className="flex flex-col gap-6 p-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Projects</h1>
          <p className="text-sm text-muted-foreground">
            {user.role === "agency_owner" || user.role === "ops_admin"
              ? "All projects across the agency."
              : user.role === "project_manager"
                ? "Projects you are managing."
                : user.role === "team_member"
                  ? "Projects you are contributing to."
                  : "Your client projects."}
          </p>
        </div>
        {(user.role === "agency_owner" || user.role === "ops_admin" || user.role === "project_manager") && (
          <Button asChild>
            <Link href="/projects/new">New Project</Link>
          </Button>
        )}
      </div>

      <Separator />

      {/* Filters */}
      <div className="flex flex-col gap-3">
        <div className="flex flex-wrap gap-3">
          {/* Text search */}
          <div className="relative min-w-[220px] flex-1">
            <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search projects..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="pl-8"
            />
          </div>

          {/* Client filter */}
          <Select value={clientFilter} onValueChange={setClientFilter}>
            <SelectTrigger className="w-[180px]">
              <SelectValue placeholder="All clients" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All clients</SelectItem>
              {clientsData.map((c) => (
                <SelectItem key={c.id} value={c.id}>
                  {c.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          {/* Priority filter */}
          <Select value={priorityFilter} onValueChange={setPriorityFilter}>
            <SelectTrigger className="w-[160px]">
              <SelectValue placeholder="All priorities" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All priorities</SelectItem>
              {PRIORITY_OPTIONS.map((p) => (
                <SelectItem key={p} value={p}>
                  {formatLabel(p)}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          {/* Date range */}
          <Popover>
            <PopoverTrigger asChild>
              <Button variant="outline" className="w-[260px] justify-start text-left font-normal">
                <CalendarDays className="mr-2 h-4 w-4" />
                {dateRange?.from ? (
                  dateRange.to ? (
                    <>
                      {dateRange.from.toLocaleDateString("en-IN", { day: "numeric", month: "short" })} –{" "}
                      {dateRange.to.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })}
                    </>
                  ) : (
                    dateRange.from.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })
                  )
                ) : (
                  <span>Pick a date range</span>
                )}
              </Button>
            </PopoverTrigger>
            <PopoverContent className="w-auto p-0" align="start">
              <Calendar
                mode="range"
                defaultMonth={dateRange?.from}
                selected={dateRange}
                onSelect={setDateRange}
                numberOfMonths={2}
              />
            </PopoverContent>
          </Popover>
        </div>

        {/* Active filters */}
        {hasActiveFilters && (
          <div className="flex flex-wrap items-center gap-2">
            {search && (
              <Badge variant="secondary" className="gap-1 pr-1">
                Search: {search}
                <button onClick={() => setSearch("")} className="ml-0.5 rounded-sm hover:bg-muted-foreground/20 p-0.5">
                  <X className="h-3 w-3" />
                </button>
              </Badge>
            )}
            {clientFilter !== "all" && (
              <Badge variant="secondary" className="gap-1 pr-1">
                Client: {clientsData.find(c => c.id === clientFilter)?.name ?? clientFilter}
                <button onClick={() => setClientFilter("all")} className="ml-0.5 rounded-sm hover:bg-muted-foreground/20 p-0.5">
                  <X className="h-3 w-3" />
                </button>
              </Badge>
            )}
            {priorityFilter !== "all" && (
              <Badge variant="secondary" className="gap-1 pr-1">
                Priority: {formatLabel(priorityFilter)}
                <button onClick={() => setPriorityFilter("all")} className="ml-0.5 rounded-sm hover:bg-muted-foreground/20 p-0.5">
                  <X className="h-3 w-3" />
                </button>
              </Badge>
            )}
            {(dateRange?.from || dateRange?.to) && (
              <Badge variant="secondary" className="gap-1 pr-1">
                {dateRange.from
                  ? dateRange.to
                    ? `${dateRange.from.toLocaleDateString("en-IN", { day: "numeric", month: "short" })} – ${dateRange.to.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })}`
                    : dateRange.from.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })
                  : ""}
                <button onClick={() => setDateRange(undefined)} className="ml-0.5 rounded-sm hover:bg-muted-foreground/20 p-0.5">
                  <X className="h-3 w-3" />
                </button>
              </Badge>
            )}
            <Button variant="ghost" size="sm" onClick={clearFilters} className="gap-1.5">
              <X className="h-3.5 w-3.5" />
              Clear all
            </Button>
          </div>
        )}
      </div>

      {/* Loading and Error States */}
      {projectsLoading ? (
        <div className="flex items-center justify-center py-12">
          <p className="text-muted-foreground">Loading projects...</p>
        </div>
      ) : projectsError ? (
        <div className="rounded-md border border-destructive/50 bg-destructive/10 p-4">
          <p className="text-sm text-destructive">{projectsError}</p>
        </div>
      ) : userProjects.length === 0 ? (
        <p className="text-sm text-muted-foreground">
          {hasActiveFilters
            ? "No projects match your filters."
            : "No projects assigned to you yet."}
        </p>
      ) : (
        <Tabs defaultValue="all" className="flex flex-col gap-4">
          <TabsList>
            {statusTabs.map((tab) => {
              const count = getCount(tab.statuses);
              return (
                <TabsTrigger key={tab.value} value={tab.value}>
                  {tab.label} ({count})
                </TabsTrigger>
              );
            })}
          </TabsList>

          {statusTabs.map((tab) => {
            const projectsByStatus =
              tab.value === "all"
                ? userProjects
                : getProjectsByStatus(tab.statuses);

            return (
              <TabsContent key={tab.value} value={tab.value}>
                {projectsByStatus.length === 0 ? (
                  <p className="py-8 text-center text-sm text-muted-foreground">
                    {hasActiveFilters
                      ? "No projects match your filters."
                      : `No ${tab.label.toLowerCase()} projects.`}
                  </p>
                ) : (
                  <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                    {projectsByStatus.map((project) => (
                      <Link key={project.id} href={`/projects/${project.id}`}>
                        <Card className="h-full transition-shadow hover:shadow-md">
                          <CardHeader className="pb-3">
                            <div className="flex items-start justify-between gap-2">
                              <CardTitle className="text-base leading-tight">
                                {project.name}
                              </CardTitle>
                              <div className="flex shrink-0 gap-1">
                                <Badge
                                  variant="secondary"
                                  className={projectStatusColors[project.status]}
                                >
                                  {formatLabel(project.status)}
                                </Badge>
                              </div>
                            </div>
                            <CardDescription className="line-clamp-2">
                              {project.description}
                            </CardDescription>
                          </CardHeader>
                          <CardContent className="space-y-3 pt-0">
                            <div className="flex items-center justify-between text-xs">
                              <span className="text-muted-foreground">Client</span>
                              <span className="font-medium">
                                {project.clientName ?? "Unknown"}
                              </span>
                            </div>
                            <div className="flex items-center justify-between text-xs">
                              <span className="text-muted-foreground">PM</span>
                              <span className="font-medium">
                                {project.projectManagerName ?? "Unassigned"}
                              </span>
                            </div>
                            {user.role !== "team_member" && (
                              <div className="flex items-center justify-between text-xs">
                                <span className="text-muted-foreground">Budget</span>
                                <span className="font-medium">
                                  {formatCurrency(project.totalBudget ?? 0)}
                                </span>
                              </div>
                            )}
                            <div className="flex items-center justify-between text-xs">
                              <span className="text-muted-foreground">Priority</span>
                              <Badge
                                variant="secondary"
                                className={`${priorityColors[project.priority]} text-[10px]`}
                              >
                                {formatLabel(project.priority)}
                              </Badge>
                            </div>
                            <div className="flex flex-wrap gap-1 pt-1">
                              {project.tags.slice(0, 3).map((tag) => (
                                <Badge
                                  key={tag}
                                  variant="outline"
                                  className="text-[10px] font-normal"
                                >
                                  {tag}
                                </Badge>
                              ))}
                            </div>
                          </CardContent>
                        </Card>
                      </Link>
                    ))}
                  </div>
                )}
              </TabsContent>
            );
          })}
        </Tabs>
      )}
    </div>
  );
}
