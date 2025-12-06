from dataclasses import dataclass

from typing import Any, Dict
from typing import List, Optional
from enums.chatBox import MessageRole
from models.chat import ChatMessage, ConversationHistory
from models.context import ContextItem, ContextMetadata, StructuredContext
from models.search import SearchResult
from config.constants import DEFAULT_SYSTEM_PROMPT, MAX_CHAT_HISTORY_MESSAGES
from config.settings import settings
from services.openai_service import OpenAIService
from services.qdrant_service import QdrantService

@dataclass
class RAGConfig:
    """RAG system configuration."""
    history_limit: int = MAX_CHAT_HISTORY_MESSAGES
    top_k: int = settings.DEFAULT_TOP_K
    score_threshold: float = settings.DEFAULT_SCORE_THRESHOLD
    collection_name: str = None


@dataclass
class PromptTemplate:
    """Prompt template for RAG."""
    template: str = """ Based on the following context, answer the question below.

{context}

Please answer the user's question using ONLY the information provided above. If the information is not sufficient, say so clearly.

User Question: {question}"""
    
    def format(self, context: str, question: str) -> str:
        """Format prompt with context and question."""
        return self.template.format(context=context, question=question)


# ============================================================================
# CONTEXT BUILDER
# ============================================================================

class ContextBuilder:
    """Builder for structured context."""
    
    @staticmethod
    def build_from_search_results(search_results: List[SearchResult]) -> StructuredContext:
        """
        Build structured context from search results.
        
        Args:
            search_results: List of search results
        
        Returns:
            StructuredContext object
        """
        context_items = []
        
        for i, result in enumerate(search_results):
            metadata = ContextMetadata(
                source=result.metadata.get('source', 'unknown'),
                chunk_index=result.metadata.get('chunk_index', 'N/A'),
                relevance_score=result.score
            )
            
            context_item = ContextItem(
                id=f"context_{i+1}",
                content=result.text,
                metadata=metadata
            )
            
            context_items.append(context_item)
        
        return StructuredContext(contexts=context_items)




class SearchService:
    """Service for performing searches."""
    
    def __init__(self, openai_service: OpenAIService, qdrant_service: QdrantService):
        """
        Initialize search service.
        
        Args:
            openai_service: OpenAI service instance
            qdrant_service: Qdrant service instance
        """
        self.openai_service = openai_service
        self.qdrant_service = qdrant_service
    
    async def search(
        self,
        query: str,
        config: RAGConfig
    ) -> List[SearchResult]:
        """
        Perform semantic search.
        
        Args:
            query: Search query
            config: RAG configuration
        
        Returns:
            List of search results
        """
        # Create embedding
        query_embedding = self.openai_service.create_embedding(query)
        if(not config.collection_name):
            raise ValueError("Collection name must be specified in RAGConfig")
        # Search in Qdrant
        raw_results = await self.qdrant_service.search_embeddings(
            collection_name=config.collection_name,
            query_embedding=query_embedding,
            top_k=config.top_k,
            score_threshold=config.score_threshold
        )
        
        # Convert to SearchResult objects
        return [SearchResult.from_qdrant_result(r) for r in raw_results]


# ============================================================================
# RESPONSE GENERATOR
# ============================================================================

class ResponseGenerator:
    """Service for generating AI responses."""
    
    def __init__(self, openai_service: OpenAIService, prompt_template: Optional[PromptTemplate] = None):
        """
        Initialize response generator.
        
        Args:
            openai_service: OpenAI service instance
            prompt_template: Custom prompt template
        """
        self.openai_service = openai_service
        self.prompt_template = prompt_template or PromptTemplate()
    
    def generate(
        self,
        user_question: str,
        context: StructuredContext,
        history: ConversationHistory,
        system_prompt: str
    ) -> str:
        """
        Generate response using context and history.
        
        Args:
            user_question: User's question
            context: Structured context
            history: Conversation history
            system_prompt: System prompt
        
        Returns:
            Generated response
        """
        # Build prompt with context
        context_json = context.to_json()
        full_prompt = self.prompt_template.format(
            context=context_json,
            question=user_question
        )
        
        # Get recent history in API format
        history_messages = history.to_api_format(exclude_last=True)
        
        # Prepare API messages
        api_messages = history_messages + [
            {"role": "user", "content": full_prompt}
        ]
        
        # Generate response
        response = self.openai_service.generate_response(
            messages=api_messages,
            system_prompt=system_prompt
        )
        
        return response



# ============================================================================
# UI MANAGER
# ============================================================================

