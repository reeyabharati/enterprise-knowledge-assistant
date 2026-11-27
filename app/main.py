import logging

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.generate import answer_question

logger = logging.getLogger("knowledge_assistant")

app = FastAPI(
    title="Enterprise Knowledge Assistant",
    description="Answers questions about a document collection with page-level citations.",
)


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, description="The question to answer")
    top_k: int = Field(5, ge=1, le=10, description="How many passages to retrieve")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(request: AskRequest):
    try:
        return answer_question(request.question, k=request.top_k)
    except Exception:
        logger.exception("Failed to answer question")
        raise HTTPException(
            status_code=500,
            detail="Something went wrong while generating the answer.",
        )