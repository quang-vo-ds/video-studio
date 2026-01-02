# Video Studio

A video processing and chatbot system that enables semantic search and Q&A over video content using AI.

## Features

- **Video Ingestion**: Automatically process videos into searchable chunks
- **Speech-to-Text**: Transcribe audio using Whisper
- **Object Detection**: Detect objects and text (OCR) in video frames
- **Semantic Search**: Find relevant video segments using text or image queries
- **AI Chat**: Ask questions about video content with multimodal LLM (Gemini)

---

## Architecture

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
                            VIDEO INGESTION PIPELINE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    ┌─────────┐      ┌────────────────┐      ┌─────────────────────────────────┐
    │  Video  │─────▶│ Stream Handler │─────▶│         For Each Chunk          │
    │  File   │      │  (Chunking)    │      │   ┌─────────┐                   │
    └─────────┘      └────────────────┘      │   │  Demux  │                   │
                                             │   └────┬────┘                   │
                                             │   ┌────┴────┐                   │
                                             │   ▼         ▼                   │
                                             │ Audio    Frames                 │
                                             │   │         │                   │
                                             │   ▼         ▼                   │
                                             │┌───────────┐┌─────────────────┐ │
                                             ││Transcriber││Keyframe Extractor││
                                             │└─────┬─────┘└────────┬────────┘ │
                                             │      │               ▼          │
                                             │      │    ┌──────────────────┐  │
                                             │      │    │Object Detection  │  │
                                             │      │    │+ OCR             │  │
                                             │      │    └────────┬─────────┘  │
                                             │      └──────┬──────┘            │
                                             └─────────────┼───────────────────┘
                                                           ▼
                                                   ┌───────────────┐
                                                   │   Embedder    │
                                                   │(Text + Image) │
                                                   └───────┬───────┘
                                                           │
                              ┌─────────────────────┬──────┴──────┐
                              ▼                     ▼             ▼
                       ┌────────────┐       ┌────────────┐  ┌──────────┐
                       │Vector Store│       │  Keyframes │  │ChunkInfo │
                       │  (Qdrant)  │       │  (MinIO)   │  │(Metadata)│
                       └────────────┘       └────────────┘  └──────────┘


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
                              QUERY PIPELINE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  ┌───────────┐     ┌────────────────────────────────────────────────────┐
  │   User    │     │           LangGraph Insights Agent                 │
  │  Query    │────▶│                                                    │
  └───────────┘     │  ┌─────────┐    ┌─────────┐    ┌────────────────┐  │
                    │  │  Agent  │───▶│  Tools  │───▶│    Generate    │  │
                    │  │  Node   │    │  Node   │    │      Node      │  │
                    │  └─────────┘    └────┬────┘    └───────┬────────┘  │
                    │                      │                 │           │
                    │         ┌────────────┴────────┐        │           │
                    │         ▼                     │        │           │
                    │  ┌─────────────────────────┐  │        │           │
                    │  │   Retrieval Pipeline    │  │        │           │
                    │  │   • Embed query         │  │        │           │
                    │  │   • Vector search       │  │        │           │
                    │  │   • Fetch keyframes     │  │        │           │
                    │  └─────────────────────────┘  │        │           │
                    └──────────────────────────────┼────────┼───────────┘
                                                   │        │
                                                   ▼        ▼
                                      ┌─────────────────────────────┐
                                      │         Gemini LLM          │
                                      │   (Multimodal: Text+Images) │
                                      └──────────────┬──────────────┘
                                                     ▼
                                            ┌────────────────┐
                                            │   Streaming    │
                                            │   Response     │
                                            └────────────────┘
```

---

## Quick Start

### Prerequisites

- Docker & Docker Compose
- NVIDIA GPU (for ML inference models)
- [NVIDIA Triton Inference Server](https://developer.nvidia.com/triton-inference-server) with models deployed
- Google API Key (for Gemini LLM)

### Environment Setup

Create a `.env` file in the project root:

```bash
# Environment
APP_ENV=dev

# Google API Key (for Gemini)
GOOGLE_API_KEY=your_google_api_key

# Triton Inference Server
TRITON_URL=your_triton_server:8000

# Qdrant Vector Database
QDRANT_URL=http://qdrant:6333
```

### Running the System

```bash
# Start all services (frontend, backend, qdrant, minio)
./video_studio.sh

