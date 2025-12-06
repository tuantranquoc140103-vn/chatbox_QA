"""
Streamlit Chatbox RAG Application
This application provides a chat interface that uses Retrieval-Augmented Generation (RAG)
to answer questions based on uploaded documents stored in Qdrant vector database.
"""
import streamlit as st
from typing import List, Dict, Any, Optional
import tempfile
import os
import asyncio
import shutil
from datetime import datetime
from pathlib import Path
from config.settings import settings
from config.constants import DEFAULT_SYSTEM_PROMPT
from models.chat import ConversationHistory
from services.chatBox import ChatHandler, RAGConfig, ResponseGenerator, SearchService, UIManager
from services.file_markdown import chunk_markdown_file
from services.qdrant_service import QdrantService, qdrant_service
from services.openai_service import openai_service
from services.file_excel import process_excel_to_qa, convert_qa_excel_to_markdown
from components.sidebar import render_primary_sidebar, render_secondary_sidebar
from utils.validators import validate_chunk_params
import logging
import shutil
import nest_asyncio

nest_asyncio.apply()

qdrant_service = QdrantService()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize session state
def init_session_state():
    """Initialize session state variables."""
    if 'uploaded_file_name' not in st.session_state: # Thêm dòng này
        st.session_state.uploaded_file_name = None
        
    if 'qdrant_config' not in st.session_state:
        st.session_state.qdrant_config = {
            'api_base': settings.QDRANT_API_BASE,
            'top_k': settings.DEFAULT_TOP_K,
            'score_threshold': settings.DEFAULT_SCORE_THRESHOLD,
            'collection_name': None
        }
    
    if 'openai_config' not in st.session_state:
        st.session_state.openai_config = {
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
        }
    
    # if 'chat_history' not in st.session_state:
    #     st.session_state.chat_history = []
    
    if 'show_secondary_sidebar' not in st.session_state:
        st.session_state.show_secondary_sidebar = False
    
    if 'qdrant_collections' not in st.session_state:
        st.session_state.qdrant_collections = []
    
    if 'new_collection_name' not in st.session_state:
        st.session_state.new_collection_name = None

    # File processing related state
    if 'uploaded_file_content' not in st.session_state:
        st.session_state.uploaded_file_content = None
    
    if 'file_chunks' not in st.session_state:
        st.session_state.file_chunks = []
    
    if 'show_chunk_modal' not in st.session_state:
        st.session_state.show_chunk_modal = False
# --- App --- 

# Initialize session state
init_session_state()

