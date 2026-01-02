import asyncio

from pytest import mark

from video_studio.vector_store import QdrantClient


COLLECTION_NAME = "test_collection"
EMBEDDING_DIMS = 1024


@mark.asyncio
async def test_create_collection():
    client = QdrantClient(
        collection_name=COLLECTION_NAME,
        embedding_model_dims=EMBEDDING_DIMS,
        url="http://localhost:6333",
    )

    await client.create_col(vector_size=EMBEDDING_DIMS, on_disk=False)

    collections = await client.list_cols()
    collection_names = [c.name for c in collections.collections]

    assert COLLECTION_NAME in collection_names


@mark.asyncio
async def test_insert_and_search():
    client = QdrantClient(
        collection_name=COLLECTION_NAME,
        embedding_model_dims=EMBEDDING_DIMS,
        url="http://localhost:6333",
    )

    vectors = [[0.1] * EMBEDDING_DIMS, [0.2] * EMBEDDING_DIMS]
    payloads = [{"id": "1", "text": "hello"}, {"id": "2", "text": "world"}]

    await client.insert(vectors=vectors, payloads=payloads)

    results = await client.search(vectors=[0.1] * EMBEDDING_DIMS, limit=2)

    assert len(results) >= 1
    print(f"Search results: {len(results)} hits")


@mark.asyncio
async def test_get_and_delete():
    client = QdrantClient(
        collection_name=COLLECTION_NAME,
        embedding_model_dims=EMBEDDING_DIMS,
        url="http://localhost:6333",
    )

    vector = [0.5] * EMBEDDING_DIMS
    await client.insert(vectors=[vector], payloads=[{"id": "test"}], ids=[999])

    record = await client.get(vector_id=999)
    assert record is not None
    assert record.payload["id"] == "test"

    await client.delete(vector_id=999)

    record = await client.get(vector_id=999)
    assert record is None


@mark.asyncio
async def test_delete_collection():
    client = QdrantClient(
        collection_name=COLLECTION_NAME,
        embedding_model_dims=EMBEDDING_DIMS,
        url="http://localhost:6333",
    )

    await client.delete_col()

    collections = await client.list_cols()
    collection_names = [c.name for c in collections.collections]

    assert COLLECTION_NAME not in collection_names


if __name__ == "__main__":
    asyncio.run(test_create_collection())
    asyncio.run(test_insert_and_search())
    asyncio.run(test_get_and_delete())
    asyncio.run(test_delete_collection())
