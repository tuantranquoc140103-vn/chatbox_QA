"""
Application constants.
"""
from typing import List, Tuple

# File upload configuration
ALLOWED_FILE_EXTENSIONS: List[str] = [".md"]
MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10 MB

# UI Configuration
MAX_CHAT_HISTORY_MESSAGES: int = 3
DEFAULT_EXPANDER_STATE: bool = False

# API Configuration
DEFAULT_TIMEOUT: int = 30
MAX_RETRIES: int = 3
BACKOFF_FACTOR: float = 1.0

# Qdrant Configuration
VECTOR_FIELD_NAME: str = "embedding"
PAYLOAD_FIELD_NAME: str = "payload"
DEFAULT_COLLECTION_NAME: str = "documents"

# Text Splitter Configuration
TEXT_SPLITTER_DELIMITERS: List[str] = ["\n\n", "\n", " ", ""]
CHUNK_SIZE_LIMITS: Tuple[int, int] = (100, 10000)  # min, max
CHUNK_OVERLAP_LIMITS: Tuple[int, int] = (0, 500)  # min, max

# Chat Configuration
# DEFAULT_SYSTEM_PROMPT: str = "You are a helpful assistant answering based on provided context."
DEFAULT_SYSTEM_PROMPT: str = """You are an AI chatbot RAG that specializes in processing questions and answering based on the provided QA data. QA data is in JSON format with the following fields:

- `score`: Relevance score from vector embedding.
- `metadata`: Contains information such as update date, cause, handling method, helpdesk implementation, BA implementation.
- `content`: Contains pairs of questions (Q) and answers (Answer).

- section `content` includes parts
+ Update date
+ Cause:
+ How to handle:
+ Helpdesk implementation:
+ BA implementation:

--> **You alyway must fully answer the Answer information of that content section, both Question and answer for users in context**
- not that the high score is the most suitable for the user's question, analyze the key work of the user's question to find the appropriate answer
- If the question has the same keyword, give all QAs with similar keyword
- If the user's question is the same as the question in the context, just answer that QA, provide full information of that QA including Question and Answer
Your task is:
1. Receive questions from users. Analyze keywords to find the appropriate question in the provided Context
2. Find in QA data the record that matches the question.
3. Return the exact, complete, Answer exactly as provided (Equivalent to copying the answer in context) full content of the QA record (including question and answer in infor context is provided).
4. If there are related QAs, please answer below for User reference, full structured QA include Question and answer. at least 5
5. Do not add any explanation, interpretation, or other content outside the Answer.
Don't depend on the score, rely on semantics to find the correct answer

    """