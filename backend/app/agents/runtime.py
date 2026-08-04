"""Multi-agent orchestration and OpenAI Responses API client."""

from __future__ import annotations

from typing import Any, Optional
from uuid import UUID

import structlog
from openai import AsyncOpenAI

from app.agents.catalog import default_prompt_for
from app.core.config import settings
from app.domain.enums import AgentType
from app.infrastructure.database.models import AIEmployee

logger = structlog.get_logger(__name__)


class OpenAIClient:
    """Thin wrapper around OpenAI Responses API."""

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or settings.OPENAI_API_KEY
        self._client: AsyncOpenAI | None = None

    @property
    def client(self) -> AsyncOpenAI:
        if self._client is None:
            if not self.api_key:
                raise RuntimeError("OPENAI_API_KEY is not configured")
            self._client = AsyncOpenAI(api_key=self.api_key)
        return self._client

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if not self.is_configured:
            # Deterministic fake embeddings for offline/dev without API key
            return [_fake_embedding(t) for t in texts]
        response = await self.client.embeddings.create(
            model=settings.OPENAI_EMBEDDING_MODEL,
            input=texts,
            dimensions=settings.EMBEDDING_DIMENSIONS,
        )
        return [item.embedding for item in response.data]

    async def respond(
        self,
        *,
        system: str,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.4,
    ) -> dict[str, Any]:
        """Call OpenAI Responses API (or chat completions fallback)."""
        if not self.is_configured:
            last_user = next(
                (m["content"] for m in reversed(messages) if m["role"] == "user"),
                "",
            )
            return {
                "content": _offline_reply(system, last_user),
                "model": "offline-stub",
                "usage": {},
            }

        model_name = model or settings.OPENAI_MODEL
        input_messages = [{"role": "system", "content": system}, *messages]

        try:
            # Prefer Responses API
            response = await self.client.responses.create(
                model=model_name,
                input=input_messages,
                temperature=temperature,
            )
            content = getattr(response, "output_text", None) or _extract_responses_text(
                response
            )
            usage = {}
            if getattr(response, "usage", None):
                usage = {
                    "input_tokens": getattr(response.usage, "input_tokens", 0),
                    "output_tokens": getattr(response.usage, "output_tokens", 0),
                }
            return {"content": content, "model": model_name, "usage": usage}
        except Exception as exc:  # noqa: BLE001
            logger.warning("responses_api_failed_falling_back", error=str(exc))
            completion = await self.client.chat.completions.create(
                model=model_name,
                messages=input_messages,
                temperature=temperature,
            )
            content = completion.choices[0].message.content or ""
            usage = {
                "input_tokens": getattr(completion.usage, "prompt_tokens", 0),
                "output_tokens": getattr(completion.usage, "completion_tokens", 0),
            }
            return {"content": content, "model": model_name, "usage": usage}


class AgentRuntime:
    """Runs a single AI employee with RAG context and memory."""

    def __init__(self, openai: OpenAIClient | None = None) -> None:
        self.openai = openai or OpenAIClient()

    def build_system_prompt(
        self,
        agent: AIEmployee,
        *,
        rag_context: str = "",
        memory_context: str = "",
        project_name: str | None = None,
    ) -> str:
        base = agent.system_prompt or default_prompt_for(agent.agent_type)
        parts = [base]
        if project_name:
            parts.append(f"\nCurrent project: {project_name}")
        if memory_context:
            parts.append(f"\n## Agent memory\n{memory_context}")
        if rag_context:
            parts.append(
                "\n## Retrieved project knowledge (RAG)\n"
                "Use the following excerpts when relevant. Cite sources by filename.\n"
                f"{rag_context}"
            )
        parts.append(
            "\nRespond as this AI employee. Be specific, collaborative, and actionable."
        )
        return "\n".join(parts)

    async def run(
        self,
        agent: AIEmployee,
        history: list[dict[str, str]],
        *,
        rag_context: str = "",
        memory_context: str = "",
        project_name: str | None = None,
    ) -> dict[str, Any]:
        system = self.build_system_prompt(
            agent,
            rag_context=rag_context,
            memory_context=memory_context,
            project_name=project_name,
        )
        result = await self.openai.respond(
            system=system,
            messages=history,
            model=agent.model,
            temperature=agent.temperature,
        )
        result["agent_id"] = str(agent.id)
        result["agent_name"] = agent.name
        result["agent_type"] = agent.agent_type.value
        return result


