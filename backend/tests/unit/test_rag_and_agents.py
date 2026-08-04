"""Unit tests for text chunking and agent catalog."""

from app.agents.catalog import AGENT_CATALOG, default_prompt_for, seed_agents_payload
from app.domain.enums import AgentType
from app.rag.service import DocumentParser, TextChunker
from app.services import slugify


def test_slugify():
    assert slugify("My Cool Team!") == "my-cool-team"
    assert slugify("@@@") == "workspace"


def test_agent_catalog_complete():
    assert AgentType.SOFTWARE_ENGINEER in AGENT_CATALOG
    assert AgentType.DESIGNER in AGENT_CATALOG
    assert AgentType.QA in AGENT_CATALOG
    assert AgentType.RESEARCHER in AGENT_CATALOG
    assert AgentType.MARKETING in AGENT_CATALOG
    assert AgentType.PRODUCT_MANAGER in AGENT_CATALOG
    assert len(seed_agents_payload()) >= 6
    assert "software" in default_prompt_for(AgentType.SOFTWARE_ENGINEER).lower() or \
           "Ava" in default_prompt_for(AgentType.SOFTWARE_ENGINEER)


def test_text_chunker_splits_long_text():
    chunker = TextChunker(chunk_size=100, overlap=20)
    text = "Paragraph one.\n\n" + ("word " * 80) + "\n\nParagraph three about design systems."
    chunks = chunker.chunk(text)
    assert len(chunks) >= 2
    assert all(isinstance(c, str) and c for c in chunks)


def test_document_parser_markdown():
    parser = DocumentParser()
    data = b"# Hello\n\nWorld"
    assert "Hello" in parser.parse(data, "readme.md", "text/markdown")


def test_orchestrator_selection():
    from uuid import uuid4
    from app.agents.runtime import Orchestrator
    from app.infrastructure.database.models import AIEmployee

    agents = [
        AIEmployee(
            id=uuid4(),
            workspace_id=uuid4(),
            name="Ava",
            agent_type=AgentType.SOFTWARE_ENGINEER,
            title="SE",
            system_prompt="x",
            is_active=True,
        ),
        AIEmployee(
            id=uuid4(),
            workspace_id=uuid4(),
            name="Maya",
            agent_type=AgentType.DESIGNER,
            title="Design",
            system_prompt="x",
            is_active=True,
        ),
        AIEmployee(
            id=uuid4(),
            workspace_id=uuid4(),
            name="Casey",
            agent_type=AgentType.PRODUCT_MANAGER,
            title="PM",
            system_prompt="x",
            is_active=True,
        ),
    ]
    orch = Orchestrator()
    selected = orch.select_agents(
        agents, user_message="Please redesign the UI layout", orchestrate=True
    )
    types = {a.agent_type for a in selected}
    assert AgentType.PRODUCT_MANAGER in types
    assert AgentType.DESIGNER in types


def test_offline_embedding_dimension():
    from app.agents.runtime import OpenAIClient

    client = OpenAIClient(api_key="")
    # Force offline path
    import asyncio

    vectors = asyncio.get_event_loop().run_until_complete(client.embed(["hello world"]))
    assert len(vectors) == 1
    assert len(vectors[0]) == 1536
