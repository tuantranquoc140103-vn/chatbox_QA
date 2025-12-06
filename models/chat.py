from dataclasses import asdict, field
from typing import Any, Dict

from attr import dataclass
from typing import List

from enums.chatBox import MessageRole
from models.search import SearchResult

from config.constants import MAX_CHAT_HISTORY_MESSAGES

@dataclass
class ChatMessage:
    """Chat message model."""
    role: MessageRole
    content: str
    citations: List[SearchResult] = []
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "role": self.role.value,
            "content": self.content,
            "citations": [asdict(c) for c in self.citations]
        }
    
    def to_api_format(self) -> Dict[str, str]:
        """Convert to API format (only role and content)."""
        return {
            "role": self.role.value,
            "content": self.content
        }


@dataclass
class ConversationHistory:
    """Conversation history manager."""
    max_pairs: int = MAX_CHAT_HISTORY_MESSAGES
    messages: List[ChatMessage] = field(default_factory=list)
    
    def __post_init__(self):
        """Ensure messages is always a list."""
        if not isinstance(self.messages, list):
            self.messages = []
    
    def add_message(self, message: ChatMessage) -> None:
        """Add message to history."""
        self.messages.append(message)
    
    def get_recent_pairs(self, exclude_last: bool = True) -> List[ChatMessage]:
        """
        Get recent conversation pairs.
        
        Args:
            exclude_last: Whether to exclude the last message
        
        Returns:
            List of recent messages
        """
        messages = self.messages[:-1] if exclude_last and len(self.messages) > 0 else self.messages
        # Take last N pairs (2*N messages)
        return messages[-(self.max_pairs * 2):] if len(messages) > 0 else []
    
    def to_api_format(self, exclude_last: bool = True) -> List[Dict[str, str]]:
        """
        Convert recent history to API format.
        
        Args:
            exclude_last: Whether to exclude the last message
        
        Returns:
            List of messages in API format
        """
        recent = self.get_recent_pairs(exclude_last)
        return [msg.to_api_format() for msg in recent]
    
    def to_dict_list(self) -> List[Dict[str, Any]]:
        """Convert all messages to dictionary list."""
        return [msg.to_dict() for msg in self.messages]