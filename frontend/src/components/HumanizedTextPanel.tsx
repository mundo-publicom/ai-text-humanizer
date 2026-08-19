import { AlertTriangle, Loader2, Sparkles } from "lucide-react"

import { ActionButtons } from "@/components/ActionButtons"
import { countCharacters, countWords, pluralize } from "@/lib/text"
import type { HumanizeResponse, RefineAction } from "@/lib/types"

interface HumanizedTextPanelProps {
  result: HumanizeResponse | null
  isPending: boolean
  pendingAction?: RefineAction
  errorMessage: string | null
  copied: boolean
  onCopy: () => void
  onRefine: (action: RefineAction) => void
}

export function HumanizedTextPanel({
  result,
  isPending,
  pendingAction,
  errorMessage,
  copied,
  onCopy,
  onRefine,
}: HumanizedTextPanelProps) {
  const text = result?.humanized ?? ""

  // One key per visual state. Remounting restarts the CSS entrance animation,
  // and because the animation's resting state is the visible state, the content
  // is readable even if the animation never runs.
  const stateKey = isPending
    ? "pending"
    : result
      ? `result:${text.length}:${errorMessage ? "err" : "ok"}`
      : errorMessage
        ? "error"
        : "empty"

  return (
    <section
      aria-labelledby="humanized-heading"
      className="flex flex-col rounded-xl border border-border bg-card shadow-[0_1px_2px_0_oklch(0.205_0.012_240_/_4%)]"
    >
      <header className="flex min-h-14 flex-wrap items-center justify-between gap-2 border-b border-border px-4 py-2">
        <h2 id="humanized-heading" className="text-sm font-semibold">
          Humanized
        </h2>
        {result && !isPending ? (
          <ActionButtons
            copied={copied}
            disabled={isPending}
            pendingAction={pendingAction}
            onCopy={onCopy}
            onRefine={onRefine}
          />
        ) : null}
      </header>

      <div className="flex-1 p-4" aria-live="polite" aria-busy={isPending}>
        <div key={stateKey} className="anim-enter">
          {isPending ? (
              <LoadingState />
          ) : result ? (
            // A failed refine keeps the last good result on screen; the error
            // appears above it instead of replacing it.
            <div className="space-y-4">
              {errorMessage ? <ErrorBanner message={errorMessage} /> : null}
              {result.warning ? <PreservationWarning result={result} /> : null}
              <p className="min-h-[18rem] max-w-[68ch] text-[15px] leading-[1.75] whitespace-pre-wrap">
                {text}
              </p>
            </div>
          ) : errorMessage ? (
            <ErrorState message={errorMessage} />
          ) : (
            <EmptyState />
          )}
        </div>
      </div>

      <footer className="flex flex-wrap items-center gap-x-2 gap-y-1 border-t border-border px-4 py-3 text-xs text-muted-foreground">
        {result && !isPending ? (
          <>
            <span className="tabular-nums">{pluralize(countWords(text), "word")}</span>
            <span aria-hidden="true">·</span>
            <span className="tabular-nums">
              {pluralize(countCharacters(text), "character")}
            </span>
          </>
        ) : (
          <span>&nbsp;</span>
        )}
      </footer>
    </section>
  )
}

function EmptyState() {
  return (
    <div className="flex min-h-[18rem] flex-col items-center justify-center gap-3 text-center">
      <span className="flex size-10 items-center justify-center rounded-full bg-accent">
        <Sparkles className="size-4 text-accent-foreground" aria-hidden="true" />
      </span>
      <p className="max-w-xs text-sm text-muted-foreground">
        Your humanized text will appear here.
      </p>
    </div>
  )
}

function LoadingState() {
  return (
    <div className="flex min-h-[18rem] flex-col items-center justify-center gap-4 text-center">
      <Loader2 className="size-5 animate-spin text-primary" aria-hidden="true" />
      <p className="text-sm text-muted-foreground">Humanizing...</p>
      {/* Justification: hierarchy. The skeleton previews the shape of the
          paragraph that is about to land, so the panel does not jump. */}
      <div className="w-full max-w-sm space-y-2.5" aria-hidden="true">
        {[100, 92, 96, 70].map((width, index) => (
          <div
            key={index}
            className="h-2.5 animate-pulse rounded-full bg-muted"
            style={{ width: `${width}%`, animationDelay: `${index * 120}ms` }}
          />
        ))}
      </div>
    </div>
  )
}

function ErrorState({ message }: { message: string }) {
  return (
    <div
      role="alert"
      className="flex min-h-[18rem] flex-col items-center justify-center gap-3 text-center"
    >
      <span className="flex size-10 items-center justify-center rounded-full bg-destructive/10">
        <AlertTriangle className="size-4 text-destructive" aria-hidden="true" />
      </span>
      <p className="max-w-sm text-sm text-foreground">{message}</p>
    </div>
  )
}

function ErrorBanner({ message }: { message: string }) {
  return (
    <div
      role="alert"
      className="anim-enter-down flex gap-3 rounded-lg border border-destructive/30 bg-destructive/10 p-3 text-sm"
    >
      <AlertTriangle className="mt-0.5 size-4 shrink-0 text-destructive" aria-hidden="true" />
      <p>{message}</p>
    </div>
  )
}

function PreservationWarning({ result }: { result: HumanizeResponse }) {
  return (
    <div
      role="status"
      className="flex gap-3 rounded-lg border border-warning/30 bg-warning/10 p-3 text-sm"
    >
      <AlertTriangle className="mt-0.5 size-4 shrink-0 text-warning" aria-hidden="true" />
      <div className="space-y-1">
        <p>{result.warning}</p>
        {result.missing_protected_values.length > 0 ? (
          <p className="text-muted-foreground">
            Check:{" "}
            <span className="font-mono text-xs">
              {result.missing_protected_values.slice(0, 8).join(", ")}
            </span>
          </p>
        ) : null}
      </div>
    </div>
  )
}
