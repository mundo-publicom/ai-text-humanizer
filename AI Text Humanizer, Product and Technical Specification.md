# AI Text Humanizer
## Product and Technical Specification

### 1. Product Goal

Build a simple web application where a user can:

1. Paste AI-generated or overly formal text.
2. Choose how they want it rewritten.
3. Click **Humanize**.
4. Receive a more natural version of the text.
5. Compare the original and rewritten versions.
6. Copy, regenerate, or fine-tune the result.

The core principle is:

**Humanize the writing without changing its meaning, facts, numbers, names, technical terminology, or intent.**

The product should not claim to guarantee that text will bypass AI detectors. The goal is better writing, not detector manipulation.

---

# 2. Core User Flow

```text
Landing Page
      ↓
Paste Text
      ↓
Choose Humanization Settings
      ↓
Click "Humanize"
      ↓
Backend sends structured prompt to LLM
      ↓
LLM returns rewritten text
      ↓
Display Original | Humanized
      ↓
Copy / Regenerate / Adjust
```

The MVP should require no account.

---

# 3. Main UI

## Input Area

Large textarea:

```text
Paste your text here...
```

Display:

```text
Characters: 1,245
Words: 218
```

Buttons:

```text
Humanize
Clear
Paste
```

Example layout:

```text
┌──────────────────────────────────────────────────────────────┐
│ AI Text Humanizer                                            │
│                                                              │
│ Make AI-written text sound natural while preserving meaning. │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│ Original Text                                                │
│ ┌──────────────────────────────────────────────────────────┐ │
│ │ Paste your AI generated text here...                    │ │
│ │                                                          │ │
│ │                                                          │ │
│ └──────────────────────────────────────────────────────────┘ │
│                                                              │
│ Tone                                                         │
│ [Natural] [Professional] [Casual] [Technical] [Direct]       │
│                                                              │
│ Humanization                                                 │
│ Light ──────────●────────── Strong                            │
│                                                              │
│ ☑ Preserve facts                                             │
│ ☑ Preserve technical terminology                             │
│ ☑ Remove AI filler                                           │
│ ☑ Reduce repetition                                          │
│                                                              │
│                    [ Humanize Text ]                          │
└──────────────────────────────────────────────────────────────┘
```

---

# 4. Result Screen

After processing, show two panels.

```text
┌──────────────────────┬──────────────────────┐
│ ORIGINAL             │ HUMANIZED            │
│                      │                      │
│ Original text...     │ Rewritten text...    │
│                      │                      │
│                      │                      │
└──────────────────────┴──────────────────────┘
```

Actions:

```text
Copy
Regenerate
Make More Natural
Make Shorter
Make More Professional
Make More Direct
Undo
```

Also display basic statistics:

```text
Original:
245 words

Humanized:
213 words

Reduced:
32 words
```

---

# 5. Humanization Modes

Provide five main presets.

## Natural

Best general-purpose mode.

```text
Natural language
Varied sentence structure
Minimal filler
Clear transitions
Normal conversational rhythm
```

## Professional

For:

```text
Emails
Business communication
Reports
Client communication
Provider communication
```

Characteristics:

```text
Professional
Direct
Clear
Not overly formal
No corporate filler
```

## Casual

Characteristics:

```text
Relaxed
Conversational
Shorter sentences
Natural contractions
Less formal vocabulary
```

## Technical

For developers and technical documentation.

Characteristics:

```text
Preserve technical terminology
Keep commands/code unchanged
Reduce unnecessary explanations
Use direct technical language
```

## Direct

Aggressive simplification.

Example:

Input:

```text
It is important to note that the implementation of this feature
could potentially provide significant improvements in the overall
user experience.
```

Output:

```text
This feature could significantly improve the user experience.
```

---

# 6. Humanization Strength

Add a slider:

```text
1      2      3      4      5
Light                    Strong
```

### Level 1

Minimal editing.

Fix:

```text
awkward wording
obvious repetition
unnecessary filler
```

### Level 2

Improve readability while preserving structure.

### Level 3

Default.

Rewrite sentences naturally while preserving meaning.

### Level 4

