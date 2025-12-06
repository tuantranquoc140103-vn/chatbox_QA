"""
Helper utilities for the Streamlit Chatbox RAG application.
"""
import os
import re
from typing import Any, Dict, List, Union
from pathlib import Path
import hashlib
import logging

logger = logging.getLogger(__name__)

def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename by removing or replacing invalid characters.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    # Remove invalid characters for most file systems
    sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
    
    # Limit length to 255 characters (most file systems limit)
    if len(sanitized) > 255:
        name, ext = os.path.splitext(sanitized)
        sanitized = name[:255-len(ext)] + ext
    
    return sanitized

def get_file_size_mb(file_path: Union[str, Path]) -> float:
    """
    Get the size of a file in MB.
    
    Args:
        file_path: Path to the file
        
    Returns:
        File size in MB
    """
    size_bytes = os.path.getsize(file_path)
    size_mb = size_bytes / (1024 * 1024)
    return round(size_mb, 2)

def calculate_md5(file_path: Union[str, Path]) -> str:
    """
    Calculate MD5 hash of a file.
    
    Args:
        file_path: Path to the file
        
    Returns:
        MD5 hash as a hexadecimal string
    """
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def format_number(num: Union[int, float]) -> str:
    """
    Format a number with thousand separators.
    
    Args:
        num: Number to format
        
    Returns:
        Formatted number as string
    """
    return f"{num:,}"

def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format.
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        Formatted file size
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.2f} KB"
    elif size_bytes < 1024 ** 3:
        return f"{size_bytes / (1024 ** 2):.2f} MB"
    else:
        return f"{size_bytes / (1024 ** 3):.2f} GB"

def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate text to a maximum length.
    
    Args:
        text: Text to truncate
        max_length: Maximum length of the text
        suffix: Suffix to add to truncated text
        
    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix

def escape_markdown(text: str) -> str:
    """
    Escape markdown characters in text.
    
    Args:
        text: Text to escape
        
    Returns:
        Escaped text
    """
    # Escape markdown characters
    markdown_chars = ['\\', '`', '*', '_', '{', '}', '[', ']', '(', ')', '#', '+', '-', '.', '!', '|']
    escaped = text
    for char in markdown_chars:
        escaped = escaped.replace(char, f'\\{char}')
    return escaped

def extract_first_paragraph(text: str) -> str:
    """
    Extract the first paragraph from text (up to the first double newline).
    
    Args:
        text: Input text
        
    Returns:
        First paragraph
    """
    paragraphs = text.split('\n\n')
    return paragraphs[0] if paragraphs else text

def safe_json_parse(obj: Any) -> str:
    """
    Safely convert an object to JSON string.
    
    Args:
        obj: Object to convert
        
    Returns:
        JSON string representation
    """
    try:
        import json
        return json.dumps(obj, default=str)
    except Exception as e:
        logger.warning(f"Failed to convert object to JSON: {e}")
        return str(obj)

def create_prompt_context(contexts: List[str], max_context_length: int = 2000) -> str:
    """
    Create a context string from a list of contexts, respecting a maximum length.
    
    Args:
        contexts: List of context strings
        max_context_length: Maximum allowed length for the context
        
    Returns:
        Combined context string
    """
    if not contexts:
        return ""
    
    context_parts = []
    current_length = 0
    
    for ctx in contexts:
        if current_length + len(ctx) > max_context_length:
            # If adding this context would exceed the limit, 
            # try to truncate it to fit remaining space
            remaining_space = max_context_length - current_length
            if remaining_space > 0:
                truncated_ctx = truncate_text(ctx, max_length=remaining_space)
                context_parts.append(truncated_ctx)
            break
        context_parts.append(ctx)
        current_length += len(ctx)
    
    return " ".join(context_parts)

def get_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """
    Get a configured logger instance.
    
    Args:
        name: Name of the logger
        level: Logging level
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Avoid adding multiple handlers if logger already has them
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    
    return logger

def dict_to_query_params(params: Dict[str, Any]) -> str:
    """
    Convert a dictionary to query parameters string.
    
    Args:
        params: Dictionary of parameters
        
    Returns:
        Query parameters string
    """
    query_parts = []
    for key, value in params.items():
        if value is not None:
            query_parts.append(f"{key}={value}")
    return "&".join(query_parts)