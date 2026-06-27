"""RAG pipeline — orchestrates ingestion and retrieval-augmented generation."""

import logging
from dataclasses import dataclass

from bot.config import Settings
from bot.services.document_loader import Document, DocumentLoader
from bot.services.embeddings import EmbeddingsService
from bot.services.llm import LLMService
from bot.services.vector_store import VectorStoreService

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are Pebble, an intelligent assistant. Answer the user's question using the provided context documents. If the context doesn't contain relevant information, say so clearly rather than making up an answer.

When citing information, reference the source document. Be concise and helpful."""


@dataclass
class RAGResponse:
    """Response from the RAG pipeline."""

    answer: str
    sources: list[dict]


class RAGPipeline:
    """Orchestrates document ingestion and retrieval-augmented generation."""

    def __init__(
        self,
        llm: LLMService,
        embeddings: EmbeddingsService,
        vector_store: VectorStoreService,
        config: Settings,
    ):
        self.llm = llm
        self.embeddings = embeddings
        self.vector_store = vector_store
        self.top_k = config.rag_top_k
        self.document_loader = DocumentLoader(config)

    async def ingest_bytes(self, data: bytes, filename: str, namespace: str) -> int:
        """Ingest a document from bytes into the vector store.

        Returns the number of chunks stored.
        """
        document = await self.document_loader.load_from_bytes(data, filename)
        return await self._ingest_document(document, namespace)

    async def ingest_url(self, url: str, namespace: str) -> int:
        """Ingest a document from a URL into the vector store.

        Returns the number of chunks stored.
        """
        document = await self.document_loader.load_from_url(url)
        return await self._ingest_document(document, namespace)

    async def _ingest_document(self, document: Document, namespace: str) -> int:
        """Chunk, embed, and store a document."""
        chunks = self.document_loader.chunk_document(document)

        if not chunks:
            return 0

        texts = [c["text"] for c in chunks]
        ids = [c["id"] for c in chunks]
        metadata_list = [c["metadata"] for c in chunks]

        embeddings = await self.embeddings.embed_batch(texts)
        await self.vector_store.upsert(
            ids=ids,
            embeddings=embeddings,
            texts=texts,
            metadata_list=metadata_list,
            namespace=namespace,
        )

        logger.info(f"Ingested '{document.source}' → {len(chunks)} chunks into '{namespace}'")
        return len(chunks)

    async def query(self, question: str, namespace: str) -> RAGResponse:
        """Answer a question using RAG — retrieve context, then generate."""
        query_embedding = await self.embeddings.embed(question)
        matches = await self.vector_store.query(
            embedding=query_embedding,
            namespace=namespace,
            top_k=self.top_k,
        )

        if not matches:
            answer = await self.llm.chat([
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": question},
            ])
            return RAGResponse(answer=answer, sources=[])

        # Build context from retrieved chunks
        context_parts = []
        sources = []
        for i, match in enumerate(matches, 1):
            context_parts.append(f"[Source {i}] ({match.metadata.get('source', 'unknown')}):\n{match.text}")
            sources.append({
                "source": match.metadata.get("source", "unknown"),
                "score": match.score,
                "chunk_index": match.metadata.get("chunk_index", 0),
            })

        context = "\n\n---\n\n".join(context_parts)

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ]

        answer = await self.llm.chat(messages)
        return RAGResponse(answer=answer, sources=sources)
