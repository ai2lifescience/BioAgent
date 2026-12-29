"""Runtime model configuration for Pipeline2Agent."""

from __future__ import annotations

import os
from typing import Any


DEFAULT_MODELS: dict[str, dict[str, Any]] = {
    "nemotron-3-super": {
        "label": "Nemotron",
        "deployment": "OpenRouter",
        "cost_tier": "Low-cost",
        "model": os.getenv(
            "AGENT_NEMOTRON_MODEL",
            "nvidia/nemotron-3-super-120b-a12b",
        ),
    },
    "gpt-oss": {
        "label": "GPT-OSS",
        "deployment": "OpenRouter",
        "cost_tier": "Low-cost",
        "model": os.getenv("AGENT_GPT_OSS_MODEL", "openai/gpt-oss-120b"),
    },
    "deepseek-v4-flash": {
        "label": "DeepSeek V4 Flash",
        "deployment": "OpenRouter",
        "cost_tier": "Standard",
        "model": os.getenv("AGENT_DEEPSEEK_V4_FLASH_MODEL", "deepseek/deepseek-v4-flash"),
    },
    "kimi-k3.1-pro": {
        "label": "Kimi K3.1 Pro",
        "deployment": "OpenRouter",
        "cost_tier": "Standard",
        "model": os.getenv(
            "AGENT_KIMI_K31_PRO_MODEL",
            "moonshotai/kimi-k3.1-pro",
        ),
    },
    "gpt-5.6-luna": {
        "label": "GPT-5.6 Luna",
        "deployment": "OpenRouter",
        "cost_tier": "Low-cost",
        "model": os.getenv(
            "AGENT_GPT_56_LUNA_MODEL",
            "openai/gpt-5.6-luna",
        ),
    },
    "gpt-5.6-sol": {
        "label": "GPT-5.6 Sol",
        "deployment": "OpenRouter",
        "cost_tier": "Premium",
        "model": os.getenv(
            "AGENT_GPT_56_SOL_MODEL",
            "openai/gpt-5.6-sol",
        ),
    },
    "gpt-6-luna": {
        "label": "GPT-6 Luna",
        "deployment": "OpenRouter",
        "cost_tier": "Low-cost",
        "model": os.getenv(
            "AGENT_GPT_6_LUNA_MODEL",
            "openai/gpt-6-luna",
        ),
    },
    "gpt-6.1-sol": {
        "label": "GPT-6.1 Sol",
        "deployment": "OpenRouter",
        "cost_tier": "Premium",
        "model": os.getenv(
            "AGENT_GPT_61_SOL_MODEL",
            "openai/gpt-6.1-sol",
        ),
    },
    "gemini-3.5-flash-lite": {
        "label": "Gemini 3.5 Flash Lite",
        "deployment": "OpenRouter",
        "cost_tier": "Low-cost",
        "model": os.getenv(
            "AGENT_GEMINI_35_FLASH_LITE_MODEL",
            "google/gemini-3.5-flash-lite",
        ),
    },
    "gemini-helium": {
        "label": "Gemini Helium",
        "deployment": "OpenRouter",
        "cost_tier": "Standard",
        "model": os.getenv(
            "AGENT_GEMINI_HELIUM_MODEL",
            "google/gemini-helium",
        ),
    },
    "gemini-4-neon": {
        "label": "Gemini 4 Neon",
        "deployment": "OpenRouter",
        "cost_tier": "Premium",
        "model": os.getenv(
            "AGENT_GEMINI_4_NEON_MODEL",
            "google/gemini-4-neon",
        ),
    },
    "qwen3.8-max-0902": {
        "label": "Qwen 3.8 Max",
        "deployment": "OpenRouter",
        "cost_tier": "Premium",
        "model": os.getenv(
            "AGENT_QWEN_38_MAX_MODEL",
            "qwen/qwen3.8-max-0902",
        ),
    },
}

DEFAULT_AGENT_MODEL_KEY = os.getenv("AGENT_MODEL_KEY", "gpt-5.6-sol")
DEFAULT_MODEL_KEYS = tuple(DEFAULT_MODELS)
DEFAULT_MAX_TURNS = int(os.getenv("AGENT_MAX_TURNS", "20"))
DEFAULT_SYNTHESIS_MODEL_KEY = os.getenv("AGENT_SYNTHESIS_MODEL_KEY", DEFAULT_AGENT_MODEL_KEY)
DEFAULT_OPENROUTER_API_BASE = os.getenv(
    "OPENROUTER_API_BASE",
    "https://openrouter.ai/api/v1",
)
EMBEDDING_MODELS = (
    "openai/text-embedding-3-small",
    "qwen/qwen3-embedding-8b",
)
DEFAULT_EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    EMBEDDING_MODELS[0],
)


def resolve_model_id(model_name: str | None) -> str:
    """Resolve a catalog alias or preserve an explicit provider-native model ID."""
    name = DEFAULT_AGENT_MODEL_KEY if model_name is None else model_name
    if not name.strip():
        raise ValueError("A model alias or provider-native model ID is required.")
    if name in DEFAULT_MODELS:
        return str(DEFAULT_MODELS[name]["model"])
    return name
