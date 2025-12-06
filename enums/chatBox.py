from enum import Enum


class MessageRole(Enum):
    """Message role enumeration."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class SearchStatus(Enum):
    """Search status enumeration."""
    SEARCHING = "searching"
    SUCCESS = "success"
    NO_RESULTS = "no_results"
    ERROR = "error"