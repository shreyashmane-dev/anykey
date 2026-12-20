<!-- Visual Navigation Tabs (Page 1 of 5 — Active: Claude Code) -->
<p align="center">
  <a href="README.md"><img src="https://img.shields.io/badge/%F0%9F%93%98_Claude_Code-E07B5A?style=for-the-badge" alt="Claude Code (Active)" /></a>
  <a href="docs/ccuse.md"><img src="https://img.shields.io/badge/%E2%9A%A1_ccuse-21262D?style=for-the-badge" alt="ccuse" /></a>
  <a href="docs/models.md"><img src="https://img.shields.io/badge/%F0%9F%A7%A0_Free_Models-21262D?style=for-the-badge" alt="Free Models" /></a>
  <a href="docs/gemini-proxy.md"><img src="https://img.shields.io/badge/%F0%9F%94%8C_Gemini_Proxy-21262D?style=for-the-badge" alt="Gemini Proxy" /></a>
  <a href="docs/providers-and-research.md"><img src="https://img.shields.io/badge/%F0%9F%94%AC_Providers_%26_Research-21262D?style=for-the-badge" alt="Providers & Research" /></a>
  <a href="docs/opencode.md"><img src="https://img.shields.io/badge/%F0%9F%92%BB_OpenCode-21262D?style=for-the-badge" alt="OpenCode" /></a>
  <a href="https://shreyashmane-dev.github.io/anykey/#builder"><img src="https://img.shields.io/badge/%F0%9F%9B%A0%EF%B8%8F_Config_Builder-7C3AED?style=for-the-badge" alt="Interactive Config Builder" /></a>
  <a href="https://shreyashmane-dev.github.io/anykey/"><img src="https://img.shields.io/badge/%F0%9F%8C%90_Interactive_Site-0EA5E9?style=for-the-badge" alt="Interactive Site" /></a>
</p>

<p align="center">
  <img src="assets/hero-banner.jpg" alt="anykey Banner" width="100%" />
</p>

<h1 align="center">anykey</h1>

<p align="center">
  <strong>Multi-provider routing toolkit for AI coding CLIs on Windows — Claude Code, custom-built <code>ccuse</code> switcher, local Gemini proxy, and OpenCode v2.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D4?style=flat-square&logo=windows" alt="Windows" />
  <img src="https://img.shields.io/badge/Claude%20Code-v2.1.353+-D97757?style=flat-square" alt="Claude Code" />
  <img src="https://img.shields.io/badge/OpenCode-v2.6.6+-38BDF8?style=flat-square" alt="OpenCode" />
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/License-MIT-34D399?style=flat-square" alt="MIT License" />
</p>

---

> **Did we build `ccuse` or did someone else make it?**
> **`ccuse` and `gemini_proxy.py` are custom-built tools created in this repo** specifically for switching Claude Code providers on Windows and translating Anthropic `/v1/messages` to Google Gemini. They are **not** external third-party packages — everything lives cleanly inside `ccuse/` and `proxy/` with zero hidden telemetry and zero hardcoded keys.

---

## Why This Exists (Intention)

Claude Code is built around Anthropic's native **Messages API** (`POST /v1/messages`). Out of the box on Windows, using free-tier routers, custom gateways, or Google Gemini introduces four real friction points:

1. **Scattered configuration** — manually editing `ANTHROPIC_BASE_URL`, `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_API_KEY`, and five model-tier variables in `%USERPROFILE%\.claude\settings.json` every time a provider hits a rate limit.
2. **Header traps** — third-party gateways require `Authorization: Bearer` (`ANTHROPIC_AUTH_TOKEN`) with `ANTHROPIC_API_KEY` set to `""`, or they return `401`.
3. **Protocol mismatch with Gemini** — Gemini speaks `generateContent` / SSE instead of Anthropic `/v1/messages`, and multi-turn tool use breaks without `thoughtSignature` preservation and JSON Schema sanitization.
4. **Windows environment quirks** — keeping API keys out of global Windows Environment Variables, handling `python.exe` vs `pythonw.exe` version mismatches, and supporting both **CMD** and **PowerShell**.

This repository packages a **clean, auditable, zero-secret toolkit** to solve all four.

<p align="center">
  <img src="assets/architecture.svg" alt="Multi-Provider Routing Architecture" width="100%" />
</p>

---

## Quick Start (From Scratch)

