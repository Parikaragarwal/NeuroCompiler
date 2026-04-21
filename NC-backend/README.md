# 🚀 AI Compiler Optimization Backend

A REST API service for an AI-powered compiler optimization platform built with **FastAPI** and **CompilerGym / LLVM**.

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Installation](#installation)
4. [Run Server](#run-server)
5. [API Routes](#api-routes)
6. [Example Requests & Responses](#example-requests--responses)
7. [How Sessions Work](#how-sessions-work)
8. [How the Model Works](#how-the-model-works)
9. [Replacing the Fake Model](#replacing-the-fake-model-with-a-real-model)
10. [Future Improvements](#future-improvements)
11. [Troubleshooting CompilerGym](#troubleshooting-compilergym-setup)

---

## Overview

This backend exposes REST APIs that let a frontend:

- **Start a user session** with an isolated compiler environment
- **Load benchmarks** (e.g. `cbench-v1/qsort`) or user code
- **Apply LLVM optimization passes** manually one-by-one
- **Auto-optimize** using an AI model (placeholder, swappable)
- **View current state** (IR code, instruction count, pass history)
- **Compare before/after** instruction counts
- **Reset or delete** sessions

All responses are JSON. No HTML is ever returned.

---

## Architecture

```
Frontend (React / Web UI)
        │
        │  HTTP Request (JSON)
        ▼
┌──────────────────────────┐
│     FastAPI Backend       │
│  ┌────────┐ ┌──────────┐ │
│  │ Routes │→│ Services │ │
│  └────────┘ └──────────┘ │
│        │          │       │
│        ▼          ▼       │
│   Session     Compiler    │
│   Manager     Service     │
│        │          │       │
│        ▼          ▼       │
│   In-Memory   CompilerGym │
│   Dict Store  / LLVM Env  │
│                           │
│   Model Service ←─────────│
│   (FakeModel / Real ML)   │
└──────────────────────────┘
```

### File Structure

```
NeuroCompiler/
├── main.py                  # FastAPI app, CORS, router registration
├── routes/
│   ├── health.py            # GET /health
│   ├── sessions.py          # Session lifecycle routes
│   ├── compiler.py          # Actions, step, compare
│   └── model.py             # Models + auto-optimize route
├── services/
│   ├── session_manager.py   # In-memory session storage
│   ├── compiler_service.py  # CompilerGym wrapper + clang→bitcode pipeline
│   └── model_service.py     # Model/policy registry (random/heuristic/o3/sequence)
├── schemas/
│   └── requests.py          # Pydantic request models
├── utils/
│   └── helpers.py           # UUID generation, timestamps
├── requirements.txt
└── README.md
```

---

## Installation

### Prerequisites

- Python **3.10** (CompilerGym does not support Python 3.11+ in many setups)
- `pip` package manager
- Linux recommended (CompilerGym has limited macOS/Windows support)
- `clang` on PATH (used to compile user-submitted C/C++ into LLVM bitcode)

### Steps

```bash
# Create a virtual environment
python3.10 -m venv venv
source venv/bin/activate

# Install dependencies
pip install "pip<24" setuptools==65.5.0 wheel==0.38.0 "numpy<2.0.0"
pip install -r requirements.txt
```

### Docker (Alternative)

```bash
docker compose up --build
```

---

## Run Server

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

## Run With Docker

```bash
docker compose up --build
```

Then open:

- Swagger UI: `http://localhost:8000/docs`

Notes:

- The image build performs a one-time **CompilerGym warmup** (installs the LLVM
  runtime + downloads the `cbench-v1` dataset) so `POST /sessions/start` is fast.
- A Docker volume keeps the CompilerGym cache between runs.

---

## API Routes

| Method   | Endpoint                                | Description                      |
| -------- | --------------------------------------- | -------------------------------- |
| `GET`    | `/health`                               | Health check                     |
| `GET`    | `/models`                               | List available optimizer models  |
| `POST`   | `/sessions/start`                       | Create a new session             |
| `POST`   | `/sessions/{id}/load-benchmark`         | Load a CompilerGym benchmark     |
| `POST`   | `/sessions/{id}/load-code`              | Compile + load user code (C/C++) |
| `GET`    | `/sessions/{id}/state`                  | Get current IR, instructions     |
| `GET`    | `/actions`                              | List all LLVM passes             |
| `POST`   | `/sessions/{id}/step`                   | Apply one optimization pass      |
| `POST`   | `/sessions/{id}/auto-optimize`          | Model-driven N-step optimization |
| `GET`    | `/sessions/{id}/compare`                | Before/after comparison          |
| `POST`   | `/sessions/{id}/reset`                  | Reset session                    |
| `DELETE` | `/sessions/{id}`                        | Delete session                   |

---

## Example Requests & Responses

### Create Session

```bash
curl -X POST http://localhost:8000/sessions/start
```

```json
{
  "success": true,
  "session_id": "a1b2c3d4e5f6",
  "benchmark": "cbench-v1/qsort"
}
```

### List Available Models

```bash
curl http://localhost:8000/models
```

```json
{
  "models": [
    { "name": "random" },
    { "name": "o3" },
    { "name": "heuristic" },
    { "name": "sequence" }
  ]
}
```

### Load User Code (C/C++)

This compiles your source code with `clang` to LLVM bitcode and loads it into
the session.

```bash
curl -X POST http://localhost:8000/sessions/a1b2c3d4e5f6/load-code \
  -H "Content-Type: application/json" \
  -d '{
    "language": "c",
    "code": "int add(int a,int b){return a+b;} int main(){return add(1,2);}"
  }'
```

```json
{
  "success": true,
  "benchmark": "benchmark://user-v0/custom-74",
  "instructions": 123
}
```

### Apply a Pass

```bash
curl -X POST http://localhost:8000/sessions/a1b2c3d4e5f6/step \
  -H "Content-Type: application/json" \
  -d '{"action": "-mem2reg"}'
```

```json
{
  "success": true,
  "action": "-mem2reg",
  "reward": 1.23,
  "instructions_before": 500,
  "instructions_after": 462,
  "changed": true
}
```

### Auto-Optimize

```bash
curl -X POST http://localhost:8000/sessions/a1b2c3d4e5f6/auto-optimize \
  -H "Content-Type: application/json" \
  -d '{"model":"heuristic","steps": 5}'
```

```json
{
  "success": true,
  "actions_used": ["-inline", "-dce", "-mem2reg", "-gvn", "-licm"],
  "instructions_before": 500,
  "instructions_after": 390,
  "total_reward": 11.2
}
```

### Compare

```bash
curl http://localhost:8000/sessions/a1b2c3d4e5f6/compare
```

```json
{
  "before": { "instructions": 500 },
  "after": { "instructions": 390 },
  "improvement_percent": 22.0
}
```

---

## How Sessions Work

Each call to `POST /sessions/start` creates an isolated session:

```python
sessions = {
    "a1b2c3d4e5f6": {
        "env": <CompilerGym LLVM env>,
        "history": ["-mem2reg", "-inline"],
        "created_at": "2025-01-01T00:00:00+00:00",
        "benchmark": "cbench-v1/qsort",
        "initial_instructions": 500,
        "total_reward": 3.45,
    }
}
```

- Sessions are stored **in-memory** (a Python `dict`).
- Each session has its own CompilerGym environment — actions in one session do not affect others.
- Sessions persist until the server restarts or they are explicitly deleted.

---

## End-to-End Verification (curl)

Run these commands in order to verify the backend end-to-end without the
frontend:

```bash
# 1) Start session
SESSION_ID="$(curl -s -X POST http://localhost:8000/sessions/start | python -c 'import sys,json; print(json.load(sys.stdin)[\"session_id\"])')"
echo "SESSION_ID=$SESSION_ID"

# 2) Load user code (C)
curl -s -X POST "http://localhost:8000/sessions/$SESSION_ID/load-code" \
  -H "Content-Type: application/json" \
  -d '{
    "language":"c",
    "code":"int add(int a,int b){return a+b;} int main(){return add(1,2);}"
  }' | python -m json.tool

# 3) Inspect state (IR + instruction count)
curl -s "http://localhost:8000/sessions/$SESSION_ID/state" | python -m json.tool

# 4) Apply a single pass
curl -s -X POST "http://localhost:8000/sessions/$SESSION_ID/step" \
  -H "Content-Type: application/json" \
  -d '{"action":"-mem2reg"}' | python -m json.tool

# 5) Auto-optimize with a selected model
curl -s -X POST "http://localhost:8000/sessions/$SESSION_ID/auto-optimize" \
  -H "Content-Type: application/json" \
  -d '{"model":"heuristic","steps":5}' | python -m json.tool

# 6) Compare before/after
curl -s "http://localhost:8000/sessions/$SESSION_ID/compare" | python -m json.tool

# 7) Cleanup
curl -s -X DELETE "http://localhost:8000/sessions/$SESSION_ID" | python -m json.tool
```

Notes:

- If `load-code` fails, ensure `clang` is installed and on PATH.
- If the server fails with `compiler_gym is not installed`, ensure you installed
  deps in a Python 3.10 virtualenv.

---

## How the Model Works

The backend ships with a small **model/policy registry** so the frontend can choose an optimizer at request time:

- **`random`**: uniformly random LLVM pass each step
- **`heuristic`**: deterministic priority list of common passes (good for stable demos)
- **`o3`**: applies `-O3` if it exists in the action space, else random
- **`sequence`**: applies an explicit action list you provide (`sequence` field)

When `POST /sessions/{id}/auto-optimize` is called:

1. Extract state features (instruction count, etc.)
2. Call `model.predict(features, available_actions)` for the chosen `model`
3. Apply the chosen pass via CompilerGym
4. Repeat for N steps

---

## Replacing the Models with a Real Model

1. Open `services/model_service.py`.
2. Implement a class with `predict(features, actions) -> str`.
3. Register it in the `_models` dict so it appears in `GET /models`.

### Example: scikit-learn

```python
import joblib

class SklearnModel:
    def __init__(self, path):
        self.clf = joblib.load(path)

    def predict(self, features, actions):
        X = [features["instructions"]]
        idx = self.clf.predict([X])[0]
        return actions[idx]

def load_model():
    return SklearnModel("models/optimizer.pkl")
```

### Example: PyTorch RL Policy

```python
import torch

class RLPolicy:
    def __init__(self, path):
        self.net = torch.load(path)
        self.net.eval()

    def predict(self, features, actions):
        state = torch.tensor([features["instructions"]], dtype=torch.float32)
        with torch.no_grad():
            logits = self.net(state)
        idx = logits.argmax().item()
        return actions[idx % len(actions)]
```

### Example: Remote API

```python
import requests

class RemoteModel:
    def __init__(self, url):
        self.url = url

    def predict(self, features, actions):
        resp = requests.post(self.url, json={"features": features, "actions": actions})
        return resp.json()["action"]
```

---

## Future Improvements

- **Persistent storage** — replace in-memory dict with Redis / PostgreSQL
- **Richer custom code support** — support headers, multiple files, linking, and more languages
- **Authentication** — add API keys or JWT tokens
- **Rate limiting** — prevent abuse of auto-optimize
- **WebSocket streaming** — stream optimization steps in real-time
- **Training pipeline** — train RL agents on CompilerGym and deploy as the model
- **Multi-environment support** — extend beyond LLVM (GCC, CUDA, etc.)
- **Caching** — cache benchmark initial states for faster session creation

---

## Troubleshooting CompilerGym Setup

### `ImportError: libtinfo.so.5`

```bash
sudo apt-get install libtinfo5
```

### `pip install compiler-gym` fails with numpy errors

```bash
pip install "numpy<2.0.0" setuptools==65.5.0 wheel==0.38.0
pip install compiler-gym
```

### CompilerGym requires Python ≤ 3.10

```bash
python3.10 -m venv venv
source venv/bin/activate
```

### `env.step()` returns 4 values (not 5)

CompilerGym `<0.3.0` uses the Gym 0.21 API: `(obs, reward, done, info)`.
Newer Gym versions use 5 values. This backend uses the 4-value convention.

### macOS / Windows Support

CompilerGym works best on Linux. On macOS, try:

```bash
pip install compiler-gym
```

Windows is not officially supported — use WSL2 or Docker.