# Stop all services
./video_studio.sh --down

# Stop and remove all data volumes
./video_studio.sh --down --volumes
```

### Services

| Service  | Port      | Description     |
| -------- | --------- | --------------- |
| Frontend | 3000      | Web UI          |
| Backend  | 8080      | REST API        |
| Qdrant   | 6333      | Vector Database |
| MinIO    | 9000/9001 | Object Storage  |

---

## API Reference

Base URL: `http://localhost:8080/api/v1`

### Health Check

```http
GET /health
```

Response:

```json
{ "status": "ok" }
```

---

### File Management

#### Upload Video

```http
POST /files/upload
Content-Type: multipart/form-data
```

| Field     | Type   | Description                                |
| --------- | ------ | ------------------------------------------ |
| `file`    | File   | Video file (.mp4, .avi, .mov, .mkv, .webm) |
| `user_id` | string | User identifier                            |

**Example:**

```bash
curl -X POST "http://localhost:8080/api/v1/files/upload" \
  -F "file=@video.mp4" \
  -F "user_id=user123"
```

**Response:**

```json
{
  "video_id": "abc123def456",
  "video_path": "/data/uploads/user123/abc123def456.mp4",
  "output_dir": "/data/output/user123/abc123def456",
  "message": "Video uploaded successfully"
}
```

#### Stream Video

```http
GET /files/video/{user_id}/{video_id}
```

#### Get Keyframe Image

```http
GET /files/keyframe/{object_path}
```

---

### Video Ingestion

#### Ingest Video

Process a video through the ingestion pipeline (chunk, transcribe, extract features, embed).

```http
POST /ingest
Content-Type: application/json
```

**Request Body:**

```json
{
  "user_id": "user123",
  "video_id": "abc123def456",
  "video_path": "/data/uploads/user123/abc123def456.mp4",
  "output_dir": "/data/output/user123/abc123def456",
  "chunk_length": 30.0,
  "overlap": 5.0,
  "prompts": ["person", "car", "text"]
}
```

| Field          | Type         | Default  | Description                         |
| -------------- | ------------ | -------- | ----------------------------------- |
| `user_id`      | string       | required | User identifier                     |
| `video_id`     | string       | required | Video identifier                    |
| `video_path`   | string       | required | Path to video file                  |
| `output_dir`   | string       | required | Output directory for processing     |
| `chunk_length` | float        | 30.0     | Chunk duration in seconds           |
| `overlap`      | float        | 5.0      | Overlap between chunks in seconds   |
| `prompts`      | list[string] | []       | Custom prompts for object detection |

**Example:**

```bash
curl -X POST "http://localhost:8080/api/v1/ingest" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user123",
    "video_id": "abc123def456",
    "video_path": "/data/uploads/user123/abc123def456.mp4",
    "output_dir": "/data/output/user123/abc123def456"
  }'
```

**Response:**

```json
{
  "video_id": "abc123def456",
  "chunks_count": 12,
  "message": "Ingested 12 chunks successfully"
}
```

---

### Retrieval

#### Search Video Chunks

```http
POST /retrieve
Content-Type: application/json
```

**Request Body:**

```json
{
  "user_id": "user123",
  "video_ids": ["abc123def456"],
  "query": "person walking in the park",
  "limit": 10,
  "score_threshold": 0.1
}
```

| Field             | Type         | Default  | Description                            |
| ----------------- | ------------ | -------- | -------------------------------------- |
| `user_id`         | string       | required | User identifier                        |
| `video_ids`       | list[string] | null     | Filter by specific videos (null = all) |
| `query`           | string       | ""       | Search query (empty = list all)        |
| `limit`           | int          | 10       | Maximum results (1-100)                |
| `score_threshold` | float        | 0.1      | Minimum similarity score               |

**Example:**

```bash
curl -X POST "http://localhost:8080/api/v1/retrieve" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user123",
    "query": "someone speaking about technology"
  }'
```

**Response:**

```json
{
  "results": [
    {
      "chunk_id": "chunk_001",
      "video_id": "abc123def456",
      "start_time": 30.0,
      "end_time": 60.0,
      "score": 0.85,
      "transcripts": [
        "Today we're going to talk about artificial intelligence..."
      ]
    }
  ],
  "total": 1
}
```

