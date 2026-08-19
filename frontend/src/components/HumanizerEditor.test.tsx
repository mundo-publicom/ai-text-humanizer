import { beforeEach, describe, expect, it, vi } from "vitest"
import { screen, waitFor, within } from "@testing-library/react"

import { HumanizerEditor } from "@/components/HumanizerEditor"
import { buildResponse, jsonResponse, renderWithProviders } from "@/test/utils"

const DRAFT = "It is important to note that we leveraged synergies to deliver the platform."

function mockFetch(...responses: Response[]) {
  const fetchMock = vi.fn()
  responses.forEach((response) => fetchMock.mockResolvedValueOnce(response))
  vi.stubGlobal("fetch", fetchMock)
  return fetchMock
}

/**
 * Must be called *after* render: `userEvent.setup()` installs its own clipboard
 * stub, which would otherwise replace this one.
 */
function stubClipboard() {
  const writeText = vi.fn().mockResolvedValue(undefined)
  Object.defineProperty(navigator, "clipboard", {
    value: { writeText, readText: vi.fn().mockResolvedValue("") },
    configurable: true,
  })
  return writeText
}

function humanizedPanel() {
  return within(screen.getByRole("region", { name: "Humanized" }))
}

beforeEach(() => {
  vi.unstubAllGlobals()
})