### 1. Check Claude Code
```cmd
claude --version
```
On Windows, Claude Code typically lives at `%USERPROFILE%\.local\bin\claude.exe`.

### 2. Install `ccuse` and the optional Gemini proxy
```powershell
git clone https://github.com/shreyashmane-dev/anykey.git
cd anykey
powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1
```
This copies the scripts into `%USERPROFILE%\.claude\` and puts `ccuse.cmd` in `%USERPROFILE%\.local\bin\`. It **never overwrites** an existing `settings.json` or `providers.json`.

### 3. Add a key & switch
```cmd
ccuse key openrouter
ccuse openrouter
claude
```

---

## How Claude Code Configuration Works

Claude Code reads its global configuration from:

```text
%USERPROFILE%\.claude\settings.json
```

*(For a single project only, use `<project>\.claude\settings.local.json`.)*

```json
{
  "autoUpdatesChannel": "latest",
  "theme": "auto",
  "env": {
    "ANTHROPIC_BASE_URL": "https://openrouter.ai/api",
    "ANTHROPIC_AUTH_TOKEN": "sk-or-v1-YOUR_OPENROUTER_API_KEY",
    "ANTHROPIC_API_KEY": "",
    "ANTHROPIC_MODEL": "nvidia/nemotron-3.5-super-vl:free",
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "nvidia/nemotron-3.5-super-vl:free",
    "ANTHROPIC_DEFAULT_OPUS_MODEL": "nvidia/nemotron-3.5-super-vl:free",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL": "nvidia/nemotron-3.5-lightning:free",
    "CLAUDE_CODE_SUBAGENT_MODEL": "nvidia/nemotron-3.5-super-vl:free"
  }
}
```

### Variable Reference

| Variable | Purpose |
| :--- | :--- |
| `ANTHROPIC_BASE_URL` | Provider's Anthropic-compatible root URL (do **not** append `/v1/messages`). |
| `ANTHROPIC_AUTH_TOKEN` | Sent as `Authorization: Bearer <token>` — required by OpenRouter, NaraRouter, and most gateways. |
| `ANTHROPIC_API_KEY` | Keep as `""` when using `ANTHROPIC_AUTH_TOKEN` to prevent auth header conflicts. |
| `ANTHROPIC_MODEL` | Main model ID override (takes precedence over `/model` defaults across restarts). |
| `ANTHROPIC_DEFAULT_SONNET_MODEL` | Model used for Sonnet-tier requests. |
| `ANTHROPIC_DEFAULT_OPUS_MODEL` | Model used for Opus-tier requests. |
| `ANTHROPIC_DEFAULT_HAIKU_MODEL` | Model used for fast/Haiku background requests. |
| `CLAUDE_CODE_SUBAGENT_MODEL` | Model used for spawned subagents. |

---

## Essential Claude Code Commands

### From CMD / PowerShell
| Command | What it does |
| :--- | :--- |
| `claude` | Start an interactive session in the current folder |
| `claude --continue` | Resume the most recent session (great after `ccuse <provider>`) |
| `claude --resume <id>` | Resume a specific session by ID |
| `claude -p "prompt"` | Non-interactive one-shot print mode |
| `claude --version` | Show installed Claude Code version |

### Inside Claude Code
| Command | What it does |
| :--- | :--- |
| `/status` | Show active base URL, auth method, and model |
| `/model <model-id>` | Switch model on the **current** provider mid-session |
| `/config` | Open built-in Claude Code settings |
| `/logout` | Sign out of a Claude.ai subscription (avoids conflicts with custom keys) |
| `/exit` | Exit cleanly (`Ctrl+C` twice also works) |
| `!<command>` | Run a shell command inline (e.g., `!ccuse gemini` or `!notepad %USERPROFILE%\.claude\settings.json`) |
| `Shift + Tab` | Cycle permission modes (`auto`, accept edits, normal) |

---

## Request Flow

```mermaid
flowchart LR
    U[Developer Terminal] --> C[Claude Code CLI]
    C -->|settings.json| R{Provider Type}
    R -->|Anthropic /v1/messages| OR[OpenRouter / NaraRouter / Custom]
    R -->|Local Translate| PX[gemini_proxy.py :8318]
    PX -->|generateContent + SSE| G[Google Gemini API]
    S[ccuse CLI] -->|Updates env block| C
    S -.->|Auto-start / stop| PX
