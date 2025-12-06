"""
Chat interface components for the Streamlit Chatbox RAG application.
"""
import streamlit as st
from typing import List, Dict, Any, Optional
from config.constants import MAX_CHAT_HISTORY_MESSAGES
import logging

logger = logging.getLogger(__name__)

def render_chat_interface(chat_history: Optional[List[Dict[str, str]]] = None) -> str:
    """
    Render the main chat interface.
    
    Args:
        chat_history: List of chat messages [{'role': 'user/assistant', 'content': 'message'}]
        
    Returns:
        User input message or empty string
    """
    if chat_history is None:
        chat_history = st.session_state.get('chat_history', [])
    
    # Display chat history
    for message in chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    # Chat input for user query
    user_input = st.chat_input("Ask a question about the documents...")
    
    return user_input

def display_search_results(results: List[Dict[str, Any]], top_k: int = 5) -> Optional[Dict[str, Any]]:
    """
    Display search results in an expander with click-to-select functionality.
    
    Args:
        results: List of search results with 'text', 'score', 'metadata' keys
        top_k: Number of results to display
        
    Returns:
        Selected result or None
    """
    if not results:
        st.info("No search results found.")
        return None
    
    # Limit results to top_k
    display_results = results[:top_k]
    
    with st.expander(f"🔬 Search Results ({len(display_results)} shown)", expanded=True):
        selected_result = None
        
        for i, result in enumerate(display_results):
            with st.container():
                st.markdown(f"**Score: {result['score']:.3f}**")
                st.markdown(f"**Context:** {result['text'][:200]}...")
                
                # Create a button for each result to select it
                if st.button(f"📋 Select Result {i+1}", key=f"select_result_{i}"):
                    selected_result = result
                    st.session_state['selected_citation'] = result
        
        if 'selected_citation' in st.session_state:
            st.success("✅ Citation selected!")
            st.markdown(f"**Selected Text:** {st.session_state['selected_citation']['text']}")
    
    return selected_result

def update_chat_history(
    chat_history: List[Dict[str, str]], 
    user_message: str, 
    assistant_message: str
) -> List[Dict[str, str]]:
    """
    Update the chat history with new messages, keeping only the last N messages.
    
    Args:
        chat_history: Current chat history
        user_message: User's message
        assistant_message: Assistant's response
        
    Returns:
        Updated chat history
    """
    # Add new messages to history
    chat_history.append({"role": "user", "content": user_message})
    chat_history.append({"role": "assistant", "content": assistant_message})
    
    # Keep only the last N messages
    if len(chat_history) > MAX_CHAT_HISTORY_MESSAGES:
        # Keep the first few messages to maintain context, but trim from the middle
        # Preserve first 2 and last 6 for example (adjust as needed)
        preserved_count = 2
        remaining_count = MAX_CHAT_HISTORY_MESSAGES - preserved_count
        return chat_history[:preserved_count] + chat_history[-remaining_count:]
    
    return chat_history

def display_loading_message(message: str = "Processing..."):
    """
    Display a loading message during API calls.
    
    Args:
        message: Loading message to display
    """
    with st.spinner(message):
        # This context is used by the calling function to wrap long operations
        pass

def add_chat_message(role: str, content: str):
    """
    Add a message to the chat interface immediately.
    
    Args:
        role: 'user' or 'assistant'
        content: Message content
    """
    with st.chat_message(role):
        st.markdown(content)