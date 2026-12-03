
def embedding_contract(settings, dimension):
    from importlib.metadata import version
    return {"model": settings.embedding_model, "dimension": dimension,
            "query_task": "RETRIEVAL_QUERY", "document_task": "RETRIEVAL_DOCUMENT",
            "normalization": "none-client;cosine-store", "distance": "Cosine",
            "preprocessing": "raw-text-v1", "chunk_size": settings.chunk_size, "chunk_overlap": settings.chunk_overlap,
            "adapter_version": version("langchain-google-genai"), "revision": 1}
