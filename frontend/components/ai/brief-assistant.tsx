"use client";

import { useEffect, useState } from "react";
import { Sparkles, AlertTriangle, CircleHelp } from "lucide-react";

import { draftBriefAction, getAIStatusAction, type AIStatus, type BriefDraftResult } from "@/actions/ai";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldDescription, FieldLabel } from "@/components/ui/field";
import { Textarea } from "@/components/ui/textarea";
import { labelList } from "@/components/ai/brief-labels";

interface BriefAssistantProps {
  projectId: string;
  onApply: (result: BriefDraftResult) => void;
}

/**
 * Paste a client email, get a draft brief from the configured LLM, review it,
 * then copy it into the form. Nothing is saved until the form is submitted.
 */
export function BriefAssistant({ projectId, onApply }: BriefAssistantProps) {
  const [status, setStatus] = useState<AIStatus | null>(null);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<BriefDraftResult | null>(null);

  useEffect(() => {
    getAIStatusAction().then(setStatus);
  }, []);

  if (!status?.enabled) return null;

  async function handleDraft() {
    setBusy(true);
    setError("");
    setResult(null);
    const res = await draftBriefAction(text.trim(), projectId);
    setBusy(false);
    if (res.success) {
      setResult(res.result);
    } else {
      setError(res.error);
    }
  }

  return (
    <Card className="max-w-3xl" data-testid="brief-assistant">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-lg">
          <Sparkles className="size-4" /> Draft from a client email
        </CardTitle>
        <CardDescription>
          Paste the client&apos;s email or meeting notes. The assistant fills the brief fields it can
          support with quotes from the text. Review everything before you save.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <Field>
          <FieldLabel htmlFor="client-email">Client email</FieldLabel>
          <Textarea
            id="client-email"
            rows={7}
            value={text}
            maxLength={12000}
            onChange={(e) => setText(e.target.value)}
            placeholder="Hi team, we want to launch..."
          />
          <FieldDescription>
            {text.length.toLocaleString()} / 12,000 characters
            {status.used_today !== null && ` · ${status.used_today} of ${status.daily_limit} drafts used today`}
          </FieldDescription>
        </Field>

        {error && (
          <Alert variant="destructive">
            <AlertTriangle className="size-4" />
            <AlertTitle>Could not draft the brief</AlertTitle>
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}

        {result && (
          <div className="flex flex-col gap-3" data-testid="brief-draft-result">
            <div className="flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
              <Badge variant="secondary">{result.provider}</Badge>
              <span>{result.model}</span>
              <span>· {(result.latency_ms / 1000).toFixed(1)} s</span>
            </div>
            {result.unverified_fields.length > 0 && (
              <Alert>
                <AlertTriangle className="size-4" />
                <AlertTitle>Check these fields</AlertTitle>
                <AlertDescription>
                  No supporting quote was found in the email for: {labelList(result.unverified_fields)}.
                </AlertDescription>
              </Alert>
            )}
            {result.missing_fields.length > 0 && (
              <p className="text-sm text-muted-foreground">
                Not in the email: {labelList(result.missing_fields)}.
              </p>
            )}
            {result.draft.questions_for_client.length > 0 && (
              <div className="rounded-md border p-3 text-sm">
                <p className="mb-1 flex items-center gap-1 font-medium">
                  <CircleHelp className="size-4" /> Questions to ask the client
                </p>
                <ul className="list-disc pl-5">
                  {result.draft.questions_for_client.map((q) => (
                    <li key={q}>{q}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </CardContent>
      <CardFooter className="flex justify-end gap-3">
        {result && (
          <Button type="button" variant="secondary" onClick={() => onApply(result)}>
            Copy into the form
          </Button>
        )}
        <Button type="button" onClick={handleDraft} disabled={busy || text.trim().length < 20}>
          {busy ? "Drafting..." : "Draft brief"}
        </Button>
      </CardFooter>
    </Card>
  );
}
