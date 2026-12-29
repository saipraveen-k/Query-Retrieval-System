import logging

from fastapi import APIRouter, Depends, HTTPException

from app.core.db import get_db
from app.core.pinecone_utils import setup_pinecone
from app.schemas.hackrx import Answer, HackRXRunRequest, HackRXRunResponse
from app.services.embedding_service import get_embeddings
from app.services.gpt_service import answer_question
from app.services.ingest_service import ensure_ingested, resolve_document
from app.services.retrieval_service import retrieve_chunks

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/api/v1/hackrx/run", response_model=HackRXRunResponse)
async def hackrx_run(req: HackRXRunRequest, db=Depends(get_db)):
    try:
        path = resolve_document(req.file_path)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

    try:
        index = setup_pinecone()
        await ensure_ingested(path, db, index)
        results = []
        for question, vector in zip(req.questions, await get_embeddings(req.questions)):
            chunks = await retrieve_chunks(vector, path.name, db, index)
            results.append(Answer(question=question, **await answer_question(question, chunks)))
        return HackRXRunResponse(results=results)
    except ValueError as e:
        logger.warning("Could not answer from %s: %s", path.name, e)
        raise HTTPException(status_code=422, detail="The document or the model's answer could not be read.")
    except Exception:
        # Provider errors can contain account details, so they stay in the log.
        logger.exception("Query failed")
        raise HTTPException(status_code=502, detail="The answer could not be generated. Try again.")
