"""RAG Engine: text chunking, cosine similarity retrieval, and Amazon Bedrock Titan/Claude integration."""

import json
import math
import os
from typing import Any, Dict, List, Optional

import boto3


def chunk_text(text: str, chunk_size: int = 400, overlap: int = 50) -> List[str]:
    """Split text into overlapping character chunks for vector indexing."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    chunks: List[str] = []
    start = 0
    while start < len(cleaned):
        end = start + chunk_size
        chunks.append(cleaned[start:end])
        if end >= len(cleaned):
            break
        start = max(0, end - overlap)
    return chunks


def cosine_similarity(a: List[float], b: List[float]) -> float:
    """Compute cosine similarity between two equal-length vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class BedrockRAGService:
    """Manages document embeddings, in-memory vector search, and Claude grounded responses."""

    def __init__(
        self,
        region: Optional[str] = None,
        embed_model_id: Optional[str] = None,
        chat_model_id: Optional[str] = None,
        bedrock_client: Any = None,
    ) -> None:
        self.region = region or os.getenv("AWS_REGION", "us-east-1")
        self.embed_model_id = embed_model_id or os.getenv("TITAN_EMBED_MODEL_ID", "amazon.titan-embed-text-v2:0")
        self.chat_model_id = chat_model_id or os.getenv("CLAUDE_MODEL_ID", "us.anthropic.claude-haiku-4-5-20251001-v1:0")
        self._client = bedrock_client
        self.documents: List[Dict[str, Any]] = []

    @property
    def client(self) -> Any:
        if self._client is None:
            self._client = boto3.client("bedrock-runtime", region_name=self.region)
        return self._client

    def embed_text(self, text: str) -> List[float]:
        body = json.dumps({"inputText": text[:8000], "dimensions": 1024, "normalize": True})
        resp = self.client.invoke_model(
            modelId=self.embed_model_id,
            body=body,
            accept="application/json",
            contentType="application/json",
        )
        return json.loads(resp["body"].read())["embedding"]

    def ingest_document(self, source: str, content: str) -> int:
        chunks = chunk_text(content)
        for idx, chunk in enumerate(chunks):
            vec = self.embed_text(chunk)
            self.documents.append(
                {
                    "id": f"{source}#chunk-{idx}",
                    "source": source,
                    "text": chunk,
                    "embedding": vec,
                }
            )
        return len(chunks)

    def retrieve(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        if not self.documents:
            return []
        q_vec = self.embed_text(query)
        scored = []
        for doc in self.documents:
            score = cosine_similarity(q_vec, doc["embedding"])
            scored.append({"id": doc["id"], "source": doc["source"], "text": doc["text"], "score": round(score, 4)})
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]

    def answer_question(self, question: str, top_k: int = 3) -> Dict[str, Any]:
        matches = self.retrieve(question, top_k=top_k)
        context = "\n\n".join([f"[{m['id']}] {m['text']}" for m in matches]) or "No context available."
        prompt = (
            "Answer the user's question concisely using ONLY the retrieved context below. "
            "Cite the chunk IDs you used.\n\n"
            f"Context:\n{context}\n\nQuestion: {question}"
        )
        body = json.dumps(
            {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 400,
                "temperature": 0.1,
                "messages": [{"role": "user", "content": [{"type": "text", "text": prompt}]}],
            }
        )
        resp = self.client.invoke_model(
            modelId=self.chat_model_id,
            body=body,
            accept="application/json",
            contentType="application/json",
        )
        payload = json.loads(resp["body"].read())
        answer = payload["content"][0]["text"].strip()
        return {"question": question, "answer": answer, "sources": matches}
