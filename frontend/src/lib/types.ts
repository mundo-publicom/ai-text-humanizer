export type Tone = "natural" | "professional" | "casual" | "technical" | "direct"

export type SentenceLength = "short" | "balanced" | "detailed"

export type Vocabulary = "simple" | "normal" | "advanced"

export type Strength = 1 | 2 | 3 | 4 | 5

export type RefineAction = "regenerate" | "shorter" | "more_direct"

export interface PreserveOptions {
  names: boolean
  numbers: boolean
  dates: boolean
  urls: boolean
  technical_terms: boolean
  code_blocks: boolean
}

export interface RemoveOptions {
  filler: boolean
  repetition: boolean
  corporate_jargon: boolean
  excessive_transitions: boolean
  unnecessary_conclusions: boolean
}

export interface HumanizerSettings {
  tone: Tone
  strength: Strength
  sentenceLength: SentenceLength
  vocabulary: Vocabulary
  preserve: PreserveOptions
  remove: RemoveOptions
}

export interface HumanizeRequest {
  text: string
  tone: Tone
  strength: Strength
  sentence_length: SentenceLength
  vocabulary: Vocabulary
  preserve: PreserveOptions
  remove: RemoveOptions
}

export interface RefineRequest {
  text: string
  action: RefineAction
  tone: Tone
  preserve: PreserveOptions
}

export interface TextStatsData {
  original_words: number
  humanized_words: number
  word_difference: number
}

export interface HumanizeResponse {
  success: boolean
  original: string
  humanized: string
  stats: TextStatsData
  warning: string | null
  missing_protected_values: string[]
}

export const MAX_TEXT_LENGTH = 20_000

export const DEFAULT_SETTINGS: HumanizerSettings = {
  tone: "natural",
  strength: 3,
  sentenceLength: "balanced",
  vocabulary: "normal",
  preserve: {
    names: true,
    numbers: true,
    dates: true,
    urls: true,
    technical_terms: true,
    code_blocks: true,
  },
  remove: {
    filler: true,
    repetition: true,
    corporate_jargon: true,
    excessive_transitions: true,
    unnecessary_conclusions: true,
  },
}
