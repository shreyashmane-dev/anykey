<!-- Visual Navigation Tabs (Page 5 of 5 — Active: OpenCode) -->
<p align="center">
  <a href="../README.md"><img src="https://img.shields.io/badge/%F0%9F%93%98_Claude_Code-21262D?style=for-the-badge" alt="Claude Code" /></a>
  <a href="ccuse.md"><img src="https://img.shields.io/badge/%E2%9A%A1_ccuse-21262D?style=for-the-badge" alt="ccuse" /></a>
  <a href="gemini-proxy.md"><img src="https://img.shields.io/badge/%F0%9F%94%8C_Gemini_Proxy-21262D?style=for-the-badge" alt="Gemini Proxy" /></a>
  <a href="providers-and-research.md"><img src="https://img.shields.io/badge/%F0%9F%94%AC_Providers_%26_Research-21262D?style=for-the-badge" alt="Providers & Research" /></a>
  <a href="opencode.md"><img src="https://img.shields.io/badge/%F0%9F%92%BB_OpenCode-E07B5A?style=for-the-badge" alt="OpenCode (Active)" /></a>
  <a href="https://shreyashmane-dev.github.io/anykey/"><img src="https://img.shields.io/badge/%F0%9F%8C%90_Interactive_Site-0EA5E9?style=for-the-badge" alt="Interactive Site" /></a>
</p>

---

# OpenCode v2 Setup (Windows)

<p align="center">
  <img src="../assets/opencode-terminal-art.jpg" alt="OpenCode amber glass terminal illustration" width="100%" />
</p>
<p align="center">
  <img src="../assets/opencode-arch-diagram.svg" alt="OpenCode v2 schema migration and routing diagram" width="100%" />
</p>

[OpenCode](https://opencode.ai/docs) (`@opencode/cli` from `anomalyco/opencode`) is a great companion CLI when your Claude Code gateway hits a daily limit — it ships with built-in free models **and** supports any custom OpenAI-compatible gateway.

---

## 1. Install Globally

```cmd
npm install -g @opencode/cli
opencode --version
```

*(Note: the package downloads native Windows binaries during install, so give it a couple minutes.)*

---

## 2. Configure `%USERPROFILE%\.config\opencode\opencode.json`

OpenCode **v2** uses `providers`, `package`, and `settings` (the older `provider` key is deprecated). See [`examples/opencode.example.json`](../examples/opencode.example.json):

```json
{
  "$schema": "https://opencode.ai/config.json",
  "model": "opencode/deepseek-v4.1-flash-free",
  "small_model": "opencode/deepseek-v4.1-flash-free",
  "providers": {
    "bynara": {
      "name": "NaraRouter",
      "package": "@ai-sdk/openai-compatible",
      "settings": {
        "baseURL": "https://router.bynara.id/v1",
        "apiKey": "sk-nry-YOUR_NARAROUTER_API_KEY"
      },
      "models": {
        "glm-5.3-flash-free": {
          "name": "GLM 5.3 Flash (Free)"
        },
        "mistral-medium-free": {
          "name": "Mistral Medium (Free)"
        }
      }
    }
  }
}
```

---

## 3. Useful Commands

| Command | What it does |
| :--- | :--- |
| `opencode` | Start interactive coding session in current folder |
| `opencode models` | List all configured custom + built-in models |
| `opencode run "prompt"` | One-shot non-interactive prompt |
| `opencode run -m bynara/glm-5.3-flash-free "prompt"` | Run using a specific provider/model |
| `/models` *(inside TUI)* | Switch models interactively |

Edit your config anytime:
```cmd
notepad "%USERPROFILE%\.config\opencode\opencode.json"
```

---

<p align="center">
  <a href="providers-and-research.md">&larr; Page 4: Providers &amp; Research</a> &nbsp;|&nbsp;
  <a href="../README.md">&#128216; Back to Page 1: Claude Code Guide</a>
</p>
