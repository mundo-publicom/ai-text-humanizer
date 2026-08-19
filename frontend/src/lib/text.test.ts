import { describe, expect, it } from "vitest"

import { countCharacters, countWords, formatSigned, pluralize } from "@/lib/text"

describe("countWords", () => {
  it("counts plain words", () => {
    expect(countWords("The quick brown fox")).toBe(4)
  })

  it("returns zero for empty and whitespace-only text", () => {
    expect(countWords("")).toBe(0)
    expect(countWords("   \n\t ")).toBe(0)
  })

  it("treats hyphenated and apostrophised words as one word", () => {
    expect(countWords("state-of-the-art doesn't count twice")).toBe(4)
  })

  it("counts accented words, and treats a dotted version as its parts", () => {
    expect(countWords("Version 2.5.3 déployée")).toBe(5)
  })
})

describe("countCharacters", () => {
  it("counts every character including whitespace", () => {
    expect(countCharacters("ab c")).toBe(4)
  })
})

describe("formatSigned", () => {
  it("formats negative, positive and zero differences", () => {
    expect(formatSigned(-34)).toBe("-34")
    expect(formatSigned(12)).toBe("+12")
    expect(formatSigned(0)).toBe("0")
  })

  it("groups thousands", () => {
    expect(formatSigned(-1234)).toBe("-1,234")
  })
})

describe("pluralize", () => {
  it("uses the singular form for exactly one", () => {
    expect(pluralize(1, "word")).toBe("1 word")
    expect(pluralize(2, "word")).toBe("2 words")
  })
})
