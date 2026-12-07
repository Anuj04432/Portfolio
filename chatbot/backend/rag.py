from pathlib import Path

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openrouter import ChatOpenRouter
from langchain_core.output_parsers import StrOutputParser
from langchain_core.messages import AIMessage,HumanMessage

from chatbot.backend.config import (COLLECTION_NAME,EMBEDDING_DEVICE,EMBEDDING_MODEL_NAME,
                                    LLM_MODEL,LLM_TEMPERATURE,NORMALIZE_EMBEDDINGS,
                                    RETRIEVER_K,VECTOR_DIR,get_openrouter_api_key)
from chatbot.backend.prompts import get_portfolio_prompt
from chatbot.backend.schemas import ChatMessage,ChatResponse


class PortfolioRAG:
    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL_NAME,
            model_kwargs={"device":EMBEDDING_DEVICE},
            encode_kwargs={"normalize_embeddings":NORMALIZE_EMBEDDINGS},
        )
        self.vector_store = Chroma(collection_name=COLLECTION_NAME,
                                   persist_directory=str(VECTOR_DIR),
                                   embedding_function=self.embeddings
                                   )
        self.retriever = self.vector_store.as_retriever(search_kwargs = {"k":RETRIEVER_K})

        self.llm = ChatOpenRouter(model=LLM_MODEL,
                                  temperature=LLM_TEMPERATURE,
                                  api_key=get_openrouter_api_key())
        self.chain = get_portfolio_prompt() | self.llm | StrOutputParser()


    @staticmethod
    def _format_docs(docs: list[Document]) -> tuple[str, list[str]]:
        if not docs:
            return "No portfolio context available.", []

        context = "\n\n---\n\n".join(doc.page_content for doc in docs)
        sources: list[str] = []
        for doc in docs:
            raw_source = doc.metadata.get("source")
            if raw_source:
                name = Path(str(raw_source)).name
                if name not in sources:
                    sources.append(name)

        return context, sources

    @staticmethod
    def _format_history(
        history: list[ChatMessage] | None,
    ) -> list[HumanMessage | AIMessage]:
        messages: list[HumanMessage | AIMessage] = []
        for msg in history or []:
            if msg.role == "user":
                messages.append(HumanMessage(content=msg.content))
            else:
                messages.append(AIMessage(content=msg.content))
        return messages

    def ask_llm(
        self,
        question: str,
        history: list[ChatMessage] | None = None,
    ) -> ChatResponse:
        """Retrieve relevant portfolio chunks and return a grounded LLM response."""
        docs = self.retriever.invoke(question)
        context, sources = self._format_docs(docs)
        lc_history = self._format_history(history)

        answer = self.chain.invoke(
            {
                "context": context,
                "history": lc_history,
                "question": question,
            }
        )
        return ChatResponse(answer=answer.strip(), sources=sources)

    def chunk_count(self) -> int:
        """Return the number of chunks currently stored in Chroma."""
        return len(self.vector_store.get(include=[])["ids"])


if __name__ == "__main__":
    rag = PortfolioRAG()
    print("Chunks loaded:", rag.chunk_count())
    reply = rag.ask_llm("Give me a brief summary")
    print("Answer:", reply.answer)
    print("Sources:", reply.sources)
