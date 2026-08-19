const WORD_PATTERN = /[\p{L}\p{N}][\p{L}\p{N}'’-]*/gu

export function countWords(text: string): number {
  return text.match(WORD_PATTERN)?.length ?? 0
}

export function countCharacters(text: string): number {
  return text.length
}

const numberFormat = new Intl.NumberFormat("en-US")

export function formatCount(value: number): string {
  return numberFormat.format(value)
}

export function formatSigned(value: number): string {
  const sign = value > 0 ? "+" : value < 0 ? "-" : ""
  return `${sign}${numberFormat.format(Math.abs(value))}`
}

export function pluralize(count: number, singular: string, plural = `${singular}s`): string {
  return `${formatCount(count)} ${count === 1 ? singular : plural}`
}