class UIManager:
    """Manager for Streamlit UI operations."""
    
    @staticmethod
    def display_citations(search_results: List[SearchResult], container):
        """
        Display search citations in UI.
        
        Args:
            search_results: List of search results
            container: Streamlit container
        """
        import streamlit as st
        
        with container.container():
            with st.expander("📚 Citations from Knowledge Base", expanded=False):
                citation_display = st.container(height=300)
                with citation_display:
                    for i, result in enumerate(search_results):
                        st.markdown(f"**Source {i+1}** (Score: {result.score:.3f})")
                        st.markdown(f"Source File: {result.metadata.get('source', 'Unknown')}")
                        st.markdown(f"> {result.text}")
                        st.markdown("---")
    
    @staticmethod
    def display_user_message(content: str, container):
        """Display user message."""
        import streamlit as st
        with container:
            with st.chat_message("user"):
                st.markdown(content)
    
    @staticmethod
    def create_assistant_placeholders(container):
        """Create placeholders for assistant response."""
        import streamlit as st
        with container:
            with st.chat_message("assistant"):
                return {
                    "search_status": st.empty(),
                    "citations_container": st.empty(),
                    "generation_status": st.empty(),
                    "response_container": st.empty()
                }


# ============================================================================
# CHAT HANDLER
# ============================================================================

class ChatHandler:
    """Main chat handler orchestrating all components."""
    
    def __init__(
        self,
        search_service: SearchService,
        response_generator: ResponseGenerator,
        ui_manager: UIManager,
        config: RAGConfig,
        logger
    ):
        """
        Initialize chat handler.
        
        Args:
            search_service: Search service instance
            response_generator: Response generator instance
            ui_manager: UI manager instance
            config: RAG configuration
            logger: Logger instance
        """
        self.search_service = search_service
        self.response_generator = response_generator
        self.ui_manager = ui_manager
        self.config = config
        self.logger = logger
    
    async def handle_user_input(
        self,
        user_input: str,
        history: ConversationHistory,
        chat_container,
        system_prompt: str
    ) -> None:
        """
        Handle user input and generate response.
        
        Args:
            user_input: User's message
            history: Conversation history
            chat_container: Streamlit chat container
            system_prompt: System prompt for AI
        """
        if not user_input:
            return
        
        # Add user message to history
        user_message = ChatMessage(
            role=MessageRole.USER,
            content=user_input
        )
        history.add_message(user_message)
        
        # Display user message
        self.ui_manager.display_user_message(user_input, chat_container)
        
        # Create assistant placeholders
        placeholders = self.ui_manager.create_assistant_placeholders(chat_container)
        
        try:
            # ===== STEP 1: SEARCH =====
            placeholders["search_status"].markdown("🔍 Đang tìm kiếm trong knowledge base...")
            
            search_results = await self.search_service.search(user_input, self.config)
            placeholders["search_status"].empty()
            
            if not search_results:
                self._handle_no_results(placeholders, history)
                return
            
            # ===== STEP 2: DISPLAY CITATIONS =====
            self.ui_manager.display_citations(search_results, placeholders["citations_container"])
            
            # ===== STEP 3: GENERATE RESPONSE =====
            await self._generate_and_display_response(
                user_input=user_input,
                search_results=search_results,
                history=history,
                system_prompt=system_prompt,
                placeholders=placeholders
            )
            
        except Exception as e:
            self._handle_error(e, placeholders, history, "search")
    
    async def _generate_and_display_response(
        self,
        user_input: str,
        search_results: List[SearchResult],
        history: ConversationHistory,
        system_prompt: str,
        placeholders: Dict
    ) -> None:
        """Generate and display AI response."""
        placeholders["generation_status"].markdown("🤖 Đang tạo câu trả lời...")
        
        try:
            # Build context
            context = ContextBuilder.build_from_search_results(search_results)
            
            # Generate response
            response = self.response_generator.generate(
                user_question=user_input,
                context=context,
                history=history,
                system_prompt=system_prompt
            )
            
            placeholders["generation_status"].empty()
            placeholders["response_container"].markdown(response)
            
            # Save to history
            assistant_message = ChatMessage(
                role=MessageRole.ASSISTANT,
                content=response,
                citations=search_results
            )
            history.add_message(assistant_message)
            
        except Exception as e:
            self._handle_error(e, placeholders, history, "generation", search_results)
    
    def _handle_no_results(self, placeholders: Dict, history: ConversationHistory) -> None:
        """Handle case when no search results found."""
        message = "Không tìm thấy thông tin liên quan trong knowledge base."
        placeholders["response_container"].markdown(f"❌ {message}")
        
        assistant_message = ChatMessage(
            role=MessageRole.ASSISTANT,
            content=message,
            citations=[]
        )
        # history.add_message(assistant_message)
    
    def _handle_error(
        self,
        error: Exception,
        placeholders: Dict,
        history: ConversationHistory,
        phase: str,
        search_results: Optional[List[SearchResult]] = None
    ) -> None:
        """Handle errors during processing."""
        error_message = f"Xin lỗi, đã xảy ra lỗi khi {phase}: {str(error)}"
        
        placeholders["search_status"].empty()
        if "generation_status" in placeholders:
            placeholders["generation_status"].empty()
        
        placeholders["response_container"].error(f"❌ {error_message}")
        self.logger.error(f"Error during {phase}: {str(error)}")
        
        assistant_message = ChatMessage(
            role=MessageRole.ASSISTANT,
            content=error_message,
            citations=search_results or []
        )
        # history.add_message(assistant_message)



