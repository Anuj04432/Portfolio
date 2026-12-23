from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from chatbot.backend.config import CORS_ORIGINS
from chatbot.backend.rag import PortfolioRAG
from chatbot.backend.schemas import ChatRequest, ChatResponse, HealthResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the RAG pipeline once at startup and attach it to app state."""
    app.state.rag = PortfolioRAG()
    yield


app = FastAPI(
    title="Anuj Wagmore Portfolio Chatbot",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)



def _get_rag(request: Request) -> PortfolioRAG | None:
    return getattr(request.app.state, "rag", None)


@app.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    """Report backend readiness and loaded Chroma chunk count."""
    rag = _get_rag(request)
    if rag is None:
        return HealthResponse(status="error", chunk_loaded=None)
    return HealthResponse(status="ok", chunk_loaded=rag.chunk_count())


@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, request: Request) -> ChatResponse:
    """Answer a visitor question using the portfolio RAG pipeline."""
    rag = _get_rag(request)
    if rag is None:
        raise HTTPException(status_code=503, detail="Chatbot service is not initialized.")

    try:
        return rag.ask_llm(question=payload.question, history=payload.history)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate chatbot response: {exc}",
        ) from exc
