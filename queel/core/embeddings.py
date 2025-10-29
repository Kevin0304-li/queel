from __future__ import annotations

import hashlib
from typing import List, Optional
import os


class SimpleEmbeddingModel:
    """Fallback deterministic embedding model for testing"""
    def __init__(self, dimension: int = 128) -> None:
        self.dimension = dimension

    def embed_text(self, text: str) -> List[float]:
        # Deterministic toy embedding based on sha256 for now
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        values = [b / 255.0 for b in digest]
        # Repeat/truncate to desired dimension
        repeated: List[float] = (values * ((self.dimension // len(values)) + 1))[: self.dimension]
        return repeated

    def encode(self, text: str) -> List[float]:
        """Alias for embed_text for compatibility"""
        return self.embed_text(text)


class ProductionEmbeddingModel:
    """Production embedding model using sentence-transformers"""
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        try:
            from sentence_transformers import SentenceTransformer
            # Try to load the model, fall back to simple model if it fails
            try:
                self.model = SentenceTransformer(model_name, trust_remote_code=True)
                self.dimension = self.model.get_sentence_embedding_dimension()
            except Exception as e:
                print(f"Warning: Failed to load {model_name}, trying alternative model: {e}")
                # Try a different model
                self.model = SentenceTransformer("paraphrase-MiniLM-L6-v2", trust_remote_code=True)
                self.dimension = self.model.get_sentence_embedding_dimension()
        except ImportError:
            raise ImportError("sentence-transformers not installed. Run: pip install sentence-transformers")

    def embed_text(self, text: str) -> List[float]:
        embedding = self.model.encode(text, convert_to_tensor=False)
        return embedding.tolist()

    def encode(self, text: str) -> List[float]:
        """Alias for embed_text for compatibility with sentence-transformers interface"""
        return self.embed_text(text)


def get_embedding_model(use_production: bool = True) -> SimpleEmbeddingModel | ProductionEmbeddingModel:
    """Factory function to get appropriate embedding model"""
    if use_production:
        try:
            return ProductionEmbeddingModel()
        except Exception as e:
            print(f"Warning: Production model failed ({e}), falling back to simple model")
            return SimpleEmbeddingModel()
    return SimpleEmbeddingModel()


