# REVA Technical Architecture

## Overview

REVA is a real-time voice RAG agent. Users speak to the agent through LiveKit WebRTC. The LiveKit worker transcribes speech with Deepgram, retrieves relevant chunks from MongoDB Atlas Vector Search, generates an answer with Groq, and streams speech back through ElevenLabs.

## Main Components

```text
React Frontend
  -> FastAPI Backend
  -> MongoDB Atlas Vector Search
  -> LiveKit Room
  -> LiveKit Agent Worker
  -> Deepgram STT
  -> Groq LLM
  -> ElevenLabs TTS
```

## Docker Services

```text
reva-frontend
  React + Vite UI
  Port: 5173

reva-backend
  FastAPI API
  Port: 8010 -> 8000

reva-agent
  LiveKit realtime agent worker

reva-livekit
  Local LiveKit development server
```

Shared runtime volume:

```text
./data:/app/data
```

## Knowledge Base Flow

```text
Document Upload
  -> DocumentParser
  -> TextChunker
  -> FastEmbedEmbeddingService
  -> MongoDBVectorStore
  -> MongoDB Atlas chunks collection
```

The embedding model is:

```text
BAAI/bge-small-en-v1.5
```

Vector dimensions:

```text
384
```

MongoDB stores:

```text
documents collection: document metadata
chunks collection: chunk text + embedding vector + metadata
```

## Text Query Flow

```text
React Query Console
  -> POST /query
  -> VoiceOrchestrator.handle_text_query
  -> RAGService.retrieve
  -> MongoDB Atlas Vector Search
  -> GroqLLMService
  -> React answer + source chunks
```

## Live Voice Flow

```text
Browser Mic
  -> LiveKit WebRTC Room
  -> LiveKit Agent Worker
  -> Deepgram STT
  -> RAG retrieval from MongoDB
  -> Groq LLM
  -> ElevenLabs TTS
  -> LiveKit audio back to Browser
```

The LiveKit agent also publishes live RAG source chunks back to the frontend through a LiveKit data message topic:

```text
reva.rag.sources
```

The frontend displays these chunks in the `Sources Used` panel beside the live transcript.

## Document Selection

Uploaded documents can be selected in the UI.

```text
React document click
  -> POST /documents/selection
  -> data/selected_documents.json
  -> RAG retrieval filter
```

If no document is selected, REVA searches all documents. If one or more are selected, REVA searches only those document IDs.

## Prompt Management

```text
React Prompt Editor
  -> POST /update-prompt
  -> data/system_prompt.txt
  -> LiveKit agent reads latest prompt on each user turn
```

## Latency Optimizations

- FastEmbed cache is persisted in `data/fastembed_cache`.
- Backend warms embeddings on startup.
- Agent warms embeddings before joining a job.
- RAG defaults are tuned to `top_k=3` and `numCandidates=40`.
- Groq response length is capped with `GROQ_MAX_TOKENS=220`.
- ElevenLabs uses `eleven_flash_v2_5` for lower latency.

## Echo Handling

The frontend requests:

```text
echoCancellation=true
noiseSuppression=true
autoGainControl=true
```

It also detects agent audio and temporarily mutes the outgoing mic to reduce REVA hearing its own voice through laptop speakers.

## Diagram Arrows

Use these for an architecture diagram:

```text
Upload:
Browser -> FastAPI -> Parser/Chunker -> FastEmbed -> MongoDB Atlas

Text RAG:
Browser -> FastAPI -> MongoDB Atlas -> Groq -> Browser

Voice RAG:
Browser Mic -> LiveKit -> Agent -> Deepgram -> MongoDB Atlas -> Groq -> ElevenLabs -> LiveKit -> Browser Speaker

Prompt:
Browser -> FastAPI -> data/system_prompt.txt -> Agent

Document selection:
Browser -> FastAPI -> data/selected_documents.json -> MongoDB filter

Live sources:
Agent -> LiveKit data message -> Browser Sources Used panel
```

