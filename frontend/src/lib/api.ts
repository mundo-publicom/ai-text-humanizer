import type {
  HumanizeRequest,
  HumanizeResponse,
  RefineRequest,
} from "@/lib/types"

// Empty by default: the Vite dev server and the production nginx image both
// proxy /api to the backend, so the browser never talks to the LLM directly.
const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "")

const GENERIC_ERROR = "We couldn't process the text. Please try again."

export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = "ApiError"
    this.status = status
  }
}

async function post<TBody, TResult>(path: string, body: TBody): Promise<TResult> {
  let response: Response

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    })
  } catch {
    throw new ApiError(
      "We couldn't reach the service. Check your connection and try again.",
      0,
    )
  }

  if (!response.ok) {
    throw new ApiError(await readErrorMessage(response), response.status)
  }

  try {
    return (await response.json()) as TResult
  } catch {
    throw new ApiError(GENERIC_ERROR, response.status)
  }
}

async function readErrorMessage(response: Response): Promise<string> {
  try {
    const payload: unknown = await response.json()
    if (payload && typeof payload === "object") {
      const record = payload as Record<string, unknown>
      if (typeof record.error === "string" && record.error.trim()) {
        return record.error
      }
      if (typeof record.detail === "string" && record.detail.trim()) {
        return record.detail
      }
    }
  } catch {
    // Fall through to the generic message below.
  }

  if (response.status === 429) {
    return "Too many requests right now. Please wait a moment and try again."
  }
  if (response.status >= 500) {
    return "The service is temporarily unavailable. Please try again shortly."
  }
  return GENERIC_ERROR
}

export function humanize(request: HumanizeRequest): Promise<HumanizeResponse> {
  return post<HumanizeRequest, HumanizeResponse>("/api/v1/humanize", request)
}

export function refine(request: RefineRequest): Promise<HumanizeResponse> {
  return post<RefineRequest, HumanizeResponse>("/api/v1/refine", request)
}
