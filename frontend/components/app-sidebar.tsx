"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Home, LogOut, FolderKanban, CheckSquare, Flag, Plus, DollarSign, Users, Clock, Settings, Bell, Building2 } from "lucide-react";
import { useAuth } from "@/lib/auth";
import { getUnreadCountAction } from "@/actions/notifications";
import { canCreateTask, canCreateMilestone } from "@/lib/permissions";
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuAction,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarSeparator,
} from "@/components/ui/sidebar";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";

export function AppSidebar() {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    async function fetchUnreadCount() {
      if (user) {
        const result = await getUnreadCountAction();
        if (result.success && result.data) {
          setUnreadCount(result.data.unreadCount);
        }
      }
    }
    fetchUnreadCount();
  }, [user]);

  const roleLabel = user?.role
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");

  const initials = user?.name
    .split(" ")
    .map((w) => w[0])
    .join("")
    .toUpperCase();

  const handleSignOut = () => {
    logout();
    router.push("/auth/signin");
  };

  return (
    <Sidebar>
      <SidebarHeader className="border-b px-4 py-3">
        <span className="text-sm font-semibold">
          {user?.role === "agency_owner" ? "Agency Owner"
            : user?.role === "ops_admin" ? "Operations"
            : user?.role === "project_manager" ? "Project Manager"
            : user?.role === "client" ? "Client Portal"
            : "Team Dashboard"}
        </span>
      </SidebarHeader>

      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupLabel>Navigation</SidebarGroupLabel>
          <SidebarGroupContent>
            <SidebarMenu>
              <SidebarMenuItem>
                <SidebarMenuButton
                  asChild
                  isActive={pathname === "/"}
                  tooltip="Home"
                >
                  <Link href="/">
                    <Home />
                    <span>Home</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>
              <SidebarMenuItem>
                <SidebarMenuButton
                  asChild
                  isActive={pathname.startsWith("/projects")}
                  tooltip="Projects"
                >
                  <Link href="/projects">
                    <FolderKanban />
                    <span>Projects</span>
                  </Link>
                </SidebarMenuButton>
                {(user?.role === "agency_owner" || user?.role === "ops_admin" || user?.role === "project_manager") && (
                  <SidebarMenuAction asChild>
                    <Link href="/projects/new">
                      <Plus />
                    </Link>
                  </SidebarMenuAction>
                )}
              </SidebarMenuItem>
              <SidebarMenuItem>
                <SidebarMenuButton
                  asChild
                  isActive={pathname.startsWith("/tasks")}
                  tooltip="Tasks"
                >
                  <Link href="/tasks">
                    <CheckSquare />
                    <span>Tasks</span>
                  </Link>
                </SidebarMenuButton>
                {user && canCreateTask(user.role) && (
                  <SidebarMenuAction asChild>
                    <Link href="/tasks/new">
                      <Plus />
                    </Link>
                  </SidebarMenuAction>
                )}
              </SidebarMenuItem>
              {user?.role !== "client" && (
                <SidebarMenuItem>
                  <SidebarMenuButton
                    asChild
                    isActive={pathname.startsWith("/timesheets")}
                    tooltip="Timesheets"
                  >
                    <Link href="/timesheets">
                      <Clock />
                      <span>Timesheets</span>
                    </Link>
                  </SidebarMenuButton>
                  <SidebarMenuAction asChild>
                    <Link href="/timesheets/new">
                      <Plus />
                    </Link>
                  </SidebarMenuAction>
                </SidebarMenuItem>
              )}
              <SidebarMenuItem>
                <SidebarMenuButton
                  asChild
                  isActive={pathname.startsWith("/milestones")}
                  tooltip="Milestones"
                >
                  <Link href="/milestones">
                    <Flag />
                    <span>Milestones</span>
                  </Link>
                </SidebarMenuButton>
                {user && canCreateMilestone(user.role) && (
                  <SidebarMenuAction asChild>
                    <Link href="/milestones/new">
                      <Plus />
                    </Link>
                  </SidebarMenuAction>
                )}
              </SidebarMenuItem>
              {(user?.role === "agency_owner" || user?.role === "ops_admin" || user?.role === "project_manager") && (
                <SidebarMenuItem>
                  <SidebarMenuButton
                    asChild
                    isActive={pathname.startsWith("/budgets")}
                    tooltip="Budgets"
                  >
                    <Link href="/budgets">
                      <DollarSign />
                      <span>Budgets</span>
                    </Link>
                  </SidebarMenuButton>
                  <SidebarMenuAction asChild>
                    <Link href="/budgets/new">
                      <Plus />
                    </Link>
                  </SidebarMenuAction>
                </SidebarMenuItem>
              )}
              {user?.role === "client" && (
                <SidebarMenuItem>
                  <SidebarMenuButton
                    asChild
                    isActive={pathname.startsWith("/budgets")}
                    tooltip="Budgets"
                  >
                    <Link href="/budgets">
                      <DollarSign />
                      <span>Budgets</span>
                    </Link>
                  </SidebarMenuButton>
                </SidebarMenuItem>
              )}
              {(user?.role === "agency_owner" || user?.role === "ops_admin") && (
                <SidebarMenuItem>
                  <SidebarMenuButton
                    asChild
                    isActive={pathname.startsWith("/team")}
                    tooltip="Teams"
                  >
                    <Link href="/team">
                      <Users />
                      <span>Teams</span>
                    </Link>
                  </SidebarMenuButton>
                  <SidebarMenuAction asChild>
                    <Link href="/team/new">
                      <Plus />
                    </Link>
                  </SidebarMenuAction>
                </SidebarMenuItem>
              )}
              {(user?.role === "agency_owner" || user?.role === "ops_admin") && (
                <SidebarMenuItem>
                  <SidebarMenuButton
                    asChild
                    isActive={pathname.startsWith("/clients")}
                    tooltip="Clients"
                  >
                    <Link href="/clients">
                      <Building2 />
                      <span>Clients</span>
                    </Link>
                  </SidebarMenuButton>
                  <SidebarMenuAction asChild>
                    <Link href="/clients/new">
                      <Plus />
                    </Link>
                  </SidebarMenuAction>
                </SidebarMenuItem>
              )}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>

      <SidebarFooter>
        <SidebarSeparator />
        <SidebarGroup>
          <SidebarGroupContent>
            <div className="flex items-center gap-3 px-2 py-2">
              <Avatar className="h-8 w-8">
                <AvatarFallback className="text-xs">
                  {initials}
                </AvatarFallback>
              </Avatar>
              <div className="flex min-w-0 flex-1 flex-col">
                <span className="truncate text-sm font-medium">
                  {user?.name}
                </span>
                <span className="truncate text-xs text-muted-foreground">
                  {roleLabel}
                </span>
              </div>
            </div>
            <SidebarMenu>
              <SidebarMenuItem>
                <SidebarMenuButton asChild isActive={pathname === "/notifications"} tooltip="Notifications">
                  <Link href="/notifications">
                    <div className="relative">
                      <Bell />
                      {unreadCount > 0 && (
                        <span className="absolute -top-1.5 -right-1.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-red-500 px-1 text-[10px] font-medium text-white">
                          {unreadCount > 99 ? "99+" : unreadCount}
                        </span>
                      )}
                    </div>
                    <span>Notifications</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>
              <SidebarMenuItem>
                <SidebarMenuButton asChild isActive={pathname === "/settings"} tooltip="Settings">
                  <Link href="/settings">
                    <Settings />
                    <span>Settings</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>
              <SidebarMenuItem>
                <SidebarMenuButton onClick={handleSignOut} tooltip="Sign Out">
                  <LogOut />
                  <span>Sign Out</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarFooter>
    </Sidebar>
  );
}
