"use client";

import React, { useEffect, useState, useMemo, useRef } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from "@/components/ui/breadcrumb";
import { Home } from "lucide-react";
import { getBreadcrumbLookupAction } from "@/actions/breadcrumbs";

function formatSegment(segment: string) {
  return segment
    .split("-")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

export function AppBreadcrumbs() {
  const pathname = usePathname();
  const [entityNames, setEntityNames] = useState<Record<string, string>>({});
  const lastFetchedPath = useRef<string>("");

  const segments = useMemo(() => pathname.split("/").filter(Boolean), [pathname]);

  useEffect(() => {
    const projectIds: string[] = [];
    const taskIds: string[] = [];
    const milestoneIds: string[] = [];
    const budgetIds: string[] = [];
    const briefIds: string[] = [];

    for (let i = 0; i < segments.length; i++) {
      const prev = segments[i - 1];
      const curr = segments[i];
      if (prev === "projects" && curr !== "projects") projectIds.push(curr);
      else if (prev === "tasks" && curr !== "tasks") taskIds.push(curr);
      else if (prev === "milestones" && curr !== "milestones") milestoneIds.push(curr);
      else if (prev === "budgets" && curr !== "budgets") budgetIds.push(curr);
      else if (prev === "brief" && curr !== "brief") briefIds.push(curr);
    }

    const hasEntities = projectIds.length || taskIds.length || milestoneIds.length || budgetIds.length || briefIds.length;

    if (lastFetchedPath.current === pathname) return;
    lastFetchedPath.current = pathname;

    if (!hasEntities) {
      setEntityNames({});
      return;
    }

    getBreadcrumbLookupAction({ projectIds, taskIds, milestoneIds, budgetIds, briefIds }).then((result) => {
      if (!result.success) return;
      const newNames: Record<string, string> = {};
      result.projects?.forEach((p) => { newNames[p.id] = p.name; });
      result.tasks?.forEach((t) => { newNames[t.id] = t.name; });
      result.milestones?.forEach((m) => { newNames[m.id] = m.name; });
      result.budgets?.forEach((b) => { newNames[b.id] = b.name; });
      result.briefs?.forEach((br) => { newNames[br.id] = br.name; });
      setEntityNames(newNames);
    });
  }, [pathname, segments]);

  const items = useMemo(() => {
    const result: { label: string; href?: string }[] = [];
    let path = "";

    for (let i = 0; i < segments.length; i++) {
      path += `/${segments[i]}`;
      const prev = segments[i - 1];
      const curr = segments[i];

      if (prev === "projects" && curr !== "projects") {
        result.push({ label: entityNames[curr] ?? formatSegment(curr), href: path });
      } else if (prev === "tasks" && curr !== "tasks") {
        result.push({ label: entityNames[curr] ?? formatSegment(curr), href: path });
      } else if (prev === "milestones" && curr !== "milestones") {
        result.push({ label: entityNames[curr] ?? formatSegment(curr), href: path });
      } else if (prev === "budgets" && curr !== "budgets") {
        result.push({ label: entityNames[curr] ?? formatSegment(curr), href: path });
      } else if (prev === "brief" && curr !== "brief") {
        result.push({ label: entityNames[curr] ?? formatSegment(curr), href: path });
      } else if (curr === "brief") {
        result.push({ label: "Brief", href: path });
      } else {
        result.push({ label: formatSegment(curr), href: i < segments.length - 1 ? path : undefined });
      }
    }

    return result;
  }, [segments, entityNames]);

  return (
    <Breadcrumb>
      <BreadcrumbList>
        <BreadcrumbItem>
          <BreadcrumbLink asChild>
            <Link href="/" className="flex items-center">
              <Home className="size-3.5" />
            </Link>
          </BreadcrumbLink>
        </BreadcrumbItem>

        {items.map((item) => (
          <React.Fragment key={item.href ?? item.label}>
            <BreadcrumbSeparator />
            <BreadcrumbItem>
              {item.href ? (
                <BreadcrumbLink asChild>
                  <Link href={item.href}>{item.label}</Link>
                </BreadcrumbLink>
              ) : (
                <BreadcrumbPage>{item.label}</BreadcrumbPage>
              )}
            </BreadcrumbItem>
          </React.Fragment>
        ))}
      </BreadcrumbList>
    </Breadcrumb>
  );
}
