def create_embedding(settings):
    from langchain_google_genai import GoogleGenerativeAIEmbeddings
    key = settings.google_embedding_api_key or settings.google_api_key
    if not key:
        raise ValueError("Missing GOOGLE_API_KEY")
    return GoogleGenerativeAIEmbeddings(model=settings.embedding_model, google_api_key=key)
