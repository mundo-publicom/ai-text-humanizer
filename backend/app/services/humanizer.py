"""Orchestration for humanize and refine requests.

Route handlers stay thin: they hand a validated request to this service, which
extracts protected values, builds the prompt, calls the provider, validates the
result, and assembles the response.
"""

from __future__ import annotations

import logging
import re
from typing import Callable

from app.models.requests import HumanizeRequest, PreserveOptions, RefineRequest
from app.models.responses import HumanizeResponse, TextStats
from app.prompts.humanize import (
    SYSTEM_PROMPT,
    build_humanize_prompt,
    build_refine_prompt,
)
from app.providers.base import LLMInvalidResponseError, LLMProvider
from app.services.protected_values import (
    ProtectedValue,
    extract_protected_values,
    filter_by_enabled,
)
from app.services.validator import find_missing_values

logger = logging.getLogger(__name__)

_WORD_RE = re.compile(r"\b[\w'’-]+\b", re.UNICODE)
_FENCE_RE = re.compile(r"^```[a-zA-Z0-9_-]*\n(.*)\n```$", re.DOTALL)

# Higher strength gets a little more freedom in the sampler.
_TEMPERATURE_BY_STRENGTH: dict[int, float] = {1: 0.3, 2: 0.45, 3: 0.6, 4: 0.75, 5: 0.9}

PRESERVATION_WARNING = (
    "Some values you asked to preserve may have changed in the rewrite. "
    "Please review the highlighted result before using it."
)


def count_words(text: str) -> int:
    return len(_WORD_RE.findall(text))


class HumanizerService:
    def __init__(self, provider: LLMProvider) -> None:
        self._provider = provider

    async def humanize(self, request: HumanizeRequest) -> HumanizeResponse:
        protected = self._protected_for(request.text, request.preserve)
        temperature = _TEMPERATURE_BY_STRENGTH[request.strength]

        def build(reinforce: bool, missing: list[ProtectedValue] | None) -> str:
            return build_humanize_prompt(request, protected, reinforce, missing)

        return await self._generate(request.text, protected, build, temperature)

    async def refine(self, request: RefineRequest) -> HumanizeResponse:
        protected = self._protected_for(request.text, request.preserve)
        # "regenerate" benefits from more variation than the tightening actions.
        temperature = 0.85 if request.action == "regenerate" else 0.55

        def build(reinforce: bool, missing: list[ProtectedValue] | None) -> str:
            return build_refine_prompt(request, request.action, protected, reinforce, missing)

        return await self._generate(request.text, protected, build, temperature)

    async def _generate(
        self,
        original: str,
        protected: list[ProtectedValue],
        build_prompt: Callable[[bool, list[ProtectedValue] | None], str],
        temperature: float,
    ) -> HumanizeResponse:
        result = await self._call_provider(build_prompt(False, None), temperature, original)
        missing = find_missing_values(result, protected)

        if missing:
            logger.info(
                "Retrying generation: %d protected value(s) missing from the first attempt",
                len(missing),
            )
            retry = await self._call_provider(
                build_prompt(True, missing), max(temperature - 0.2, 0.1), original
            )
            retry_missing = find_missing_values(retry, protected)
            # Keep whichever attempt preserved more, rather than blindly taking the retry.
            if len(retry_missing) <= len(missing):
                result, missing = retry, retry_missing

        warning = PRESERVATION_WARNING if missing else None
        return HumanizeResponse(
            success=True,
            original=original,
            humanized=result,
            stats=_build_stats(original, result),
            warning=warning,
            missing_protected_values=[value.value for value in missing],
        )

    async def _call_provider(self, user_prompt: str, temperature: float, original: str) -> str:
        raw = await self._provider.generate(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=temperature,
        )
        cleaned = _clean_output(raw, original)
        if not cleaned:
            raise LLMInvalidResponseError("provider returned an empty rewrite")
        return cleaned

    @staticmethod
    def _protected_for(text: str, preserve: PreserveOptions) -> list[ProtectedValue]:
        enabled = {field for field in type(preserve).model_fields if getattr(preserve, field)}
        # Names are honoured through the prompt only; see protected_values docs.
        enabled.discard("names")
        values = extract_protected_values(text)
        return filter_by_enabled(values, enabled)


def _build_stats(original: str, humanized: str) -> TextStats:
    original_words = count_words(original)
    humanized_words = count_words(humanized)
    return TextStats(
        original_words=original_words,
        humanized_words=humanized_words,
        word_difference=humanized_words - original_words,
    )


def _clean_output(raw: str, original: str) -> str:
    """Drop a wrapping code fence or leading label the model may have added.

    A fence is only removed when the source text did not open with one - if the
    author pasted a code block, that fence is part of the content.
    """

    text = raw.strip()
    if not original.lstrip().startswith("```"):
        fenced = _FENCE_RE.match(text)
        if fenced:
            text = fenced.group(1).strip()
    for prefix in ("Rewritten text:", "Here is the rewritten text:", "Revised text:"):
        if text.lower().startswith(prefix.lower()):
            text = text[len(prefix):].lstrip(" \n:")
    return text.strip()
