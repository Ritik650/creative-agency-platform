import { describe, expect, it } from "vitest";

import { BRIEF_FIELD_LABELS, labelList } from "@/components/ai/brief-labels";

describe("brief assistant field labels", () => {
  it("covers every brief field the API can return", () => {
    expect(Object.keys(BRIEF_FIELD_LABELS)).toEqual([
      "content",
      "objectives",
      "target_audience",
      "deliverables",
      "brand_guidelines",
      "messaging",
      "channels",
      "special_instructions",
      "timeline",
      "budget_notes",
    ]);
  });

  it("turns API field names into readable labels", () => {
    expect(labelList(["budget_notes", "target_audience"])).toBe("Budget notes, Target audience");
    expect(labelList(["unknown_field"])).toBe("unknown_field");
  });
});
