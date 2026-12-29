"""FastAPI RAG Chatbot service running on Amazon ECS Fargate with Amazon Bedrock."""

from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.rag_engine import BedrockRAGService

app = FastAPI(title="AWS Bedrock RAG Chatbot (ECS Fargate)", version="1.0.0")
rag_service = BedrockRAGService()


class IngestRequest(BaseModel):
    source: str = Field(..., example="devops-runbook.md")
    content: str = Field(..., min_length=5)


class ChatRequest(BaseModel):
    question: str = Field(..., example="How do we roll back a failed ECS deployment?")
    top_k: int = Field(default=3, ge=1, le=10)


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "indexed_chunks": len(rag_service.documents),
        "embed_model": rag_service.embed_model_id,
        "chat_model": rag_service.chat_model_id,
    }


@app.post("/ingest")
def ingest(req: IngestRequest) -> dict:
    count = rag_service.ingest_document(source=req.source, content=req.content)
    return {"status": "indexed", "source": req.source, "chunks_added": count}


@app.post("/chat")
def chat(req: ChatRequest) -> dict:
    return rag_service.answer_question(question=req.question, top_k=req.top_k)
