import unittest
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from pydantic import ValidationError

from chatbot.backend.app import app
from chatbot.backend.schemas import ChatMessage, ChatRequest, ChatResponse


class TestSchemas(unittest.TestCase):
    def test_chat_request_strips_whitespace(self) -> None:
        req = ChatRequest(
            question="  What projects did Anuj build?  ",
            history=[ChatMessage(role="user", content="  Hi  ")],
        )
        self.assertEqual(req.question, "What projects did Anuj build?")
        self.assertEqual(req.history[0].content, "Hi")

    def test_chat_request_rejects_blank_question(self) -> None:
        with self.assertRaises(ValidationError):
            ChatRequest(question="   ")

    def test_chat_message_rejects_invalid_role(self) -> None:
        with self.assertRaises(ValidationError):
            ChatMessage(role="system", content="Hello")


class TestChatAPI(unittest.TestCase):
    def test_health_ok_and_cors(self) -> None:
        fake_rag = MagicMock()
        fake_rag.chunk_count.return_value = 21

        with patch("chatbot.backend.app.PortfolioRAG", return_value=fake_rag):
            with TestClient(app) as client:
                resp = client.get("/health", headers={"Origin": "http://127.0.0.1:5500"})

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"status": "ok", "chunk_loaded": 21})
        self.assertEqual(
            resp.headers.get("access-control-allow-origin"),
            "http://127.0.0.1:5500",
        )

    def test_health_when_rag_missing(self) -> None:
        with patch("chatbot.backend.app.PortfolioRAG", return_value=None):
            with TestClient(app) as client:
                resp = client.get("/health")

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"status": "error", "chunk_loaded": None})

    def test_chat_success_with_history(self) -> None:
        fake_rag = MagicMock()
        fake_rag.ask_llm.return_value = ChatResponse(
            answer="Anuj built Offline AI Assistant using Ollama and FastAPI.",
            sources=["portfolio.txt"],
        )

        with patch("chatbot.backend.app.PortfolioRAG", return_value=fake_rag):
            with TestClient(app) as client:
                resp = client.post(
                    "/chat",
                    json={
                        "question": "  Tell me about Offline AI Assistant  ",
                        "history": [{"role": "user", "content": "Hi"}],
                    },
                )

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(
            resp.json(),
            {
                "answer": "Anuj built Offline AI Assistant using Ollama and FastAPI.",
                "sources": ["portfolio.txt"],
            },
        )
        fake_rag.ask_llm.assert_called_once_with(
            question="Tell me about Offline AI Assistant",
            history=[ChatMessage(role="user", content="Hi")],
        )

    def test_chat_rejects_blank_question(self) -> None:
        fake_rag = MagicMock()
        with patch("chatbot.backend.app.PortfolioRAG", return_value=fake_rag):
            with TestClient(app) as client:
                resp = client.post("/chat", json={"question": "   "})

        self.assertEqual(resp.status_code, 422)
        fake_rag.ask_llm.assert_not_called()

    def test_chat_returns_503_when_rag_not_initialized(self) -> None:
        with patch("chatbot.backend.app.PortfolioRAG", return_value=None):
            with TestClient(app) as client:
                resp = client.post("/chat", json={"question": "Hello"})

        self.assertEqual(resp.status_code, 503)

    def test_chat_returns_500_when_llm_fails(self) -> None:
        fake_rag = MagicMock()
        fake_rag.ask_llm.side_effect = RuntimeError("OpenRouter timeout")

        with patch("chatbot.backend.app.PortfolioRAG", return_value=fake_rag):
            with TestClient(app) as client:
                resp = client.post("/chat", json={"question": "Hello"})

        self.assertEqual(resp.status_code, 500)
        self.assertIn("OpenRouter timeout", resp.json()["detail"])


if __name__ == "__main__":
    unittest.main()
