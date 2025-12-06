"""
Service for interacting with OpenAI API for embeddings and LLM operations.
"""
from typing import List, Dict, Any, Optional
import openai
from config.settings import settings
from tenacity import retry, stop_after_attempt, wait_exponential
import logging

logger = logging.getLogger(__name__)

class OpenAIService:
    """Service class for handling OpenAI API operations."""
    
    def __init__(
        self, 
        embedding_api_key: str = None, 
        embedding_api_base: str = None,
        llm_api_key: str = None,
        llm_api_base: str = None
    ):
        """
        Initialize the OpenAI service.
        
        Args:
            embedding_api_key: OpenAI API key for embeddings (default from settings)
            embedding_api_base: OpenAI API base for embeddings (default from settings)
            llm_api_key: OpenAI API key for LLM (default from settings)
            llm_api_base: OpenAI API base for LLM (default from settings)
        """
        # Set up embedding client
        self.embedding_api_key = embedding_api_key or settings.OPENAI_EMBEDDING_API_KEY
        self.embedding_api_base = embedding_api_base or settings.OPENAI_EMBEDDING_API_BASE
        
        self.embedding_client = openai.OpenAI(
            api_key=self.embedding_api_key,
            base_url=self.embedding_api_base
        )
        
        # Set up LLM client
        self.llm_api_key = llm_api_key or settings.OPENAI_LLM_API_KEY
        self.llm_api_base = llm_api_base or settings.OPENAI_LLM_API_BASE
        
        self.llm_client = openai.OpenAI(
            api_key=self.llm_api_key,
            base_url=self.llm_api_base
        )
        
        self.embedding_model = settings.OPENAI_EMBEDDING_MODEL
        self.llm_model = settings.OPENAI_LLM_MODEL
        self.llm_max_tokens = settings.OPENAI_LLM_MAX_TOKENS
        self.llm_temperature = settings.OPENAI_LLM_TEMPERATURE
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def create_embedding(self, text: str) -> List[float]:
        """
        Create an embedding for a single text.
        
        Args:
            text: Input text to embed
            
        Returns:
            Embedding vector as a list of floats
        """
        try:
            response = self.embedding_client.embeddings.create(
                input=text,
                model=self.embedding_model
            )
            
            embedding = response.data[0].embedding
            logger.info(f"Created embedding for text of length {len(text)}")
            return embedding
        except Exception as e:
            logger.error(f"Error creating embedding: {str(e)}")
            raise
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def create_embeddings(self, texts: List[str], batch_size: int = 100) -> List[List[float]]:
        """
        Create embeddings for a list of texts in batches.
        
        Args:
            texts: List of input texts to embed
            batch_size: Number of texts to process in each batch
            
        Returns:
            List of embedding vectors
        """
        all_embeddings = []
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            
            try:
                response = self.embedding_client.embeddings.create(
                    input=batch,
                    model=self.embedding_model
                )
                
                batch_embeddings = [data.embedding for data in response.data]
                all_embeddings.extend(batch_embeddings)
                
                logger.info(f"Created embeddings for batch {i//batch_size + 1}/{(len(texts)-1)//batch_size + 1}")
            except Exception as e:
                logger.error(f"Error creating embeddings for batch {i//batch_size + 1}: {str(e)}")
                raise
        
        logger.info(f"Created embeddings for {len(texts)} texts")
        return all_embeddings
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def generate_response(
        self, 
        messages: List[Dict[str, str]], 
        system_prompt: Optional[str] = None
    ) -> str:
        """
        Generate a response using the LLM.
        
        Args:
            messages: List of messages in the conversation history
            system_prompt: Optional system prompt to prepend
            
        Returns:
            Generated response as a string
        """
        try:
            # Prepare the messages with system prompt if provided
            formatted_messages = []
            
            if system_prompt:
                formatted_messages.append({"role": "system", "content": system_prompt})
            
            formatted_messages.extend(messages)
            # logger.info(f"Messages for LLM: {formatted_messages}")
            self.llm_client.base_url = self.llm_api_base
            response = self.llm_client.chat.completions.create(
                model=self.llm_model,
                messages=formatted_messages,
                max_tokens=self.llm_max_tokens,
                temperature=self.llm_temperature
            )
            
            generated_text = response.choices[0].message.content
            logger.info(f"Generated response of length {len(generated_text) if generated_text else 0}")
            return generated_text
        except Exception as e:
            logger.error(f"Error generating response: {str(e)}")
            raise

# Create a singleton instance
openai_service = OpenAIService()