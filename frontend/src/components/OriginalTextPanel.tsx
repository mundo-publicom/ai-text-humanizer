import { ClipboardPaste, Eraser } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/textarea"
import { countCharacters, countWords, formatCount, pluralize } from "@/lib/text"
import { MAX_TEXT_LENGTH } from "@/lib/types"
import { cn } from "@/lib/utils"

interface OriginalTextPanelProps {
  value: string
  onChange: (value: string) => void
  disabled?: boolean
}

export function OriginalTextPanel({ value, onChange, disabled }: OriginalTextPanelProps) {
  const words = countWords(value)
  const characters = countCharacters(value)
  const overLimit = characters > MAX_TEXT_LENGTH

  async function handlePaste() {
    if (!navigator.clipboard?.readText) {
      toast.error("Your browser blocks clipboard access. Use ⌘V or Ctrl+V instead.")
      return
    }
    try {
      const clipboardText = await navigator.clipboard.readText()
      if (clipboardText) {
        onChange(clipboardText.slice(0, MAX_TEXT_LENGTH))
      }
    } catch {
      toast.error("We couldn't read your clipboard. Use ⌘V or Ctrl+V instead.")
    }
  }

  return (
    <section
      aria-labelledby="original-heading"
      className="flex flex-col rounded-xl border border-border bg-card shadow-[0_1px_2px_0_oklch(0.205_0.012_240_/_4%)]"
    >
      <header className="flex min-h-14 items-center justify-between border-b border-border px-4 py-2">
        <h2 id="original-heading" className="text-sm font-semibold">
          Original
        </h2>
        <div className="flex gap-1">
          <Button variant="ghost" size="sm" onClick={handlePaste} disabled={disabled}>
            <ClipboardPaste className="size-4" aria-hidden="true" />
            Paste
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => onChange("")}
            disabled={disabled || !value}
          >
            <Eraser className="size-4" aria-hidden="true" />
            Clear
          </Button>
        </div>
      </header>

      <div className="flex-1 p-4">
        <Textarea
          value={value}
          onChange={(event) => onChange(event.target.value)}
          placeholder="Paste your text here..."
          maxLength={MAX_TEXT_LENGTH}
          aria-label="Original text"
          aria-describedby="original-counts"
          className={cn(
            "h-full min-h-[18rem] max-w-[68ch] resize-y border-0 bg-transparent p-0",
            "text-[15px] leading-[1.75]",
            "focus-visible:border-0 focus-visible:ring-0 dark:bg-transparent",
          )}
        />
      </div>

      <footer
        id="original-counts"
        className="flex flex-wrap items-center gap-x-2 gap-y-1 border-t border-border px-4 py-3 text-xs text-muted-foreground"
      >
        <span className="tabular-nums">{pluralize(words, "word")}</span>
        <span aria-hidden="true">·</span>
        <span className={cn("tabular-nums", overLimit && "text-destructive")}>
          {pluralize(characters, "character")}
        </span>
        <span className="ml-auto tabular-nums">Limit {formatCount(MAX_TEXT_LENGTH)}</span>
      </footer>
    </section>
  )
}
