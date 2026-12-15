# Sunraise

A modular Python CLI for multi-turn conversations with LLM agents (**v0.1.5**).

## What it does

- Interactive multi-turn chat from the terminal
- LLM support — **Anthropic**, **Google**, **OpenAI**, **Mistral**, **OpenLLM** (LM Studio / Ollama / vLLM), and a **dummy** provider (no API key)
- Built-in tools — `get_weather`, `get_current_time`, `read_skill` (all providers except dummy)
- Skills catalog — YAML frontmatter skills under `src/skills/`, loaded into the system prompt
- ReAct loop — optional multi-step reason→act→observe (`--react N`)
- MCP servers — optional local stdio MCP (`--mcp yes`): greetings, arithm, calendar
- CLI slash commands — inspect agent, model, tools, skills, MCP, system prompt, last context usage
- Context metadata — per-response token/usage info (logged + `/context`)
- Rich spinner while waiting for the model

## Project structure

```
sunraise/
├── src/
│   ├── main.py                 # CLI entry point
│   ├── agent.py                # Agent wrapper around an LLM provider
│   ├── banner.py               # Startup banner
│   ├── config.py               # Provider map, CMD catalog, system-prompt builders
│   ├── system_prompt.py        # SYSTEM_INSTRUCTION / REACT_SYSTEM_INSTRUCTION
│   ├── context.py              # Per-provider usage/context metadata helpers
│   ├── conversation.py         # Serialize + save conversations
│   ├── llm.py                  # LLMProvider ABC
│   ├── provider_*.py           # Anthropic, Google, OpenAI, OpenLLM, Mistral, Dummy
│   ├── skills_loader.py        # Discover / load skills
│   ├── mcp_client.py           # MCP session client
│   ├── mcp_manager.py          # MCP server lifecycle
│   ├── mcp_config.py           # Wire local MCP servers + tool adapters
│   ├── prepare_mcp_tools.py    # Normalize MCP tools per provider
│   ├── mcp_servers/
│   │   ├── greetings/          # greetings / farewell
│   │   ├── arithm/             # add / multiply
│   │   └── calendar/           # get_calendar_events
│   ├── skills/                 # Skill packs (SKILL.md)
│   └── tools/                  # Built-in tools + per-provider schemas
├── requirements.txt
└── README.md
```

## Prerequisites

- Python 3.10+
- API keys for the providers you use (not required for `--provider dummy`)
- Extra packages used by the CLI/MCP path: `rich`, and the MCP Python SDK (if not already installed in your env)

## Setup

1. Clone the repository and enter the project directory:

```bash
cd sunraise
```

2. Create and activate a virtual or conda environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

or

```bash
conda create -n sunraise python=3.10
conda activate sunraise
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

`requirements.txt` includes:
- provider SDKs: `google-genai`, `anthropic`, `openai`, `mistralai`
- `python-dotenv`, `pyyaml`
- `tzdata` on Windows (needed by `get_current_time`'s `zoneinfo`)
- dev tooling: `pre-commit`, `black`, `ruff`

Also install if missing in your env: `rich` (CLI spinner) and the MCP Python SDK (local MCP servers).

4. Create a `.env` file in `src/` with your API keys and model names (see table below).

API keys are free for Google Gemini and Mistral AI:

- [https://aistudio.google.com/api-keys](https://aistudio.google.com/api-keys)
- [https://admin.mistral.ai/organization/api-keys](https://admin.mistral.ai/organization/api-keys)

### Environment variables

Add these to `src/.env` (only the variables for your chosen provider are required):

| Variable | Description |
| -------- | ----------- |
| `API_KEY_GEMINI` | Google Gemini API key |
| `LLM_MODEL_GEMINI` | Gemini model name (e.g. `gemini-flash-latest`) |
| `API_KEY_CLAUDE` | Anthropic API key |
| `LLM_MODEL_CLAUDE` | Claude model name (e.g. `claude-opus-4-8`) |
| `API_KEY_GPT` | OpenAI API key |
| `LLM_MODEL_GPT` | OpenAI model name (e.g. `gpt-5.5`) |
| `API_KEY_MISTRAL` | Mistral API key |
| `LLM_MODEL_MISTRAL` | Mistral model name (e.g. `mistral-small-latest`) |
| `API_KEY_OPENLLM` | OpenLLM API key |
| `LLM_MODEL_OPENLLM` | OpenLLM model name (e.g. `google/gemma-4-26b-a4b-qat`) for LM Studio |
| `BASE_URL_OPENLLM` | OpenLLM base URL (e.g. `http://127.0.0.1:1234/v1`) for LM Studio |