More aggressive restructuring.

### Level 5

Rewrite heavily while preserving the original information.

---

# 7. Advanced Controls

Add an expandable:

```text
Advanced Settings
```

Options:

### Sentence Length

```text
Short
Balanced
Detailed
```

### Vocabulary

```text
Simple
Normal
Advanced
```

### Personality

```text
Neutral
Confident
Friendly
Authoritative
```

### Preserve

Checkboxes:

```text
[x] Names
[x] Numbers
[x] Dates
[x] URLs
[x] Technical terminology
[x] Quotes
[x] Code blocks
```

### Remove

```text
[x] AI filler
[x] Repetitive conclusions
[x] Excessive transitions
[x] Corporate jargon
[x] Redundant explanations
```

---

# 8. Important Architecture Decision

Do not simply send:

```text
Make this sound human.
```

That prompt is too weak.

Instead, create a structured humanization engine.

```text
User Input
    ↓
Text Analysis
    ↓
Rewrite Instructions
    ↓
LLM
    ↓
Validation
    ↓
Humanized Output
```

---

# 9. Stage 1, Analyze the Text

Before rewriting, analyze:

```json
{
  "tone": "formal",
  "sentence_variation": "low",
  "repetition": "medium",
  "filler": "high",
  "technical_content": true,
  "contains_numbers": true,
  "contains_urls": false
}
```

This analysis can initially be performed in the same LLM request.

For a more advanced version, make it a separate operation.

---

# 10. Core System Prompt

Use something similar to:

```text
You are a professional writing editor.

Your job is to rewrite text so that it reads naturally while preserving
the author's original meaning.

Rules:

1. Preserve all facts.
2. Preserve names.
3. Preserve numbers.
4. Preserve dates.
5. Preserve URLs.
6. Preserve technical terminology where appropriate.
7. Do not invent personal experiences.
8. Do not invent facts.
9. Do not change the author's position.
10. Remove unnecessary filler.
11. Reduce repetition.
12. Avoid generic AI-style introductions.
13. Avoid unnecessary summaries.
14. Vary sentence length naturally.
15. Prefer clear and direct sentences.
16. Avoid excessive transitional phrases.
17. Avoid corporate jargon unless needed.
18. Do not intentionally add spelling or grammatical mistakes.
19. Do not add fake slang.
20. Maintain the requested tone.

Return only the rewritten text.
```

---

# 11. Dynamic Prompt

Backend constructs the final request.

Example:

```text
Rewrite the following text.

Tone: Professional
Humanization strength: 3/5
Sentence length: Balanced
Vocabulary: Normal

Preserve:
- facts
- names
- numbers
- technical terminology

Improve:
- sentence variation
- natural flow
- clarity
- conciseness

Remove:
- AI filler
- repetitive statements
- excessive transitions
- unnecessary conclusions

Do not add information that is not present in the original.

TEXT:

{{USER_TEXT}}
```

---

# 12. Better Approach, Protected Facts

One major problem with LLM rewriting is accidental factual modification.

Before sending text for rewriting, extract protected entities.

Example input:

```text
We deployed version 2.5.3 on August 18, 2026 using
Google Cloud Run in us-central1.
```

Extract:

```json
{
  "protected": [
    "2.5.3",
    "August 18, 2026",
    "Google Cloud Run",
    "us-central1"
  ]
}
```

After generation, validate that these elements still exist.

If one disappears, reject the output and regenerate.

---

# 13. Humanization Pipeline

Recommended pipeline:

```text
POST /api/humanize

        ↓

Validate input

        ↓

Extract protected entities

        ↓

Build humanization instructions

        ↓

Call LLM

        ↓

Check protected entities

        ↓

Check output similarity

        ↓

Return result
```

---

# 14. Technology Stack

For a fast MVP:

## Frontend

```text
Vite
React
TypeScript
Tailwind CSS
shadcn/ui
```

## Backend

```text
Python
FastAPI
Pydantic
```

## AI Layer

Create a provider abstraction:

```text
OpenAI
Anthropic
Gemini
OpenRouter
Local models
```

Do not lock the application to one provider.

Example:

