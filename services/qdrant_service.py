"""
Service for interacting with Qdrant vector database.
"""
from typing import List, Dict, Any, Optional
import asyncio
from qdrant_client import AsyncQdrantClient
from qdrant_client.http import models
from qdrant_client.http.models import PointStruct
from config.settings import settings
from config.constants import VECTOR_FIELD_NAME, PAYLOAD_FIELD_NAME, DEFAULT_COLLECTION_NAME
import logging
import uuid

logger = logging.getLogger(__name__)

class QdrantService:
    """Service class for handling Qdrant operations."""
    
    def __init__(self, api_base: str = None):
        """
        Initialize the Qdrant service.
        
        Args:
            api_base: Qdrant API base URL (default from settings)
        """
        self.api_base = api_base or settings.QDRANT_API_BASE
        # Initialize AsyncQdrantClient with the URL
        self._client: Optional[AsyncQdrantClient] = None # Change: Initialize client to None
    
    async def _get_client(self) -> AsyncQdrantClient:
        """
        Lazily initialize and return the AsyncQdrantClient.
        """
        if self._client is None:
            logger.info(f"Initializing AsyncQdrantClient for {self.api_base}")
            self._client = AsyncQdrantClient(url=self.api_base,
                                             timeout=settings.QDRANT_CLIENT_TIMEOUT)
        return self._client

    async def list_collections(self) -> List[str]:
        """
        List all collections in Qdrant.
        
        Returns:
            List of collection names
        """
        try:
            client = await self._get_client()
            logger.info(f"Listing collections from {self.api_base}")
            collections = await client.get_collections()
            collection_names = [collection.name for collection in collections.collections]
            logger.info(f"Found collections: {collection_names}")
            return collection_names
        except Exception as e:
            logger.error(f"Error listing collections: {str(e)}")
            raise
    
    async def collection_exists(self, collection_name: str) -> bool:
        """
        Check if a collection exists in Qdrant.
        
        Args:
            collection_name: Name of the collection to check
            
        Returns:
            True if collection exists, False otherwise
        """
        try:
            collections = await self.list_collections()
            exists = collection_name in collections
            logger.info(f"Collection {collection_name} exists: {exists}")
            return exists
        except Exception as e:
            logger.error(f"Error checking if collection {collection_name} exists: {str(e)}")
            return False
    
    async def create_collection(self, collection_name: str, vector_size: int = None) -> bool:
        """
        Create a new collection in Qdrant.
        
        Args:
            collection_name: Name of the collection to create
            vector_size: Size of the vectors (default from embedding model)
            
        Returns:
            True if collection was created successfully, False otherwise
        """
        try:
            logger.info(f"Attempting to create collection: {collection_name}")
            vector_size = vector_size or settings.OPENAI_EMBEDDING_DIMENSIONS
            
            # Check if collection already exists
            if await self.collection_exists(collection_name):
                logger.warning(f"Collection {collection_name} already exists")
                return False
            
            # Create the collection
            logger.info(f"Creating collection {collection_name} with vector size {vector_size}")
            client = await self._get_client()
            await client.create_collection(
                collection_name=collection_name,
                vectors_config=models.VectorParams(
                    size=vector_size,
                    distance=models.Distance.COSINE
                )
            )
            
            logger.info(f"Collection {collection_name} created successfully")
            return True
        except Exception as e:
            logger.error(f"Error creating collection {collection_name}: {str(e)}")
            raise
    
    async def delete_collection(self, collection_name: str) -> bool:
        """
        Delete a collection from Qdrant.
        
        Args:
            collection_name: Name of the collection to delete
            
        Returns:
            True if collection was deleted successfully, False otherwise
        """
        try:
            client = await self._get_client()
            logger.info(f"Deleting collection: {collection_name}")
            await client.delete_collection(collection_name)
            logger.info(f"Collection {collection_name} deleted successfully")
            return True
        except Exception as e:
            logger.error(f"Error deleting collection {collection_name}: {str(e)}")
            raise
    
    # async def add_embeddings(
    #     self, 
    #     collection_name: str, 
    #     embeddings: List[List[float]], 
    #     texts: List[str], 
    #     metadata_list: Optional[List[Dict[str, Any]]] = None
    # ) -> bool:
    #     """
    #     Add embeddings to a Qdrant collection.
        
    #     Args:
    #         collection_name: Name of the collection to add embeddings to
    #         embeddings: List of embedding vectors
    #         texts: List of original texts
    #         metadata_list: Optional list of metadata dictionaries for each text
            
    #     Returns:
    #         True if embeddings were added successfully
    #     """
    #     try:
    #         logger.info(f"Adding {len(embeddings)} embeddings to collection {collection_name}")
    #         # Prepare points for insertion
    #         points = []
    #         for i, (embedding, text) in enumerate(zip(embeddings, texts)):
    #             # Create metadata with text content and any provided metadata
    #             metadata = {
    #                 "text": text,
    #                 "original_index": i
    #             }
                
    #             if metadata_list and i < len(metadata_list):
    #                 metadata.update(metadata_list[i])
                
    #             point = PointStruct(
    #                 id=str(uuid.uuid4()),
    #                 vector=embedding,
    #                 payload=metadata
    #             )
                
    #             points.append(point)
            
    #         # Upsert points to the collection
    #         client = await self._get_client()
    #         await client.upsert(
    #             collection_name=collection_name,
    #             points=points
    #         )
            
    #         logger.info(f"Added {len(points)} embeddings to collection {collection_name}")
    #         return True
    #     except Exception as e:
    #         logger.error(f"Error adding embeddings to collection {collection_name}: {e}", exc_info=True)
    #         raise
    
    async def add_embeddings(
        self,
        collection_name: str,
        embeddings: List[List[float]],
        texts: List[str],
        metadata_list: Optional[List[Dict[str, Any]]] = None
        ) -> bool:
        """
        Add embeddings to a Qdrant collection in batches.

        Args:
            collection_name: Name of the collection to add embeddings to
            embeddings: List of embedding vectors
            texts: List of original texts
            metadata_list: Optional list of metadata dictionaries for each text

        Returns:
            True if embeddings were added successfully
        """
        try:
            total_embeddings = len(embeddings)
            batch_size = settings.QDRANT_UPSERT_BATCH_SIZE  # Use batch size from settings
            logger.info(f"Adding {total_embeddings} embeddings to collection {collection_name} in batches of {batch_size}")

            client = await self._get_client()

            for i in range(0, total_embeddings, batch_size):
                batch_embeddings = embeddings[i:i + batch_size]
                batch_texts = texts[i:i + batch_size]
                # Conditional slicing for metadata_list
                batch_metadata_list = metadata_list[i:i + batch_size] if metadata_list else None

                points = []
                for j, (embedding, text) in enumerate(zip(batch_embeddings, batch_texts)):
                    metadata = {
                        "text": text,
                        "original_index": i + j  # Adjust original_index for batching
                    }

                    if batch_metadata_list and j < len(batch_metadata_list):
                        metadata.update(batch_metadata_list[j])

                    point = PointStruct(
                        id=str(uuid.uuid4()),
                        vector=embedding,
                        payload=metadata
                    )

                    points.append(point)

                if points:
                    logger.info(
                        f"Upserting batch {i // batch_size + 1}/{(total_embeddings - 1) // batch_size + 1} "
                        f"with {len(points)} points to collection {collection_name}"
                    )
                    await client.upsert(
                        collection_name=collection_name,
                        points=points
                    )

            logger.info(f"Successfully added {total_embeddings} embeddings to collection {collection_name}")
            return True
        except Exception as e:
            logger.error(f"Error adding embeddings to collection {collection_name}: {e}", exc_info=True)
            raise

    
    async def search_embeddings(
        self, 
        collection_name: str, 
        query_embedding: List[float], 
        top_k: int = 10, 
        score_threshold: float = 0.0
    ) -> List[Dict[str, Any]]:
        """
        Search for similar embeddings in a Qdrant collection.
        
        Args:
            collection_name: Name of the collection to search in
            query_embedding: Query embedding vector
            top_k: Number of top results to return
            score_threshold: Minimum score threshold for results
            
        Returns:
            List of dictionaries with 'text', 'score', and 'metadata' keys
        """
        try:
            logger.info(f"Searching in collection {collection_name}, top_k={top_k}, threshold={score_threshold}")
            client = await self._get_client()
            results = await client.search(
                collection_name=collection_name,
                query_vector=query_embedding,
                limit=top_k,
                score_threshold=score_threshold
            )
            
            # Format results
            formatted_results = []
            for result in results:
                formatted_results.append({
                    "text": result.payload.get("text", ""),
                    "score": result.score,
                    "metadata": result.payload,
                    "id": result.id
                })
            
            logger.info(f"Found {len(formatted_results)} results in collection {collection_name}")
            return formatted_results
        except Exception as e:
            logger.error(f"Error searching embeddings in collection {collection_name}: {str(e)}")
            raise

# Create a singleton instance (async instance will be initialized when needed)
qdrant_service = QdrantService()