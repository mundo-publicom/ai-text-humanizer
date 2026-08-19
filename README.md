# Humanizer

Turn AI drafts into natural writing.

Humanizer takes AI-generated or overly formal text and rewrites it so it reads
the way a person would actually write it - clearer, less padded, more varied in
rhythm - while keeping the meaning, facts, numbers, names, and technical
terminology intact.

**What this is not.** Humanizer is a writing tool, not a detector-evasion tool.
It makes no claim that its output will bypass AI-detection systems, and it
reports no "percentage human" score. The word counts it shows describe length
only. Always review a rewrite before you publish it.

---

## Architecture

```text
┌────────────────────────┐        ┌───────────────────────────┐       ┌──────────────┐
│  frontend (Vite/React) │  /api  │  backend (FastAPI)        │       │ LLM provider │
│  React Query mutations │ ─────► │  validate → protect →     │ ────► │ OpenAI-compat│
│  Tailwind + shadcn/ui  │        │  prompt → call → verify   │       │ /chat/compl. │
└────────────────────────┘        └───────────────────────────┘       └──────────────┘
```

The browser only ever calls same-origin `/api/*` paths. The Vite dev server and
the production nginx image both proxy those to the backend, so **the LLM API key
never leaves the backend process** and is never present in the client bundle.

Request flow inside the backend:

```text
Request
   ↓ Pydantic validation (length, tone, strength, …)
   ↓ Extract protected values (URLs, numbers, dates, versions, identifiers, code)
   ↓ Build the prompt (user text delimited, never concatenated into the system prompt)
   ↓ Call the LLM provider
   ↓ Verify the protected values survived - retry once with stronger instructions
   ↓ Response (+ warning if values are still missing)
```

### Repository layout

```text
.
├── backend/
│   ├── app/
│   │   ├── main.py                     FastAPI app, CORS, error handlers
│   │   ├── config.py                   Environment-driven settings
│   │   ├── dependencies.py             Provider lifecycle + DI
│   │   ├── api/{health,humanize}.py    Thin route handlers
│   │   ├── models/{requests,responses} Pydantic schemas
│   │   ├── services/
│   │   │   ├── humanizer.py            Orchestration
│   │   │   ├── protected_values.py     Value extraction
│   │   │   └── validator.py            Post-generation checks
│   │   ├── providers/
│   │   │   ├── base.py                 LLMProvider ABC + error types
│   │   │   └── openai_compatible.py    OpenAI-style implementation
│   │   └── prompts/humanize.py         System + dynamic user prompts
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/                 Editor, panels, selectors, stats
│   │   ├── hooks/useHumanizer.ts       React Query mutations + editor state
│   │   ├── lib/{api,types,text}.ts     Client, shared types, counters
│   │   └── test/
│   ├── nginx.conf
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

### Design decisions worth knowing

- **Provider abstraction.** `LLMProvider` is an ABC with a single `generate`
  method. `OpenAICompatibleProvider` implements it against any service exposing
  an OpenAI-style `/chat/completions` endpoint (OpenAI, Together, Groq, vLLM,
  Ollama's compatible API, an internal gateway, …). Adding another provider
  means adding one class - nothing else changes.
- **Protected values.** Before the rewrite, the backend extracts concrete
  literals from the source: URLs, email addresses, numbers, currency amounts,
  percentages, dates, semantic versions, and identifier-shaped tokens like
  `us-central1` or `snake_case_name`. They are listed in the prompt and checked
  afterwards. Proper names are *not* extracted - reliable name detection needs
  an NER model, and a "capitalised word" heuristic would warn on almost every
  rewrite. The `Names` toggle is still honoured through the prompt.
- **Retry, then warn.** If a rewrite drops a value whose preservation category
  is enabled, the backend retries once with explicit instructions naming the
  lost values. If the second attempt is no better, it returns the best attempt
  along with `warning` and `missing_protected_values` rather than pretending the
  check passed. The UI shows that warning above the result.
- **Prompt injection.** The user's text is placed in the *user* message between
  `<<<TEXT_TO_REWRITE` / `TEXT_TO_REWRITE>>>` markers and never interpolated
  into the system prompt. The system prompt instructs the model to rewrite any
  instruction-shaped wording inside those markers as ordinary text.
- **No database.** The MVP is stateless. Nothing is persisted, and no account is
  required.

---

## Design system

The interface is governed by a small set of locked decisions. They live in
`frontend/src/index.css` as CSS custom properties, so a change there propagates
through every component.

**One accent, locked.** A single teal carries every interactive affordance:
primary button, slider fill, checkboxes, focus ring, selected segment, the mark
beside the wordmark. There is no second accent. Red, amber, and green appear
only as semantic state (destructive, warning, success), never as decoration.

**Contrast is measured, not assumed.** Every text-on-surface pair in the app
clears WCAG AA (4.5:1) in both themes. The light-mode accent and status colours
were darkened specifically to hit that bar. The lowest measured ratio is 5.19
(button label on the primary button, light) and 6.42 (unselected segment, dark);
body copy sits at 17.3 and 16.9.

| Pair | Light | Dark |
| --- | --- | --- |
| Body text on page | 17.28 | 16.88 |
| Editor text on card | 17.90 | 15.55 |
| Primary button label on button | 5.19 | 8.35 |
| Muted text (counters, helper copy) on card | 5.84 | 6.78 |
| Difference value on card | 5.36 | 8.59 |

**No pure black or pure white.** Both grounds are tinted off-neutrals so
surfaces have depth. The dark theme is off-black, never `#000`.

