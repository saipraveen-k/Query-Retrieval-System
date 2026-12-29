from app.core.openai_client import get_openai

EMBEDDING_MODEL = "text-embedding-ada-002"
BATCH_SIZE = 100


async def get_embeddings(texts: list[str]) -> list[list[float]]:
    """Embed texts in batches, keeping their order."""
    vectors: list[list[float]] = []
    for start in range(0, len(texts), BATCH_SIZE):
        response = await get_openai().embeddings.create(
            model=EMBEDDING_MODEL, input=texts[start:start + BATCH_SIZE]
        )
        vectors.extend(item.embedding for item in response.data)
    return vectors


async def get_embedding(text: str) -> list[float]:
    return (await get_embeddings([text]))[0]
