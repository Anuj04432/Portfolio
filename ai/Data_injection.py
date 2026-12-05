from functools import lru_cache
import hashlib
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

PROJECT_ROOT = Path(__file__).resolve().parent.parent
VECTOR_DIR = PROJECT_ROOT / "vectors"
COLLECTION_NAME = "portfolio"
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
KNOWLEDGE_FILES = (PROJECT_ROOT / "portfolio.txt", PROJECT_ROOT / "linkedin.txt")


@lru_cache(maxsize=1)
def embedding_model() -> HuggingFaceEmbeddings:
    """Return a cached local Hugging Face embedding model instance."""
    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL_NAME,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def load_knowledge_documents(
    knowledge_files: tuple[Path, ...] = KNOWLEDGE_FILES,
) -> list[Document]:
    """Load all existing text knowledge files into LangChain Document objects."""
    documents: list[Document] = []
    for knowledge_file in knowledge_files:
        if knowledge_file.exists():
            content = knowledge_file.read_text(encoding="utf-8").replace("\r\n", "\n")
            documents.append(
                Document(
                    page_content=content,
                    metadata={"source": str(knowledge_file)},
                )
            )

    if not documents:
        raise FileNotFoundError(
            "No knowledge files found. Create portfolio.txt and/or linkedin.txt "
            f"inside {PROJECT_ROOT}"
        )

    return documents


def get_chunks(
    knowledge_files: tuple[Path, ...] = KNOWLEDGE_FILES,
) -> list[Document]:
    """Split loaded knowledge documents into section-aware chunks."""
    knowledge_documents = load_knowledge_documents(knowledge_files)
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1200,
        chunk_overlap=100,
        separators=[
            "\n\n================================================================================",
            "\n\n--------------------------------------------------------------------------------",
            "\n\n",
            "\n",
            " ",
            "",
        ],
    )
    return text_splitter.split_documents(knowledge_documents)


def vectorstore() -> Chroma:
    """Open the persisted Chroma vector store for querying or ingestion."""
    return Chroma(
        embedding_function=embedding_model(),
        persist_directory=str(VECTOR_DIR),
        collection_name=COLLECTION_NAME,
    )


def _build_chunk_id(chunk: Document) -> str:
    source = str(chunk.metadata.get("source", ""))
    payload = f"{source}\n{chunk.page_content}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def data_injection(
    knowledge_files: tuple[Path, ...] = KNOWLEDGE_FILES,
) -> Chroma:
    """Sync knowledge file chunks into Chroma, removing stale IDs and adding new ones."""
    chunks = get_chunks(knowledge_files)
    store = vectorstore()

    # Deduplicate identical chunks within the same source so Chroma add_documents never fails.
    deduped_chunks: list[Document] = []
    deduped_ids: list[str] = []
    seen_ids: set[str] = set()
    for chunk in chunks:
        chunk_id = _build_chunk_id(chunk)
        if chunk_id not in seen_ids:
            deduped_chunks.append(chunk)
            deduped_ids.append(chunk_id)
            seen_ids.add(chunk_id)

    existing_ids = set(store.get(include=[])["ids"])
    stale_ids = list(existing_ids - seen_ids)
    if stale_ids:
        store.delete(ids=stale_ids)

    new_chunks = [
        chunk
        for chunk, chunk_id in zip(deduped_chunks, deduped_ids)
        if chunk_id not in existing_ids
    ]
    new_ids = [
        chunk_id for chunk_id in deduped_ids if chunk_id not in existing_ids
    ]

    if new_chunks:
        store.add_documents(documents=new_chunks, ids=new_ids)

    return store


if __name__ == "__main__":
    store = data_injection()
    print("Total chunks:", len(store.get(include=[])["ids"]))

    retriever = store.as_retriever(search_kwargs={"k": 4})
    docs = retriever.invoke("Tell me about Anuj's open-source contributions")
    for idx, doc in enumerate(docs, start=1):
        print(f"--- Result {idx} ---")
        print(doc.page_content)
