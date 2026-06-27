"""Pinecone vector store service."""

import logging
from dataclasses import dataclass

from pinecone import Pinecone, ServerlessSpec

from bot.config import Settings

logger = logging.getLogger(__name__)


@dataclass
class Match:
    """A vector search result."""

    id: str
    score: float
    text: str
    metadata: dict


class VectorStoreService:
    """Async wrapper around Pinecone for document storage and retrieval."""

    def __init__(self, config: Settings):
        self.api_key = config.pinecone_api_key
        self.index_name = config.pinecone_index_name
        self._pc = None
        self._index = None

    async def initialize(self):
        """Initialize Pinecone client and ensure index exists."""
        self._pc = Pinecone(api_key=self.api_key)

        existing_indexes = [idx.name for idx in self._pc.list_indexes()]
        if self.index_name not in existing_indexes:
            logger.info(f"Creating Pinecone index: {self.index_name}")
            self._pc.create_index(
                name=self.index_name,
                dimension=1536,
                metric="cosine",
                spec=ServerlessSpec(cloud="aws", region="us-east-1"),
            )

        self._index = self._pc.Index(self.index_name)
        logger.info(f"Connected to Pinecone index: {self.index_name}")

    async def upsert(
        self,
        ids: list[str],
        embeddings: list[list[float]],
        texts: list[str],
        metadata_list: list[dict] | None = None,
        namespace: str = "",
    ):
        """Upsert document vectors with metadata."""
        vectors = []
        for i, (id_, embedding) in enumerate(zip(ids, embeddings)):
            meta = metadata_list[i] if metadata_list else {}
            meta["text"] = texts[i]
            vectors.append({"id": id_, "values": embedding, "metadata": meta})

        # Upsert in batches of 100
        batch_size = 100
        for i in range(0, len(vectors), batch_size):
            batch = vectors[i : i + batch_size]
            self._index.upsert(vectors=batch, namespace=namespace)

        logger.info(f"Upserted {len(vectors)} vectors to namespace '{namespace}'")

    async def query(
        self,
        embedding: list[float],
        namespace: str = "",
        top_k: int = 5,
    ) -> list[Match]:
        """Query for similar vectors."""
        results = self._index.query(
            vector=embedding,
            namespace=namespace,
            top_k=top_k,
            include_metadata=True,
        )

        matches = []
        for match in results.matches:
            matches.append(
                Match(
                    id=match.id,
                    score=match.score,
                    text=match.metadata.get("text", ""),
                    metadata={k: v for k, v in match.metadata.items() if k != "text"},
                )
            )
        return matches

    async def delete(self, ids: list[str], namespace: str = ""):
        """Delete vectors by ID."""
        self._index.delete(ids=ids, namespace=namespace)
        logger.info(f"Deleted {len(ids)} vectors from namespace '{namespace}'")

    async def delete_namespace(self, namespace: str):
        """Delete all vectors in a namespace."""
        self._index.delete(delete_all=True, namespace=namespace)
        logger.info(f"Deleted all vectors in namespace '{namespace}'")

    async def close(self):
        """Cleanup resources."""
        pass
