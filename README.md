# 🤖 AI-Powered Hybrid Search Chatbot

A production-ready, domain-specific **RAG (Retrieval-Augmented Generation)** conversational agent. This project integrates **Meilisearch's** advanced hybrid search capabilities (Semantic + Keyword) with state-of-the-art **Large Language Models** via OpenRouter to provide accurate, context-aware responses based on your proprietary content.

---

## 🚀 Key Features

*   **🧠 Advanced Hybrid Search**: Combines the precision of keyword search with the understanding of semantic (vector) search using **Meilisearch**.
*   **🤖 Universal LLM Support**: Built on **OpenRouter**, allowing you to switch between models (GPT-5, Claude 4.5, Gemini 3, etc.) without changing code.
*   **📚 Automated Indexing Pipeline**: Fetches content from external sources (ElasticSearch), intelligently chunks text, generates embeddings, and indexes them for retrieval.
*   **🔐 Secure Authentication**: Full user management system with JWT-based authentication and secure password hashing.
*   **💾 Persistent Memory**: Stores user conversations and message history in **MySQL** for a continuous chat experience.
*   **⚡ Production Ready**: Dockerized architecture, modular codebase, and environment-based configuration.

---

## 🛠️ Tech Stack

*   **Backend**: Python, Flask
*   **Vector Database**: Meilisearch 
*   **Primary Database**: MySQL 8.0
*   **AI/ML**: OpenRouter API (Embeddings + Chat Completion)
*   **Containerization**: Docker & Docker Compose

---

## 🏗️ Architecture

1.  **Ingestion**: Content is fetched from a source (e.g., ElasticSearch CMS), cleaned, and split into semantic chunks using NLTK.
2.  **Embedding**: Chunks are converted into vector embeddings using the `openai/text-embedding-3-small` model via OpenRouter.
3.  **Storage**: Vectors and text are stored in Meilisearch. Standard relational data (users, chats) is stored in MySQL.
4.  **Retrieval**: When a user asks a question, the system performs a hybrid search to find the most relevant context.
5.  **Generation**: The context and the user's query are sent to the LLM to generate a natural, fact-based response.

---

## 📦 Project Structure

```bash
├── app
│   ├── core/         # Configuration and low-level utilities (db, common)
│   ├── models/       # Database models (User, Chat)
│   ├── services/     # Business logic (Auth, Indexer, Search Engine)
│   ├── web/          # Flask web application and API routes
│   └── scripts/      # Standalone maintenance scripts
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

---

## 🔧 Installation & Setup

### 1. Prerequisites
Ensure you have **Docker** and **Docker Compose** installed on your machine.

### 2. Environment Configuration
Create a `.env` file in the root directory. This is critical for security.

```bash
# AI Provider API Key (Required)
OPENROUTER_API_KEY=sk-or-v1-xxxxxxxxxxxxxxxxxxxx

# Content Source (Required for Indexing)
ELASTIC_URL=https://your-cms-endpoint.com/api/search

# Security (Change these in production)
JWT_SECRET_KEY=super_secret_random_string_for_tokens
MYSQL_PASSWORD=secure_db_password
MYSQL_DATABASE=app_chatbot

# Optional: Customize LLM settings in app/core/config.py if needed
```

### 3. Launch with Docker
Build and start the services. This will spin up the Python app, Meilisearch, and MySQL.

```bash
docker-compose up -d --build
```

---

## 🚦 Usage Guide

### 🧱 Step 1: Initialize Database
Before first use, create the necessary tables in MySQL.

```bash
docker-compose exec python-app python -m app.scripts.setup_database
```

### 🧱 Step 2: Index Content
Run the indexer to populate Meilisearch with your data. This script fetches data, embeds it, and sends it to Meilisearch.

```bash
docker-compose exec python-app python -m app.services.indexer
```

### 🚀 Step 3: Run the App
The application should already be running on port `5000`.
*   **Web Interface**: Visit `http://localhost:5000`
*   **API Health Check**: `GET http://localhost:5000/health`

---

## 🔌 API Reference

| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `POST` | `/auth/register` | Create a new user account | No |
| `POST` | `/auth/login` | Login and receive a JWT token | No |
| `POST` | `/search` | Send a query to the chatbot | **Yes** |
| `GET` | `/conversations` | Get user's chat history | **Yes** |
| `GET` | `/meili/stats` | View index statistics | No |


