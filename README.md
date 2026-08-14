# RepoLens 🔍⚡

**RepoLens** is a native local desktop developer tool for deep repository intelligence, persistent code graph analysis, integrated Git workflows, and portable LLM context generation.

Unlike typical AI chat tools that naively dump raw source files into an LLM context window, RepoLens ingests codebases locally, constructs a **persistent mathematical graph model** of symbols and dependencies, continuously synchronizes with filesystem changes, and uses Gemini as an optional reasoning layer over structured repository facts.

---

## 🌟 Key Features

* **🖥️ 100% Native Local Desktop Experience**: Built with PySide6 (Qt6) — runs locally on your machine with high performance, quiet dark IDE styling, and non-blocking background workers.
* **🕸️ Persistent Code Graph Engine**: Static AST analysis for Python, JavaScript/TypeScript, Java, and configuration files. Tracks symbols, function calls, class inheritances, imports, and file dependencies.
* **🔄 Real-Time Incremental Sync**: Uses SHA-256 hash trees to track modified, added, or deleted files instantly without needing full re-scans.
* **📋 Portable LLM Context Generation**: Produces token-budgeted, structured repository context packages (Compact, Balanced, Detailed, Full) ready to copy & paste into **ChatGPT, Claude, Gemini**, or any LLM. Automatic secret redacting included.
* **🌿 Integrated Git Intelligence Workspace**: Complete Git workflow right inside the app — view file diffs, stage/unstage changes, generate AI commit messages, commit, fetch, pull, and push with explicit safety dialogs.
* **📜 Architectural Commit Analysis**: Cross-references Git commit history, file diffs, symbol changes, and graph dependencies to explain the architectural impact of any commit.
* **🔒 Offline-First & Privacy-Preserving**: Core repository scanning, graph operations, context generation, and Git operations work 100% offline. Gemini API key is stored securely in **Windows Credential Manager**.

---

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
git clone https://github.com/your-username/RepoLens.git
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
* Navigate to **Ask Gemini** to ask architectural or function-level questions. RepoLens retrieves relevant graph nodes and passes structured facts to Gemini for high-accuracy reasoning.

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

Run the full automated integration test suite:

```bash
python -m pytest -v
```

---

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information.
