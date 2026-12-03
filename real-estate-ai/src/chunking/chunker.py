"""Shared text splitting for indexing and the embedding contract."""

from langchain_text_splitters import RecursiveCharacterTextSplitter


def create_chunker(settings):
    return RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size, chunk_overlap=settings.chunk_overlap,
    )
