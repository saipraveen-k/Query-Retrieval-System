from typing import Literal

from pydantic import BaseModel, Field


class HackRXRunRequest(BaseModel):
    questions: list[str] = Field(min_length=1, max_length=20)
    file_path: str


class Answer(BaseModel):
    question: str
    decision: Literal["yes", "no", "not sure"]
    justification: str
    source_clauses: list[str]


class HackRXRunResponse(BaseModel):
    results: list[Answer]
