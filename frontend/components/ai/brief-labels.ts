/** Readable names for brief fields returned by the AI assistant API. */
export const BRIEF_FIELD_LABELS: Record<string, string> = {
  content: "Brief content",
  objectives: "Objectives",
  target_audience: "Target audience",
  deliverables: "Deliverables",
  brand_guidelines: "Brand guidelines",
  messaging: "Messaging",
  channels: "Channels",
  special_instructions: "Special instructions",
  timeline: "Timeline",
  budget_notes: "Budget notes",
};

export function labelList(fields: string[]): string {
  return fields.map((f) => BRIEF_FIELD_LABELS[f] ?? f).join(", ");
}
