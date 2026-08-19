import { Label } from "@/components/ui/label"
import { Slider } from "@/components/ui/slider"
import type { Strength } from "@/lib/types"
import { cn } from "@/lib/utils"

const STRENGTH_DESCRIPTIONS: Record<Strength, string> = {
  1: "Minimal rewriting. Fixes awkward phrasing only.",
  2: "Improves readability, mostly keeping the sentence structure.",
  3: "Natural rewrite with moderate restructuring.",
  4: "Strong restructuring of sentences and paragraphs.",
  5: "Aggressive rewriting while preserving meaning.",
}

const STEPS: readonly Strength[] = [1, 2, 3, 4, 5]

interface StrengthSliderProps {
  value: Strength
  onChange: (value: Strength) => void
  disabled?: boolean
}

export function StrengthSlider({ value, onChange, disabled }: StrengthSliderProps) {
  return (
    <div className="space-y-3">
      <div className="flex items-baseline justify-between gap-4">
        <Label htmlFor="strength-slider">Humanization strength</Label>
        <span className="text-sm text-muted-foreground tabular-nums">{value} / 5</span>
      </div>

      <Slider
        id="strength-slider"
        aria-label="Humanization strength"
        min={1}
        max={5}
        step={1}
        value={value}
        disabled={disabled}
        onValueChange={(next) => {
          const raw = Array.isArray(next) ? next[0] : next
          onChange(raw as Strength)
        }}
      />

      <div className="flex justify-between text-xs text-muted-foreground">
        {STEPS.map((step) => (
          <span
            key={step}
            className={cn("tabular-nums", step === value && "font-semibold text-foreground")}
          >
            {step}
          </span>
        ))}
      </div>

      <div className="flex items-baseline justify-between gap-4 text-xs text-muted-foreground">
        <span>Light</span>
        <span>Strong</span>
      </div>

      <p className="text-sm text-muted-foreground">{STRENGTH_DESCRIPTIONS[value]}</p>
    </div>
  )
}
