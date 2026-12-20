<!-- Visual Navigation Tabs (Page 3 of 5 — Active: Gemini Proxy) -->
<p align="center">
  <a href="../README.md"><img src="https://img.shields.io/badge/%F0%9F%93%98_Claude_Code-21262D?style=for-the-badge" alt="Claude Code" /></a>
  <a href="ccuse.md"><img src="https://img.shields.io/badge/%E2%9A%A1_ccuse-21262D?style=for-the-badge" alt="ccuse" /></a>
  <a href="gemini-proxy.md"><img src="https://img.shields.io/badge/%F0%9F%94%8C_Gemini_Proxy-E07B5A?style=for-the-badge" alt="Gemini Proxy (Active)" /></a>
  <a href="providers-and-research.md"><img src="https://img.shields.io/badge/%F0%9F%94%AC_Providers_%26_Research-21262D?style=for-the-badge" alt="Providers & Research" /></a>
  <a href="opencode.md"><img src="https://img.shields.io/badge/%F0%9F%92%BB_OpenCode-21262D?style=for-the-badge" alt="OpenCode" /></a>
  <a href="https://shreyashmane-dev.github.io/anykey/"><img src="https://img.shields.io/badge/%F0%9F%8C%90_Interactive_Site-0EA5E9?style=for-the-badge" alt="Interactive Site" /></a>
</p>

---

# Local Anthropic-to-Gemini Proxy (`gemini_proxy.py`)

<p align="center">
  <img src="../assets/proxy-bridge-art.jpg" alt="API protocol translator bridge illustration" width="100%" />
</p>
<p align="center">
  <img src="../assets/proxy-pipeline-diagram.svg" alt="Anthropic /v1/messages to Gemini generateContent translation pipeline" width="100%" />
</p>

Because Google's Gemini API exposes `generateContent` / `streamGenerateContent` (and an OpenAI-compatible layer) rather than Anthropic's native `POST /v1/messages`, Claude Code cannot point directly at `generativelanguage.googleapis.com`.

`proxy/gemini_proxy.py` bridges that gap cleanly on `http://127.0.0.1:8318` using only `fastapi`, `uvicorn`, and `httpx`.

---

## Key Design Decisions

1. **Header-based auth (no Windows environment variables needed):**
   - Reads your Gemini API key per request from `Authorization: Bearer <key>` (or `x-api-key`).
   - Changing your key in `providers.json` / `settings.json` takes effect immediately — no proxy restart and no global Windows env var required.
   - Bound strictly to `127.0.0.1` (localhost only).
2. **`thoughtSignature` LRU cache:**
   - Gemini 3.x tool-calling turns return a `thoughtSignature` alongside `functionCall`.
   - Stripping it breaks multi-turn agentic loops; the proxy caches signatures keyed by Anthropic `tool_use.id` (4,096-entry LRU) and re-attaches them automatically on subsequent turns.
3. **JSON Schema sanitizer:**
   - Recursively normalizes `anyOf` / `oneOf` / `allOf`, nullable union types (`["string", "null"]`), `OBJECT` `required` lists, and strips unsupported JSON Schema keywords before sending `functionDeclarations` to Gemini.
4. **Full streaming & non-streaming SSE translation:**
   - Emits valid Anthropic SSE lifecycle events (`message_start` → `content_block_start` → `content_block_delta` → `content_block_stop` → `message_delta` → `message_stop`) plus `/v1/messages/count_tokens` and `/health`.
5. **Safe logging under `pythonw.exe`:**
   - On Windows, `pythonw.exe` sets `sys.stdout = None`. The proxy writes to `gemini_proxy.log` and passes `log_config=None` to `uvicorn.run()` so silent background launches never crash.

---

## Endpoints

| Route | Purpose |
| :--- | :--- |
| `GET /health` | Returns `{"status": "ok", "auth_mode": "request-header", ...}` |
| `GET /v1/models` | Returns mapped model IDs |
| `POST /v1/messages` | Translates streaming & non-streaming Anthropic Messages requests |
| `POST /v1/messages/count_tokens` | Approximate token counter so Claude Code preflight checks succeed |

---

## Windows `pythonw.exe` Version Mismatch

A subtle Windows pitfall when multiple Python versions are installed:

- `python.exe` may point to **Python 3.14** (where `fastapi`, `uvicorn`, `httpx` are installed)
- `pythonw.exe` on `PATH` may point to **Python 3.15** (without those packages)

`proxy/start-gemini-proxy.ps1` prevents this by resolving `pythonw.exe` from the **exact same directory as `sys.executable`** returned by `python.exe`.

```powershell
$pythonExe = (& python -c "import sys; print(sys.executable)" 2>$null).Trim()
$pythonw = Join-Path (Split-Path $pythonExe) "pythonw.exe"
```

---

## Running & Stopping Manually

```powershell
# Start silently in the background and wait for /health
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.claude\start-gemini-proxy.ps1" -Wait

# Health check
Invoke-RestMethod http://127.0.0.1:8318/health

# Stop when finished (or simply run: ccuse openrouter)
Get-NetTCPConnection -LocalPort 8318 -State Listen |
  ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
```

---

## Dependencies

```powershell
pip install fastapi uvicorn httpx
```

*(Only needed if you use the `gemini` provider. `ccuse`, OpenRouter, NaraRouter, and any other Anthropic-compatible gateway require zero pip installs.)*

---

<p align="center">
  <a href="ccuse.md">&larr; Page 2: ccuse Switcher</a> &nbsp;|&nbsp;
  <a href="providers-and-research.md">&#128300; Page 4: Providers &amp; Research &rarr;</a>
</p>