Notes:
- Without a `.env` file, only the **dummy** provider works.
- OpenLLM requires the extra `BASE_URL_OPENLLM` variable.

## Usage

```bash
cd src
python main.py --provider google
python main.py --provider anthropic --react 5 --mcp yes --logging INFO
```

### CLI flags

| Flag | Description |
| ---- | ----------- |
| `--provider` | `dummy` \| `anthropic` \| `google` \| `openai` \| `openllm` \| `mistral` (default: `dummy`) |
| `--react N` | ReAct step budget: `3`, `5`, `7`, `9`, `100` |
| `--mcp` | `yes` \| `no` — start local MCP servers and expose their tools (default: `no`) |
| `--logging` | `WARNING` \| `INFO` \| `DEBUG` (default: `WARNING`) |

### In-session commands

| Command | Description |
| ------- | ----------- |
| `/cmd` | List available commands |
| `/agent` | Agent name + id |
| `/conversation` | Session UUID |
| `/context` | Last usage / context metadata |
| `/model` | Running LLM model |
| `/tools` | Available tools |
| `/skills` | Loaded skills |
| `/mcp` | MCP servers (when `--mcp yes`) |
| `/system` | Active system prompt |
| `/exit` `/quit` `/q` | End session and save conversation |

During the session:
- Type your message at the `[user]:` prompt
- Read the agent reply at `[agent]:`
- End with `/exit`, `/quit`, or `/q`

### Tools / function calling

Built-in tools in `src/tools/`:

- `get_weather(city)` — weather for a city
- `get_current_time(timezone)` — current date/time for a timezone
- `read_skill(skill_name)` — load a skill as a dictionary

Each provider expects tools in a different shape, so every tool defines a per-provider schema:

- **Anthropic** — `block` definition
- **Google** — `part` definition + `config` helper
- **OpenAI** / **Mistral** / **OpenLLM** — `item` definition

The **dummy** provider has no tools.

### Skills

`skills_loader.py` loads skills from `src/skills/`. Skills are discovered and injected as a catalog in the system prompt. Skill packs follow a YAML frontmatter + body layout (see `basic-skill/SKILL.md`).

### MCP

With `--mcp yes`, Sunraise starts local stdio MCP servers (`greetings`, `arithm`, `calendar`), registers their tools with the selected provider, and extends the system prompt. Default is `--mcp no` (no servers started).

```bash
cd src
python main.py --provider anthropic --mcp yes
```

### ReAct loop

By default, each provider does a single reason→tool→answer round-trip.  
Passing `--react N` enables a multi-step ReAct loop where the agent repeatedly:

1. Calls the model with the running conversation
2. Executes any requested tools
3. Appends the observations back into the conversation
4. Repeats until the model returns a final answer with no tool calls, or `N` steps are reached

`N` must be one of `3`, `5`, `7`, `9`, `100`. Supported for `anthropic`, `google`, `openai`, `openllm`, `mistral`.

```bash
cd src
python main.py --provider openai --react 3
```

### Architecture

```mermaid
flowchart LR
    User["User (CLI)"] --> Main["main.py"]
    Main --> Agent["Agent"]
    Agent --> LLM["LLMProvider"]
    Agent --> Tools
    Agent --> Skills
    Agent --> MCP["MCP servers"]
    Agent --> ReAct
    ReAct --> Agent
    LLM --> Anthropic
    LLM --> Google
    LLM --> OpenAI
    LLM --> OpenLLM
    LLM --> Mistral
    LLM --> Dummy
```

- **LLMProvider** — abstract base class; each provider implements `__call__` / `react_call`
- **Agent** — holds a provider instance and delegates inference (including optional `mcp_managers`)
- **main.py** — CLI flags, conversation loop, slash commands, persistence on exit
- **context.py** — usage/context metadata helpers used by providers and `/context`
- **mcp_*** — local MCP client/manager/config + tool preparation
- **tools/** — built-in tools routed via `TOOL_SWITCH`

## Development

Pre-commit hooks are configured via `.pre-commit-config.yaml` (`black`, `ruff`).

## License

See [LICENSE](LICENSE).
