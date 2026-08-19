import { formatCount, formatSigned } from "@/lib/text"
import type { TextStatsData } from "@/lib/types"
import { cn } from "@/lib/utils"

interface TextStatsProps {
  stats: TextStatsData
}

export function TextStats({ stats }: TextStatsProps) {
  const { original_words, humanized_words, word_difference } = stats

  return (
    <section
      aria-label="Text statistics"
      className="anim-stagger grid grid-cols-3 divide-x divide-border overflow-hidden rounded-xl border border-border bg-card"
    >
      <Stat index={0} label="Original" value={`${formatCount(original_words)} words`} />
      <Stat index={1} label="Humanized" value={`${formatCount(humanized_words)} words`} />
      <Stat
        index={2}
        label="Difference"
        value={`${formatSigned(word_difference)} words`}
        // Shorter is the usual goal, so a reduction reads as the good outcome.
        className={cn(
          word_difference < 0 && "text-success",
          word_difference > 0 && "text-warning",
        )}
      />
    </section>
  )
}

function Stat({
  index,
  label,
  value,
  className,
}: {
  index: number
  label: string
  value: string
  className?: string
}) {
  return (
    <div
      className="px-4 py-3.5"
      style={{ "--stagger-index": index } as React.CSSProperties}
    >
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className={cn("mt-1 text-sm font-semibold tabular-nums", className)}>{value}</p>
    </div>
  )
}
