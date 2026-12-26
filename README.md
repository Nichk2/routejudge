# RouteJudge

RouteJudge analyzes a prompt, classifies its difficulty (`EASY` / `MEDIUM` / `HARD`), and is meant to help pick a cost-effective model.

Fine-tuned classifier (LoRA adapter and model card): [routejudge-qwen3-1.7b-v3-lora on Hugging Face](https://huggingface.co/Nihck/routejudge-qwen3-1.7b-v3-lora)

This README is a command cheat sheet. Run everything from the project root unless noted.

---

## One-time setup

```bash
# Activate the project venv
source venv/bin/activate

# Modal auth (browser login) — needed before any `modal` command
modal setup

# Optional: confirm Modal is authenticated
modal profile current
```

Put your OpenAI key in `.env` at the project root (used only for **data labeling**):

```bash
OPENAI_API_KEY=sk-...
```

---

## 1. Generate & split training data

```bash
# Expand seed prompts + label with GPT-4o-mini (~$0.05, several minutes)
cd data
python generate_data.py

# Move labeled file into the dataset folder if generate_data wrote it in data/
# (skip if train_data.jsonl is already under data/dataset/)
# mv train_data.jsonl dataset/

# Quality-check + 90/10 split → train.jsonl, valid.jsonl
cd dataset
python validate_data.py
cd ../..
```

---

## 2. Upload data to Modal (volume)

Training reads `/data/train.jsonl` and `/data/valid.jsonl` on the `routejudge-data` volume.

```bash
# Upload split files into the volume root
modal volume put routejudge-data data/dataset/train.jsonl /train.jsonl
modal volume put routejudge-data data/dataset/valid.jsonl /valid.jsonl

# Confirm
modal volume ls routejudge-data /
```

---

## 3. Train on Modal (uses GPU credits)

```bash
source venv/bin/activate
modal run training/modal_train.py
```

Saves to volume `routejudge-models`:

- `/tinyllama-router/final` — LoRA adapter
- `/tinyllama-router/merged` — merged model for Ollama

**If merged export is wrong for Ollama** (e.g. GGUF `unknown data type: U8`), remerge without full retrain:

```bash
modal run training/modal_train.py::remerge_model
```

(If that entrypoint form fails on your Modal CLI version, call `remerge_model.remote()` from a small local entrypoint — the function already lives in `training/modal_train.py`.)

---

## 4. Download the trained model

```bash
# Adapter (and usually merged) from Modal → local folder
modal volume get routejudge-models /tinyllama-router/merged ./tinyllama-router/merged
modal volume get routejudge-models /tinyllama-router/final ./tinyllama-router/final
```

`Modelfile` expects:

```text
FROM ./tinyllama-router/merged
```

---

## 5. Import into Ollama & run

```bash
# List local models (v2 should appear after create)
ollama list

# Create v2 from Modelfile-v2 (from project root; needs ./tinyllama-router-v2/merged)
ollama create tinyllama-router-v2 -f Modelfile-v2

# One-shot classify
ollama run tinyllama-router-v2 "What is 7 * 8?"
ollama run tinyllama-router-v2 "Write a short poem about the ocean at night"
```

If you see `pulling manifest` / `file does not exist`, the local model is missing or broken — recreate it with `ollama create` above (don’t pull from the Hub; this model is local-only).

Expected answer style: a single label — `EASY`, `MEDIUM`, or `HARD`.

---

## 6. Run the FastAPI backend

From the **project root** (not `backend/`):

```bash
source venv/bin/activate
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Health check: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

Optional: point the classifier at a different Ollama model:

```bash
export CLASSIFIER_MODEL=tinyllama-router-v2
```

---

## 7. Run with Docker (backend + frontend)

Serves the FastAPI backend and the built frontend as containers. Ollama is **not** containerized here — on macOS, Docker Desktop can't pass the GPU/Metal through to containers, so a dockerized Ollama would run classifier inference on CPU only, noticeably slower than the Ollama you already run natively. The backend container reaches your host's Ollama instead.

```bash
# 1. Make sure Ollama is running on the host first
ollama serve   # or just have the Ollama app open
ollama list    # confirm tinyllama-router-v2 is there

# 2. Build and start backend + frontend
docker compose up --build

# Backend:  http://localhost:8000  (docs at /docs)
# Frontend: http://localhost:3000
```

The backend container bind-mounts your local `leaderboard.db` (same file `uvicorn` uses when run locally) — query history and RAG data are shared between the Docker and local-dev workflows, not duplicated into a separate database.

**Ports**: backend on 8000, frontend on 3000. If either is already taken by something else on your machine, change the left side of the `ports:` mapping in `docker-compose.yml` (e.g. `"3001:80"`).

### Build / stop / down lifecycle

| Goal | Command |
|---|---|
| First run, or after changing code/Dockerfiles | `docker compose up --build` |
| Same, but detached (frees your terminal) | `docker compose up --build -d`, then `docker compose logs -f` |
| Build images without starting containers | `docker compose build` |
| Pause without destroying anything | `Ctrl+C` (foreground) or `docker compose stop` (detached) |
| Resume a stopped stack (fast — no rebuild) | `docker compose start` |
| Stop and remove containers | `docker compose down` |
| Remove the built images too (frees disk) | `docker rmi routejudge-backend routejudge-frontend` |

`up --build` without `--build` reuses whatever image was last built, even if the code has since changed — always pass `--build` after editing anything under `backend/` or `frontend/`. `down` never touches `leaderboard.db` (it's bind-mounted from the repo, not a Docker-managed volume) or the built images — that's what `docker rmi` is for.

**Running Ollama in Docker too** (e.g. for a Linux/GPU deployment): add an `ollama/ollama` service to `docker-compose.yml` with a volume for its models and `--gpus all` (NVIDIA runtime required), then point the backend's `OLLAMA_HOST` at that service name instead of `host.docker.internal`.

---

## Quick reference

| Goal | Command |
|------|---------|
| Activate venv | `source venv/bin/activate` |
| Generate labeled data | `cd data && python generate_data.py` |
| Split train/valid | `cd data/dataset && python validate_data.py` |
| Upload data to Modal | `modal volume put routejudge-data data/dataset/train.jsonl /train.jsonl` (and same for `valid.jsonl`) |
| Train | `modal run training/modal_train.py` |
| Download merged model | `modal volume get routejudge-models /tinyllama-router/merged ./tinyllama-router/merged` |
| Register classifier in Ollama | `ollama create tinyllama-router-v2 -f Modelfile-v2` |
| Run classifier | `ollama run tinyllama-router-v2 "your query"` |
| Start API | `uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000` |
| Run everything in Docker | `docker compose up --build` (needs Ollama running on the host) |

**Note:** Modal A100 training uses your Modal credits/balance. Failed runs that still build images or start GPUs still incur usage.
