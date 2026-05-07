# REVA Real-Time Voice AI

REVA is an end-to-end real-time voice RAG agent. A user speaks to the agent over LiveKit WebRTC, the agent transcribes with Deepgram, retrieves context from uploaded documents stored in MongoDB Atlas Vector Search, generates an answer with Groq, and speaks back with ElevenLabs.

## Architecture Diagram

![REVA Architecture](Architecture.png)

## What It Includes

- React + Vite dark SaaS-style control UI
- FastAPI backend with modular service architecture
- LiveKit WebRTC voice room
- LiveKit agent worker for realtime STT -> RAG -> LLM -> TTS
- Deepgram Nova-3 STT
- Groq `llama-3.1-8b-instant` LLM
- ElevenLabs streaming TTS
- FastEmbed `BAAI/bge-small-en-v1.5` local embeddings
- MongoDB Atlas Vector Search for document chunks
- Document upload, chunking, embeddings, vector storage
- Click-to-select document filtering
- Editable system prompt
- Live transcript and live RAG sources panel
- Docker Compose setup

## Architecture

```text
Browser React UI
  |-- upload documents
  |-- edit prompt
  |-- select documents
  |-- connect to LiveKit room
  |
FastAPI Backend
  |-- API routes
  |-- document ingestion
  |-- prompt store
  |-- selected document store
  |-- text query orchestrator
  |
MongoDB Atlas Vector Search
  |-- documents collection
  |-- chunks collection with embeddings
  |
LiveKit Agent Worker
  |-- Deepgram STT
  |-- RAG retrieval
  |-- Groq LLM
  |-- ElevenLabs TTS
  |-- sends live RAG source chunks to frontend
```

More detail is in [tech_arch.md](tech_arch.md).

## Folder Structure

```text
backend/
  api/routes/              FastAPI route modules
  core/                    config, dependency wiring, logging
  models/                  Pydantic schemas
  services/
    documents/             parsing, chunking, selected document store
    embeddings/            FastEmbed embedding service
    livekit/               token service
    llm/                   Groq LLM service
    orchestration/         text/voice orchestrator
    prompts/               persisted prompt store
    rag/                   ingestion + retrieval service
    stt/                   Deepgram REST STT service
    tts/                   ElevenLabs REST TTS service
    vector_store/          MongoDB Atlas vector store
  workers/                 LiveKit realtime agent

frontend/
  src/App.jsx              main React UI
  src/lib/api.js           API client
  src/styles.css           UI styling

data/                      runtime volume, ignored by Git
```

## Prerequisites

Install:

- Docker Desktop
- MongoDB Atlas cluster with Vector Search enabled
- API keys for Groq, Deepgram, ElevenLabs
- LiveKit Cloud project, or use the local LiveKit container included in Docker Compose

## Environment Setup

Copy the example env file:

```powershell
copy .env.example .env
```

Paste your real values in `.env`.

Minimum required values:

```env
MONGODB_URI=your_mongodb_atlas_uri
GROQ_API_KEY=your_groq_key
DEEPGRAM_API_KEY=your_deepgram_key
ELEVENLABS_API_KEY=your_elevenlabs_key
ELEVENLABS_VOICE_ID=your_voice_id
LIVEKIT_API_KEY=your_livekit_key
LIVEKIT_API_SECRET=your_livekit_secret
```

For local Docker LiveKit, keep:

```env
LIVEKIT_URL=ws://livekit:7880
LIVEKIT_BROWSER_URL=ws://localhost:7880
LIVEKIT_API_KEY=devkey
LIVEKIT_API_SECRET=secret
```

For LiveKit Cloud, use:

```env
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_BROWSER_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=your_cloud_key
LIVEKIT_API_SECRET=your_cloud_secret
```

Do not commit `.env`.

## MongoDB Atlas Vector Index

The app stores vectors in the `chunks` collection. Create the Atlas Vector Search index after setting `.env`:

```powershell
docker compose run --rm backend python -m backend.scripts.create_mongodb_vector_index
```

Index defaults:

```text
Database: reva_kb
Collection: chunks
Index name: vector_index
Vector path: embedding
Dimensions: 384
Similarity: cosine
```

If the index already exists, MongoDB may return an index-exists error. That is fine.

## Run With Docker

Build and start everything:

```powershell
docker compose up --build
```

Open the frontend:

```text
http://localhost:5173
```

Backend health:

```text
http://localhost:8010/health
```

Stop everything:

```powershell
docker compose down
```

## Demo Flow

Use this sequence for the submission video:

1. Open `http://localhost:5173`.
2. Upload a document into the Knowledge Base.
3. Click the uploaded document so it becomes selected.
4. Edit and save the system prompt.
5. Connect to the LiveKit voice room.
6. Enable mic.
7. Ask a question that can only be answered from the uploaded document.
8. Show REVA answering through voice.
9. Show the live RAG sources panel with retrieved chunks.

Good demo questions for `REVA_Internal_Product_Playbook.txt`:

```text
What is the blue lantern escalation rule?
What is the REVA demo discount code?
What is the refund policy?
```

## Key API Endpoints

```text
GET  /health
GET  /documents
POST /upload-doc
GET  /documents/selection
POST /documents/selection
GET  /prompt
POST /update-prompt
POST /query
POST /voice-query
POST /livekit/token
```

## Runtime Data

Runtime files are stored in `data/` and ignored by Git:

```text
data/system_prompt.txt
data/selected_documents.json
data/fastembed_cache/
data/audio/
```

These files are created automatically when the app runs.

## Operational Notes

- The backend health endpoint reports whether MongoDB, Groq, Deepgram, ElevenLabs, and LiveKit are configured.
- Docker Compose includes a backend healthcheck.
- Embeddings are cached in `data/fastembed_cache` to reduce first-query delay after the first successful run.
- The LiveKit agent warms the embedding model before handling a room job.
- The frontend includes echo cancellation and an echo guard to reduce the agent hearing its own voice through laptop speakers.

## Known Tradeoffs

- Browser captions are used as a UI fallback; authoritative realtime STT for the agent is Deepgram inside the LiveKit agent worker.
- Barge-in is reduced while REVA is speaking because the frontend briefly mutes the outgoing mic to avoid self-capture.
- First startup can take longer while Docker pulls images and FastEmbed warms/downloads the embedding model.
- MongoDB Atlas Vector Search index creation can take a little time before queries work.
- For the lowest echo risk during demo, use earphones.

## GitHub Submission Checklist

Before pushing:

```powershell
docker compose config --quiet
docker compose build
```

Make sure:

- `.env` is not committed.
- API keys are not present in committed files.
- `data/` runtime files are not committed.
- README setup works from a fresh clone.
- Demo video shows document upload, prompt save, voice call, RAG answer, and live sources.