```python
class LLMProvider:
    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float
    ) -> str:
        ...
```

Implementations:

```text
OpenAIProvider
AnthropicProvider
OpenRouterProvider
OllamaProvider
```

---

# 15. API

## Humanize Text

```http
POST /api/v1/humanize
```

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
    "technical_terms": true
  },
  "remove": {
    "filler": true,
    "repetition": true,
    "corporate_jargon": true
  }
}
```

Response:

```json
{
  "success": true,
  "original": "Original text...",
  "humanized": "Humanized text...",
  "stats": {
    "original_words": 243,
    "humanized_words": 211,
    "difference_percent": 18
  }
}
```

---

# 16. Regeneration API

```http
POST /api/v1/humanize/refine
```

Request:

```json
{
  "text": "Current humanized text...",
  "instruction": "make_more_direct"
}
```

Supported instructions:

```text
more_natural
more_direct
more_professional
more_casual
shorter
longer
simpler
```

---

# 17. Backend Structure

```text
backend/
│
├── app/
│   ├── main.py
│   │
│   ├── api/
│   │   ├── humanize.py
│   │   └── health.py
│   │
│   ├── models/
│   │   ├── requests.py
│   │   └── responses.py
│   │
│   ├── services/
│   │   ├── humanizer.py
│   │   ├── analyzer.py
│   │   ├── entity_extractor.py
│   │   └── validator.py
│   │
│   ├── providers/
│   │   ├── base.py
│   │   ├── openai.py
│   │   ├── anthropic.py
│   │   └── openrouter.py
│   │
│   ├── prompts/
│   │   ├── humanize.py
│   │   └── analyze.py
│   │
│   └── config.py
│
├── requirements.txt
└── Dockerfile
```

---

# 18. Frontend Structure

```text
frontend/
│
├── src/
│   ├── components/
│   │   ├── TextInput.tsx
│   │   ├── HumanizedOutput.tsx
│   │   ├── ToneSelector.tsx
│   │   ├── StrengthSlider.tsx
│   │   ├── AdvancedSettings.tsx
│   │   └── TextStats.tsx
│   │
│   ├── pages/
│   │   └── HumanizerPage.tsx
│   │
│   ├── services/
│   │   └── humanizerApi.ts
│   │
│   ├── hooks/
│   │   └── useHumanizer.ts
│   │
│   └── types/
│       └── humanizer.ts
```

---

# 19. State

Example:

```typescript
interface HumanizerState {
  originalText: string;
  humanizedText: string;

  tone:
    | "natural"
    | "professional"
    | "casual"
    | "technical"
    | "direct";

  strength: number;

  sentenceLength:
    | "short"
    | "balanced"
    | "detailed";

  vocabulary:
    | "simple"
    | "normal"
    | "advanced";

  loading: boolean;
}
```

---

# 20. Text Comparison

A useful feature would be:

```text
Show Changes
```

Highlight:

```text
Removed text
Added text
Modified sentences
```

Do not make this part of the first MVP unless implementation is straightforward.

---

# 21. History

Phase 2:

Keep previous generations:

```text
Original
Version 1
Version 2
Version 3
```

Example:

```text
History

10:42 AM  Natural
10:43 AM  More Direct
10:45 AM  Professional
```

Users can restore any version.

---

# 22. Privacy

For the MVP:

Do not save text by default.

Process:

```text
Browser
   ↓
API
   ↓
LLM
   ↓
Return result
```

If history is added, allow:

```text
Temporary session history

or

User account history
```

Make permanent storage opt-in.

---

# 23. Abuse Protection

Backend limits should include:

```text
Maximum characters per request
Rate limiting
Request timeout
API-key protection
Input validation
```

Example:

```text
Free:
5,000 characters/request
20 requests/day

Pro:
25,000 characters/request
Higher limits
```

---

# 24. Humanization Quality Score

A later version could show:

```text
Naturalness

