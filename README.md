# JemyAI

> A personal AI workspace for research, documents, diagrams, file management, and safe code experiments.

JemyAI combines a Streamlit chat experience with tool-using agents, persistent memory, retrieval over your documents, a private file vault, Mermaid visualizations, and an isolated Python coding workspace. The repository also includes **Project Chimera**, a local Blender co-pilot.

## Highlights

- **Choose your model** — switch the main agent between Gemini 3.5 Flash and Groq's GPT-OSS 120B.
- **Tool-using agent** — web search, long-term memory lookup, document Q&A, library management, and coding tools.
- **Document intelligence** — upload PDF, DOCX, TXT, CSV, or images and ask questions over their contents.
- **Fast persistent memory** — summaries are indexed with FAISS only when needed and incrementally updated afterward.
- **Diagram pipeline** — turn a natural-language request into Mermaid diagrams through a dedicated creative-brief and diagramming flow.
- **Private library** — save, browse, read, and organize project files in a path-protected local vault.
- **Coding sandbox** — let the agent write and run self-contained Python tests in an isolated workspace with execution limits.
- **Sandbox packages** — explicitly requested Python packages install only into the sandbox's own virtual environment.

## Architecture

```text
You
 │
 ▼
Streamlit chat ──► Gemini 3.5 Flash / Groq GPT-OSS 120B
                         │
          ┌──────────────┼──────────────────────┐
          ▼              ▼                      ▼
     Web search      Memory + RAG         Library + sandbox
     (Tavily)       (FAISS vectors)       (restricted Python)
                         │
                         ▼
                  Mermaid visualization
```

## Quick start

### 1. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure API keys

Create `.streamlit/secrets.toml`. This file is ignored by Git and must never be committed.

```toml
GEMINI_API_KEY = "your-gemini-api-key"
TAVILY_API_KEY = "your-tavily-api-key"
GROQ_API_KEY = "your-groq-api-key" # Optional; required only for the Groq model option
```

### 3. Run JemyAI

```bash
streamlit run JemyOS.py
```

Open the **Chat** page from the Streamlit sidebar. Select Gemini or Groq from the model menu beside the message field, then send a prompt.

## Features in detail

### Agent and model switching

The main ReAct agent can use either:

| Provider | Model | Best for |
| --- | --- | --- |
| Google | `gemini-3.5-flash` | Multimodal reasoning and Gemini-based workflows |
| Groq | `openai/gpt-oss-120b` | Fast tool-using conversations through Groq |

The selected model controls the main chat agent. The diagram, image-description, and summarization helpers continue to use Gemini because they are dedicated Gemini workflows.

### Memory and document retrieval

- Chat messages are saved as daily JSONL history files.
- Long conversations are condensed into summaries after the configured threshold.
- Saved summaries use `all-MiniLM-L6-v2` embeddings in a persistent FAISS index.
- The summary index is lazy-loaded: normal startup does not build embeddings.
- Uploaded documents are chunked and retrieved through a temporary document Q&A chain for the current session.

### File library

The `library/` directory is a persistent local vault. Jemy can list, read, create folders, and write supported text files without being able to escape the library root.

### Coding sandbox

The `sandbox_workspace/` folder is separate from the file library and ignored by Git. The agent can:

1. Write and inspect sandbox files.
2. Run self-contained Python test files with time, memory, output, and file-size limits.
3. Install user-requested Python packages only into `sandbox_workspace/.venv`.

The sandbox rejects shell commands, paths outside the workspace, unsafe imports, dunder escape paths, and installer URLs or flags. It is a practical local guardrail, not a replacement for a Docker container or virtual machine when executing untrusted code.

### Mermaid diagrams

Diagram prompts are routed through a three-stage flow:

1. The main agent produces a creative brief.
2. A prompt manager turns it into precise diagram instructions.
3. A diagrammer produces Mermaid syntax for the local visualizer.

Explore sample diagrams in [`examples/`](examples/).

## Project Chimera: Blender co-pilot

Project Chimera is a separate local Streamlit app that turns natural-language requests into Blender scene changes.

1. Install and enable `blender_add_on.py` in Blender.
2. Set `BLENDER_EXECUTABLE_PATH` in `bridge_app.py` for your computer.
3. Start the companion app:

   ```bash
   streamlit run bridge_app.py
   ```

Chimera must run locally because it invokes a local Blender executable.

## Project structure

```text
JemyOS.py                   Streamlit landing page
pages/app.py                Main chat UI and model selector
agent.py                    ReAct agent construction
tools.py                    Agent, RAG, diagram, library, and sandbox tools
memory.py / database.py     Chat history and persistent summary memory
sandbox.py                  Restricted local Python workspace
file_manager.py             Path-protected persistent file library
visualizer.py               Mermaid visualizer integration
bridge_app.py               Project Chimera Streamlit app
blender_add_on.py           Blender live-sync add-on
examples/                   Mermaid diagram examples
```

## Privacy and Git hygiene

The repository intentionally excludes API keys, `.env` files, chat history, summaries, library files, sandbox output, generated Blender artifacts, Python environments, and caches. Before committing, verify the staged files with:

```bash
git status
git diff --cached
```

## License

No license has been selected yet. Add one before distributing the project publicly.
