import { useCallback, useEffect, useState } from "react"
import { RotateCcw, Sparkles, Loader2 } from "lucide-react"
import { toast } from "sonner"

import { AdvancedSettings } from "@/components/AdvancedSettings"
import { HumanizedTextPanel } from "@/components/HumanizedTextPanel"
import { OriginalTextPanel } from "@/components/OriginalTextPanel"
import { StrengthSlider } from "@/components/StrengthSlider"
import { TextStats } from "@/components/TextStats"
import { ToneSelector } from "@/components/ToneSelector"
import { Button } from "@/components/ui/button"
import { useHumanizer } from "@/hooks/useHumanizer"
import type { PreserveOptions, RemoveOptions } from "@/lib/types"

export function HumanizerEditor() {
  const {
    text,
    setText,
    settings,
    setSettings,
    result,
    isPending,
    pendingAction,
    errorMessage,
    runHumanize,
    runRefine,
    reset,
  } = useHumanizer()

  const [advancedOpen, setAdvancedOpen] = useState(false)
  const [copied, setCopied] = useState(false)

  // Reset the "Copied" confirmation shortly after it is shown.
  useEffect(() => {
    if (!copied) return
    const timer = window.setTimeout(() => setCopied(false), 2000)
    return () => window.clearTimeout(timer)
  }, [copied])

  const handleCopy = useCallback(async () => {
    const value = result?.humanized
    if (!value) return
    try {
      await navigator.clipboard.writeText(value)
      setCopied(true)
    } catch {
      toast.error("We couldn't copy the text. Select it and copy manually.")
    }
  }, [result])

  const canSubmit = text.trim().length > 0 && !isPending

  return (
    <div className="space-y-6">
      <div className="grid gap-4 lg:grid-cols-2">
        <OriginalTextPanel value={text} onChange={setText} disabled={isPending} />
        <HumanizedTextPanel
          result={result}
          isPending={isPending}
          pendingAction={pendingAction}
          errorMessage={errorMessage}
          copied={copied}
          onCopy={handleCopy}
          onRefine={runRefine}
        />
      </div>

      {result && !isPending ? <TextStats stats={result.stats} /> : null}

      <div className="space-y-7 rounded-xl border border-border bg-card p-4 shadow-[0_1px_2px_0_oklch(0.205_0.012_240_/_4%)] sm:p-6">
        <ToneSelector
          value={settings.tone}
          onChange={(tone) => setSettings((current) => ({ ...current, tone }))}
          disabled={isPending}
        />

        <StrengthSlider
          value={settings.strength}
          onChange={(strength) => setSettings((current) => ({ ...current, strength }))}
          disabled={isPending}
        />

        <AdvancedSettings
          open={advancedOpen}
          onOpenChange={setAdvancedOpen}
          sentenceLength={settings.sentenceLength}
          vocabulary={settings.vocabulary}
          preserve={settings.preserve}
          remove={settings.remove}
          disabled={isPending}
          onSentenceLengthChange={(sentenceLength) =>
            setSettings((current) => ({ ...current, sentenceLength }))
          }
          onVocabularyChange={(vocabulary) =>
            setSettings((current) => ({ ...current, vocabulary }))
          }
          onPreserveChange={(key: keyof PreserveOptions, value: boolean) =>
            setSettings((current) => ({
              ...current,
              preserve: { ...current.preserve, [key]: value },
            }))
          }
          onRemoveChange={(key: keyof RemoveOptions, value: boolean) =>
            setSettings((current) => ({
              ...current,
              remove: { ...current.remove, [key]: value },
            }))
          }
        />

        <div className="flex flex-col gap-2 sm:flex-row-reverse sm:items-center">
          <Button
            size="lg"
            className="h-11 w-full px-6 text-[0.9375rem] sm:w-auto"
            onClick={runHumanize}
            disabled={!canSubmit}
          >
            {isPending ? (
              <Loader2 className="size-4 animate-spin" aria-hidden="true" />
            ) : (
              <Sparkles className="size-4" aria-hidden="true" />
            )}
            {isPending ? "Humanizing..." : "Humanize Text"}
          </Button>

          <Button
            variant="ghost"
            size="lg"
            className="h-11 w-full px-5 sm:w-auto"
            onClick={reset}
            disabled={isPending || (!text && !result)}
          >
            <RotateCcw className="size-4" aria-hidden="true" />
            Start over
          </Button>
        </div>
      </div>
    </div>
  )
}
