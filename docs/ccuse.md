<!-- Visual Navigation Tabs (Page 2 of 5 — Active: ccuse) -->
<p align="center">
  <a href="../README.md"><img src="https://img.shields.io/badge/%F0%9F%93%98_Claude_Code-21262D?style=for-the-badge" alt="Claude Code" /></a>
  <a href="ccuse.md"><img src="https://img.shields.io/badge/%E2%9A%A1_ccuse-E07B5A?style=for-the-badge" alt="ccuse (Active)" /></a>
  <a href="gemini-proxy.md"><img src="https://img.shields.io/badge/%F0%9F%94%8C_Gemini_Proxy-21262D?style=for-the-badge" alt="Gemini Proxy" /></a>
  <a href="providers-and-research.md"><img src="https://img.shields.io/badge/%F0%9F%94%AC_Providers_%26_Research-21262D?style=for-the-badge" alt="Providers & Research" /></a>
  <a href="opencode.md"><img src="https://img.shields.io/badge/%F0%9F%92%BB_OpenCode-21262D?style=for-the-badge" alt="OpenCode" /></a>
  <a href="https://shreyashmane-dev.github.io/anykey/"><img src="https://img.shields.io/badge/%F0%9F%8C%90_Interactive_Site-0EA5E9?style=for-the-badge" alt="Interactive Site" /></a>
</p>

---

# `ccuse` — Instant Multi-Provider Switcher

<p align="center">
  <img src="../assets/ccuse-workflow-art.jpg" alt="ccuse multi-provider switcher dial illustration" width="100%" />
</p>
<p align="center">
  <img src="../assets/ccuse-flow-diagram.svg" alt="Step-by-step diagram showing how ccuse switches Claude Code providers" width="100%" />
</p>

> **Origin:** `ccuse` was **built directly for this toolkit** in pure Python standard library (`ccuse/ccuse.py`) plus a tiny Windows batch launcher (`ccuse/ccuse.cmd`). It has **zero external dependencies** and runs identically in **CMD, PowerShell, VS Code Terminal, and Windows Terminal**.

<p align="center">
  <img src="../assets/ccuse-terminal.svg" alt="ccuse terminal preview" width="100%" />
</p>

---

## All Commands

| Command | Description |
| :--- | :--- |
| `ccuse` | Opens an interactive numbered menu and shows which provider is `[ACTIVE]` |
| `ccuse list` | Lists every saved provider, base URL, active model, and key status (`key OK` / `NO KEY`) |
| `ccuse <provider>` | Switches `settings.json` to that provider (auto-starts Gemini proxy if `proxy: true`, stops it otherwise) |
| `ccuse <provider> <model>` | Switches provider **and** overrides the model ID in one step |
| `ccuse key <provider>` | Prompts for an API key with **hidden input**, prints the saved character count, and updates active `settings.json` immediately |
| `ccuse add <name>` | Guided wizard to add **any** new Anthropic-compatible provider with its Base URL, API key, main model, fast model, and auth header |
| `ccuse edit` | Opens `%USERPROFILE%\.claude\providers.json` in Notepad |
| `ccuse help` | Prints command usage |

---

## Step-by-Step Workflows

### Switch to OpenRouter
```cmd
ccuse key openrouter
ccuse openrouter
claude --continue
```

### Add a brand-new custom provider (e.g., DeepSeek, Z.ai, LiteLLM, self-hosted gateway)
```cmd
ccuse add mygateway
```
You will be prompted for:
1. **Base URL** — Anthropic-compatible root URL (e.g., `https://api.example.com`, **without** `/v1/messages`)
2. **API key** — hidden input (press Enter to leave blank and set later with `ccuse key mygateway`)
3. **Default model ID** — exact string expected by that gateway
4. **Fast/Haiku model ID** — press Enter to reuse the default model
5. **Auth header** — `bearer` (default for most gateways) or `x-api-key` (Anthropic-native style)

### Switch mid-conversation while inside Claude Code
Claude Code reads `env` from `settings.json` at **startup**, so run:
```text
!ccuse bynara
/exit
```
Then resume the exact same conversation on the new provider:
```cmd
claude --continue
```

---

## Profile Schema (`providers.json`)

See [`examples/providers.example.json`](../examples/providers.example.json):

```json
{
  "openrouter": {
    "baseUrl": "https://openrouter.ai/api",
    "apiKey": "sk-or-v1-YOUR_OPENROUTER_API_KEY",
    "authMode": "bearer",
    "model": "nvidia/nemotron-3.5-super-vl:free",
    "opusModel": "nvidia/nemotron-3.5-super-vl:free",
    "fastModel": "nvidia/nemotron-3.5-lightning:free",
    "proxy": false
  }
}
```

| Field | Required | Meaning |
| :--- | :---: | :--- |
| `baseUrl` | Yes | Root Anthropic-compatible URL |
| `apiKey` | Yes | Provider token (never commit real keys!) |
| `authMode` | No | `"bearer"` (default) writes `ANTHROPIC_AUTH_TOKEN`; `"x-api-key"` writes `ANTHROPIC_API_KEY` |
| `model` | Yes | Mapped to `ANTHROPIC_MODEL`, `ANTHROPIC_DEFAULT_SONNET_MODEL`, and `CLAUDE_CODE_SUBAGENT_MODEL` |
| `opusModel` | No | Mapped to `ANTHROPIC_DEFAULT_OPUS_MODEL` (falls back to `model`) |
| `fastModel` | No | Mapped to `ANTHROPIC_DEFAULT_HAIKU_MODEL` (falls back to `model`) |
| `proxy` | No | When `true`, `ccuse` silently launches `start-gemini-proxy.ps1 -Wait`; when `false`, stops port `8318` if running |

---

## How `ccuse` Protects Your Existing Settings

When switching providers, `ccuse`:
- Reads your existing `settings.json` and preserves unrelated keys (`autoUpdatesChannel`, `theme`, `permissions`, etc.).
- Explicitly blanks the unused auth variable (`ANTHROPIC_API_KEY=""` for `bearer`, or `ANTHROPIC_AUTH_TOKEN=""` for `x-api-key`) to avoid conflicting headers.
- Prints only key **status** and **character length** — never the secret value itself.

<details>
<summary><strong>How to remove or uninstall <code>ccuse</code></strong></summary>

Delete these files:
- `%USERPROFILE%\.local\bin\ccuse.cmd`
- `%USERPROFILE%\.claude\ccuse.py`
- `%USERPROFILE%\.claude\providers.json` (optional)
</details>

---

<p align="center">
  <a href="../README.md">&larr; Page 1: Claude Code Guide</a> &nbsp;|&nbsp;
  <a href="gemini-proxy.md">&#128268; Page 3: Gemini Proxy &rarr;</a>
</p>