**One radius scale.** `--radius` drives everything; containers step up from the
control radius so nested corners stay concentric.

**Motion is CSS, and content never depends on it.** Entrances are transitions
paired with `@starting-style`, not keyframes with `fill-mode: both`. The declared
state is the final, visible state, and `@starting-style` only supplies the value
to animate from. If the transition never runs (older browser, reduced-motion
preference, throttled frame loop), the content is simply there. Every animation
in the app is justified in a comment next to its rule; there are four, and all of
them collapse under `prefers-reduced-motion: reduce`.

**Typography.** Plus Jakarta Sans, self-hosted through Fontsource. No external
font requests at runtime. Tabular figures are on globally so the word and
character counters do not jitter as the user types, and the editor panels are
capped at a 68-character measure for readability.

---

## Requirements

- **Node.js 20+** (developed against 22) and npm
- **Python 3.12+**
- An API key for any OpenAI-compatible chat-completions endpoint
- Optional: Docker with Compose v2

---

## Local installation

Clone the repository, then create your environment file:

```bash
cp .env.example .env
```

Fill in `LLM_API_KEY`, and adjust `LLM_BASE_URL` / `LLM_MODEL` if you are not
using OpenAI.

### Backend

```bash
cd backend && python -m venv .venv && pip install -r requirements-dev.txt
```

Run it:

```bash
cd backend && python -m uvicorn app.main:app --reload --port 8000
```

The API is now on <http://localhost:8000>, with interactive docs at
<http://localhost:8000/docs>.

### Frontend

```bash
cd frontend && npm install
```

Run it:

```bash
cd frontend && npm run dev
```

The app is now on <http://localhost:5173>. Its `/api` requests are proxied to
the backend, so no CORS configuration is needed for local development.

---

## Environment variables

All of these are read by the **backend**. None of them reach the browser.

| Variable | Default | Purpose |
| --- | --- | --- |
| `LLM_API_KEY` | *(empty)* | Credential for the provider. Required. Without it the API returns `503`. |
| `LLM_BASE_URL` | `https://api.openai.com/v1` | Base URL of the OpenAI-compatible API. `/chat/completions` is appended. |
| `LLM_MODEL` | `gpt-4o-mini` | Model identifier passed to the provider. |
| `LLM_TIMEOUT_SECONDS` | `90` | Per-request timeout. |
| `LLM_MAX_OUTPUT_TOKENS` | `16384` | Upper bound on the completion. Reasoning models count hidden reasoning tokens against this too. |
| `LLM_MAX_TOKENS_PARAM` | `auto` | `auto`, `max_tokens`, or `max_completion_tokens`. See model compatibility below. |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated origins allowed to call the API directly. Only relevant when bypassing the proxy. |
| `BACKEND_PORT` | `8000` | Host port published by Compose. |
| `FRONTEND_PORT` | `5173` | Host port published by Compose. |

