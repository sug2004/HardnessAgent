# HardnessAgent

**HardnessAgent** is a local AI coding assistant that runs on your machine and helps you write, edit, and manage code through natural language. It uses the Model Context Protocol (MCP) to provide the LLM with tools for file operations and command execution — all while keeping you in control with explicit confirmation for destructive actions.

---

## 🎯 Features

- **Natural language coding** – Describe what you want; the agent writes the code
- **Local-first** – Runs entirely on your machine; no code leaves your system except LLM API calls
- **MCP-powered tools** – File read/write and shell execution via a standardized protocol
- **Safety by default** – Destructive tools (`execute_bash`, `write_file`) require explicit user confirmation
- **Windows-native** – Commands run via `cmd.exe` (no Unix tools required)
- **Streaming responses** – See the model's reasoning and output in real-time
- **Retry resilience** – Automatic retries with backoff for transient API errors

---

## 🏗 Architecture

```
┌──────────────────┐     MCP (stdio)      ┌──────────────────┐
│  main.py         │ ◄──────────────────► │  mcp_server.py   │
│  (Agent Loop)    │   Tools:             │  (MCP Server)    │
│                  │   • read_file        │                  │
│  • LangChain     │   • write_file       │  • FastMCP       │
│  • NVIDIA        │   • execute_bash     │  • subprocess    │
│    Nemotron-3    │                      │                  │
└──────────────────┘                      └──────────────────┘
```

- **`main.py`** – Orchestrates the conversation, binds tools to the model, handles the agent loop, streaming, and confirmations
- **`mcp_server.py`** – Exposes three tools via FastMCP over stdio transport:
  - `read_file(path)` – Read any file
  - `write_file(path, content)` – Create/overwrite files
  - `execute_bash(command)` – Run shell commands (Windows `cmd.exe`)

---

## 📦 Installation

### Prerequisites

- **Python 3.14+** (see `.python-version`)
- **NVIDIA API Key** – Get one at [build.nvidia.com](https://build.nvidia.com/)
- **uv** (recommended) or pip for dependency management

### Setup

```bash
# Clone the repository
git clone <your-repo-url>
cd HardnessAgent

# Create virtual environment and install dependencies (using uv)
uv sync

# Or with pip
python -m venv .venv
.venv\Scripts\activate
pip install -e .

# Configure environment
cp .env.example .env  # See below
# Edit .env and add your NVIDIA_API_KEY
```

### Environment Variables (`.env`)

```env
NVIDIA_API_KEY=your_nvidia_api_key_here
```

> **Never commit your `.env` file.** It's already in `.gitignore`.

---

## 🚀 Usage

### Run the Agent

```bash
# With uv
uv run main.py

# Or with activated venv
python main.py
```

### Example Session

```
You: Create a Python script that fetches the current weather for a given city using OpenWeatherMap API

AI agent: [thinking] I'll create a weather script...
Successfully wrote 1,234 characters to weather.py.

You: Run it for "London"

AI agent: Agent wants to run 'execute_bash' with args: {'command': 'python weather.py London'}
Proceed? (yes/no): yes

Command ran successfully. Output: London, UK: 15°C, Cloudy
```

### Exit

Type `exit` or `quit` at the prompt.

---

## 🛠 Available Tools (via MCP)

| Tool | Description | Requires Confirmation |
|------|-------------|----------------------|
| `read_file` | Read the contents of any file | No |
| `write_file` | Create or overwrite a file with full content | **Yes** |
| `execute_bash` | Run a shell command via `cmd.exe` | **Yes** |

> The agent will **always ask before** writing files or running commands.

---

## ⚙️ Configuration

### Model Settings (in `main.py`)

```python
model = ChatNVIDIA(
    model="nvidia/nemotron-3-ultra-550b-a55b",
    temperature=1,
    top_p=0.95,
    max_tokens=16_384,
    reasoning_budget=16_384,
    chat_template_kwargs={"enable_thinking": True},
    timeout=300,
)
```

### Confirmable Tools

```python
CONFIRM_TOOLS = {"execute_bash", "write_file"}
# Add/remove tool names to change confirmation behavior
```

### Retry Logic

```python
safe_stream(model, messages, max_attempts=3, wait_seconds=15)
```

---

## 📁 Project Structure

```
HardnessAgent/
├── .env                    # Environment variables (gitignored)
├── .gitignore
├── .python-version         # Python version (3.14)
├── main.py                 # Agent entry point & loop
├── mcp_server.py           # MCP tool server (FastMCP)
├── pyproject.toml          # Project metadata & dependencies
├── uv.lock                 # Locked dependencies (uv)
└── README.md               # This file
```

---

## 🔧 Dependencies

| Package | Purpose |
|---------|---------|
| `langchain` | Core LLM orchestration |
| `langchain-core` | Base abstractions |
| `langchain-mcp-adapters` | Bridge LangChain ↔ MCP |
| `langchain-nvidia-ai-endpoints` | NVIDIA Nemotron model access |
| `mcp` | Model Context Protocol (FastMCP server) |
| `python-dotenv` | Load `.env` configuration |

See `pyproject.toml` for exact versions.

---

## 🧪 Development

### Run MCP Server Directly (for testing)

```bash
python mcp_server.py
# Server runs on stdio; connect with any MCP client
```

### Add New Tools

1. Decorate a function in `mcp_server.py` with `@mcp.tool()`
2. Restart the agent — tools are discovered automatically at startup

---

## 🛡 Safety & Security

- **No autonomous destruction** – Every `write_file` and `execute_bash` requires your `yes`
- **No background agents** – The loop only runs when you type
- **Local execution** – Tools run on *your* machine with *your* permissions
- **API key isolation** – Only the NVIDIA API key leaves your machine (for model inference)

---

## 🐛 Troubleshooting

| Issue | Fix |
|-------|-----|
| `ModuleNotFoundError` | Run `uv sync` or `pip install -e .` |
| `NVIDIA_API_KEY not set` | Add it to `.env` |
| `Command failed` | Check the command works manually in `cmd.exe` |
| Streaming hangs | Increase `timeout` in `ChatNVIDIA` or check network |

---

## 📄 License

MIT License — see `LICENSE` (add one if needed).

---

## 🙏 Acknowledgments

- [Model Context Protocol](https://modelcontextprotocol.io/) for the tool standard
- [LangChain](https://langchain.com/) for the agent framework
- [NVIDIA](https://build.nvidia.com/) for Nemotron-3-Ultra

---

## 📖 Inspiration

This project draws inspiration from the minimalist philosophy demonstrated in:

> **"The Emperor Has No Clothes: How to Code Claude Code in 200 Lines of Code"**

That article shows how a capable coding agent can be built with remarkably little code by leveraging:
- A tight agent loop with tool-calling
- The Model Context Protocol (MCP) for standardized tool access
- Streaming for real-time feedback
- Explicit user confirmation for safety

HardnessAgent follows a similar spirit — keeping the core agent loop simple (~150 lines in `main.py`) while delegating tool execution to a separate MCP server, enabling a clean, auditable, and extensible architecture.

---

**Happy coding!** 🎉