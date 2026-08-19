import { ChevronDown } from "lucide-react"

import { Checkbox } from "@/components/ui/checkbox"
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible"
import { Label } from "@/components/ui/label"
import { Separator } from "@/components/ui/separator"
import { SegmentedControl, type SegmentedOption } from "@/components/SegmentedControl"
import type {
  PreserveOptions,
  RemoveOptions,
  SentenceLength,
  Vocabulary,
} from "@/lib/types"
import { cn } from "@/lib/utils"

const SENTENCE_LENGTH_OPTIONS: readonly SegmentedOption<SentenceLength>[] = [
  { value: "short", label: "Short" },
  { value: "balanced", label: "Balanced" },
  { value: "detailed", label: "Detailed" },
]

const VOCABULARY_OPTIONS: readonly SegmentedOption<Vocabulary>[] = [
  { value: "simple", label: "Simple" },
  { value: "normal", label: "Normal" },
  { value: "advanced", label: "Advanced" },
]

const PRESERVE_FIELDS: readonly { key: keyof PreserveOptions; label: string }[] = [
  { key: "names", label: "Names" },
  { key: "numbers", label: "Numbers" },
  { key: "dates", label: "Dates" },
  { key: "urls", label: "URLs" },
  { key: "technical_terms", label: "Technical terminology" },
  { key: "code_blocks", label: "Code blocks" },
]

const REMOVE_FIELDS: readonly { key: keyof RemoveOptions; label: string }[] = [
  { key: "filler", label: "AI filler" },
  { key: "repetition", label: "Repetition" },
  { key: "corporate_jargon", label: "Corporate jargon" },
  { key: "excessive_transitions", label: "Excessive transitions" },
  { key: "unnecessary_conclusions", label: "Unnecessary conclusions" },
]

interface AdvancedSettingsProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  sentenceLength: SentenceLength
  vocabulary: Vocabulary
  preserve: PreserveOptions
  remove: RemoveOptions
  onSentenceLengthChange: (value: SentenceLength) => void
  onVocabularyChange: (value: Vocabulary) => void
  onPreserveChange: (key: keyof PreserveOptions, value: boolean) => void
  onRemoveChange: (key: keyof RemoveOptions, value: boolean) => void
  disabled?: boolean
}

export function AdvancedSettings({
  open,
  onOpenChange,
  sentenceLength,
  vocabulary,
  preserve,
  remove,
  onSentenceLengthChange,
  onVocabularyChange,
  onPreserveChange,
  onRemoveChange,
  disabled,
}: AdvancedSettingsProps) {
  return (
    <Collapsible open={open} onOpenChange={onOpenChange}>
      <CollapsibleTrigger
        className={cn(
          "flex w-full items-center justify-between rounded-lg border border-border px-3 py-2.5",
          "text-sm font-medium transition-colors hover:bg-muted/60",
          "focus-visible:outline-none focus-visible:ring-3 focus-visible:ring-ring/50",
        )}
      >
        Advanced settings
        <ChevronDown
          className={cn("size-4 text-muted-foreground transition-transform", open && "rotate-180")}
          aria-hidden="true"
        />
      </CollapsibleTrigger>

      <CollapsibleContent className="pt-4">
        <div className="space-y-6">
          <div className="grid gap-6 sm:grid-cols-2">
            <div className="space-y-2">
              <Label>Sentence length</Label>
              <SegmentedControl
                label="Sentence length"
                value={sentenceLength}
                options={SENTENCE_LENGTH_OPTIONS}
                onChange={onSentenceLengthChange}
                disabled={disabled}
              />
            </div>
            <div className="space-y-2">
              <Label>Vocabulary</Label>
              <SegmentedControl
                label="Vocabulary"
                value={vocabulary}
                options={VOCABULARY_OPTIONS}
                onChange={onVocabularyChange}
                disabled={disabled}
              />
            </div>
          </div>

          <Separator />

          <div className="grid gap-6 sm:grid-cols-2">
            <CheckboxGroup
              legend="Preserve"
              hint="Values kept exactly as written."
              fields={PRESERVE_FIELDS}
              values={preserve}
              onChange={onPreserveChange}
              disabled={disabled}
            />
            <CheckboxGroup
              legend="Remove"
              hint="Patterns stripped from the rewrite."
              fields={REMOVE_FIELDS}
              values={remove}
              onChange={onRemoveChange}
              disabled={disabled}
            />
          </div>
        </div>
      </CollapsibleContent>
    </Collapsible>
  )
}

interface CheckboxGroupProps<K extends string> {
  legend: string
  hint: string
  fields: readonly { key: K; label: string }[]
  values: Record<K, boolean>
  onChange: (key: K, value: boolean) => void
  disabled?: boolean
}

function CheckboxGroup<K extends string>({
  legend,
  hint,
  fields,
  values,
  onChange,
  disabled,
}: CheckboxGroupProps<K>) {
  return (
    <fieldset className="space-y-3">
      <legend className="text-sm font-medium">{legend}</legend>
      <p className="text-xs text-muted-foreground">{hint}</p>
      <div className="space-y-2.5">
        {fields.map(({ key, label }) => {
          const id = `${legend.toLowerCase()}-${key}`
          return (
            <div key={key} className="flex items-center gap-2.5">
              <Checkbox
                id={id}
                checked={values[key]}
                disabled={disabled}
                onCheckedChange={(checked) => onChange(key, checked === true)}
              />
              <Label htmlFor={id} className="cursor-pointer font-normal text-muted-foreground">
                {label}
              </Label>
            </div>
          )
        })}
      </div>
    </fieldset>
  )
}
