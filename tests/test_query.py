import os
from types import SimpleNamespace as NS

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routes import hackrx
from app.services import embedding_service, gpt_service

URL = "/api/v1/hackrx/run"


class FakeIndex:
    """Keeps vectors in memory and ranks them by dot product."""

    def __init__(self):
        self.spaces = {}
        self.upserts = 0

    def upsert(self, vectors, namespace):
        self.upserts += 1
        self.spaces.setdefault(namespace, []).extend(vectors)

    def query(self, vector, top_k, namespace):
        score = lambda item: sum(a * b for a, b in zip(vector, item["values"]))
        best = sorted(self.spaces.get(namespace, []), key=score, reverse=True)[:top_k]
        return NS(matches=[NS(id=item["id"]) for item in best])


class FakeOpenAI:
    def __init__(self):
        self.prompts = []
        self.embeddings = NS(create=self.embed)
        self.chat = NS(completions=NS(create=self.complete))

    async def embed(self, model, input):
        words = ("cataract", "maternity", "ambulance")
        return NS(data=[NS(embedding=[float(t.lower().count(w)) for w in words]) for t in input])

    async def complete(self, messages, **_):
        self.prompts.append(messages[-1]["content"])
        answer = '{"decision": "yes", "justification": "Covered.", "source_clauses": ["clause"]}'
        return NS(choices=[NS(message=NS(content=answer))])


@pytest.fixture
def world(monkeypatch):
    index, ai = FakeIndex(), FakeOpenAI()
    monkeypatch.setattr(hackrx, "setup_pinecone", lambda: index)
    monkeypatch.setattr(embedding_service, "get_openai", lambda: ai)
    monkeypatch.setattr(gpt_service, "get_openai", lambda: ai)
    with TestClient(app) as client:
        yield client, index, ai


def ask(client, question, path):
    return client.post(URL, json={"questions": [question], "file_path": path})


def test_answers_from_the_document_and_loads_it_once(world):
    client, index, ai = world
    first = ask(client, "Is cataract surgery covered?", "data/HDFC.pdf")
    assert first.status_code == 200, first.text
    assert first.json()["results"][0]["decision"] == "yes"
    assert "cataract" in ai.prompts[0].split("Excerpts:")[1].lower()

    loaded = index.upserts
    assert loaded > 0
    ask(client, "Is cataract surgery covered?", "data/HDFC.pdf")
    assert index.upserts == loaded


@pytest.mark.parametrize("path", ["../secret.pdf", "data/../.env.example", "requirements.txt", "data/none.pdf"])
def test_only_reads_pdfs_in_the_data_folder(world, path):
    client, index, _ = world
    assert ask(client, "Anything?", path).status_code == 404
    assert index.upserts == 0


def test_provider_errors_are_not_shown_to_the_caller(world, monkeypatch):
    client, _, ai = world

    async def fail(**_):
        raise RuntimeError("Incorrect API key provided: secret")

    monkeypatch.setattr(ai.embeddings, "create", fail)
    response = ask(client, "Anything?", "data/ICICI.pdf")
    assert response.status_code == 502
    assert "secret" not in response.text


def test_webhook_endpoint(world):
    client, _, _ = world
    assert client.post("/webhook/receive", json={"event_type": "x", "data": {}}).status_code == 200
