# NeuroCompiler: End-to-End Documentation

Welcome to NeuroCompiler, an AI-powered compiler optimization platform that leverages CompilerGym and LLVM. This document serves as an in-depth guide to understanding the backend APIs, the frontend architecture, the integrated ML models, and how to start the application.

---

## Backend Architecture & API Routes

The backend is built with **FastAPI** and uses **CompilerGym** as its optimization engine. It provides a RESTful interface to manage compiler sessions, load code/benchmarks, apply LLVM passes, and leverage AI models for auto-optimization.

### Session Management (`/routes/sessions.py`)
- **`POST /sessions/start`**: Initializes a new compiler session. Returns a unique `session_id` and sets up the default benchmark (e.g., `qsort`).
- **`POST /sessions/{session_id}/load-benchmark`**: Loads an official CompilerGym benchmark into the active session.
- **`POST /sessions/{session_id}/load-code`**: Accepts custom C/C++ source code from the user. It writes the code to a temporary file, uses `clang` to compile it to LLVM Bitcode (`.bc`), and loads it into the environment as a custom benchmark.
- **`GET /sessions/{session_id}/state`**: Returns the current state of the compiler session, including the number of instructions, the current LLVM IR code, and the history of applied passes.
- **`POST /sessions/{session_id}/reset`**: Resets the compiler environment and clears the optimization history.
- **`DELETE /sessions/{session_id}`**: Closes the CompilerGym environment and cleans up the session from memory.

### Compiler Actions (`/routes/compiler.py`)
- **`GET /actions`**: Returns a list of all available LLVM optimization passes (flags) from the environment's action space.
- **`POST /sessions/{session_id}/step`**: Applies a single LLVM optimization pass to the session. Returns the reward, instructions before/after, and whether the code changed.
- **`GET /sessions/{session_id}/compare`**: Compares the initial instruction count with the current count and calculates the percentage improvement.

### AI Models (`/routes/model.py`)
- **`GET /models`**: Lists the available optimization models/policies that can be used for auto-optimization.
- **`POST /sessions/{session_id}/auto-optimize`**: Runs an auto-optimization loop for `N` steps using a specified model. It extracts the current compiler state (instruction count, sequence index), asks the AI model for the best next action, applies the action, and accumulates the total reward.

---

## Frontend Architecture

The frontend is a modern **Next.js** application featuring a highly interactive, dynamic, and aesthetic dashboard to visualize the compiler optimization race.

### Core Components
- **Sidebar (Configuration Menu)**: Allows users to manage the target benchmark and select the preferred ML Engine (model) to run the optimization.
- **Feature Vector (HUD)**: A real-time heads-up display that extracts and shows key metrics from the LLVM IR, such as total Instruction Count, Memory Loads, and Branches.
- **Comparative Race Curve (Reward Graph)**: A time-series chart that plots the accumulated reward (instruction reduction) over time, visually comparing the ML Agent's performance against standard LLVM baselines (like `-O3`).
- **Raw Source / Pipeline Diff Viewer**: A code editor window (powered by Monaco Editor) that shows the user's C++ source code. It can also switch to show the raw LLVM Intermediate Representation (IR) to visualize exactly how the code changes after each pass.
- **Agent Match Console**: A terminal-like logging interface that streams the progress of the backend session in real-time, showing when the backend session is created, code is compiled to bitcode, and which passes are applied at each step.
- **Decision Graph (AI)**: A node-based visualization (powered by React Flow) that renders the sequence of applied optimization passes as a flowchart.

### API Integration
The frontend uses a centralized API client located in `src/lib/neurocompiler/client.ts`. It communicates with the backend via `fetch` requests pointing to `http://localhost:8000`. 
When a user clicks "Start Optimization Race":
1. It calls `POST /sessions/start` to get a session ID.
2. It calls `POST /sessions/{session_id}/load-code` to inject the code from the editor into the backend.
3. It calls `POST /sessions/{session_id}/auto-optimize` with the selected ML model to let the backend run the passes.
4. It calls `GET /sessions/{session_id}/state` to retrieve the final LLVM IR and instruction count.

### ML Models Overview
The ML Models dropdown in the frontend dictates the decision policy the backend will use during the `auto-optimize` route:
- **`heuristic`**: Uses hardcoded compiler knowledge and predefined logic to identify specific code patterns (e.g., high memory loads) and apply known effective passes (like `-mem2reg` or `-gvn`).
- **`random`**: Randomly selects valid LLVM passes from the action space. Useful as a baseline for comparison.
- **`o3`**: Represents the standard LLVM `-O3` optimization pipeline.
- **`sequence`**: Represents a sequential or sequence-to-sequence AI model approach for predicting the next best pass.

---

## How to Start the Application on Any Machine

This project is designed to run seamlessly across different environments. You will need the following prerequisites installed on your machine:
- **Docker & Docker Compose**: Required to run the isolated CompilerGym backend environment without installing LLVM locally.
- **Node.js (v18+) & npm**: Required to run the Next.js frontend.

### 1. Starting the Backend
The backend is completely dockerized to avoid complex compiler dependencies. We have provided a startup script that stops any running containers and restarts the backend smoothly. 

Run the following command from the root directory:
```bash
./start_backend.sh
```
*Note: If you install new Python packages or modify the Dockerfile, you will need to manually rebuild using `cd NC-backend && docker compose build`.*

### 2. Starting the Frontend
The frontend requires Node.js. Run the following commands from the root directory:
```bash
cd NC-frontend
npm install
npm run dev
```
The frontend will be available at [http://localhost:3000](http://localhost:3000).
