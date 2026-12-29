import pymupdf


def parse_pdf_to_chunks(pdf_path: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    """Split a PDF's text into overlapping chunks, so a clause cut by one chunk is whole in the next."""
    with pymupdf.open(pdf_path) as doc:
        text = " ".join(" ".join(page.get_text() for page in doc).split())
    step = chunk_size - overlap
    return [text[i:i + chunk_size] for i in range(0, max(len(text) - overlap, 1), step) if text[i:i + chunk_size]]