describe("HumanizerEditor", () => {
  it("shows the empty result placeholder before anything is generated", () => {
    renderWithProviders(<HumanizerEditor />)
    expect(screen.getByText("Your humanized text will appear here.")).toBeInTheDocument()
  })

  it("keeps Humanize disabled until text is entered", async () => {
    const { user } = renderWithProviders(<HumanizerEditor />)
    const button = screen.getByRole("button", { name: /humanize text/i })
    expect(button).toBeDisabled()

    await user.type(screen.getByLabelText("Original text"), "Hello")
    expect(button).toBeEnabled()
  })

  it("updates the word and character counters as the user types", async () => {
    const { user } = renderWithProviders(<HumanizerEditor />)
    await user.type(screen.getByLabelText("Original text"), "one two three")

    expect(screen.getByText("3 words")).toBeInTheDocument()
    expect(screen.getByText("13 characters")).toBeInTheDocument()
  })

  it("sends the chosen settings and renders the result with statistics", async () => {
    const fetchMock = mockFetch(
      jsonResponse(
        buildResponse({
          original: DRAFT,
          humanized: "We built and shipped the platform.",
          stats: { original_words: 13, humanized_words: 6, word_difference: -7 },
        }),
      ),
    )

    const { user } = renderWithProviders(<HumanizerEditor />)
    await user.type(screen.getByLabelText("Original text"), DRAFT)
    await user.click(screen.getByRole("radio", { name: "Professional" }))
    await user.click(screen.getByRole("button", { name: /humanize text/i }))

    expect(await screen.findByText("We built and shipped the platform.")).toBeInTheDocument()

    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe("/api/v1/humanize")
    const body = JSON.parse((init as RequestInit).body as string)
    expect(body.text).toBe(DRAFT)
    expect(body.tone).toBe("professional")
    expect(body.strength).toBe(3)
    expect(body.preserve.numbers).toBe(true)

    const stats = screen.getByRole("region", { name: "Text statistics" })
    expect(within(stats).getByText("13 words")).toBeInTheDocument()
    expect(within(stats).getByText("6 words")).toBeInTheDocument()
    expect(within(stats).getByText("-7 words")).toBeInTheDocument()
  })

  it("shows a loading state while the request is in flight", async () => {
    let resolve: (response: Response) => void = () => {}
    const pending = new Promise<Response>((res) => {
      resolve = res
    })
    vi.stubGlobal("fetch", vi.fn().mockReturnValue(pending))

    const { user } = renderWithProviders(<HumanizerEditor />)
    await user.type(screen.getByLabelText("Original text"), DRAFT)
    await user.click(screen.getByRole("button", { name: /humanize text/i }))

    expect(await humanizedPanel().findByText("Humanizing...")).toBeInTheDocument()
    expect(screen.getByRole("button", { name: /humanizing/i })).toBeDisabled()
    // The original text stays visible and readable during generation.
    expect(screen.getByLabelText("Original text")).toHaveValue(DRAFT)

    resolve(jsonResponse(buildResponse()))
    await waitFor(() =>
      expect(humanizedPanel().queryByText("Humanizing...")).not.toBeInTheDocument(),
    )
  })

  it("shows a friendly message when the backend fails", async () => {
    mockFetch(jsonResponse({ success: false, error: "We couldn't process the text. Please try again." }, 502))

    const { user } = renderWithProviders(<HumanizerEditor />)
    await user.type(screen.getByLabelText("Original text"), DRAFT)
    await user.click(screen.getByRole("button", { name: /humanize text/i }))

    const alert = await screen.findByRole("alert")
    expect(alert).toHaveTextContent("We couldn't process the text. Please try again.")
  })

  it("copies the result and confirms with a temporary label", async () => {
    mockFetch(jsonResponse(buildResponse({ humanized: "A cleaner draft." })))

    const { user } = renderWithProviders(<HumanizerEditor />)
    const writeText = stubClipboard()
    await user.type(screen.getByLabelText("Original text"), DRAFT)
    await user.click(screen.getByRole("button", { name: /humanize text/i }))
    await screen.findByText("A cleaner draft.")

    await user.click(screen.getByRole("button", { name: "Copy" }))
    expect(writeText).toHaveBeenCalledWith("A cleaner draft.")
    expect(await screen.findByRole("button", { name: "Copied" })).toBeInTheDocument()
  })

  it("keeps the previous result visible when a refine call fails", async () => {
    mockFetch(
      jsonResponse(buildResponse({ original: DRAFT, humanized: "A cleaner draft." })),
      jsonResponse({ success: false, error: "Too many requests right now." }, 429),
    )

    const { user } = renderWithProviders(<HumanizerEditor />)
    await user.type(screen.getByLabelText("Original text"), DRAFT)
    await user.click(screen.getByRole("button", { name: /humanize text/i }))
    await screen.findByText("A cleaner draft.")

    await user.click(screen.getByRole("button", { name: "Shorter" }))

    expect(await screen.findByRole("alert")).toHaveTextContent("Too many requests right now.")
    expect(screen.getByText("A cleaner draft.")).toBeInTheDocument()
  })

  it("sends a refine request when Shorter is used", async () => {
    const fetchMock = mockFetch(
      jsonResponse(buildResponse({ original: DRAFT, humanized: "A cleaner draft." })),
      jsonResponse(
        buildResponse({
          humanized: "Cleaner.",
          stats: { original_words: 1, humanized_words: 1, word_difference: 0 },
        }),
      ),
    )

    const { user } = renderWithProviders(<HumanizerEditor />)
    await user.type(screen.getByLabelText("Original text"), DRAFT)
    await user.click(screen.getByRole("button", { name: /humanize text/i }))
    await screen.findByText("A cleaner draft.")

    await user.click(screen.getByRole("button", { name: "Shorter" }))
    expect(await screen.findByText("Cleaner.")).toBeInTheDocument()

    const [url, init] = fetchMock.mock.calls[1]
    expect(url).toBe("/api/v1/refine")
    const body = JSON.parse((init as RequestInit).body as string)
    expect(body.action).toBe("shorter")
    expect(body.text).toBe("A cleaner draft.")
  })

  it("regenerates from the user's original text", async () => {
    const fetchMock = mockFetch(
      jsonResponse(buildResponse({ original: DRAFT, humanized: "First attempt." })),
      jsonResponse(buildResponse({ original: DRAFT, humanized: "Second attempt." })),
    )

    const { user } = renderWithProviders(<HumanizerEditor />)
    await user.type(screen.getByLabelText("Original text"), DRAFT)
    await user.click(screen.getByRole("button", { name: /humanize text/i }))
    await screen.findByText("First attempt.")

    await user.click(screen.getByRole("button", { name: "Regenerate" }))
    expect(await screen.findByText("Second attempt.")).toBeInTheDocument()

    const [url, init] = fetchMock.mock.calls[1]
    expect(url).toBe("/api/v1/humanize")
    expect(JSON.parse((init as RequestInit).body as string).text).toBe(DRAFT)
  })

  it("surfaces a preservation warning without hiding the result", async () => {
    mockFetch(
      jsonResponse(
        buildResponse({
          humanized: "We shipped a new release.",
          warning: "Some values you asked to preserve may have changed in the rewrite.",
          missing_protected_values: ["2.5.3"],
        }),
      ),
    )

    const { user } = renderWithProviders(<HumanizerEditor />)
    await user.type(screen.getByLabelText("Original text"), DRAFT)
    await user.click(screen.getByRole("button", { name: /humanize text/i }))

    expect(await screen.findByText("We shipped a new release.")).toBeInTheDocument()
    expect(screen.getByRole("status")).toHaveTextContent("may have changed")
    expect(screen.getByText(/2\.5\.3/)).toBeInTheDocument()
  })

  it("clears the editor when Start over is used", async () => {
    mockFetch(jsonResponse(buildResponse({ humanized: "A cleaner draft." })))

    const { user } = renderWithProviders(<HumanizerEditor />)
    await user.type(screen.getByLabelText("Original text"), DRAFT)
    await user.click(screen.getByRole("button", { name: /humanize text/i }))
    await screen.findByText("A cleaner draft.")

    await user.click(screen.getByRole("button", { name: /start over/i }))

    expect(screen.getByLabelText("Original text")).toHaveValue("")
    // The result panel cross-fades between states, so the placeholder mounts
    // after the outgoing result has finished exiting.
    expect(await screen.findByText("Your humanized text will appear here.")).toBeInTheDocument()
  })

  it("reveals the advanced settings and toggles a preserve option", async () => {
    const fetchMock = mockFetch(jsonResponse(buildResponse()))

    const { user } = renderWithProviders(<HumanizerEditor />)
    await user.type(screen.getByLabelText("Original text"), DRAFT)
    await user.click(screen.getByRole("button", { name: /advanced settings/i }))

    const numbers = await screen.findByRole("checkbox", { name: "Numbers" })
    expect(numbers).toBeChecked()
    await user.click(numbers)

    await user.click(screen.getByRole("button", { name: /humanize text/i }))
    await waitFor(() => expect(fetchMock).toHaveBeenCalled())

    const body = JSON.parse((fetchMock.mock.calls[0][1] as RequestInit).body as string)
    expect(body.preserve.numbers).toBe(false)
    expect(body.preserve.dates).toBe(true)
  })
})
