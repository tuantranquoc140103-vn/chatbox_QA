"""
Sidebar UI components for the Streamlit Chatbox RAG application.
"""
import streamlit as st
from typing import Dict, Any, Optional
from config.settings import settings
from config.constants import ALLOWED_FILE_EXTENSIONS, DEFAULT_SYSTEM_PROMPT
from utils.validators import (
    validate_api_key, validate_url, validate_collection_name,
    validate_numerical_range, validate_file_extension, 
    validate_top_k, validate_score_threshold
)
import logging

logger = logging.getLogger(__name__)

def create_collection_callback():
    """Callback function for creating a collection."""
    collection_name = st.session_state.get('collection_name_input', '').strip()
    
    if collection_name:
        if validate_collection_name(collection_name):
            st.session_state['new_collection_name'] = collection_name
            st.session_state['collection_name_input'] = ''
        else:
            st.error("Invalid collection name. Use letters, numbers, underscores, and hyphens only.")
    else:
        st.error("Collection name cannot be empty.")

def render_primary_sidebar(
    qdrant_config: Optional[Dict[str, Any]] = None,
    collections: Optional[list] = None
) -> Dict[str, Any]:
    """
    Render the primary sidebar with Qdrant configuration and file upload.
    
    Args:
        qdrant_config: Current Qdrant configuration
        collections: List of available collections
        
    Returns:
        Dictionary with updated configuration
    """
    if qdrant_config is None:
        qdrant_config = st.session_state.get('qdrant_config', {
            'api_base': settings.QDRANT_API_BASE,
            'top_k': settings.DEFAULT_TOP_K,
            'score_threshold': settings.DEFAULT_SCORE_THRESHOLD
        })
    
    if collections is None:
        collections = st.session_state.get('qdrant_collections', [])

    # Initialize return values
    uploaded_file = None
    process_clicked = False
    convert_to_md_clicked = False
    col_index_question = 1
    col_index_dropped = "0,4,5"
    chunk_size = 2000
    chunk_overlap = 0
    delimiter_input = r"\n# Q:"

    with st.expander("🔍 Qdrant Configuration", expanded=False):
        api_base = st.text_input(
            "Qdrant API Base URL",
            value=qdrant_config.get('api_base', settings.QDRANT_API_BASE),
            help="Enter the base URL for your Qdrant instance"
        )
        top_k = st.number_input(
            "Top K Results",
            min_value=1,
            max_value=20,
            value=qdrant_config.get('top_k', settings.DEFAULT_TOP_K),
            step=1,
            help="Maximum number of search results to return"
        )
        score_threshold = st.number_input(
            "Score Threshold", 
            min_value=0.0,
            max_value=1.0,
            value=qdrant_config.get('score_threshold', settings.DEFAULT_SCORE_THRESHOLD),
            step=0.05,
            help="Minimum Cosine similarity score for search results (0.0 to 1.0)"
        )
        if not validate_url(api_base):
            st.error("Invalid Qdrant API Base URL format")
        if not validate_top_k(top_k):
            st.error("Top K must be between 1 and 20")

    with st.expander("📚 Collection Management", expanded=False):
        collection_name = st.selectbox(
            "Select Collection",
            options=collections,
            format_func=lambda x: x if x else "No collections available",
            help="Select an existing Qdrant collection"
        )
        if 'qdrant_config' not in st.session_state:
            st.session_state.qdrant_config = {}
        st.session_state.qdrant_config['collection_name'] = collection_name
        st.text_input("New Collection Name", key='collection_name_input', placeholder="Enter name and press button")
        st.button("➕ Create Collection", on_click=create_collection_callback)

    with st.expander("📤 File Processing", expanded=False):
        uploaded_file = st.file_uploader(
            "Upload File",
            type=['md', 'xlsx', 'xls'],
            help="Upload a Markdown or Excel file"
        )
        
        if uploaded_file:
            st.success(f"✅ File uploaded: {uploaded_file.name}")
            file_extension = uploaded_file.name.split('.')[-1].lower()

            if file_extension in ['xlsx', 'xls']:
                col_index_question = st.number_input(
                    "Column Index Question", 
                    min_value=0, 
                    value=1, 
                    step=1,
                    help="Index of the column containing questions. Beginning at 0."
                )
                col_index_dropped = st.text_input(
                    "The index column was dropped. Separated by commas", 
                    value="0,4,5",
                    help="Index of the column containing questions. Beginning at 0."
                )
                convert_to_md_clicked = st.button(
                    "🔄 Convert to Markdown", 
                    help="Convert Excel to QA format and download as Markdown"
                )
            
            elif file_extension == 'md':
                st.header("✂️ Chunk Configuration")
                chunk_size = st.number_input(
                    "Chunk Size", 
                    min_value=100, 
                    max_value=4000, 
                    value=2000, 
                    step=100
                )
                chunk_overlap = st.number_input(
                    "Chunk Overlap", 
                    min_value=0, 
                    max_value=500, 
                    value=0, 
                    step=10
                )
                delimiter_input = st.text_input(
                    "Delimiter for QA format",
                    value=r"\n# Q:"
                )
                
                process_disabled = not (uploaded_file and collection_name)
                process_clicked = st.button(
                    "✂️ Chunk File",
                    disabled=process_disabled,
                    help="Split the uploaded file into chunks" if not process_disabled else "Select a collection and file first"
                )

    chat_settings_clicked = st.button(
        "💬 Chat Settings",
        help="Toggle secondary sidebar with OpenAI settings"
    )
    
    return {
        'api_base': api_base,
        'top_k': top_k,
        'score_threshold': score_threshold,
        'collection_name': collection_name,
        'uploaded_file': uploaded_file,
        'chunk_size': chunk_size,
        'chunk_overlap': chunk_overlap,
        'delimiter': delimiter_input,
        'process_clicked': process_clicked,
        'chat_settings_clicked': chat_settings_clicked,
        'convert_to_md_clicked': convert_to_md_clicked,
        'col_index_question': col_index_question,
        'col_index_dropped': col_index_dropped
    }