#### List User Videos

```http
GET /retrieve/videos?user_id={user_id}
```

**Example:**

```bash
curl "http://localhost:8080/api/v1/retrieve/videos?user_id=user123"
```

**Response:**

```json
{
  "videos": [
    { "video_id": "abc123def456", "chunk_count": 12 },
    { "video_id": "xyz789ghi012", "chunk_count": 8 }
  ],
  "total": 2
}
```

---

### Insights (Chat)

#### Chat with Agent

Ask questions about video content using the AI assistant.

```http
POST /insights
Content-Type: application/json
```

**Request Body:**

```json
{
  "user_id": "user123",
  "video_ids": ["abc123def456"],
  "message": "What is the person doing in the video?",
  "thread_id": "conversation_1",
  "history": []
}
```

| Field       | Type         | Default   | Description                    |
| ----------- | ------------ | --------- | ------------------------------ |
| `user_id`   | string       | required  | User identifier                |
| `video_ids` | list[string] | null      | Filter by specific videos      |
| `message`   | string       | required  | User question                  |
| `thread_id` | string       | "default" | Conversation thread ID         |
| `history`   | list         | []        | Previous conversation messages |

**Example:**

```bash
curl -X POST "http://localhost:8080/api/v1/insights" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user123",
    "message": "What topics are discussed in the video?"
  }'
```

**Response:**

```json
{
  "answer": "Based on the video content, the main topics discussed include...",
  "thread_id": "default"
}
```

#### Stream Chat Response (SSE)

```http
POST /insights/stream
Content-Type: application/json
```

Same request body as `/insights`. Returns Server-Sent Events (SSE) stream.

**Example:**

```bash
curl -X POST "http://localhost:8080/api/v1/insights/stream" \
  -H "Content-Type: application/json" \
  -H "Accept: text/event-stream" \
  -d '{
    "user_id": "user123",
    "message": "Summarize the video content"
  }'
```

**Response (SSE Stream):**

```
data: {"type": "tool_start", "name": "retrieve_video_chunks"}

data: {"type": "tool_end", "name": "retrieve_video_chunks"}

data: {"type": "token", "content": "Based"}

data: {"type": "token", "content": " on"}

data: {"type": "token", "content": " the"}

...

data: [DONE]
```

---

## Complete Workflow Example

```bash
# 1. Upload a video
UPLOAD_RESPONSE=$(curl -s -X POST "http://localhost:8080/api/v1/files/upload" \
  -F "file=@my_video.mp4" \
  -F "user_id=demo_user")

VIDEO_ID=$(echo $UPLOAD_RESPONSE | jq -r '.video_id')
VIDEO_PATH=$(echo $UPLOAD_RESPONSE | jq -r '.video_path')
OUTPUT_DIR=$(echo $UPLOAD_RESPONSE | jq -r '.output_dir')

echo "Uploaded video: $VIDEO_ID"

# 2. Ingest the video (process and index)
curl -X POST "http://localhost:8080/api/v1/ingest" \
  -H "Content-Type: application/json" \
  -d "{
    \"user_id\": \"demo_user\",
    \"video_id\": \"$VIDEO_ID\",
    \"video_path\": \"$VIDEO_PATH\",
    \"output_dir\": \"$OUTPUT_DIR\"
  }"

# 3. Search for specific content
curl -X POST "http://localhost:8080/api/v1/retrieve" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "demo_user",
    "query": "important announcement"
  }'

# 4. Ask questions about the video
curl -X POST "http://localhost:8080/api/v1/insights" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "demo_user",
    "message": "What are the key points discussed in this video?"
  }'
```

---

## Tech Stack

| Component        | Technology                        |
| ---------------- | --------------------------------- |
| Backend          | FastAPI (Python)                  |
| Frontend         | React + TypeScript + Tailwind CSS |
| Vector Database  | Qdrant                            |
| Object Storage   | MinIO                             |
| ML Inference     | NVIDIA Triton                     |
| LLM              | Google Gemini                     |
| Agent Framework  | LangGraph                         |
| Speech-to-Text   | Whisper                           |
| Object Detection | OWL-ViT                           |
| OCR              | PaddleOCR                         |
| Embeddings       | Jina CLIP                         |

---

## License

MIT License
