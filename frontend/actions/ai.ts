"use server";

/**
 * Server actions for the AI brief assistant.
 * The browser never calls the API directly: requests go through the Next.js
 * server, which forwards the httpOnly auth cookie.
 */

import { ApiError, apiGet, apiPost } from "@/lib/api";

export interface AIStatus {
  enabled: boolean;
  provider: string;
  model: string | null;
  daily_limit: number;
  used_today: number | null;
}

export interface BriefDraft {
  content: string;
  objectives: string;
  target_audience: string;
  deliverables: string[];
  brand_guidelines: string;
  messaging: string;
  channels: string[];
  special_instructions: string;
  timeline: string;
  budget_notes: string;
  evidence: { field: string; quote: string }[];
  questions_for_client: string[];
}

export interface BriefDraftResult {
  draft: BriefDraft;
  missing_fields: string[];
  unverified_fields: string[];
  dropped_quotes: number;
  provider: string;
  model: string;
  prompt_version: string;
  latency_ms: number;
}

export async function getAIStatusAction(): Promise<AIStatus | null> {
  try {
    return await apiGet<AIStatus>("/api/ai/status");
  } catch {
    return null;
  }
}

export async function draftBriefAction(
  text: string,
  projectId?: string
): Promise<{ success: true; result: BriefDraftResult } | { success: false; error: string }> {
  try {
    const result = await apiPost<BriefDraftResult>("/api/ai/brief-draft", {
      text,
      project_id: projectId ?? null,
    });
    return { success: true, result };
  } catch (error) {
    if (error instanceof ApiError) {
      const message =
        error.status === 422
          ? "Paste between 20 and 12,000 characters."
          : error.message || "The AI assistant could not draft this brief.";
      return { success: false, error: message };
    }
    return { success: false, error: "The AI assistant could not draft this brief." };
  }
}
