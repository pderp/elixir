#!/usr/bin/env python3
"""
ai_client.py — Pluggable LLM API layer for Elixir V2.

Supports OpenAI, Anthropic, and any OpenAI-compatible endpoint (vLLM, Ollama, LM Studio).
Used for literature ranking, relation extraction, cross-stage synthesis, and interpretation.
"""

import os
import json
import logging
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)

SEED = 42


class AIClient:
    """Pluggable LLM client supporting OpenAI, Anthropic, and custom endpoints."""

    def __init__(
        self,
        provider: str = "openai",
        model: str = "gpt-4o",
        api_key_env: str = "OPENAI_API_KEY",
        base_url: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 4096,
    ):
        self.provider = provider.lower()
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.base_url = base_url

        api_key = os.environ.get(api_key_env, "")

        if self.provider == "openai":
            from openai import OpenAI
            kwargs = {"api_key": api_key}
            if base_url:
                kwargs["base_url"] = base_url
            self.client = OpenAI(**kwargs)
        elif self.provider == "anthropic":
            from anthropic import Anthropic
            self.client = Anthropic(api_key=api_key)
        else:
            # Fallback: treat as OpenAI-compatible
            from openai import OpenAI
            kwargs = {"api_key": api_key}
            if base_url:
                kwargs["base_url"] = base_url
            self.client = OpenAI(**kwargs)
            self.provider = "openai"  # use OpenAI protocol

        logger.info(f"AIClient initialized: provider={self.provider}, model={self.model}")

    def chat(
        self,
        messages: List[Dict[str, str]],
        response_format: Optional[Dict] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Send a chat completion request and return the text response."""
        temp = temperature if temperature is not None else self.temperature
        mt = max_tokens if max_tokens is not None else self.max_tokens

        if self.provider == "anthropic":
            # Anthropic uses a different message format
            system_msg = ""
            user_msgs = []
            for m in messages:
                if m["role"] == "system":
                    system_msg += m["content"] + "\n"
                else:
                    user_msgs.append(m)

            response = self.client.messages.create(
                model=self.model,
                max_tokens=mt,
                temperature=temp,
                system=system_msg.strip() if system_msg else None,
                messages=user_msgs,
            )
            return response.content[0].text

        # OpenAI-compatible
        kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": temp,
            "max_tokens": mt,
        }
        if response_format:
            kwargs["response_format"] = response_format

        response = self.client.chat.completions.create(**kwargs)
        return response.choices[0].message.content

    def chat_json(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Send a chat request and parse the response as JSON."""
        if self.provider == "anthropic":
            raw = self.chat(messages, temperature=temperature)
            # Try to extract JSON from the response
            try:
                return json.loads(raw)
            except json.JSONDecodeError:
                # Try to find JSON block
                import re
                match = re.search(r"```json\s*(.*?)\s*```", raw, re.DOTALL)
                if match:
                    return json.loads(match.group(1))
                match = re.search(r"\{.*\}", raw, re.DOTALL)
                if match:
                    return json.loads(match.group(0))
                logger.error("Failed to parse JSON from Anthropic response")
                return {}
        else:
            response = self.chat(
                messages,
                response_format={"type": "json_object"},
                temperature=temperature,
            )
            return json.loads(response)

    def extract_relations(
        self,
        text: str,
        disease: str = "breast cancer",
    ) -> List[Dict[str, Any]]:
        """Extract disease-gene-pathway-target relations from text using LLM."""
        system_prompt = (
            "You are a biomedical knowledge extraction agent. "
            "Extract structured relations from the given text. "
            "Output JSON with keys: relations (list of objects with keys: "
            "disease, gene, pathway, target, relation_type, confidence). "
            "relation_type: one of [disease_gene, gene_pathway, pathway_target, "
            "disease_pathway, gene_target]. confidence: 0.0-1.0."
        )
        user_prompt = (
            f"Disease context: {disease}\n\n"
            f"Extract relations from this text:\n{text[:8000]}\n\n"
            "Return JSON: {\"relations\": [...]}"
        )
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        result = self.chat_json(messages, temperature=0.1)
        return result.get("relations", [])

    def rank_papers(
        self,
        papers: List[Dict[str, Any]],
        disease: str = "breast cancer",
        top_n: int = 50,
    ) -> List[Dict[str, Any]]:
        """Rank papers by relevance to drug discovery for the disease."""
        system_prompt = (
            "You are a literature ranking agent for drug discovery. "
            "Rank papers by relevance to identifying druggable targets "
            f"for {disease}. Consider: molecular mechanism clarity, "
            "target identification, clinical relevance, data quality. "
            "Output JSON: {\"ranked_papers\": [{\"pmid\": ..., \"title\": ..., "
            "\"relevance_score\": 0.0-1.0, \"reason\": ...}]}"
        )
        paper_summaries = [
            {"pmid": p.get("pmid", ""), "title": p.get("title", ""), "abstract": p.get("abstract", "")[:500]}
            for p in papers[:200]  # cap at 200 for context
        ]
        user_prompt = (
            f"Rank these {len(paper_summaries)} papers for {disease} drug discovery.\n\n"
            f"Papers: {json.dumps(paper_summaries, indent=2)}\n\n"
            f"Return top {top_n} as JSON."
        )
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        result = self.chat_json(messages, temperature=0.1)
        return result.get("ranked_papers", [])[:top_n]

    def synthesize_summary(
        self,
        context: str,
        question: str = "Summarize the key findings and recommendations.",
    ) -> str:
        """Generate a narrative synthesis from accumulated context."""
        messages = [
            {
                "role": "system",
                "content": (
                    "You are a drug discovery synthesis agent. "
                    "Given multi-stage pipeline results, provide a concise, "
                    "evidence-based summary with actionable recommendations."
                ),
            },
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ]
        return self.chat(messages, temperature=0.3, max_tokens=2048)


def get_client(config: Optional[Dict] = None) -> AIClient:
    """Factory to create AIClient from config dict or environment."""
    if config is None:
        config = {}
    provider = config.get("provider", os.environ.get("ELIXIR_AI_PROVIDER", "openai"))
    model = config.get("model", os.environ.get("ELIXIR_AI_MODEL", "gpt-4o"))
    api_key_env = config.get("api_key_env", "OPENAI_API_KEY")
    base_url = config.get("base_url", os.environ.get("OPENAI_BASE_URL"))
    return AIClient(
        provider=provider,
        model=model,
        api_key_env=api_key_env,
        base_url=base_url,
        temperature=config.get("temperature", 0.2),
        max_tokens=config.get("max_tokens", 4096),
    )


if __name__ == "__main__":
    # Quick smoke test
    client = get_client()
    resp = client.chat([
        {"role": "system", "content": "You are a test assistant."},
        {"role": "user", "content": "Say 'Elixir V2 AI client is online.' and nothing else."},
    ], max_tokens=50)
    print(f"AI Client smoke test: {resp}")