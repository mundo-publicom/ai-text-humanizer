import { ArrowRightLeft, Check, Copy, RefreshCw, Scissors } from "lucide-react"

import { Button } from "@/components/ui/button"
import type { RefineAction } from "@/lib/types"

interface ActionButtonsProps {
  copied: boolean
  disabled: boolean
  pendingAction?: RefineAction
  onCopy: () => void
  onRefine: (action: RefineAction) => void
}

const REFINE_BUTTONS: readonly {
  action: RefineAction
  label: string
  Icon: typeof RefreshCw
}[] = [
  { action: "regenerate", label: "Regenerate", Icon: RefreshCw },
  { action: "shorter", label: "Shorter", Icon: Scissors },
  { action: "more_direct", label: "More Direct", Icon: ArrowRightLeft },
]

export function ActionButtons({
  copied,
  disabled,
  pendingAction,
  onCopy,
  onRefine,
}: ActionButtonsProps) {
  return (
    <div className="flex flex-wrap gap-1.5">
      <Button variant="outline" size="sm" onClick={onCopy} disabled={disabled}>
        {/* `key` restarts the scale-in so the confirmation reads as a change. */}
        <span key={copied ? "copied" : "copy"} className="anim-enter-scale flex items-center gap-1">
          {copied ? (
            <Check className="size-3.5 text-success" aria-hidden="true" />
          ) : (
            <Copy className="size-3.5" aria-hidden="true" />
          )}
          {copied ? "Copied" : "Copy"}
        </span>
      </Button>

      {REFINE_BUTTONS.map(({ action, label, Icon }) => (
        <Button
          key={action}
          variant="outline"
          size="sm"
          onClick={() => onRefine(action)}
          disabled={disabled}
        >
          <Icon
            className={pendingAction === action ? "size-3.5 animate-spin" : "size-3.5"}
            aria-hidden="true"
          />
          {label}
        </Button>
      ))}
    </div>
  )
}
