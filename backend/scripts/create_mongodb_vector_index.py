from pymongo import MongoClient
from pymongo.operations import SearchIndexModel

from backend.core.config import settings


def main() -> None:
    if not settings.mongodb_uri:
        raise RuntimeError("MONGODB_URI is not configured")

    client = MongoClient(settings.mongodb_uri)
    collection = client[settings.mongodb_db][settings.mongodb_chunks_collection]
    index = SearchIndexModel(
        definition={
            "fields": [
                {
                    "type": "vector",
                    "path": "embedding",
                    "numDimensions": settings.embedding_dimensions,
                    "similarity": "cosine",
                }
            ]
        },
        name=settings.mongodb_vector_index,
        type="vectorSearch",
    )
    name = collection.create_search_index(index)
    print(f"Created MongoDB Atlas Vector Search index: {name}")


if __name__ == "__main__":
    main()
