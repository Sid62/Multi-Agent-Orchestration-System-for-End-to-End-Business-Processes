"""
Base agent logic: Ollama LLM invocation and structured JSON output.
All specialized agents use this to call the local model and parse responses.
"""
import json
import re
from typing import Any, Optional

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser
from tenacity import retry, stop_after_attempt, wait_exponential

from backend.config import settings
from backend.logging_config import get_logger

logger = get_logger(__name__)


def get_llm(temperature: float = 0.2) -> ChatOllama:
    """Return configured Ollama chat model (runs 100% locally)."""
    return ChatOllama(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
        temperature=temperature,
    )


def _extract_json(text: str) -> Optional[dict[str, Any]]:
    """Try to extract a JSON object from model output (handles markdown code blocks)."""
    text = text.strip()
    # Remove optional markdown code fence
    for pattern in [r"```(?:json)?\s*([\s\S]*?)```", r"```\s*([\s\S]*?)```"]:
        m = re.search(pattern, text)
        if m:
            text = m.group(1).strip()
            break
    # Find first { ... }
    start = text.find("{")
    if start == -1:
        return None
    depth = 0
    end = -1
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                end = i
                break
    if end == -1:
        return None
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
def invoke_llm(
    system_prompt: str,
    user_prompt: str,
    expect_json: bool = True,
) -> dict[str, Any]:
    """
    Call Ollama with system + user prompt. If expect_json, parse and return a dict;
    otherwise return {"response": raw_string}.
    """
    llm = get_llm()
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]
    chain = llm | StrOutputParser()
    try:
        raw = chain.invoke(messages)
    except Exception as e:
        logger.error("ollama_invoke_error", error=str(e))
        return {"error": str(e), "success": False}
    if not expect_json:
        return {"response": raw, "success": True}
    parsed = _extract_json(raw)
    if parsed is None:
        return {"response": raw, "raw": raw, "success": False, "parse_error": "No valid JSON found"}
    return {**parsed, "success": True}
