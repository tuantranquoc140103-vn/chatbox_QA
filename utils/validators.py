"""
Validation utilities for the Streamlit Chatbox RAG application.
"""
import re
from typing import Any, List
from urllib.parse import urlparse
from config.constants import CHUNK_SIZE_LIMITS, CHUNK_OVERLAP_LIMITS

def validate_api_key(api_key: str, key_type: str = "generic") -> bool:
    """
    Validate an API key based on its type.
    
    Args:
        api_key: The API key to validate
        key_type: Type of API key ('openai', 'generic')
        
    Returns:
        True if valid, False otherwise
    """
    if not api_key or not isinstance(api_key, str):
        return False
    return True
    if key_type == "openai":
        # OpenAI API keys start with "sk-" and are at least 20 characters long
        return api_key.startswith("sk-") and len(api_key) >= 20
    
    # For generic keys, just check if not empty
    return len(api_key.strip()) > 0

def validate_url(url: str) -> bool:
    """
    Validate a URL.
    
    Args:
        url: The URL to validate
        
    Returns:
        True if valid, False otherwise
    """
    if not url or not isinstance(url, str):
        return False
    
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception:
        return False

def validate_collection_name(name: str) -> bool:
    """
    Validate a Qdrant collection name.
    
    Args:
        name: The collection name to validate
        
    Returns:
        True if valid, False otherwise
    """
    if not name or not isinstance(name, str):
        return False
    
    # Collection names must be 1-255 characters long
    # Only contain alphanumeric characters, underscores, hyphens
    if len(name) < 1 or len(name) > 255:
        return False
    
    # Check for valid characters
    return re.match(r'^[a-zA-Z0-9_-]+$', name) is not None

def validate_file_extension(filename: str, allowed_extensions: List[str]) -> bool:
    """
    Validate a file extension against allowed extensions.
    
    Args:
        filename: The filename to validate
        allowed_extensions: List of allowed extensions (with dots, e.g., ['.md'])
        
    Returns:
        True if valid, False otherwise
    """
    if not filename or not isinstance(filename, str):
        return False
    
    # Extract extension
    ext = filename.lower().split('.')[-1]
    return f'.{ext}' in allowed_extensions

def validate_numerical_range(value: Any, min_val: float, max_val: float, inclusive: bool = True) -> bool:
    """
    Validate that a numerical value is within a specified range.
    
    Args:
        value: The value to validate
        min_val: Minimum allowed value
        max_val: Maximum allowed value
        inclusive: Whether the range is inclusive
        
    Returns:
        True if valid, False otherwise
    """
    try:
        num_value = float(value)
    except (ValueError, TypeError):
        return False
    
    if inclusive:
        return min_val <= num_value <= max_val
    else:
        return min_val < num_value < max_val

def validate_chunk_size(chunk_size: int) -> bool:
    """
    Validate chunk size against allowed limits.
    
    Args:
        chunk_size: Chunk size to validate
        
    Returns:
        True if valid, False otherwise
    """
    min_size, max_size = CHUNK_SIZE_LIMITS
    return validate_numerical_range(chunk_size, min_size, max_size, inclusive=True)

def validate_chunk_overlap(chunk_overlap: int) -> bool:
    """
    Validate chunk overlap against allowed limits.
    
    Args:
        chunk_overlap: Chunk overlap to validate
        
    Returns:
        True if valid, False otherwise
    """
    min_overlap, max_overlap = CHUNK_OVERLAP_LIMITS
    return validate_numerical_range(chunk_overlap, min_overlap, max_overlap, inclusive=True)

def validate_chunk_params(chunk_size: int, chunk_overlap: int) -> bool:
    """
    Validate chunk size and overlap parameters together.
    
    Args:
        chunk_size: Chunk size
        chunk_overlap: Chunk overlap
        
    Returns:
        True if parameters are valid together, False otherwise
    """
    if not validate_chunk_size(chunk_size) or not validate_chunk_overlap(chunk_overlap):
        return False
    
    # Chunk overlap should be less than chunk size
    return chunk_overlap < chunk_size

def validate_top_k(top_k: int) -> bool:
    """
    Validate top_k parameter for search results.
    
    Args:
        top_k: Top-K value to validate
        
    Returns:
        True if valid, False otherwise
    """
    # Typically top_k should be between 1 and 20 as per the rule
    return validate_numerical_range(top_k, 1, 20, inclusive=True)

def validate_score_threshold(score_threshold: float) -> bool:
    """
    Validate score threshold parameter.
    
    Args:
        score_threshold: Score threshold to validate
        
    Returns:
        True if valid, False otherwise
    """
    # Score threshold between 0.0 and 10.0 as per the rule
    return validate_numerical_range(score_threshold, 0.0, 10.0, inclusive=True)

def validate_temperature(temperature: float) -> bool:
    """
    Validate temperature parameter for LLM.
    
    Args:
        temperature: Temperature to validate
        
    Returns:
        True if valid, False otherwise
    """
    # Temperature between 0.0 and 1.0 as per the rule
    return validate_numerical_range(temperature, 0.0, 1.0, inclusive=True)

def validate_max_tokens(max_tokens: int) -> bool:
    """
    Validate max tokens parameter for LLM.
    
    Args:
        max_tokens: Max tokens to validate
        
    Returns:
        True if valid, False otherwise
    """
    # Max tokens between 100 and 4096 as per the rule
    return validate_numerical_range(max_tokens, 100, 4096, inclusive=True)

def validate_embedding_dimensions(dimensions: int) -> bool:
    """
    Validate embedding dimensions parameter.
    
    Args:
        dimensions: Dimensions to validate
        
    Returns:
        True if valid, False otherwise
    """
    # Dimensions between 128 and 4096 as per the rule
    return validate_numerical_range(dimensions, 128, 4096, inclusive=True)