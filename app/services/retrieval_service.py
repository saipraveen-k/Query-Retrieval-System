import asyncio

from sqlalchemy import select

from app.models.chunk import Chunk


async def retrieve_chunks(query_embedding: list[float], filename: str, db, index, top_k: int = 5) -> list[str]:
    """Return the text of the chunks closest to the question, best match first."""
    results = await asyncio.to_thread(
        index.query, vector=query_embedding, top_k=top_k, namespace=filename
    )
    ids = [match.id for match in results.matches]
    rows = await db.scalars(select(Chunk).where(Chunk.embedding_id.in_(ids)))
    text_by_id = {row.embedding_id: row.chunk_text for row in rows}
    return [text_by_id[i] for i in ids if i in text_by_id]