The frontend reads two optional build-time variables (see
`frontend/.env.example`):

| Variable | Default | Purpose |
| --- | --- | --- |
| `VITE_BACKEND_URL` | `http://localhost:8000` | Where `npm run dev` forwards `/api`. |
| `VITE_API_BASE_URL` | *(empty)* | Set only if you want the browser to call the backend directly instead of via the proxy. Requires a matching `CORS_ORIGINS`. |

Never put a provider key in a `VITE_`-prefixed variable: those are inlined into
the client bundle at build time.

---

## Development commands

### Backend (from `backend/`)

| Command | Description |
| --- | --- |
| `./.venv/bin/python -m uvicorn app.main:app --reload` | Run the API with hot reload |
| `./.venv/bin/python -m pytest` | Run the test suite |
| `./.venv/bin/python -m pytest -q tests/test_provider.py` | Run one test file |

### Frontend (from `frontend/`)

| Command | Description |
| --- | --- |
| `npm run dev` | Vite dev server with the `/api` proxy |
| `npm run build` | Type check (`tsc -b`) and produce a production build |
| `npm run typecheck` | Type check only |
| `npm run test` | Run the Vitest suite once |
| `npm run test:watch` | Run Vitest in watch mode |
| `npm run lint` | Run oxlint |
| `npm run preview` | Serve the production build locally |

---

## Docker

Build and start both services:

```bash
docker compose up --build
```

The app is served at <http://localhost:5173> (nginx), and the API is alsoJ
published directly at <http://localhost:8000>. Compose reads your `.env` file
at the repository root. If `LLM_API_KEY` is unset the stack still starts, but
`/api/health` reports `"llm_configured": false` and rewrite requests answer
`503`.

Stop everything:

```bash
docker compose down
```

The frontend image is a two-stage build: Node compiles the Vite bundle, then
nginx serves the static files and proxies `/api/` to the `backend` service on
the internal network. The backend image runs as a non-root user.

---

## API endpoints

### `GET /api/health`

```json
{ "status": "ok", "llm_configured": true }
```

Reports readiness without exposing any configuration values.

### `POST /api/v1/humanize`

Request:

```json
{
  "text": "Original text...",
  "tone": "natural",
  "strength": 3,
  "sentence_length": "balanced",
  "vocabulary": "normal",
  "preserve": {
    "names": true,
    "numbers": true,
    "dates": true,
    "urls": true,
    "technical_terms": true,
    "code_blocks": true
  },
  "remove": {
    "filler": true,
    "repetition": true,
    "corporate_jargon": true,
    "excessive_transitions": true,
    "unnecessary_conclusions": true
  }
}
```

- `tone`: `natural` | `professional` | `casual` | `technical` | `direct`
- `strength`: integer `1`-`5` (1 = minimal edits, 5 = aggressive rewrite)
- `sentence_length`: `short` | `balanced` | `detailed`
- `vocabulary`: `simple` | `normal` | `advanced`
- `text`: 1-20,000 characters, not whitespace-only

Response:

```json
{
  "success": true,
  "original": "Original text...",
  "humanized": "Humanized text...",
  "stats": { "original_words": 245, "humanized_words": 211, "word_difference": -34 },
  "warning": null,
  "missing_protected_values": []
}
```

### `POST /api/v1/refine`

Request:

```json
{ "text": "Current humanized text...", "action": "shorter" }
```

`action` is one of `regenerate`, `shorter`, `more_direct`. Optional `tone` and
`preserve` fields accept the same values as `/humanize`. The response shape is
identical to `/humanize`.

### Errors

Every failure returns `{"success": false, "error": "...", "detail": null}` with
a message safe to show a user. The real cause is logged server-side; provider
hostnames, payloads, and credentials are never returned.

