import { useCallback, useState } from "react"
import { useMutation } from "@tanstack/react-query"

import { ApiError, humanize, refine } from "@/lib/api"
import {
  DEFAULT_SETTINGS,
  type HumanizeResponse,
  type HumanizerSettings,
  type RefineAction,
} from "@/lib/types"

interface RefineVariables {
  text: string
  action: RefineAction
}

/**
 * Owns the editor's state: the source text, the settings, and the two
 * mutations that produce a result. React Query supplies the loading and error
 * states so the UI never has to track them by hand.
 */
export function useHumanizer() {
  const [text, setText] = useState("")
  const [settings, setSettings] = useState<HumanizerSettings>(DEFAULT_SETTINGS)
  const [result, setResult] = useState<HumanizeResponse | null>(null)

  const humanizeMutation = useMutation({
    mutationFn: (source: string) =>
      humanize({
        text: source,
        tone: settings.tone,
        strength: settings.strength,
        sentence_length: settings.sentenceLength,
        vocabulary: settings.vocabulary,
        preserve: settings.preserve,
        remove: settings.remove,
      }),
    onSuccess: setResult,
  })

  const refineMutation = useMutation({
    mutationFn: ({ text: source, action }: RefineVariables) =>
      refine({
        text: source,
        action,
        tone: settings.tone,
        preserve: settings.preserve,
      }),
    // Keep the original text from the first pass so the comparison stays honest.
    onSuccess: (response) =>
      setResult((previous) => ({
        ...response,
        original: previous?.original ?? response.original,
        stats: {
          ...response.stats,
          original_words: previous?.stats.original_words ?? response.stats.original_words,
          word_difference:
            response.stats.humanized_words -
            (previous?.stats.original_words ?? response.stats.original_words),
        },
      })),
  })

  const isPending = humanizeMutation.isPending || refineMutation.isPending

  const runHumanize = useCallback(() => {
    const source = text.trim()
    if (!source || isPending) return
    humanizeMutation.mutate(source)
  }, [humanizeMutation, isPending, text])

  const runRefine = useCallback(
    (action: RefineAction) => {
      const source = result?.humanized?.trim()
      if (!source || isPending) return
      // "Regenerate" restarts from the user's original text; the tightening
      // actions build on the text currently displayed.
      if (action === "regenerate") {
        humanizeMutation.mutate(result?.original ?? source)
        return
      }
      refineMutation.mutate({ text: source, action })
    },
    [humanizeMutation, isPending, refineMutation, result],
  )

  const reset = useCallback(() => {
    setText("")
    setResult(null)
    setSettings(DEFAULT_SETTINGS)
    humanizeMutation.reset()
    refineMutation.reset()
  }, [humanizeMutation, refineMutation])

  const error = humanizeMutation.error ?? refineMutation.error
  const errorMessage =
    error instanceof ApiError
      ? error.message
      : error
        ? "We couldn't process the text. Please try again."
        : null

  return {
    text,
    setText,
    settings,
    setSettings,
    result,
    isPending,
    pendingAction: refineMutation.isPending ? refineMutation.variables?.action : undefined,
    errorMessage,
    runHumanize,
    runRefine,
    reset,
  }
}
