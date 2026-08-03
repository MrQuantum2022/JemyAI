# JemyOS & Project Chimera

Two related AI projects sharing a codebase: **JemyOS**, a tool-using conversational assistant with persistent memory and RAG, and **Project Chimera**, a natural-language-driven Blender co-pilot. Both are built on LangChain + Google Gemini.

---

## JemyOS

A multi-page Streamlit assistant ("Jemy") that goes beyond a chat wrapper: it has long-term memory, retrieval over your own documents, a sandboxed persistent file library, and a dedicated multi-model pipeline for turning conversation into rendered diagrams.

### Architecture

**Agent.** A LangChain ReAct agent (`create_react_agent` + `AgentExecutor`, Gemini 2.5 Flash) orchestrating six tools: web search (Tavily), long-term memory search, RAG document Q&A, and three sandboxed file-library operations (list / read / create).

**Memory — three tiers.**
1. *Session buffer*: every message is appended to a per-day JSONL file (`chat_history/YYYY-MM-DD.jsonl`) and reloaded on the next session that day.
2. *Consolidation*: once the live buffer passes 50 messages, a Gemini call summarizes the conversation, saves it to `summaries/`, and trims the active buffer to the last 4 messages.
3. *Long-term recall*: every saved summary is embedded (`instructor-large`) into a FAISS index the agent can semantically search via a dedicated tool.

![Memory Crawler architecture](landingPage/image.png)

**RAG pipeline.** Multimodal ingestion — PDF, DOCX, TXT, CSV (row-as-document), and images (described by a vision model, then fed into the same text pipeline) — chunked and embedded into a FAISS store, retrieved through an LCEL chain.

**Diagram pipeline — three specialized models, not one.** A keyword dispatcher routes requests across 20+ diagram types to a three-stage chain: the main agent drafts a natural-language "creative brief," a Prompt Manager chain converts that into unambiguous step-by-step instructions, and a temperature-0 Diagrammer emits nothing but syntax-constrained Mermaid.js. The result is written into `landingPage/mermaid.html` for live viewing.

![Prompt Manager pipeline](landingPage/promptManager.png)

See `examples/` for real saved outputs from this pipeline across very different domains (a rocket engine flow diagram, a UML class diagram, a sorting-algorithm flowchart, a mixture-of-experts architecture diagram, a Gantt timeline) — evidence it holds up outside one narrow use case.

**File library.** A sandboxed vault (`library/`) the agent can list, read from, and write to, with path-traversal protection: every path is resolved and checked for containment within the library root before any file operation runs.

**Voice.** Every response is condensed to a short spoken-style summary and converted to audio via a direct call to Gemini's TTS endpoint (not yet in the Python SDK at time of writing), manually decoded from base64 PCM into a WAV file and autoplayed.

### Setup

```bash
python -m venv .venv
source .venv/bin/activate   # .venv\Scripts\activate on Windows
pip install -r requirements.txt
```

Create `.streamlit/secrets.toml` (gitignored — never commit this):
```toml
GEMINI_API_KEY = "your-gemini-api-key"
TAVILY_API_KEY = "your-tavily-api-key"
```

Run:
```bash
streamlit run JemyOS.py
```

---

## Project Chimera — LLM-Driven Blender Co-Pilot

A separate Streamlit app that turns natural language into live changes in an open Blender scene.

**How it works.** You describe a scene or an edit; Gemini generates a Blender Python (`bpy`) script, which runs in headless Blender via `subprocess`. File I/O is deliberately kept out of the model's hands — open/save commands are wrapped deterministically around the generated code rather than left to the prompt, which removed a recurring class of failure during development.

**Live sync.** A companion Blender add-on (`blender_add_on.py`) registers a timer that polls the session `.blend` file every second and reverts/reloads the open scene when it changes — so edits made through the chat show up in an already-open Blender window without manual reloading.

### Requirements

- A local Blender installation (developed against Blender 4.5). **This cannot run as a hosted web app** — it shells out to a Blender executable on the machine it runs on, so it's a local tool, not something deployable to a cloud host.
- Update `BLENDER_EXECUTABLE_PATH` in `bridge_app.py` to your local Blender path.

### Setup

1. Install and enable `blender_add_on.py` in Blender (Edit → Preferences → Add-ons → Install).
2. In Blender's 3D viewport sidebar, open the "IntelliChat" tab and click "Start Live Sync."
3. Run the co-pilot app:
   ```bash
   streamlit run bridge_app.py
   ```
4. Describe a scene or an edit in the chat — watch it appear in Blender.

---

## Project structure

```
JemyOS.py              Streamlit entry point / landing page
agent.py                ReAct agent construction
tools.py                 Tool definitions: RAG, search, memory, library, diagram chains
memory.py, database.py  Three-tier memory system
summarizer.py            Conversation summarization
visualizer.py            Embedded Mermaid renderer (Streamlit component)
file_manager.py          Sandboxed file library backend
voice.py                  Text-to-speech pipeline
pages/app.py              Main chat page
pages/Library_Explorer.py Library browser page
bridge_app.py              Project Chimera entry point
blender_add_on.py          Blender live-sync add-on
blender_scripts/            Example standalone bpy scripts
examples/                    Saved sample diagram outputs
```

## Notes

- `chat_history/`, `summaries/`, and `library/` are gitignored — they hold real personal data generated at runtime, not source code. They're created automatically on first run.
- Dependencies are version-pinned to a tested-compatible set. LangChain has an active 1.x rewrite in progress that changes several core import paths (`AgentExecutor`, `hub`, `ConversationBufferMemory`, and the text splitter module are absent from the new API); this project intentionally stays on the last stable 0.3.x line until a deliberate migration.