Before: 43/100
After: 82/100
```

Do not present this as an objective measurement.

It should instead be described as an internal writing-quality score based on things such as:

```text
Sentence variation
Repetition
Filler
Readability
Vocabulary repetition
Paragraph variation
```

---

# 25. Important Feature, User Voice

This is where the product could become significantly better than a basic "humanizer."

Allow users to provide writing samples.

Example:

```text
Train My Style
```

User pastes:

```text
3 to 10 examples of their own writing.
```

The system extracts characteristics such as:

```json
{
  "sentence_length": "short",
  "formality": "medium",
  "directness": "high",
  "technical_language": "high",
  "contractions": "medium",
  "paragraph_length": "short"
}
```

Then offer:

```text
Humanize using My Voice
```

The model receives the style profile plus the text.

This turns the product from:

```text
Generic AI Humanizer
```

into:

```text
Personal Writing Engine
```

That is a much stronger product.

---

# 26. Quality Validation

Do not assume every generation is good.

Validate automatically.

## Meaning Preservation

Original and rewritten versions should maintain high semantic similarity.

## Protected Data

Verify:

```text
Names
Dates
Numbers
URLs
Currency amounts
Technical identifiers
```

## Hallucination Detection

Check whether the generated version contains entities or factual statements absent from the original.

## Repetition

Detect repeated phrases.

---

# 27. Recommended MVP

Do not overbuild version one.

Build only:

```text
1. Text input
2. Humanize button
3. Five tone presets
4. Humanization strength
5. Original vs humanized output
6. Copy
7. Regenerate
8. Make shorter
9. Make more direct
10. Preserve facts/numbers/names
```

Skip initially:

```text
Accounts
Payments
Database
Style training
Browser extensions
AI detection
Chrome extension
Team accounts
Complex analytics
```

---

# 28. MVP Interface

```text
                      HUMANIZER

       Make AI-written text sound natural.


┌────────────────────────────────────────────────────┐
│ Paste your text...                                 │
│                                                    │
│                                                    │
│                                                    │
└────────────────────────────────────────────────────┘

Tone

[Natural] [Professional] [Casual] [Technical] [Direct]


Humanization

Light ─────────────●──────── Strong


Advanced ▾


              [ Humanize Text ]


──────────────────────────────────────────────────────

Humanized Version

┌────────────────────────────────────────────────────┐
│ The rewritten text appears here...                 │
│                                                    │
└────────────────────────────────────────────────────┘

[Copy] [Regenerate] [Shorter] [More Direct]
```

---

# 29. Phase 2

Add:

```text
User accounts
Generation history
Saved styles
Custom instructions
Writing samples
API access
Chrome extension
WordPress integration
Google Docs integration
Team accounts
```

---

# 30. Phase 3

The stronger product direction would be:

## Personal Writing Profiles

Instead of asking:

```text
How human should this sound?
```

ask:

```text
Who should this sound like?
```

Profiles:

```text
My Voice
Professional Me
Technical Me
Casual Me
LinkedIn Me
Email Me
```

For example:

```text
Andres, Technical

Directness: 90
Formality: 60
Technical depth: 85
Sentence length: Short
Filler tolerance: Very Low
```

The engine then rewrites text according to that profile.

---

# 31. Product Positioning

Avoid building another generic:

```text
AI Humanizer
```

There are many products with essentially that functionality.

A stronger positioning is:

# "Turn AI drafts into your writing."

The differentiation becomes:

```text
AI-generated draft
        ↓
Meaning protection
        ↓
Personal writing profile
        ↓
Natural rewrite
        ↓
Your voice
```

That gives the product a defensible direction beyond simply sending a "make this sound human" prompt to an LLM.

---

# 32. MVP Acceptance Criteria

The MVP is complete when:

- [ ] User can paste text.
- [ ] User can select a tone.
- [ ] User can select humanization strength.
- [ ] User can submit the text.
- [ ] Backend communicates with an LLM.
- [ ] Humanized result is displayed.
- [ ] Names and numbers are preserved.
- [ ] User can copy the result.
- [ ] User can regenerate the result.
- [ ] User can request a shorter result.
- [ ] User can request a more direct result.
- [ ] Loading and error states are implemented.
- [ ] API keys remain server-side.
- [ ] Requests have character limits.
- [ ] Text is not permanently stored by default.
- [ ] Application works on desktop and mobile.