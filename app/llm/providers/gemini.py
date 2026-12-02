"""GeminiProvider."""

from __future__ import annotations

import json
from typing import Any

from google import genai
from google.genai import types

from app.llm.gateway import ToolRequest


def _parts(resp: types.GenerateContentResponse) -> list[types.Part]:
    """Your test 4 crashed on resp.text. Never use .text, read the parts."""
    cands = resp.candidates or []
    if not cands or cands[0].content is None:
        return []
    return cands[0].content.parts or []


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str, model: str) -> None:
        self._client = genai.Client(api_key=api_key)
        self._model = model

    def generate_json(self, prompt: str, schema: dict[str, Any], max_output_tokens: int) -> dict[str, Any]:
        resp = self._client.models.generate_content(
            model=self._model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=schema,
                max_output_tokens=max_output_tokens,
            )
        )
        text = "".join(p.text for p in _parts(resp) if p.text)
        data = json.loads(text)  # bad JSON raises, the gateway tries the next provider
        if not isinstance(data, dict):
            raise TypeError("model returned JSON that is not an object")
        return data

    def generate_step(self, prompt: str, tools: list[dict[str, Any]], max_output_tokens: int) -> str | ToolRequest:
        resp = self._client.models.generate_content(
            model=self._model,
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[types.Tool(
                    function_declarations=[types.FunctionDeclaration(**t) for t in tools]
                )],
                max_output_tokens=max_output_tokens,
            ),
        )
        parts = _parts(resp)
        for p in parts:  # a tool request wins over any text next to it
            if p.function_call and p.function_call.name:
                return ToolRequest(name=p.function_call.name)
        text = "".join(p.text for p in parts if p.text)
        if not text.strip():
            raise ValueError("empty response from Gemini")
        return text