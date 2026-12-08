from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from chatbot.backend.config import CORS_ORIGINS
from chatbot.backend.rag import PortfolioRAG
from chatbot.backend.schemas import ChatRequest,ChatResponse,HealthResponse
from contextlib import asynccontextmanager


