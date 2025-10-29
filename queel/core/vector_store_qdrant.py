from __future__ import annotations

import asyncio
import uuid
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance, VectorParams, CreateCollection, PointStruct, 
    Filter, FieldCondition, MatchValue, SearchRequest
)
import structlog
import os

logger = structlog.get_logger()


@dataclass
class VectorItem:
    id: str
    vector: List[float]
    metadata: Dict[str, Any]


class QdrantVectorStore:
    """Production-ready vector store using Qdrant"""
    
    def __init__(
        self, 
        collection_name: str = "queel_users",
        dimension: int = 384,
        qdrant_url: str = None,
        qdrant_api_key: str = None
    ):
        self.collection_name = collection_name
        self.dimension = dimension
        
        # Initialize Qdrant client
        self.qdrant_url = qdrant_url or os.getenv("QDRANT_URL", "http://localhost:6333")
        self.qdrant_api_key = qdrant_api_key or os.getenv("QDRANT_API_KEY")
        
        self.client = AsyncQdrantClient(
            url=self.qdrant_url,
            api_key=self.qdrant_api_key,
            timeout=30.0
        )
        
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize the vector collection"""
        if self._initialized:
            return
            
        try:
            # Check if collection exists
            collections = await self.client.get_collections()
            collection_names = [col.name for col in collections.collections]
            
            if self.collection_name not in collection_names:
                # Create collection
                await self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=self.dimension,
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"Created Qdrant collection: {self.collection_name}")
            else:
                logger.info(f"Using existing Qdrant collection: {self.collection_name}")
                
            self._initialized = True
            
        except Exception as e:
            logger.error("Failed to initialize Qdrant collection", error=str(e))
            raise

    async def upsert(self, item_id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
        """Insert or update a vector"""
        await self.initialize()
        
        try:
            point = PointStruct(
                id=item_id,
                vector=vector,
                payload=metadata
            )
            
            await self.client.upsert(
                collection_name=self.collection_name,
                points=[point]
            )
            
            logger.debug(f"Upserted vector for {item_id}")
            
        except Exception as e:
            logger.error(f"Failed to upsert vector for {item_id}", error=str(e))
            raise

    async def batch_upsert(self, items: List[VectorItem]) -> None:
        """Batch insert/update vectors for better performance"""
        await self.initialize()
        
        try:
            points = [
                PointStruct(
                    id=item.id,
                    vector=item.vector,
                    payload=item.metadata
                )
                for item in items
            ]
            
            # Process in batches of 100
            batch_size = 100
            for i in range(0, len(points), batch_size):
                batch = points[i:i + batch_size]
                await self.client.upsert(
                    collection_name=self.collection_name,
                    points=batch
                )
            
            logger.info(f"Batch upserted {len(items)} vectors")
            
        except Exception as e:
            logger.error(f"Failed to batch upsert vectors", error=str(e))
            raise

    async def search(
        self, 
        query_vector: List[float], 
        top_k: int = 5,
        filter_conditions: Optional[Dict[str, Any]] = None
    ) -> List[Tuple[str, float, Dict[str, Any]]]:
        """Search for similar vectors"""
        await self.initialize()
        
        try:
            # Build filter if provided
            query_filter = None
            if filter_conditions:
                conditions = []
                for field, value in filter_conditions.items():
                    if isinstance(value, list):
                        # Handle list values (e.g., skills)
                        for v in value:
                            conditions.append(
                                FieldCondition(key=field, match=MatchValue(value=v))
                            )
                    else:
                        conditions.append(
                            FieldCondition(key=field, match=MatchValue(value=value))
                        )
                
                if conditions:
                    query_filter = Filter(must=conditions)
            
            # Perform search
            results = await self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=top_k,
                query_filter=query_filter,
                with_payload=True
            )
            
            # Format results
            formatted_results = [
                (str(result.id), result.score, result.payload or {})
                for result in results
            ]
            
            logger.debug(f"Found {len(formatted_results)} similar vectors")
            return formatted_results
            
        except Exception as e:
            logger.error("Failed to search vectors", error=str(e))
            raise

    async def delete(self, item_id: str) -> None:
        """Delete a vector by ID"""
        await self.initialize()
        
        try:
            await self.client.delete(
                collection_name=self.collection_name,
                points_selector=[item_id]
            )
            logger.debug(f"Deleted vector for {item_id}")
            
        except Exception as e:
            logger.error(f"Failed to delete vector for {item_id}", error=str(e))
            raise

    async def get_collection_info(self) -> Dict[str, Any]:
        """Get collection statistics"""
        await self.initialize()
        
        try:
            info = await self.client.get_collection(self.collection_name)
            return {
                "name": info.config.params.vectors.size,
                "vectors_count": info.vectors_count,
                "indexed_vectors_count": info.indexed_vectors_count,
                "points_count": info.points_count,
                "segments_count": info.segments_count,
                "status": info.status
            }
        except Exception as e:
            logger.error("Failed to get collection info", error=str(e))
            return {}

    async def health_check(self) -> bool:
        """Check if Qdrant is accessible"""
        try:
            await self.client.get_collections()
            return True
        except Exception as e:
            logger.error("Qdrant health check failed", error=str(e))
            return False


class HybridVectorStore:
    """Hybrid vector store that falls back to in-memory if Qdrant unavailable"""
    
    def __init__(self, dimension: int = 384):
        self.dimension = dimension
        self.qdrant_store = QdrantVectorStore(dimension=dimension)
        self.fallback_store = None  # Will use in-memory store as fallback
        self.use_qdrant = True

    async def initialize(self) -> None:
        """Initialize the vector store"""
        try:
            await self.qdrant_store.initialize()
            qdrant_healthy = await self.qdrant_store.health_check()
            
            if not qdrant_healthy:
                raise Exception("Qdrant not accessible")
                
            logger.info("Using Qdrant vector store")
            
        except Exception as e:
            logger.warning("Qdrant unavailable, falling back to in-memory store", error=str(e))
            
            # Import and use the original in-memory store
            from .vector_store import InMemoryVectorStore
            self.fallback_store = InMemoryVectorStore(self.dimension)
            self.use_qdrant = False

    async def upsert(self, item_id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
        """Insert or update a vector"""
        if self.use_qdrant:
            await self.qdrant_store.upsert(item_id, vector, metadata)
        else:
            # Convert metadata to strings for in-memory store compatibility
            str_metadata = {k: str(v) for k, v in metadata.items()}
            self.fallback_store.upsert(item_id, vector, str_metadata)

    async def search(
        self, 
        query_vector: List[float], 
        top_k: int = 5,
        filter_conditions: Optional[Dict[str, Any]] = None
    ) -> List[Tuple[str, float, Dict[str, Any]]]:
        """Search for similar vectors"""
        if self.use_qdrant:
            return await self.qdrant_store.search(query_vector, top_k, filter_conditions)
        else:
            # Use fallback store (ignoring filters for simplicity)
            results = self.fallback_store.search(query_vector, top_k)
            # Convert to expected format
            return [(item_id, score, {}) for item_id, score in results]

    async def batch_upsert(self, items: List[VectorItem]) -> None:
        """Batch insert/update vectors"""
        if self.use_qdrant:
            await self.qdrant_store.batch_upsert(items)
        else:
            for item in items:
                str_metadata = {k: str(v) for k, v in item.metadata.items()}
                self.fallback_store.upsert(item.id, item.vector, str_metadata)

    async def get_stats(self) -> Dict[str, Any]:
        """Get vector store statistics"""
        if self.use_qdrant:
            return await self.qdrant_store.get_collection_info()
        else:
            return {
                "store_type": "in_memory",
                "points_count": len(self.fallback_store.items),
                "status": "active"
            }


# Global vector store instance
vector_store = HybridVectorStore()
