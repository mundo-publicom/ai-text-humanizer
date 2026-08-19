import type { ReactElement } from "react"
import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { render, type RenderResult } from "@testing-library/react"
import userEvent from "@testing-library/user-event"

import type { HumanizeResponse } from "@/lib/types"

export function renderWithProviders(ui: ReactElement): RenderResult & {
  user: ReturnType<typeof userEvent.setup>
} {
  const queryClient = new QueryClient({
    defaultOptions: { mutations: { retry: false }, queries: { retry: false } },
  })

  const result = render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>)
  return { ...result, user: userEvent.setup() }
}

export function buildResponse(overrides: Partial<HumanizeResponse> = {}): HumanizeResponse {
  const original = overrides.original ?? "The original draft text."
  const humanized = overrides.humanized ?? "A cleaner draft."
  return {
    success: true,
    original,
    humanized,
    stats: {
      original_words: 4,
      humanized_words: 3,
      word_difference: -1,
    },
    warning: null,
    missing_protected_values: [],
    ...overrides,
  }
}

export function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  })
}
