import logging
import uuid
from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from app.config.config import settings

logger = logging.getLogger(__name__)

class VectorService:
    def __init__(self):
        self.collection_name = "pharma_sttm_rules"
        
        # Configure client dynamically (In-memory or standard)
        if settings.QDRANT_IN_MEMORY:
            logger.info("Initializing in-memory Qdrant Client...")
            self.client = QdrantClient(location=":memory:")
        else:
            logger.info(f"Connecting to Qdrant at {settings.QDRANT_HOST}:{settings.QDRANT_PORT}...")
            try:
                self.client = QdrantClient(
                    host=settings.QDRANT_HOST,
                    port=settings.QDRANT_PORT,
                    api_key=settings.QDRANT_API_KEY if settings.QDRANT_API_KEY else None
                )
            except Exception as e:
                logger.error(f"Failed to connect to Qdrant, falling back to in-memory: {e}")
                self.client = QdrantClient(location=":memory:")

        self._ensure_collection()

    def _ensure_collection(self):
        try:
            collections = self.client.get_collections().collections
            exists = any(c.name == self.collection_name for c in collections)
            
            if not exists:
                logger.info(f"Creating Qdrant collection: {self.collection_name}...")
                # We will use 384 dimensions for standard sentence-transformers or 1536 for OpenAI.
                # To make it robust, we'll configure standard vector size = 384
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=qmodels.VectorParams(
                        size=384, 
                        distance=qmodels.Distance.COSINE
                    )
                )
        except Exception as e:
            logger.error(f"Error ensuring vector collection: {e}")

    def _get_embedding(self, text: str) -> List[float]:
        """Generate local embeddings using a mock/simple hash vector or real model.
        To maintain state-of-the-art while being offline/local-friendly, we try to use a simple 
        consistent hash-based vector matching if sentence-transformers is not initialized,
        or we can load sentence-transformers."""
        try:
            from sentence_transformers import SentenceTransformer
            # Load a small 120MB model for semantic extraction
            model = SentenceTransformer('all-MiniLM-L6-v2')
            return model.encode(text).tolist()
        except Exception as e:
            # Consistent deterministic vector representation if model fails to load
            logger.warning(f"Using deterministic fallback embedding due to: {e}")
            vector = [0.0] * 384
            # Seed-based hashing
            for i, char in enumerate(text[:384]):
                vector[i % 384] += ord(char) / 255.0
            # Normalize
            norm = sum(x**2 for x in vector)**0.5
            if norm > 0:
                vector = [x / norm for x in vector]
            return vector

    def upsert_mapping(self, mapping_rule_id: str, text_content: str, metadata: Dict[str, Any]):
        vector = self._get_embedding(text_content)
        
        try:
            self.client.upsert(
                collection_name=self.collection_name,
                points=[
                    qmodels.PointStruct(
                        id=str(uuid.uuid5(uuid.NAMESPACE_DNS, mapping_rule_id)),
                        vector=vector,
                        payload={
                            "mapping_rule_id": mapping_rule_id,
                            "text_content": text_content,
                            **metadata
                        }
                    )
                ]
            )
            logger.debug(f"Upserted vector for {mapping_rule_id}")
        except Exception as e:
            logger.error(f"Failed to upsert vector: {e}")

    def search_mappings(self, query: str, top_k: int = 5, filter_domain: Optional[str] = None) -> List[Dict[str, Any]]:
        query_vector = self._get_embedding(query)
        
        # Build filter if domain is provided
        query_filter = None
        if filter_domain:
            query_filter = qmodels.Filter(
                must=[
                    qmodels.FieldCondition(
                        key="target_domain",
                        match=qmodels.MatchValue(value=filter_domain)
                    )
                ]
            )
            
        try:
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=top_k,
                query_filter=query_filter
            )
            
            output = []
            for hit in results:
                payload = hit.payload or {}
                payload["score"] = hit.score
                output.append(payload)
            return output
        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            return []

# Singleton instance
vector_service = VectorService()
