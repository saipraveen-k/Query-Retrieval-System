import asyncio
from pathlib import Path

from sqlalchemy import select

from app.models.chunk import Chunk
from app.services.embedding_service import get_embeddings
from app.services.pdf_service import parse_pdf_to_chunks

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
UPSERT_BATCH = 100


def resolve_document(file_path: str) -> Path:
    """Find a PDF in data/. Requests can't reach files anywhere else."""
    path = (DATA_DIR.parent / file_path).resolve()
    if not path.is_relative_to(DATA_DIR) or path.suffix.lower() != ".pdf" or not path.is_file():
        raise FileNotFoundError(f"No PDF called {file_path!r} in the data folder.")
    return path


async def ensure_ingested(path: Path, db, index) -> None:
    """Load a document into the database and the vector index, the first time it's asked about."""
    if await db.scalar(select(Chunk.id).where(Chunk.filename == path.name).limit(1)):
        return
    texts = await asyncio.to_thread(parse_pdf_to_chunks, str(path))
    if not texts:
        raise ValueError(f"{path.name} has no readable text. It may be a scan.")
    vectors = await get_embeddings(texts)

    rows = [
        Chunk(filename=path.name, chunk_text=text, embedding_id=f"{path.name}#{i}")
        for i, text in enumerate(texts)
    ]
    items = [{"id": row.embedding_id, "values": vector} for row, vector in zip(rows, vectors)]
    for start in range(0, len(items), UPSERT_BATCH):
        await asyncio.to_thread(index.upsert, vectors=items[start:start + UPSERT_BATCH], namespace=path.name)
    # Saved last: if anything above fails, the next request tries again.
    db.add_all(rows)
    await db.commit()
