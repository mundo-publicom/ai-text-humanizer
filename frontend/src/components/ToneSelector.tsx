import { Label } from "@/components/ui/label"
import { SegmentedControl, type SegmentedOption } from "@/components/SegmentedControl"
import type { Tone } from "@/lib/types"

const TONE_OPTIONS: readonly SegmentedOption<Tone>[] = [
  { value: "natural", label: "Natural", description: "Clear and unforced, like explaining to a colleague." },
  { value: "professional", label: "Professional", description: "Polished and credible, without corporate padding." },
  { value: "casual", label: "Casual", description: "Relaxed and conversational, still precise." },
  { value: "technical", label: "Technical", description: "Precise and comfortable with domain terminology." },
  { value: "direct", label: "Direct", description: "Short sentences, plain words, no hedging." },
]

interface ToneSelectorProps {
  value: Tone
  onChange: (tone: Tone) => void
  disabled?: boolean
}

export function ToneSelector({ value, onChange, disabled }: ToneSelectorProps) {
  return (
    <div className="space-y-2">
      <Label>Tone</Label>
      <SegmentedControl
        label="Tone"
        value={value}
        options={TONE_OPTIONS}
        onChange={onChange}
        disabled={disabled}
      />
      <p className="text-sm text-muted-foreground">
        {TONE_OPTIONS.find((option) => option.value === value)?.description}
      </p>
    </div>
  )
}
