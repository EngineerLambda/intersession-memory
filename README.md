# Intersession Memory with Semantic Search

## Overview

Welcome to the **Intersession Memory with Semantic Search** project! This repository presents a powerful solution for building intelligent conversational agents that leverage both short-term (in-session) and long-term (intersession) memory. By integrating a traditional chat history database with a vector database for semantic search, the agent can maintain context within a single conversation and retrieve relevant information from past, unrelated sessions.

This project is built using Python, FastAPI for the backend API, Streamlit for the frontend user interface, LangChain for the agent orchestrations, MongoDB for chat history, and Pinecone for vector-based intersession memory.

## Features

- **Dual Memory System**: Combines a conventional chat history for immediate context with a semantic search-enabled intersession memory for retrieving relevant past interactions.
- **Conversational AI Agent**: Leverages Google Gemini (via LangChain) to power the core conversational logic, enhanced with a search tool (Tavily).
- **FastAPI Backend**: Provides a robust and scalable API for managing chat sessions, messages, and agent interactions.
- **Streamlit Frontend**: Offers an intuitive and interactive web interface for users to engage with the agent, create new chats, and manage sessions.
- **Dynamic Session Naming**: Automatically generates descriptive titles for new chat sessions based on the first user message using an LLM.
- **MongoDB for Chat History**: Persists all chat messages and session metadata, ensuring continuity across application restarts.
- **Pinecone for Vector Memory**: Stores semantic embeddings of past messages, enabling efficient retrieval of contextually similar information for intersession memory.
- **Modular Design**: Clearly separated concerns for the API, UI, agent logic, database interactions, and vector store management.

## Architecture

The project follows a client-server architecture:

1.  **Streamlit Frontend (`src/app.py`)**: The user interacts with this web application. It makes API calls to the FastAPI backend for all operations (creating sessions, sending messages, retrieving history, etc.).
2.  **FastAPI Backend (`src/api.py`)**: This serves as the central hub. It processes requests from the Streamlit app, orchestrates interactions with the agent, MongoDB, and Pinecone, and returns responses.
3.  **Conversational Agent (`src/utils/agent.py`)**: This component, powered by LangChain and Google Gemini, takes user input, current chat history, and relevant intersession memory to generate intelligent responses. It can also utilize external tools like Tavily Search.
4.  **MongoDB Database (`src/utils/database.py`)**: Stores all structured chat data, including session details and message history, ensuring short-term memory.
5.  **Pinecone Vector Database (`src/utils/vector_db.py`)**: Stores vector embeddings of messages. When a new message comes in, a semantic search is performed against this database to retrieve contextually similar past interactions, providing the "intersession memory."

```
intersession-memory/
├── .streamlit/                 # Streamlit specific configuration
├── src/
│   ├── __init__.py             # Python package initialization
│   ├── api.py                  # FastAPI backend application
│   ├── app.py                  # Streamlit frontend application
│   └── utils/                  # Utility functions and modules
│       ├── __init__.py
│       ├── agent.py            # LangChain agent setup, LLM, tools, and title generation
│       ├── database.py         # MongoDB operations for chat sessions and messages
│       ├── schema.py           # Pydantic models for data structures
│       └── vector_db.py        # Pinecone vector database interactions for intersession memory
├── .gitignore                  # Git ignore rules
├── pyproject.toml              # Project configuration (uv)
├── requirements.txt            # Python dependencies
└── README.md                   
```

## Installation

To set up and run this project, follow these steps:

1.  **Clone the Repository**:

    ```bash
    git clone https://github.com/EngineerLambda/intersession-memory.git
    cd intersession-memory
    ```

