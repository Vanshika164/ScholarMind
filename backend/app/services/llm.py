"""Multi-provider LLM factory supporting Gemini, OpenAI, and Hugging Face."""

import json
import re
from typing import Any, Dict, Optional, Type, TypeVar

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from app.core.config import get_settings
from app.core.logging import logger

T = TypeVar("T", bound=BaseModel)


class MissingLLMKeyError(RuntimeError):
    """Raised when the configured LLM provider lacks required credentials."""


def get_chat_model(temperature: float = 0.2) -> BaseChatModel:
    """Instantiate the configured LangChain chat model."""
    settings = get_settings()
    provider = settings.llm_provider.strip().lower()

    if provider == "gemini":
        if not settings.gemini_api_key:
            raise MissingLLMKeyError(
                "GEMINI_API_KEY is not configured. Set GEMINI_API_KEY in your .env file "
                "or switch LLM_PROVIDER to openai or huggingface."
            )
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=settings.gemini_api_key,
            temperature=temperature,
        )

    if provider == "openai":
        if not settings.openai_api_key:
            raise MissingLLMKeyError(
                "OPENAI_API_KEY is not configured. Set OPENAI_API_KEY in your .env file."
            )
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            temperature=temperature,
        )

    if provider == "huggingface":
        if not settings.huggingface_api_token:
            raise MissingLLMKeyError(
                "HUGGINGFACE_API_TOKEN is not configured. Set HUGGINGFACE_API_TOKEN in your .env file."
            )
        from langchain_huggingface import ChatHuggingFace, HuggingFaceEndpoint

        llm = HuggingFaceEndpoint(
            repo_id=settings.huggingface_model,
            huggingfacehub_api_token=settings.huggingface_api_token,
            temperature=max(temperature, 0.01),
            max_new_tokens=2048,
        )
        return ChatHuggingFace(llm=llm)

    if provider == "huggingface_local":
        from langchain_huggingface import ChatHuggingFace, HuggingFacePipeline

        pipe = HuggingFacePipeline.from_model_id(
            model_id=settings.huggingface_model,
            task="text-generation",
            pipeline_kwargs={"max_new_tokens": 1024, "temperature": max(temperature, 0.01)},
        )
        return ChatHuggingFace(llm=pipe)

    raise ValueError(f"Unsupported LLM_PROVIDER: '{settings.llm_provider}'.")


def _extract_text_content(content: Any) -> str:
    """Normalize LangChain AIMessage.content (str or list of content blocks) to plain text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and item.get("type") == "text" and "text" in item:
                parts.append(str(item["text"]))
        if parts:
            return "\n".join(parts)
    return str(content)


def _extract_json_block(text: str) -> str:
    """Extract raw JSON object or array from markdown fences or prose."""
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if fenced:
        return fenced.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    return text.strip()


def invoke_structured_llm(
    system_prompt: str,
    user_prompt: str,
    schema: Type[T],
    llm: Optional[BaseChatModel] = None,
    temperature: float = 0.15,
) -> T:
    """Call an LLM and parse its output into a validated Pydantic model."""
    model = llm or get_chat_model(temperature=temperature)

    # Try native structured output first, then fall back to strict JSON prompting.
    try:
        structured = model.with_structured_output(schema)
        result = structured.invoke(
            [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
        )
        if isinstance(result, schema):
            return result
        if isinstance(result, dict):
            return schema.model_validate(result)
    except Exception as exc:
        logger.debug("with_structured_output fallback triggered: %s", exc)

    schema_json = json.dumps(schema.model_json_schema(), indent=2)
    json_instruction = (
        f"{user_prompt}\n\n"
        f"Return ONLY valid JSON matching this JSON schema (no markdown commentary):\n{schema_json}"
    )
    response = model.invoke(
        [SystemMessage(content=system_prompt), HumanMessage(content=json_instruction)]
    )
    content = _extract_text_content(response.content)
    raw_json = _extract_json_block(content)
    data: Dict[str, Any] = json.loads(raw_json)
    return schema.model_validate(data)


def invoke_text_llm(
    system_prompt: str,
    user_prompt: str,
    llm: Optional[BaseChatModel] = None,
    temperature: float = 0.25,
) -> str:
    """Call an LLM and return plain/markdown text."""
    model = llm or get_chat_model(temperature=temperature)
    response = model.invoke(
        [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
    )
    return _extract_text_content(response.content)