# Set page configuration
st.set_page_config(
    page_title="RAG Chatbox",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# init services with config
search_service = SearchService(openai_service, qdrant_service)
response_generator = ResponseGenerator(openai_service)
ui_manager = UIManager()

# Initialize config
rag_config = RAGConfig(
    top_k=5,
    score_threshold=0.7,
    collection_name=st.session_state.qdrant_config['collection_name']
)

# Initialize chat handler
chat_handler = ChatHandler(
    search_service=search_service,
    response_generator=response_generator,
    ui_manager=ui_manager,
    config=rag_config,
    logger=logger
)

if 'conversation_history' not in st.session_state:
    st.session_state.conversation_history = ConversationHistory(
        messages=[]
    )

# Main title
st.title("💬 AI Chat QA")

# Helper async function to create a collection and refresh the list
async def _create_and_refresh_collection(collection_name: str, vector_size: int):
    """Helper async function to create a collection and refresh the list."""
    success = await qdrant_service.create_collection(
        collection_name=collection_name,
        vector_size=vector_size
    )

    if success:
        st.toast(f"✅ Collection '{collection_name}' created successfully!", icon="✅")
        # Refresh collections list
        current_collections = await qdrant_service.list_collections()
        st.session_state.qdrant_collections = current_collections
        # Set the newly created collection as selected
        st.session_state.qdrant_config['collection_name'] = collection_name
    else:
        st.toast(f"⚠️ Collection '{collection_name}' already exists!", icon="⚠️")
    return success


# Update collections list on every run to ensure it's current
try:
    current_collections = asyncio.run(qdrant_service.list_collections())
    st.session_state.qdrant_collections = current_collections
except Exception as e:
    st.error("Failed to fetch Qdrant collections. Please check connection.")
    logger.error(f"Error fetching collections: {str(e)}")
    st.session_state.qdrant_collections = []  # Ensure it's an empty list on failure


if st.session_state.get('new_collection_name'):
    collection_name = st.session_state.new_collection_name
    st.session_state.new_collection_name = None  # Clear to prevent duplicate creation
    try:
        # Create the collection
        asyncio.run(_create_and_refresh_collection(
            collection_name=collection_name,
            vector_size=st.session_state.openai_config['embedding']['dimensions']
        ))
        
        
        # Clear the flag
        st.session_state.new_collection_name = None
        # st.rerun()
        
    except Exception as e:
        st.toast(f"❌ Error creating collection: {str(e)}", icon="❌")
        logger.error(f"Error creating collection {collection_name}: {str(e)}")
        st.session_state.new_collection_name = None

# --- Sidebar --- 
with st.sidebar:
    primary_sidebar_result = render_primary_sidebar(
        qdrant_config=st.session_state.qdrant_config,
        collections=st.session_state.qdrant_collections
    )
    
    # Update qdrant config
    st.session_state.qdrant_config.update({
        'api_base': primary_sidebar_result['api_base'],
        'top_k': primary_sidebar_result['top_k'],
        'score_threshold': primary_sidebar_result['score_threshold'],
        'collection_name': primary_sidebar_result['collection_name']
    })
    
    # Handle chat settings toggle
    if primary_sidebar_result.get('chat_settings_clicked', False):
        st.session_state.show_secondary_sidebar = not st.session_state.show_secondary_sidebar
        # st.rerun() # Remove st.rerun() here
    
    # Handle file chunking
    if primary_sidebar_result.get('process_clicked', False):
        uploaded_file = primary_sidebar_result.get('uploaded_file')
        chunk_size = primary_sidebar_result.get('chunk_size', 2000)
        chunk_overlap = primary_sidebar_result.get('chunk_overlap', 0)
        delimiter = primary_sidebar_result.get('delimiter', r'\n# Q:')
        st.session_state.uploaded_file_name = uploaded_file.name  # Lưu tên file được tải lên
        if uploaded_file:
            try:
                # Read file content
                file_content = uploaded_file.read().decode('utf-8')
                st.session_state.uploaded_file_content = file_content
                
                # Validate chunk parameters
                if validate_chunk_params(chunk_size, chunk_overlap):
                    # Chunk the file
                    with st.spinner("Đang chia file thành các chunks..."):
                        # Parse delimiter - convert escape sequences
                        parsed_delimiter = delimiter.encode().decode('unicode_escape')
                        
                        chunks = chunk_markdown_file(
                            content=file_content,
                            chunk_size=chunk_size,
                            chunk_overlap=chunk_overlap,
                            qa_format=True,
                            separators=[parsed_delimiter]
                        )
                        st.session_state.file_chunks = chunks
                        st.session_state.show_chunk_modal = True
                        st.success(f"✅ Đã chia file thành {len(chunks)} chunks!")
                        st.rerun()
                else:
                    st.error("Invalid chunk parameters. Please check chunk size and overlap.")
            except Exception as e:
                st.error(f"Error processing file: {str(e)}")
                logger.error(f"Error chunking file: {str(e)}")
    
    # Handle Excel file processing
    if primary_sidebar_result.get('convert_to_md_clicked', False):
        uploaded_file = primary_sidebar_result.get('uploaded_file')
        col_index_question = primary_sidebar_result.get('col_index_question', 1)
        col_index_dropped_str = primary_sidebar_result.get('col_index_dropped', "")
        if col_index_dropped_str.strip() == "":
            col_index_dropped = []
        else:
            col_index_dropped = [int(idx.strip()) for idx in col_index_dropped_str.split(",") if idx.strip().isdigit()]
        
        if uploaded_file:
            try:
                # Create tmp_excel directory if it doesn't exist
                tmp_dir = Path("tmp_excel")
                tmp_dir.mkdir(exist_ok=True)
                
                # Create a timestamped filename to avoid conflicts
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                tmp_excel_path = tmp_dir / f"tmp_{timestamp}_{uploaded_file.name}"
                
                # Save uploaded file to tmp_excel directory
                with open(tmp_excel_path, 'wb') as f:
                    f.write(uploaded_file.getvalue())
                
                st.info(f"💾 Saved temporary file to: {tmp_excel_path}")
                
                # Process Excel to QA format using the temp file
                qa_excel_path = process_excel_to_qa(str(tmp_excel_path), 
                                                    col_index_question,
                                                    col_index_dropped=col_index_dropped)
                
                # Convert QA Excel to Markdown
                md_path = convert_qa_excel_to_markdown(qa_excel_path)
                
                # Create download button for markdown file
                with open(md_path, 'rb') as f:
                    md_content = f.read()
                    st.download_button(
                        label="📥 Download Markdown",
                        data=md_content,
                        file_name=f"QA_{uploaded_file.name.rsplit('.', 1)[0]}.md",
                        mime="text/markdown"
                    )
                
                # Cleanup temp files after processing
                try:
                    if tmp_excel_path.exists():
                        tmp_excel_path.unlink()
                    if Path(qa_excel_path).exists():
                        Path(qa_excel_path).unlink()
                    if Path(md_path).exists():
                        Path(md_path).unlink()
                    st.success("✨ Temporary files cleaned up successfully")
                except Exception as e:
                    st.warning(f"Note: Some temporary files could not be cleaned up: {e}")
                
            except Exception as e:
                st.error(f"Error processing Excel file: {str(e)}")
                logger.error(f"Error processing Excel: {str(e)}")

# --- Chunk Preview Modal ---
if st.session_state.show_chunk_modal and st.session_state.file_chunks:
    with st.expander("📄 Preview Chunks", expanded=True):
        st.write(f"**Total chunks: {len(st.session_state.file_chunks)}**")
        
        # Chunk navigation
        col1, col2, col3 = st.columns([1, 3, 1])
        
        # Initialize chunk index if not exists
        if 'current_chunk_index' not in st.session_state:
            st.session_state.current_chunk_index = 0
        
        with col1:
            if st.button("⬅️ Previous") and st.session_state.current_chunk_index > 0:
                st.session_state.current_chunk_index -= 1
                st.rerun()
        
        with col2:
            st.write(f"**Chunk {st.session_state.current_chunk_index + 1} / {len(st.session_state.file_chunks)}**")
        
        with col3:
            if st.button("Next ➡️") and st.session_state.current_chunk_index < len(st.session_state.file_chunks) - 1:
                st.session_state.current_chunk_index += 1
                st.rerun()
        
        # Display current chunk
        current_chunk = st.session_state.file_chunks[st.session_state.current_chunk_index]
        st.text_area(
            f"Chunk {st.session_state.current_chunk_index + 1} Content:",
            value=current_chunk,
            height=300,
            disabled=True
        )
        
        st.write(f"**Character count:** {len(current_chunk)}")
        
        # Action buttons
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("💾 Save to Qdrant"):
                collection_name = st.session_state.qdrant_config.get('collection_name')
                file_name = st.session_state.uploaded_file_name
                if collection_name:
                    try:
                        with st.spinner("Creating embeddings for chunks..."):
                            # Create embeddings for all chunks in batch
                            embeddings = openai_service.create_embeddings(
                                texts=st.session_state.file_chunks,
                                batch_size=100
                            )
                        
                        with st.spinner("Saving chunks to Qdrant..."):
                            # Prepare metadata for each chunk
                            metadata_list = [
                                {"chunk_index": i, "source": file_name}
                                for i in range(len(st.session_state.file_chunks))
                            ]
                            
                            # Save all embeddings to Qdrant
                            asyncio.run(qdrant_service.add_embeddings(
                                collection_name=collection_name,
                                embeddings=embeddings,
                                texts=st.session_state.file_chunks,
                                metadata_list=metadata_list
                            ))
                            
                            st.success(f"✅ Saved {len(st.session_state.file_chunks)} chunks to collection '{collection_name}'!")
                            st.session_state.show_chunk_modal = False
                            st.session_state.file_chunks = []
                            st.session_state.current_chunk_index = 0
                            st.rerun()
                    except Exception as e:
                        st.error(f"Error saving to Qdrant: {str(e)}")
                        logger.error(f"Error saving chunks: {str(e)}")
                else:
                    st.error("Please select a collection first!")
        
        with col2:
            if st.button("🔄 Re-chunk"):
                st.session_state.show_chunk_modal = False
                st.session_state.file_chunks = []
                st.session_state.current_chunk_index = 0
                st.rerun()
        
        with col3:
            if st.button("❌ Close"):
                st.session_state.show_chunk_modal = False
                st.session_state.current_chunk_index = 0
                st.rerun()

# Define a function to encapsulate chat rendering logic
def _render_main_chat_interface():

    # --- Main Content --- 
    chat_container = st.container(height=600)
    with chat_container:
        conversation_history: ConversationHistory = st.session_state.conversation_history
        for message in conversation_history.messages:
            with st.chat_message(message.role.value):
                if message.citations and len(message.citations) > 0:
                    citations = message.citations
                    with st.expander("📚 Citations", expanded=False):
                        citation_container = st.container(height=300)
                        with citation_container:
                            for i, citation in enumerate(citations):
                                st.markdown(f"**Source {i+1}** (Score: {citation.score:.3f})")
                                st.markdown(f"Source File: {citation.metadata.get('source', 'Unknown')}")
                                st.markdown(f"> {citation.text}")
                                st.markdown("---")
                st.markdown(message.content)
    
    # Chat input và Clear button
    input_col, button_col = st.columns([5, 1])
    
    with input_col:
        user_input = st.chat_input("Hỏi AI về tài liệu:")
        
        
    with button_col:
        if st.button("🗑️ Clear", use_container_width=True, help="Clear chat history"):
            st.session_state.conversation_history = ConversationHistory(
                messages=[]
            )
            st.rerun()
    
    # Chat input processing
    if user_input:
        rag_config.collection_name = st.session_state.qdrant_config['collection_name']
        rag_config.top_k = st.session_state.qdrant_config['top_k']
        rag_config.score_threshold = st.session_state.qdrant_config['score_threshold']
        
        openai_service.llm_temperature = st.session_state.openai_config['llm']['temperature']
        openai_service.llm_max_tokens = st.session_state.openai_config['llm']['max_tokens']
        openai_service.llm_model = st.session_state.openai_config['llm']['model']
        openai_service.llm_api_base = st.session_state.openai_config['llm']['api_base']
        openai_service.llm_api_key = st.session_state.openai_config['llm']['api_key']
        
        asyncio.run( chat_handler.handle_user_input(
            user_input=user_input,
            history=st.session_state.conversation_history,
            chat_container=chat_container,
            system_prompt=st.session_state.openai_config['llm']['prompt']
        ))
 
# --- Main Content Layout ---
if st.session_state.show_secondary_sidebar:
    chat_col, settings_col = st.columns([2, 1]) # Adjust column ratios as needed
    with settings_col:
        with st.expander("⚙️ OpenAI Configuration", expanded=True):
            secondary_sidebar_result = render_secondary_sidebar(st.session_state.openai_config)
            st.session_state.openai_config = secondary_sidebar_result
    
    # Render chat interface inside chat_col
    with chat_col:
        _render_main_chat_interface()
else:
    # Render chat interface full width
    _render_main_chat_interface()