```

---

## Interactive Troubleshooting (Click to Expand)

<details>
<summary><strong>401 Missing Authentication header</strong></summary>

1. Check for a stray extra character when pasting into a hidden prompt (e.g., an OpenRouter key should start with `sk-or-v1-`, not `ssk-or-v1-`, and is typically 73 characters).
2. Confirm `ANTHROPIC_API_KEY` is `""` when using `ANTHROPIC_AUTH_TOKEN`.
3. Re-enter cleanly with `ccuse key openrouter` — it reports the saved character count so typos stand out immediately.
</details>

<details>
<summary><strong>402 Insufficient credits / 429 Quota exceeded</strong></summary>

- Free tiers enforce daily request caps (e.g., Gemini Free Tier `gemini-3-flash-preview` = 20 RPD; OpenRouter `:free` = 50 RPD without \$10 lifetime credits).
- Switch instantly with `ccuse openrouter`, `ccuse bynara`, or `ccuse gemini`.
- For an independent fallback CLI, see [Page 5: OpenCode](docs/opencode.md).
</details>

<details>
<summary><strong>ECONNREFUSED on 127.0.0.1:8318</strong></summary>

- That only happens when `gemini` is active and the local translator isn't running.
- Run `ccuse gemini` (which auto-starts the proxy silently), or inspect `%USERPROFILE%\.claude\gemini_proxy.log`.
- If you have multiple Python versions installed, read [Page 3: Gemini Proxy](docs/gemini-proxy.md#windows-pythonwexe-version-mismatch).
</details>

<details>
<summary><strong>"Model isn't recognized · context assumed to be 1m tokens"</strong></summary>

Harmless informational warning from Claude Code when using a custom gateway model ID. It does not block requests.
</details>

<details>
<summary><strong>"Auto mode classifier" prompt on third-party gateways</strong></summary>

Claude Code displays a notice that gateway sessions are not eligible for free auto-mode classifier billing. Press **Enter** to continue, or press **`Shift + Tab`** to switch permission modes.
</details>

<details>
<summary><strong>Will Claude Code stop working if I close my editor or proxy?</strong></summary>

- **No** when using direct providers (`openrouter`, `bynara`, or any custom Anthropic-compatible Base URL) — no background server is needed.
- **Only** `gemini` requires `gemini_proxy.py` running on `127.0.0.1:8318`.
</details>

---

## Repository Structure

```text
anykey/
├── README.md                          # Page 1 — Claude Code guide (you are here)
├── assets/
│   ├── hero-banner.png                # Hero banner artwork
│   ├── architecture.svg               # Multi-provider routing diagram
│   └── ccuse-terminal.svg             # Terminal preview for ccuse
├── ccuse/
│   ├── ccuse.py                       # Custom provider switcher (stdlib Python only)
│   └── ccuse.cmd                      # Windows PATH launcher (CMD & PowerShell)
├── proxy/
│   ├── gemini_proxy.py                # Header-auth Anthropic -> Gemini proxy
│   └── start-gemini-proxy.ps1         # Silent version-matched pythonw.exe launcher
├── examples/
│   ├── settings.example.json          # Sanitized Claude Code settings template
│   ├── providers.example.json         # Sanitized ccuse profiles template
│   └── opencode.example.json          # Sanitized OpenCode v2 config template
├── scripts/
│   └── install.ps1                    # Safe Windows installer
└── docs/
    ├── ccuse.md                       # Page 2 — ccuse switcher deep dive
    ├── gemini-proxy.md                # Page 3 — Local Gemini proxy internals
    ├── providers-and-research.md      # Page 4 — Providers, rate limits & references
    ├── opencode.md                    # Page 5 — OpenCode v2 setup
    └── index.html                     # Optional interactive tabbed web view (GitHub Pages)
```

---

## Security Notice

- **Never commit** `settings.json`, `providers.json`, `opencode.json`, or any `.env` file containing real API keys (all are excluded by `.gitignore`).
- Keep file ACLs restricted to your Windows user account (standard under `%USERPROFILE%`).
- If you ever paste an API key into a chat or log, **rotate/regenerate it** in your provider's dashboard.

---

<p align="center">
  <strong>Next Page:</strong> <a href="docs/ccuse.md">&#9889; Page 2: ccuse Provider Switcher &rarr;</a>
</p>
