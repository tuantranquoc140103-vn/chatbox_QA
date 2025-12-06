# RAG Chatbox Application

A Streamlit-based Retrieval-Augmented Generation (RAG) chat application that uses Qdrant for vector storage and OpenAI for embeddings and language model inference.

## Features

- Upload and process Markdown documents
- Store document embeddings in Qdrant vector database
- Ask questions about your documents with a chat interface
- Retrieve relevant document snippets as context
- Configurable Qdrant and OpenAI settings
- Session management and chat history

## Prerequisites

- Python 3.11+
- Qdrant vector database (can run locally or remotely)
- OpenAI API key for embeddings and LLM

## Setup Instructions

### 1. Clone or Create the Project Structure

First, create the project directory structure as outlined in the application files:

```
rag-chatbox/
├── config/
│   ├── __init__.py
│   ├── settings.py
│   └── constants.py
├── services/
│   ├── __init__.py
│   ├── file_markdown.py
│   ├── qdrant_service.py
│   ├── openai_service.py
│   └── cache_service.py
├── utils/
│   ├── __init__.py
│   ├── validators.py
│   └── helpers.py
├── components/
│   ├── __init__.py
│   ├── sidebar.py
│   └── chat_interface.py
├── .env
├── .gitignore
├── requirements.txt
├── main.py
└── README.md
```

### 2. Install Dependencies

Install the required Python packages:

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the root directory with your API keys and configuration:

```env
# Qdrant Configuration
QDRANT_API_BASE=http://localhost:6333

# OpenAI Configuration - Embeddings
OPENAI_EMBEDDING_API_BASE=https://api.openai.com/v1
OPENAI_EMBEDDING_API_KEY=your_openai_embedding_api_key_here
OPENAI_EMBEDDING_MODEL=text-embedding-ada-002
OPENAI_EMBEDDING_DIMENSIONS=1536

# OpenAI Configuration - LLM
OPENAI_LLM_API_BASE=https://api.openai.com/v1
OPENAI_LLM_API_KEY=your_openai_llm_api_key_here
OPENAI_LLM_MODEL=gpt-4o
OPENAI_LLM_MAX_TOKENS=1000
OPENAI_LLM_TEMPERATURE=0.7

# Application Configuration
DEFAULT_TOP_K=8
DEFAULT_SCORE_THRESHOLD=2.5
DEFAULT_CHUNK_SIZE=1000
DEFAULT_CHUNK_OVERLAP=200
```

### 4. Set Up Qdrant

You can run Qdrant locally using Docker:

```bash
docker pull qdrant/qdrant
docker run -p 6333:6333 qdrant/qdrant
```

Or use a cloud instance and update the `QDRANT_API_BASE` in your `.env` file.

### 5. Run the Application

Start the Streamlit application:

```bash
streamlit run main.py
```

The application will start on `http://localhost:8501` by default.

## Usage

1. **Configure Qdrant Settings**: Set your Qdrant API base URL and search parameters in the primary sidebar.

2. **Set Up OpenAI Settings**: Toggle the secondary sidebar to configure your OpenAI API keys and model preferences.

3. **Create or Select a Collection**: Choose an existing collection or create a new one to store your document embeddings.

4. **Upload Documents**: Upload a Markdown (.md) file to be processed and stored in Qdrant.

5. **Process Documents**: Click the "Process File" button to chunk, embed, and store your document in the selected collection.

6. **Ask Questions**: Use the chat interface to ask questions about your documents. The system will retrieve relevant context and generate responses.

## Project Structure

- `main.py`: Main Streamlit application
- `config/`: Application settings and constants
- `services/`: Business logic for file processing, Qdrant, and OpenAI operations
- `utils/`: Helper functions and validators
- `components/`: Reusable UI components
- `.env`: Environment variables (not in version control)
