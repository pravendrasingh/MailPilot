"""Minimal OpenAI-compatible chat client (works with Kimi / Moonshot / LiteLLM gateways)."""
import json
import re

import httpx

from ..config import get_settings

settings = get_settings()


class AIError(RuntimeError):
    pass


def chat(
    messages: list[dict],
    max_tokens: int | None = None,
    temperature: float = 0.2,
    model: str | None = None,
) -> str:
    """Run a chat completion and return the assistant content as a string.

    Handles reasoning models: some providers put the final answer in
    `content` and the chain of thought in `reasoning_content`. If `content`
    is empty we fall back to `reasoning_content` so callers still get text.
    """
    if not settings.ai_api_key:
        raise AIError("AI API key is not configured (set AI_API_KEY in .env)")

    url = settings.ai_api_base.rstrip("/") + "/chat/completions"
    payload = {
        "model": model or settings.ai_model,
        "messages": messages,
        "max_tokens": max_tokens or 4096,
        "temperature": temperature,
    }
    if settings.ai_ca_bundle:
        verify: str | bool = settings.ai_ca_bundle
    elif settings.ai_ssl_verify:
        verify = True
    else:
        verify = False

    try:
        resp = httpx.post(
            url,
            headers={
                "Authorization": f"Bearer {settings.ai_api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=settings.ai_timeout_seconds,
            verify=verify,
        )
    except httpx.HTTPError as exc:
        raise AIError(f"AI request failed: {exc}") from exc

    if resp.status_code != 200:
        raise AIError(f"AI API error {resp.status_code}: {resp.text[:500]}")

    data = resp.json()
    try:
        choice = data["choices"][0]["message"]
    except (KeyError, IndexError) as exc:
        raise AIError(f"Unexpected AI response shape: {json.dumps(data)[:500]}") from exc

    content = (choice.get("content") or "").strip()
    if not content:
        # Reasoning models may leave content empty; fall back to the reasoning trace.
        content = (choice.get("reasoning_content") or "").strip()
    return content


def extract_json(text: str) -> dict:
    """Robustly pull the first JSON object out of a model reply.

    Strips markdown fences, then scans balanced braces so prose around the
    JSON does not break parsing.
    """
    if not text:
        raise AIError("Empty AI response")

    cleaned = re.sub(r"```(?:json)?", "", text)
    cleaned = cleaned.replace("```", "").strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    start = cleaned.find("{")
    while start != -1:
        depth = 0
        in_string = False
        escaped = False
        for i in range(start, len(cleaned)):
            ch = cleaned[i]
            if in_string:
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    in_string = False
            else:
                if ch == '"':
                    in_string = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        candidate = cleaned[start : i + 1]
                        try:
                            return json.loads(candidate)
                        except json.JSONDecodeError:
                            break
        start = cleaned.find("{", start + 1)

    raise AIError(f"No JSON object found in AI response: {text[:300]}")
