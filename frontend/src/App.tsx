import { HumanizerEditor } from "@/components/HumanizerEditor"
import { ThemeToggle } from "@/components/ThemeToggle"

export default function App() {
  return (
    <div className="min-h-svh bg-background text-foreground">
      {/* Keyboard users land here first and can jump straight to the editor. */}
      <a
        href="#editor"
        className="sr-only focus:not-sr-only focus:fixed focus:top-4 focus:left-4 focus:z-50 focus:rounded-lg focus:bg-primary focus:px-4 focus:py-2 focus:text-sm focus:font-medium focus:text-primary-foreground"
      >
        Skip to the editor
      </a>

      <div className="mx-auto w-full max-w-6xl px-4 py-8 sm:px-6 sm:py-12">
        <header className="mb-8 flex items-start justify-between gap-4 sm:mb-10">
          <div>
            <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">
              Humanizer
              <span
                aria-hidden="true"
                className="ml-2 inline-block size-2 rounded-full bg-primary align-middle"
              />
            </h1>
            <p className="mt-1.5 text-sm text-muted-foreground sm:text-base">
              Turn AI drafts into natural writing.
            </p>
          </div>
          <ThemeToggle />
        </header>

        <main id="editor" tabIndex={-1} className="focus:outline-none">
          <HumanizerEditor />
        </main>

        <footer className="mt-12 border-t border-border pt-6 text-xs leading-relaxed text-muted-foreground">
          <p className="max-w-[70ch]">
            Humanizer rewrites AI-assisted drafts so they read naturally while preserving your
            meaning, facts, and intent. Word counts describe length only. They say nothing about
            whether a text was written by a person, and this tool makes no claim about AI
            detection. Always review the result before you publish it.
          </p>
        </footer>
      </div>
    </div>
  )
}
