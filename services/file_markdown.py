"""
Service for handling Markdown file processing and chunking.
"""
from typing import List, Dict, Any
try:
    # For newer versions of langchain
    from langchain_text_splitters import RecursiveCharacterTextSplitter, MarkdownHeaderTextSplitter
except ImportError:
    # For older versions of langchain
    from langchain.text_splitter import RecursiveCharacterTextSplitter, MarkdownHeaderTextSplitter
from config.settings import settings
from config.constants import TEXT_SPLITTER_DELIMITERS
import logging
import re

logger = logging.getLogger(__name__)

def chunk_markdown_qa_format(content: str, chunk_size: int = 2000, chunk_overlap: int = 0, separators: List[str] = None) -> List[str]:
    """
    Chunk a Markdown file with QA format (Q: ... A: ...) into separate QA pairs.
    Splits by the specified delimiter without recombining based on size limits.
    Each QA pair will be in a separate chunk regardless of size, unless it exceeds chunk_size.
    
    Args:
        content: The content of the Markdown file as a string
        chunk_size: Size of each chunk (default 2000) - applies to individual QA pairs
        chunk_overlap: Overlap between chunks (default 0)
        separators: List of separator strings to split on (default ["\n# Q:"])
        
    Returns:
        List of text chunks, each containing a complete Q&A pair
    """
    # Default separators for QA format - split at each new question
    if separators is None:
        separators = ["\n# Q:"]
    
    # First, split the content manually using the separator to preserve QA pairs
    # This avoids the issue where RecursiveCharacterTextSplitter recombines chunks
    if separators:
        # Using the first separator for the manual split
        separator = separators[0]
        # Split content using the separator but keep the content
        parts = content.split(separator)
        
        # Reconstruct QA pairs by adding the separator back to all parts except the first
        qa_pairs = []
        for i, part in enumerate(parts):
            if i == 0:
                # First part may start with content before the first separator
                if part.strip():
                    qa_pairs.append(part.strip())
            else:
                # Add back the separator for subsequent parts
                qa_pair = f"# Q:{part}"
                if qa_pair.strip():
                    qa_pairs.append(qa_pair.strip())
    else:
        # If no separators provided, treat the whole content as one chunk
        qa_pairs = [content.strip()] if content.strip() else []
    
    # Now apply size constraints to each individual QA pair if needed
    result = []
    for qa_pair in qa_pairs:
        if len(qa_pair) > chunk_size:
            # If a single QA pair is too large, split it using RecursiveCharacterTextSplitter
            # with the specified chunk_size
            splitter = RecursiveCharacterTextSplitter(
                separators=["\n\n", "\n", " ", ""],
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
                length_function=len,
                is_separator_regex=False,
            )
            sub_chunks = splitter.split_text(qa_pair)
            result.extend([chunk.strip() for chunk in sub_chunks if chunk.strip()])
        else:
            result.append(qa_pair)
    
    logger.info(f"Markdown QA file chunked into {len(result)} Q&A pairs using separator '{separators[0] if separators else 'default'}'")
    
    return result

def chunk_markdown_by_headers(content: str) -> List[str]:
    """
    Chunk a Markdown file using headers as separators.
    
    Args:
        content: The content of the Markdown file as a string
        
    Returns:
        List of text chunks
    """
    # Use langchain's MarkdownHeaderTextSplitter
    headers_to_split_on = [
        ("#", "Header 1"),
        ("##", "Header 2"),
        ("###", "Header 3"),
    ]
    
    markdown_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=headers_to_split_on
    )
    
    chunks = markdown_splitter.split_text(content)
    
    # Extract the content from the chunks (langchain returns documents with metadata)
    result = [chunk.page_content for chunk in chunks if chunk.page_content.strip()]
    
    logger.info(f"Markdown file chunked into {len(result)} pieces by headers")
    
    return result

def chunk_markdown_file(content: str, chunk_size: int = None, chunk_overlap: int = None, qa_format: bool = True, separators: List[str] = None) -> List[str]:
    """
    Chunk a Markdown file content into smaller pieces.
    For QA format files, use the QA-specific chunking method.
    
    Args:
        content: The content of the Markdown file as a string
        chunk_size: Size of each chunk (default from settings)
        chunk_overlap: Overlap between chunks (default from settings)
        qa_format: Whether to treat the file as QA format (default True)
        separators: List of separator strings to use for QA format chunking
        
    Returns:
        List of text chunks
    """
    if qa_format:
        # For QA format, split by Q: markers
        chunks = chunk_markdown_qa_format(content, chunk_size, chunk_overlap, separators)
    else:
        # For regular markdown, split by headers
        chunks = chunk_markdown_by_headers(content)
    
    logger.info(f"Markdown file chunked into {len(chunks)} pieces using {'QA format' if qa_format else 'header format'}")
    
    return chunks

def process_markdown_file(file_path: str, qa_format: bool = True, chunk_size: int = None, chunk_overlap: int = None, separators: List[str] = None) -> List[str]:
    """
    Process a Markdown file by reading and chunking it.
    
    Args:
        file_path: Path to the Markdown file
        qa_format: Whether to treat the file as QA format (default True)
        chunk_size: Size of each chunk (for QA format)
        chunk_overlap: Overlap between chunks (for QA format)
        separators: List of separator strings to use for QA format chunking
        
    Returns:
        List of text chunks
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
        
        chunks = chunk_markdown_file(content, chunk_size, chunk_overlap, qa_format, separators)
        return chunks
    except Exception as e:
        logger.error(f"Error processing Markdown file {file_path}: {str(e)}")
        raise