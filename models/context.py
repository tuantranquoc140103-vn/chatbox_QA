import json
from typing import Any, List
from typing import Dict
from attr import dataclass


@dataclass
class ContextMetadata:
    """Metadata for a context chunk."""
    source: str
    chunk_index: Any
    relevance_score: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "source": self.source,
            "chunk_index": self.chunk_index,
            "relevance_score": round(self.relevance_score, 3)
        }


@dataclass
class ContextItem:
    """Single context item from knowledge base."""
    id: str
    content: str
    metadata: ContextMetadata
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "content": self.content,
            "metadata": self.metadata.to_dict()
        }


@dataclass
class StructuredContext:
    """Structured context data for AI."""
    contexts: List[ContextItem]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "contexts": [ctx.to_dict() for ctx in self.contexts]
        }
    
    def to_json(self, indent: int = 2) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)