| Status | Cause |
| --- | --- |
| `422` | Invalid input (empty text, over 20,000 characters, unknown tone/action, strength out of range) |
| `429` | Provider rate limit |
| `502` | Provider returned an unusable response |
| `503` | Missing configuration, bad credentials, or provider unavailable |
| `504` | Provider timeout |

---

## Configuring the LLM provider

Any service that speaks the OpenAI chat-completions protocol works. Set three
variables in `.env`:

```env
LLM_API_KEY=sk-...
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
```

Examples for other providers:

```env
# Groq
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_MODEL=llama-3.3-70b-versatile

# Together AI
LLM_BASE_URL=https://api.together.xyz/v1
LLM_MODEL=meta-llama/Llama-3.3-70B-Instruct-Turbo

# A local vLLM or Ollama OpenAI-compatible server
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.1
```

`LLM_BASE_URL` must be the base - the provider appends `/chat/completions`
itself.

### Model compatibility

Not every OpenAI-compatible endpoint accepts the same request body. Newer OpenAI
models replaced `max_tokens` with `max_completion_tokens`, and the reasoning
models (gpt-5, o-series) reject a custom `temperature` entirely.

The provider handles this by negotiating. When the API rejects a parameter it
names in `error.param`, the provider adapts the payload and retries, then
remembers the adaptation for the rest of the process lifetime. A gpt-5 request
therefore looks like this:

```text
1. max_tokens + temperature          -> 400, 'max_tokens' unsupported
2. max_completion_tokens + temperature -> 400, 'temperature' unsupported
3. max_completion_tokens             -> 200
   every later request               -> 200, no probes
```

Two probe requests on the first call after boot, then no overhead. To skip them
entirely, pin the parameter:

```env
LLM_MAX_TOKENS_PARAM=max_completion_tokens
```

Reasoning models also bill their hidden reasoning against the completion cap, so
a generous-looking budget can be spent before any visible text is produced. When
that happens the API returns `finish_reason: "length"`, and the backend answers
`502` with "The rewrite was cut off before it finished" rather than an opaque
error. Raise `LLM_MAX_OUTPUT_TOKENS` if you hit it on long inputs.

A `400`, `404`, or `422` that cannot be adapted is reported as a configuration
error (`503`), not a transient outage, because retrying an identical request
will not help. A wrong `LLM_MODEL` is the usual cause.

### Adding a different provider

Implement the ABC in `backend/app/providers/base.py`:

```python
class LLMProvider(ABC):
    @abstractmethod
    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
    ) -> str: ...
```

Raise the error types from the same module (`LLMTimeoutError`,
`LLMRateLimitError`, `LLMUnavailableError`, `LLMInvalidResponseError`,
`LLMConfigurationError`) so the API maps failures to the right status codes.
Then return your class from `build_provider` in
`backend/app/dependencies.py`.

---

## Project skills

`.claude/skills/` holds 20 design and UI skills installed from three upstream
repositories:

| Source | Skills |
| --- | --- |
| [leonxlnx/taste-skill](https://github.com/leonxlnx/taste-skill) | `design-taste-frontend`, `redesign-existing-projects`, `high-end-visual-design`, `minimalist-ui`, `industrial-brutalist-ui`, `gpt-taste`, `stitch-design-taste`, `image-to-code`, `full-output-enforcement`, `brandkit`, `imagegen-frontend-web`, `imagegen-frontend-mobile` |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | `ui-ux-pro-max`, `ui-styling`, `design-system`, `design`, `brand`, `banner-design`, `slides` |
| [freshtechbro/claudedesignskills](https://github.com/freshtechbro/claudedesignskills) | `motion-framer` |

`taste-skill-v1` was skipped: it is a legacy duplicate of `design-taste-frontend`,
and installing both would put two competing design-taste skills in the listing.

`ui-ux-pro-max` ships a local search tool used to derive this project's palette
and type direction:

```bash
python3 .claude/skills/ui-ux-pro-max/scripts/search.py "AI writing tool text editor productivity SaaS" --design-system
```

Note that `.claude/skills/` is about 11 MB, most of it the searchable CSV and
JSON datasets behind `ui-ux-pro-max` and `ui-styling`.
