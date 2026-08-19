"""Request models for the public API."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

Tone = Literal["natural", "professional", "casual", "technical", "direct"]
SentenceLength = Literal["short", "balanced", "detailed"]
Vocabulary = Literal["simple", "normal", "advanced"]
RefineAction = Literal["regenerate", "shorter", "more_direct"]

MAX_TEXT_LENGTH = 20_000


class PreserveOptions(BaseModel):
    """Categories of content that must survive the rewrite unchanged."""

    names: bool = True
    numbers: bool = True
    dates: bool = True
    urls: bool = True
    technical_terms: bool = True
    code_blocks: bool = True


class RemoveOptions(BaseModel):
    """Categories of writing noise the rewrite should strip out."""

    filler: bool = True
    repetition: bool = True
    corporate_jargon: bool = True
    excessive_transitions: bool = True
    unnecessary_conclusions: bool = True


class _TextPayload(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_TEXT_LENGTH)

    @field_validator("text")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text must contain at least one non-whitespace character")
        return value


class HumanizeRequest(_TextPayload):
    tone: Tone = "natural"
    strength: int = Field(default=3, ge=1, le=5)
    sentence_length: SentenceLength = "balanced"
    vocabulary: Vocabulary = "normal"
    preserve: PreserveOptions = Field(default_factory=PreserveOptions)
    remove: RemoveOptions = Field(default_factory=RemoveOptions)


class RefineRequest(_TextPayload):
    action: RefineAction
    tone: Tone = "natural"
    preserve: PreserveOptions = Field(default_factory=PreserveOptions)