2.  **Set Up Environment Variables**:
    Create a `.env` file in the root directory of the project and add the following:

    ```
    GOOGLE_API_KEY="YOUR_GOOGLE_GEMINI_API_KEY"
    PINECONE_API_KEY="YOUR_PINECONE_API_KEY"
    DATABASE_URI="YOUR_MONGODB_CONNECTION_STRING"
    BASE_URL="http://localhost:8000" # Or the deployed URL of your FastAPI backend
    TAVILY_API_KEY="YOUR_TAVILY_API_KEY" # Optional, if you want to enable search
    ```

    - **GOOGLE_API_KEY**: Obtain this from Google AI Studio.
    - **PINECONE_API_KEY**: Get this from your Pinecone dashboard.
    - **DATABASE_URI**: Your MongoDB connection string (e.g., `mongodb+srv://user:pass@cluster.mongodb.net/?retryWrites=true&w=majority`).
    - **TAVILY_API_KEY**: Obtain this from Tavily if you wish to use the search tool.

3.  **Install Dependencies**:
    with `pip`
    ```bash
    pip install -r requirements.txt
    ```
    or with `uv`
    ```bash
    uv add -r requirements.txt
    ```

4.  **Run the FastAPI Backend**:
    Open a terminal and navigate to the project root. Run the FastAPI application using Uvicorn:

    ```bash
    uvicorn src.api:app --reload
    ```

    The API will be available at `http://localhost:8000`. Wait for api to start before running the frontend

5.  **Run the Streamlit Frontend**:
    Open a _separate_ terminal and navigate to the project root. Run the Streamlit application:

    ```bash
    streamlit run src/app.py
    ```

    The Streamlit app will typically open in your web browser at `http://localhost:8501`.

## Usage

Once both the FastAPI backend and Streamlit frontend are running:

1.  **Start a New Chat**: Click on "Create New Chat" in the sidebar. The system will automatically generate a new session for first time usage.
2.  **Interact with the Agent**: Type your messages in the chat input box. The agent will respond based on current conversation history and relevant insights from intersession memory.
3.  **Dynamic Session Naming**: The first message in a new chat will trigger an LLM to generate a descriptive title for that session, replacing "New Chat" or "Chat Session."
4.  **Switch Sessions**: All your chat sessions will be listed in the sidebar. Click on a session name to load its history and continue the conversation.
5.  **Delete Sessions**: Use the trash can icon next to a session name in the sidebar to delete it permanently.

### Example Interaction Flow:

1.  **User**: "What is the capital of France?"
2.  **(New chat, title changes to "Capital of France")**
3.  **Agent**: "The capital of France is Paris."
4.  **User**: "Tell me about the Eiffel Tower."
5.  **Agent**: "The Eiffel Tower is an iron lattice tower on the Champ de Mars in Paris..."
6.  **(Later, in a new session)**
7.  **User**: "What's that famous landmark in Paris we talked about?"
8.  **(Agent queries Pinecone with "famous landmark in Paris" and retrieves relevant context from the previous session, then responds)**
9.  **Agent**: "You might be thinking of the Eiffel Tower, which we discussed earlier. It's an iconic iron lattice tower located in Paris."

## Project Structure

A detailed breakdown of the project directories and key files:

- **`/intersession-memory`**: The root directory of the project.
- **`src/api.py`**: Defines the FastAPI routes for creating/managing sessions, adding messages, and invoking the LLM agent.
- **`src/app.py`**: The Streamlit application entry point, handling the UI and interaction with the FastAPI backend.
- **`src/utils/agent.py`**: Configures the LangChain agent, including the LLM, prompt templates, tools (like Tavily search), and the logic for generating chat titles.
- **`src/utils/database.py`**: Manages CRUD operations for chat sessions and messages within MongoDB. It also orchestrates the addition of messages to the vector database.
- **`src/utils/schema.py`**: Contains Pydantic models for request and response data, ensuring consistent data structures across the API.
- **`src/utils/vector_db.py`**: Initializes and interacts with the Pinecone vector database for embedding and querying messages to establish intersession memory.

## Contributing

We welcome contributions! If you'd like to contribute, please follow these steps:

1.  Fork the repository.
2.  Create a new branch for your feature or bug fix.
3.  Ensure your code adheres to the existing style and conventions.
4.  Write appropriate tests for your changes.
5.  Submit a pull request with a clear description of your changes.