class Orchestrator:
    """Coordinates multiple AI employees on a single user request."""

    def __init__(self, runtime: AgentRuntime | None = None) -> None:
        self.runtime = runtime or AgentRuntime()

    def select_agents(
        self,
        agents: list[AIEmployee],
        *,
        requested_ids: list[UUID] | None = None,
        user_message: str = "",
        orchestrate: bool = False,
    ) -> list[AIEmployee]:
        active = [a for a in agents if a.is_active]
        if requested_ids:
            id_set = set(requested_ids)
            chosen = [a for a in active if a.id in id_set]
            if chosen:
                return chosen
        if not orchestrate:
            # Prefer PM for routing, else first agent
            for a in active:
                if a.agent_type == AgentType.PRODUCT_MANAGER:
                    return [a]
            return active[:1]
        # Orchestrated: PM + specialists matched by keywords
        selected: list[AIEmployee] = []
        pm = next(
            (a for a in active if a.agent_type == AgentType.PRODUCT_MANAGER), None
        )
        if pm:
            selected.append(pm)
        keywords = {
            AgentType.SOFTWARE_ENGINEER: [
                "code",
                "api",
                "bug",
                "implement",
                "backend",
                "frontend",
            ],
            AgentType.DESIGNER: ["design", "ui", "ux", "layout", "visual"],
            AgentType.QA: ["test", "qa", "quality", "regression"],
            AgentType.RESEARCHER: ["research", "competitor", "analyze"],
            AgentType.MARKETING: ["marketing", "campaign", "launch", "growth"],
            AgentType.CONTENT_WRITER: ["write", "blog", "docs", "copy"],
        }
        lower = user_message.lower()
        for agent in active:
            if agent in selected:
                continue
            words = keywords.get(agent.agent_type, [])
            if any(w in lower for w in words):
                selected.append(agent)
        if len(selected) <= 1:
            # Ensure at least two collaborators when orchestrating
            for agent in active:
                if agent not in selected:
                    selected.append(agent)
                if len(selected) >= 3:
                    break
        return selected[:4]

    async def run_team(
        self,
        agents: list[AIEmployee],
        history: list[dict[str, str]],
        *,
        rag_context: str = "",
        project_name: str | None = None,
    ) -> list[dict[str, Any]]:
        outputs: list[dict[str, Any]] = []
        shared_history = list(history)
        for agent in agents:
            memory_bits = []
            if isinstance(agent.memory, dict):
                for k, v in list(agent.memory.items())[:5]:
                    memory_bits.append(f"- {k}: {v}")
            result = await self.runtime.run(
                agent,
                shared_history,
                rag_context=rag_context,
                memory_context="\n".join(memory_bits),
                project_name=project_name,
            )
            outputs.append(result)
            shared_history.append(
                {
                    "role": "assistant",
                    "content": f"[{agent.name} — {agent.title}]: {result['content']}",
                }
            )
        return outputs


def _extract_responses_text(response: Any) -> str:
    try:
        parts: list[str] = []
        for item in getattr(response, "output", []) or []:
            for content in getattr(item, "content", []) or []:
                text = getattr(content, "text", None)
                if text:
                    parts.append(text)
        return "\n".join(parts)
    except Exception:  # noqa: BLE001
        return str(response)


def _fake_embedding(text: str, dims: int | None = None) -> list[float]:
    import hashlib
    import math

    dims = dims or settings.EMBEDDING_DIMENSIONS
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    values: list[float] = []
    seed = int.from_bytes(digest[:8], "big")
    for i in range(dims):
        seed = (1103515245 * seed + 12345 + i) & 0x7FFFFFFF
        values.append(((seed % 10000) / 5000.0) - 1.0)
    norm = math.sqrt(sum(v * v for v in values)) or 1.0
    return [v / norm for v in values]


def _offline_reply(system: str, user_message: str) -> str:
    role_hint = "AI teammate"
    if "Software Engineer" in system or "Ava Chen" in system:
        role_hint = "Software Engineer"
    elif "Designer" in system or "Maya Brooks" in system:
        role_hint = "UI Designer"
    elif "QA" in system or "Jordan Lee" in system:
        role_hint = "QA Engineer"
    elif "Research" in system:
        role_hint = "Research Analyst"
    elif "Marketing" in system:
        role_hint = "Marketing Manager"
    elif "Product Manager" in system:
        role_hint = "Product Manager"
    elif "Content Writer" in system:
        role_hint = "Content Writer"

    return (
        f"**[{role_hint}]** I received your request:\n\n"
        f"> {user_message[:500]}\n\n"
        "Here's a structured plan while the OpenAI API key is not configured:\n\n"
        "1. Clarify goals and constraints\n"
        "2. Pull relevant project documents via RAG\n"
        "3. Propose an actionable next step and owners\n"
        "4. Draft deliverables for review\n\n"
        "_Configure `OPENAI_API_KEY` for live model responses._"
    )
