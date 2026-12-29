"""Unit & FastAPI endpoint tests for the Bedrock RAG Chatbot (mocked Bedrock client for CI)."""

import io
import json
import unittest

from fastapi.testclient import TestClient

from app.main import app, rag_service
from app.rag_engine import BedrockRAGService, chunk_text, cosine_similarity


class FakeBedrockClient:
    """Deterministic local mock for Amazon Bedrock Titan Embeddings + Anthropic Claude."""

    def invoke_model(self, modelId: str, body: str, **kwargs):
        payload = json.loads(body)
        if "titan-embed" in modelId:
            text = payload["inputText"].lower()
            vec = [
                1.0 if "ecs" in text or "rollback" in text else 0.1,
                1.0 if "s3" in text or "bucket" in text else 0.1,
                0.5,
            ]
            return {"body": io.BytesIO(json.dumps({"embedding": vec}).encode("utf-8"))}

        answer = "Use ECS deployment circuit breaker or update the task definition to the previous revision [runbook.md#chunk-0]."
        return {"body": io.BytesIO(json.dumps({"content": [{"text": answer}]}).encode("utf-8"))}


class TestRagChatbot(unittest.TestCase):
    def setUp(self) -> None:
        rag_service.documents.clear()
        rag_service._client = FakeBedrockClient()
        self.client = TestClient(app)

    def test_chunk_and_cosine_similarity(self) -> None:
        chunks = chunk_text("A" * 500, chunk_size=200, overlap=50)
        self.assertEqual(len(chunks), 3)
        self.assertAlmostEqual(cosine_similarity([1.0, 0.0], [1.0, 0.0]), 1.0)
        self.assertAlmostEqual(cosine_similarity([1.0, 0.0], [0.0, 1.0]), 0.0)

    def test_health_ingest_and_chat_flow(self) -> None:
        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["status"], "ok")

        ing1 = self.client.post(
            "/ingest",
            json={
                "source": "runbook.md",
                "content": "To rollback a failed ECS Fargate deployment, revert the task definition revision in ECS.",
            },
        )
        self.assertEqual(ing1.status_code, 200)
        self.assertEqual(ing1.json()["chunks_added"], 1)

        ing2 = self.client.post(
            "/ingest",
            json={
                "source": "s3-guide.md",
                "content": "Enable S3 versioning and block public access on all data lake buckets.",
            },
        )
        self.assertEqual(ing2.status_code, 200)

        chat = self.client.post("/chat", json={"question": "How do I rollback an ECS deployment?", "top_k": 1})
        self.assertEqual(chat.status_code, 200)
        data = chat.json()
        self.assertIn("task definition", data["answer"].lower())
        self.assertEqual(data["sources"][0]["source"], "runbook.md")


if __name__ == "__main__":
    unittest.main()
