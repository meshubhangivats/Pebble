"""Document loading and ingestion service."""

import hashlib
import logging
from io import BytesIO

import aiohttp
from pypdf import PdfReader

from bot.config import Settings
from bot.utils.chunking import recursive_chunk

logger = logging.getLogger(__name__)


class Document:
    """A loaded document with content and metadata."""

    def __init__(self, content: str, source: str, metadata: dict | None = None):
        self.content = content
        self.source = source
        self.metadata = metadata or {}


class DocumentLoader:
    """Loads documents from files and URLs, splits into chunks."""

    def __init__(self, config: Settings):
        self.chunk_size = config.rag_chunk_size
        self.chunk_overlap = config.rag_chunk_overlap

    async def load_from_bytes(self, data: bytes, filename: str) -> Document:
        """Load a document from raw bytes based on file extension."""
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "txt"

        if ext == "pdf":
            content = self._extract_pdf(data)
        elif ext in ("txt", "md", "py", "js", "ts", "json", "yaml", "yml"):
            content = data.decode("utf-8", errors="replace")
        else:
            content = data.decode("utf-8", errors="replace")

        return Document(content=content, source=filename, metadata={"type": ext})

    async def load_from_url(self, url: str) -> Document:
        """Load a document from a URL."""
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                response.raise_for_status()
                data = await response.read()
                content_type = response.headers.get("content-type", "")

        if "pdf" in content_type:
            content = self._extract_pdf(data)
            doc_type = "pdf"
        else:
            content = data.decode("utf-8", errors="replace")
            doc_type = "web"

        return Document(content=content, source=url, metadata={"type": doc_type})

    def chunk_document(self, document: Document) -> list[dict]:
        """Split document into chunks with IDs and metadata."""
        chunks = recursive_chunk(
            document.content,
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
        )

        result = []
        for i, chunk_text in enumerate(chunks):
            chunk_id = hashlib.md5(
                f"{document.source}:{i}".encode()
            ).hexdigest()

            result.append({
                "id": chunk_id,
                "text": chunk_text,
                "metadata": {
                    "source": document.source,
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                    **document.metadata,
                },
            })

        return result

    def _extract_pdf(self, data: bytes) -> str:
        """Extract text from PDF bytes."""
        reader = PdfReader(BytesIO(data))
        pages = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages.append(text)
        return "\n\n".join(pages)
