# DocuMind AI

**Multimodal Document Intelligence powered by Retrieval-Augmented Generation (RAG).**

DocuMind AI is a local-first document intelligence application designed to extract, retrieve, and reason over information from documents. It combines a React frontend with a FastAPI backend to provide document ingestion, evidence-based question answering, and visual document exploration.

## Project Overview

DocuMind AI aims to go beyond basic text-based RAG by supporting information from document text, tables, charts, and images.

The application uses a backend-controlled Gemini integration to generate grounded answers from retrieved document evidence. The frontend provides a workspace for uploading documents, asking questions, inspecting evidence, and reviewing analytics.

## Architecture

```text
                  DocuMind AI
                       |
          +------------+------------+
          |                         |
      Frontend                   Backend
       React                    FastAPI
          |                         |
          |      HTTP API           |
          +-------------------------+
                                    |
                    +---------------+---------------+
                    |               |               |
                 SQLite        Retrieval         Gemini API
                              BM25 / Semantic     Generation
                              Hybrid / Reranking
                    |
             Document Evidence
             Text / Tables / Visuals
```

### Technology Stack

**Frontend**
- React 18
- TypeScript
- Vite
- Tailwind CSS
- Zustand
- PDF.js
- KaTeX for mathematical rendering

**Backend**
- Python 3.11
- FastAPI
- SQLite
- PyMuPDF
- pdfplumber
- Pillow
- Sentence Transformers
- ChromaDB
- Google Gemini API

## Key Features

- PDF document ingestion and processing.
- Persistent document, page, chunk, and evidence storage.
- BM25 lexical retrieval.
- Optional semantic retrieval using MiniLM embeddings.
- Hybrid retrieval with Reciprocal Rank Fusion (RRF).
- Cross-Encoder reranking.
- Table extraction and row-oriented retrieval.
- PDF image extraction and visual asset processing.
- Gemini Vision-based image descriptions.
- Combined text and visual evidence retrieval.
- Gemini-grounded answer generation.
- Evidence references and citation validation.
- Abstention when sufficient supporting evidence is unavailable.
- Multi-document retrieval and document isolation.
- Interactive PDF workspace and analytics.

## Repository Structure

```text
DocuMind-AI/
│
├── backend/
│   ├── app/
│   ├── tests/
│   ├── docs/
│   ├── requirements.txt
│   ├── .env.example
│   └── README.md
│
├── frontend/
│   ├── src/
│   ├── package.json
│   ├── package-lock.json
│   ├── .env.example
│   └── README.md
│
└── README.md
```

## Requirements

- Python 3.11
- Node.js and npm
- Gemini API key
- Tesseract OCR for OCR-dependent processing
- Internet connection for installing dependencies and accessing the Gemini API

## Local Installation

### 1. Clone the repository

```powershell
git clone YOUR_GITHUB_REPOSITORY_URL
cd DocuMind-AI
```

### 2. Set up the backend

```powershell
cd backend

py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt

Copy-Item .env.example .env
```

Add your Gemini API key to `backend/.env`:

```env
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
DOCUMIND_ENABLE_EMBEDDINGS=true
DOCUMIND_ENABLE_CHROMA=true
```

Start the backend:

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

Backend health:

`http://127.0.0.1:8001/health`

API documentation:

`http://127.0.0.1:8001/docs`

### 3. Set up the frontend

Open a second terminal:

```powershell
cd frontend

npm install

Copy-Item .env.example .env.local
```

The frontend configuration should be:

```env
VITE_API_BASE_URL=http://127.0.0.1:8001
VITE_USE_MOCK=false
```

Start the frontend:

```powershell
npm run dev
```

Open:

`http://localhost:5173`

## Testing

### Backend tests

From the backend directory:

```powershell
python -m pytest -q
```

### Frontend production build

From the frontend directory:

```powershell
npm run build
```

## Configuration and Security

- The backend and frontend use separate environment configurations.
- Gemini API credentials are stored only in the backend environment.
- API keys and local `.env` files must never be committed.
- `.env.example` files provide configuration templates.
- Uploaded documents, databases, virtual environments, dependency folders, and generated build files are excluded from version control.

## Current Project Status

The project has undergone local integration and functional testing, including:

- Text-based question answering.
- Mathematical reasoning.
- Table extraction and calculations.
- Chart interpretation.
- Visual evidence retrieval.
- Cross-page reasoning.
- Citation validation.
- Contradiction handling and abstention.
- Multi-document isolation.

The backend test suite has passed 13 tests in the validated development environment. The frontend production build has also passed.

These results describe the tested local development configuration; they are not a guarantee of compatibility with every document or deployment environment.

## Project Goals

DocuMind AI is being developed to explore how retrieval, multimodal document understanding, and grounded generation can work together in a practical document intelligence system.

The long-term goal is to make complex documents easier to search, understand, verify, and analyze.

---

**DocuMind AI — From documents to evidence-based intelligence.**