# ============================================================================
# Dockerfile — RouteJudge backend (FastAPI serving image)
# ============================================================================
# Does NOT bundle Ollama or the fine-tuned classifier weights — those are
# multi-GB and live outside this image. The container talks to an Ollama
# instance reachable at $OLLAMA_HOST (see docker-compose.yml, which points
# it at the host's Ollama by default).

FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .
# CPU-only torch first: sentence-transformers pulls torch in transitively,
# and the default PyPI wheel drags in the full CUDA toolkit (~8GB of image)
# even on a machine with no GPU to use it. Installing the CPU wheel first
# satisfies that dependency before pip gets a chance to pick the CUDA one.
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download the RAG embedding model at build time (not on first request)
# so a cold container start doesn't depend on network access to Hugging Face.
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

COPY backend/ backend/

ENV PYTHONUNBUFFERED=1
# Lets `backend` be imported regardless of the container's working directory
# — docker-compose.yml runs this image with working_dir set to a mounted
# volume (not /app), so the DB file (Config.DATABASE_PATH's relative
# default) lands on persistent storage instead of the container's writable
# layer.
ENV PYTHONPATH=/app

# Deliberately not setting DATABASE_PATH here: backend/repositories and
# core/rag.py's RAGSystem each resolve their own "leaderboard.db" default
# relative to the process's cwd — overriding one but not the other would
# split routing data and RAG data into two different files. Leaving both on
# their shared relative default keeps them pointed at the same file
# regardless of what that cwd is (see docker-compose.yml's working_dir).

EXPOSE 8000

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
