import logging
import asyncio

from qdrant_client import AsyncQdrantClient, models

from ..config import settings

logger = logging.getLogger(__name__)


class QdrantClient:
    def __init__(
        self,
        collection_name: str,
        embedding_model_dims: int,
        common_fields: list[str] = [],
        vector_names: list[str] | None = None,
        url: str = settings.QDRANT_URL,
        on_disk: bool = True,
        api_key: str | None = None,
    ):
        """
        Initialize the Qdrant vector store.

        Args:
            collection_name (str): Name of the collection.
            common_fields (list[str]): Common fields to create indexes for.
            embedding_model_dims (int): Dimensions of the embedding model.
            vector_names (list[str], optional): Named vectors for multi-vector support.
                If None, uses a single unnamed vector.
            url (str, optional): URL for Qdrant server. Defaults to settings.QDRANT_URL.
            on_disk (bool, optional): Enables persistent storage. Defaults to True.
            api_key (str, optional): API key for Qdrant server. Defaults to None.
        """
        self.client = AsyncQdrantClient(url=url, api_key=api_key)
        self.collection_name = collection_name
        self.embedding_model_dims = embedding_model_dims
        self.on_disk = on_disk
        self.common_fields = common_fields
        self.vector_names = vector_names

    async def create_col(
        self,
        vector_size: int,
        on_disk: bool,
        distance: models.Distance = models.Distance.COSINE,
    ) -> None:
        """
        Create a new collection.

        Args:
            vector_size (int): Size of the vectors to be stored.
            on_disk (bool): Enables persistent storage.
            distance (Distance, optional): Distance metric for vector similarity. Defaults to Distance.COSINE.
        """
        # Skip creating collection if already exists
        response = await self.list_cols()
        for collection in response.collections:
            if collection.name == self.collection_name:
                logger.info(
                    f"Collection {self.collection_name} already exists. Skipping creation."
                )
                await self._create_filter_indexes(self.common_fields)
                return

        # Use named vectors if vector_names is provided, otherwise use single vector
        if self.vector_names:
            vectors_config = {
                name: models.VectorParams(size=vector_size, distance=distance, on_disk=on_disk)
                for name in self.vector_names
            }
        else:
            vectors_config = models.VectorParams(
                size=vector_size, distance=distance, on_disk=on_disk
            )

        await self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config=vectors_config,
        )
        await self._create_filter_indexes(self.common_fields)

        return

    async def insert(
        self,
        vectors: list | dict[str, list],
        payloads: list,
        ids: list | None = None,
    ):
        """
        Insert vectors into a collection.

        Args:
            vectors (list | dict[str, list]): List of vectors to insert, or dict of named vectors.
                For named vectors, provide {"name1": [vec1, vec2, ...], "name2": [vec1, vec2, ...]}.
            payloads (list): List of payloads corresponding to vectors.
            ids (list, optional): List of IDs corresponding to vectors. Defaults to None.
        """
        # Handle named vectors (dict) vs single vectors (list)
        if isinstance(vectors, dict):
            # Named vectors: vectors is {"name": [list of vectors]}
            first_name = next(iter(vectors))
            num_points = len(vectors[first_name])
            logger.info(
                f"Inserting {num_points} points with named vectors into collection {self.collection_name}"
            )
            points = [
                models.PointStruct(
                    id=idx if ids is None else ids[idx],
                    vector={name: vecs[idx] for name, vecs in vectors.items()},
                    payload=payloads[idx] if payloads else {},
                )
                for idx in range(num_points)
            ]
        else:
            # Single vector per point
            logger.info(
                f"Inserting {len(vectors)} vectors into collection {self.collection_name}"
            )
            points = [
                models.PointStruct(
                    id=idx if ids is None else ids[idx],
                    vector=vector,
                    payload=payloads[idx] if payloads else {},
                )
                for idx, vector in enumerate(vectors)
            ]
        await self.client.upsert(collection_name=self.collection_name, points=points)

    async def search(
        self,
        vectors: list,
        limit: int | None = None,
        score_threshold: float = 0.1,
        filters: dict | None = None,
        using: str | None = None,
    ) -> list:
        """
        Search for similar vectors.

        Args:
            vectors (list): Query vector.
            limit (int | None, optional): Number of results to return. None for no limit.
            filters (dict, optional): Filters to apply to the search. Defaults to None.
            using (str, optional): Name of the vector to search (for named vectors).

        Returns:
            list: Search results.
        """
        query_filter = self._create_filter(filters) if filters else None
        hits = await self.client.query_points(
            collection_name=self.collection_name,
            query=vectors,
            score_threshold=score_threshold,
            query_filter=query_filter,
            limit=limit,
            using=using,
        )
        return hits.points

    async def scroll(
        self,
        limit: int | None = None,
        filters: dict | None = None,
    ) -> list:
        """
        Scroll through points in the collection (list without vector search).

        Args:
            limit (int | None, optional): Number of results to return. None for all results.
            filters (dict, optional): Filters to apply. Defaults to None.

        Returns:
            list: List of points.
        """
        query_filter = self._create_filter(filters) if filters else None
        
        # If no limit, scroll through all results
        if limit is None:
            all_results = []
            offset = None
            batch_size = 100  # Fetch in batches
            
            while True:
                results, next_offset = await self.client.scroll(
                    collection_name=self.collection_name,
                    scroll_filter=query_filter,
                    limit=batch_size,
                    offset=offset,
                    with_payload=True,
                )
                all_results.extend(results)
                
                if next_offset is None:
                    break
                offset = next_offset
            
            return all_results
        else:
            results, _ = await self.client.scroll(
                collection_name=self.collection_name,
                scroll_filter=query_filter,
                limit=limit,
                with_payload=True,
            )
            return results

    async def delete(self, vector_id: int):
        """
        Delete a vector by ID.

        Args:
            vector_id (int): ID of the vector to delete.
        """
        await self.client.delete(
            collection_name=self.collection_name,
            points_selector=models.PointIdsList(
                points=[vector_id],
            ),
        )

    async def update(
        self, vector_id: int, vector: list, payload: dict | None = None
    ) -> None:
        """
        Update a vector and its payload.

        Args:
            vector_id (int): ID of the vector to update.
            vector (list, optional): Updated vector. Defaults to None.
            payload (dict, optional): Updated payload. Defaults to None.
        """
        point = models.PointStruct(id=vector_id, vector=vector, payload=payload)
        await self.client.upsert(collection_name=self.collection_name, points=[point])

    async def get(self, vector_id: int) -> models.Record | None:
        """
        Retrieve a vector by ID.

        Args:
            vector_id (int): ID of the vector to retrieve.

        Returns:
            dict: Retrieved vector.
        """
        result = await self.client.retrieve(
            collection_name=self.collection_name, ids=[vector_id], with_payload=True
        )
        return result[0] if result else None

    async def list_cols(self) -> models.CollectionsResponse:
        """
        List all collections.

        Returns:
            list: List of collection names.
        """

        collections = await self.client.get_collections()

        return collections

    async def delete_col(self) -> None:
        """Delete a collection."""
        await self.client.delete_collection(collection_name=self.collection_name)
        return

    async def col_info(self) -> models.CollectionInfo:
        """
        Get information about a collection.

        Returns:
            CollectionInfo: Collection information.
        """
        return await self.client.get_collection(collection_name=self.collection_name)

    async def reset(self) -> None:
        """Reset the index by deleting and recreating it."""
        logger.warning(f"Resetting index {self.collection_name}...")
        await self.delete_col()
        await self.create_col(self.embedding_model_dims, self.on_disk)
        return

    async def _create_filter_indexes(self, common_fields: list[str]):
        """Create indexes for commonly used filter fields to enable filtering."""
        for field in common_fields:
            try:
                await self.client.create_payload_index(
                    collection_name=self.collection_name,
                    field_name=field,
                    field_schema=models.TextIndexParams(
                        type=models.TextIndexType.TEXT,
                        on_disk=self.on_disk,
                    ),
                )
                logger.info(
                    f"Created index for {field} in collection {self.collection_name}"
                )
            except Exception as e:
                logger.debug(f"Index for {field} might already exist: {e}")

    def _create_filter(self, filters: dict | None) -> models.Filter | None:
        """
        Create a Filter object from the provided filters.

        Args:
            filters (dict): Filters to apply. Supports:
                - Range filters: {"field": {"gte": x, "lte": y}}
                - String match: {"field": "value"}
                - List match (any): {"field": ["value1", "value2"]}

        Returns:
            Filter: The created Filter object.
        """
        if not filters:
            return None

        conditions = []
        for key, value in filters.items():
            if value is None:
                continue
            if isinstance(value, dict) and "gte" in value and "lte" in value:
                conditions.append(
                    models.FieldCondition(
                        key=key, range=models.Range(gte=value["gte"], lte=value["lte"])
                    )
                )
            elif isinstance(value, list):
                # Match any of the values in the list
                conditions.append(
                    models.FieldCondition(
                        key=key, match=models.MatchAny(any=value)
                    )
                )
            elif isinstance(value, str):
                conditions.append(
                    models.FieldCondition(key=key, match=models.MatchValue(value=value))
                )

        return models.Filter(must=conditions) if conditions else None

    @staticmethod
    def _init_client(
        host: str | None = None,
        port: int | None = None,
        url: str | None = None,
        on_disk: bool = True,
    ) -> AsyncQdrantClient:
        """
        Initialize the Qdrant client.

        Args:
            host (str, optional): Host address for Qdrant server. Defaults to None.
            port (int, optional): Port for Qdrant server. Defaults to None.
            url (str, optional): URL for Qdrant server. Defaults to None.
            on_disk (bool, optional): Enables persistent storage. Defaults to False.
        """
        return AsyncQdrantClient(host=host, port=port, url=url, on_disk=on_disk)
