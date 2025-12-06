from dataclasses import dataclass
from typing import Any, Dict



@dataclass
class SearchResult:
    """Search result from vector database."""
    text: str
    score: float
    metadata: Dict[str, Any]
    
    @classmethod
    def from_qdrant_result(cls, result: Dict) -> 'SearchResult':
        """Create from Qdrant search result."""
        return cls(
            text=result.get('text', ''),
            score=result.get('score', 0.0),
            metadata=result.get('metadata', {})
        )