def render_secondary_sidebar(openai_config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Render the secondary sidebar with OpenAI configuration.
    
    Args:
        openai_config: Current OpenAI configuration
        
    Returns:
        Dictionary with updated configuration
    """
    if openai_config is None:
        openai_config = st.session_state.get('openai_config', {
            'embedding': {
                'api_base': settings.OPENAI_EMBEDDING_API_BASE,
                'api_key': settings.OPENAI_EMBEDDING_API_KEY,
                'model': settings.OPENAI_EMBEDDING_MODEL,
                'dimensions': settings.OPENAI_EMBEDDING_DIMENSIONS
            },
            'llm': {
                'api_base': settings.OPENAI_LLM_API_BASE,
                'api_key': settings.OPENAI_LLM_API_KEY,
                'model': settings.OPENAI_LLM_MODEL,
                'max_tokens': settings.OPENAI_LLM_MAX_TOKENS,
                'temperature': settings.OPENAI_LLM_TEMPERATURE,
                'prompt': DEFAULT_SYSTEM_PROMPT
            }
        })
    
    st.header("⚙️ Chat Settings")
    
    with st.expander("🔑 OpenAI Settings", expanded=True):
        # Embedding Configuration
        st.subheader("Embedding Configuration")
        
        embedding_api_base = st.text_input(
            "Embedding API Base",
            value=openai_config['embedding'].get('api_base', settings.OPENAI_EMBEDDING_API_BASE)
        )
        
        embedding_api_key = st.text_input(
            "Embedding API Key",
            value=openai_config['embedding'].get('api_key', settings.OPENAI_EMBEDDING_API_KEY or ""),
            type="password"
        )
        
        embedding_model = st.text_input(
            "Embedding Model",
            value=openai_config['embedding'].get('model', settings.OPENAI_EMBEDDING_MODEL)
        )
        
        embedding_dimensions = st.number_input(
            "Embedding Dimensions",
            min_value=128,
            max_value=4096,
            value=openai_config['embedding'].get('dimensions', settings.OPENAI_EMBEDDING_DIMENSIONS),
            step=1
        )
        
        # LLM Configuration
        st.subheader("LLM Configuration")
        
        llm_api_base = st.text_input(
            "LLM API Base",
            value=openai_config['llm'].get('api_base', settings.OPENAI_LLM_API_BASE)
        )
        
        llm_api_key = st.text_input(
            "LLM API Key",
            value=openai_config['llm'].get('api_key', settings.OPENAI_LLM_API_KEY or ""),
            type="password"
        )
        
        llm_model = st.text_input(
            "LLM Model",
            value=openai_config['llm'].get('model', settings.OPENAI_LLM_MODEL)
        )
        
        llm_max_tokens = st.number_input(
            "Max Tokens",
            min_value=100,
            max_value=4096,
            value=openai_config['llm'].get('max_tokens', settings.OPENAI_LLM_MAX_TOKENS),
            step=1
        )
        
        llm_temperature = st.slider(
            "Temperature",
            min_value=0.0,
            max_value=1.0,
            value=openai_config['llm'].get('temperature', settings.OPENAI_LLM_TEMPERATURE),
            step=0.1
        )
        
        llm_prompt = st.text_area(
            "System Prompt",
            value=openai_config['llm'].get('prompt', "You are a helpful assistant answering based on provided context."),
            height=100
        )
        
        # Validation
        if embedding_api_key and not validate_api_key(embedding_api_key, "openai"):
            st.error("Invalid OpenAI Embedding API Key format")
        
        if llm_api_key and not validate_api_key(llm_api_key, "openai"):
            st.error("Invalid OpenAI LLM API Key format")
        
        # Return updated configuration
        return {
            'embedding': {
                'api_base': embedding_api_base,
                'api_key': embedding_api_key,
                'model': embedding_model,
                'dimensions': embedding_dimensions
            },
            'llm': {
                'api_base': llm_api_base,
                'api_key': llm_api_key,
                'model': llm_model,
                'max_tokens': llm_max_tokens,
                'temperature': llm_temperature,
                'prompt': llm_prompt
            }
        }