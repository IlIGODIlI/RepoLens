# RepoLens

**Understand a codebase locally, then hand an LLM only the parts that matter.**

RepoLens is a desktop app (PySide6) that parses a local repository into a graph of files, symbols and dependencies, keeps it in sync as you edit, and exports compact, redacted context you can paste into any LLM.

## What it does

- **Code graph.** Python is parsed with `ast`. JavaScript/TypeScript and Java use regular expressions, so expect less detail there.
- **Real dependencies.** Imports are resolved to files (`DEPENDS_ON`) and calls to functions (`CALLS`). When a call's target can't be proven, RepoLens counts it as unresolved instead of guessing.
- **Incremental sync.** SHA-256 hashes find changed files. A test checks that syncing gives the same graph as a full rescan.
- **Context export.** Four size presets. Token counts are estimates (about 4 characters per token).
- **Questions.** With a Gemini key, ask about the code. RepoLens ranks symbols, then sends the lines around them.
- **Git workspace.** Diffs, staging, commits, and symbol-level commit analysis.

## Privacy

Scanning, graph building and export run offline. Asking a question, generating a commit message, or enriching an export sends text to Gemini. Exported context and question context skip files such as `.env` and `*.pem` and redact common key formats first. Redaction is pattern-based and **can miss secrets**, so check before sharing private code.

## 🏗️ System Architecture & Workflow

```text
  Local Repository (Filesystem)
             │
             ▼
  ┌─────────────────────────────────────────────────────────────┐
  │                 RepoLens Local Desktop App                   │
  ├─────────────────────────────────────────────────────────────┤
  │                                                             │
  │  [ File & AST Scanner ] ──► [ Graph Engine (Nodes & Edges) ]│
  │            │                               │                │
  │            ▼                               ▼                │
  │  [ Hash Tree / Sync ] ◄─────► [ SQLite Graph Storage ]      │
  │                                            │                │
  └────────────────────┬───────────────────────┼────────────────┘
                       │                       │
                       ▼                       ▼
           ┌───────────────────────┐ ┌───────────────────┐
           │ Git Intelligence      │ │ Portable Context  │
           │ Staging / Commit / AI │ │ Token-Budgeted MD │
           └───────────┬───────────┘ └─────────┬─────────┘
                       │                       │
                       ▼                       ▼
            [ Git Remote Repository ]    [ Copy to LLM ]
                                         (ChatGPT/Claude/Gemini)
```

```mermaid
graph TD
    A[Local Codebase] --> B[Repository Manager]
    B --> C[AST & File Analyzers]
    C --> D[Graph Engine]
    D --> E[SQLite Database]
    
    B --> F[Git Service & Manager]
    F --> G[Git Intelligence View]
    F --> H[Git Workspace View]
    
    D --> I[Context Generator]
    I --> J[Portable Markdown Context]
    J -->|Copy & Paste| K[External LLM: ChatGPT / Claude]
    
    D --> L[Gemini Provider]
    F --> L
    L --> M[AI Commit Generator & Q&A]
```

---

## 🚀 Installation & Setup

### Prerequisites
* **Windows 10/11** (or macOS / Linux)
* **Python 3.10+**
* **Git** installed and configured in PATH

### 1. Clone the Repository
```bash
git clone https://github.com/IlIGODIlI/RepoLens.git
cd RepoLens
```

### 2. Create a Virtual Environment & Install Dependencies
```bash
python -m venv venv
venv\Scripts\activate   # On Windows
# source venv/bin/activate  # On macOS/Linux

pip install -r requirements.txt
```

### 3. Launch RepoLens
```bash
python -m repolens.app
```

---

## 💡 How to Use RepoLens

### 1. Open a Local Repository
* Launch RepoLens.
* Click **Open a repository** on the welcome screen or in the top header.
* RepoLens automatically detects Git initialization state and performs an background ingestion scan.

### 2. Repository Overview
* View repository health, branch status, working tree state, graph node counts, and symbol breakdowns.
* Click **Sync** to incrementally process recent code edits or **Full Rescan** to rebuild the graph model.

### 3. Portable Context Generation
* Navigate to the **Context** view.
* Select a context budget preset:
  * **Compact** (~5k–10k tokens): Highlights & high-level architecture.
  * **Balanced** (~15k–30k tokens): Recommended for most LLM prompts.
  * **Detailed** (~30k–50k tokens): Includes key symbol definitions.
  * **Full** (~75k+ tokens): Complete code structural representation.
* Click **Copy Context** to copy the formatted Markdown package to your clipboard, or **Export** to save as a `.md` file.

### 4. Git Workspace & Intelligence
* Navigate to **Changes** to inspect modified/untracked files and preview diffs.
* Stage or unstage files with one click.
* Click **Suggest** to let Gemini generate a concise commit message based on your staged diffs.
* Click **Commit**, **Pull**, or **Push** (all actions require explicit confirmation dialogs for safety).
* Navigate to **History** to select any past commit and analyze symbol-level additions/modifications alongside graph dependency impacts.

### 5. Gemini Repository Q&A (Optional)
* Navigate to **Settings** to add your **Google Gemini API Key** (stored securely in Windows Credential Manager).
* Navigate to **Ask Gemini** to ask architectural or function-level questions. RepoLens retrieves relevant graph nodes and passes structured facts to Gemini.

---

## 📦 Building Standalone Executable (.exe)

RepoLens can be packaged into a standalone Windows desktop executable with PyInstaller:

```bash
python build_exe.py
```

The resulting standalone executable folder will be generated under:
`dist/RepoLens/RepoLens.exe`

---

## 🛠️ Technology Stack

* **GUI Framework**: PySide6 (Qt for Python 6)
* **Graph Storage**: SQLite + Custom Graph Engine
* **AST Parsers**: Python `ast`, regex symbol extractors for JS/TS/Java
* **Git Integration**: Native Git CLI wrapper (`GitService` / `GitManager`)
* **Credential Vault**: `keyring` (Windows Credential Manager API)
* **LLM Engine**: `google-genai` SDK with dynamic model discovery and fallback chains (`gemini-2.5-flash` › `gemini-2.5-pro` › `gemini-1.5-flash`)
* **Testing**: `pytest` & `pytest-asyncio`

---

## 🧪 Running Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

Tests use an in-memory keyring, so they never touch your saved Gemini key.

## Known limits

- Calls through objects of unknown type (`client.save()`) stay unresolved. That is most calls in typical code, because it includes library and built-in calls.
- Python base classes are recorded but inherited methods aren't resolved.
- JS/TS calls aren't extracted, and path aliases such as `@/lib` aren't followed.
- RepoLens creates a `.repolens.db` file in the repository you open.

---

## 📄 License

MIT. See `LICENSE`.
