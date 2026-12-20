<!-- Visual Navigation Tabs (Page 4 of 5 — Active: Providers & Research) -->
<p align="center">
  <a href="../README.md"><img src="https://img.shields.io/badge/%F0%9F%93%98_Claude_Code-21262D?style=for-the-badge" alt="Claude Code" /></a>
  <a href="ccuse.md"><img src="https://img.shields.io/badge/%E2%9A%A1_ccuse-21262D?style=for-the-badge" alt="ccuse" /></a>
  <a href="gemini-proxy.md"><img src="https://img.shields.io/badge/%F0%9F%94%8C_Gemini_Proxy-21262D?style=for-the-badge" alt="Gemini Proxy" /></a>
  <a href="providers-and-research.md"><img src="https://img.shields.io/badge/%F0%9F%94%AC_Providers_%26_Research-E07B5A?style=for-the-badge" alt="Providers & Research (Active)" /></a>
  <a href="opencode.md"><img src="https://img.shields.io/badge/%F0%9F%92%BB_OpenCode-21262D?style=for-the-badge" alt="OpenCode" /></a>
  <a href="https://shreyashmane-dev.github.io/anykey/"><img src="https://img.shields.io/badge/%F0%9F%8C%90_Interactive_Site-0EA5E9?style=for-the-badge" alt="Interactive Site" /></a>
</p>

---

# Providers, Rate Limits & Research Notes

This page documents the **protocol realities, live-tested model notes, rate-limit economics, and technical references** behind this toolkit (verified December 2026 — free tiers and upstream availability change frequently).

---

## Protocol Compatibility Matrix

| Provider / Gateway | Native `/v1/messages`? | OpenAI `/v1/chat/completions`? | Local Proxy Needed? | Auth Variable |
| :--- | :---: | :---: | :---: | :--- |
| **OpenRouter** (`https://openrouter.ai/api`) | Yes | Yes (`/api/v1`) | No | `ANTHROPIC_AUTH_TOKEN` |
| **NaraRouter** (`https://router.bynara.id`) | Yes | Yes (`/v1`) | No | `ANTHROPIC_AUTH_TOKEN` |
| **Google Gemini API** (`generativelanguage.googleapis.com`) | No | Yes (`/v1beta/openai`) | **Yes** (`gemini_proxy.py`) | `ANTHROPIC_AUTH_TOKEN` (forwarded as `x-goog-api-key`) |
| **Other Anthropic-compatible gateways** | Yes | Often | No | `ANTHROPIC_AUTH_TOKEN` (or `ANTHROPIC_API_KEY` if `x-api-key`) |

---

## Tested Free-Tier Models & Observations

### OpenRouter (`:free` models)
| Model ID | Observed Status | Notes |
| :--- | :---: | :--- |
| `nvidia/nemotron-3.5-super-vl:free` | Working | Reliable default for Claude Code |
| `nvidia/nemotron-3.5-lightning:free` | Working | Fast model for Haiku / lightweight tier |
| `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` | Working | Reasoning-capable free fallback |
| `nvidia/nemotron-3-ultra-550b-a55b:free` | Upstream `400` (`DEGRADED`) | Valid ID (`$0/$0`), temporarily degraded on NVIDIA's side during testing |

**OpenRouter `:free` rate limits (shared across all `:free` models on a key):**
- `< $10` lifetime credits: **20 RPM / 50 RPD**
- `$10+` lifetime credits: **20 RPM / 1,000 RPD**
- Resets daily at **00:00 UTC**. Limits count **requests**, not tokens.
- *Agentic reality check:* One user prompt in Claude Code often triggers 3–10 tool-call requests, so 50 RPD can run out quickly during heavy coding sessions.

### NaraRouter (`router.bynara.id`)
- `glm-5.3-flash-free` and `mistral-medium-free` both support `/v1/messages` and `/v1/chat/completions`, subject to active account credit/rate-limit windows.
- Paid models (`claude-sonnet-5.5`, etc.) return `402` without credits; tier-gated models (`gpt-6-luna-free`) return `403`.

### Google Gemini API (Free Tier)
- `gemini-3.1-flash-lite` & `gemini-3.5-flash-lite` — working and higher daily limits.
- `gemini-3-flash-preview` — working, capped at **20 requests/day** on Free Tier (`RESOURCE_EXHAUSTED`).
- `gemini-3.1-pro-preview` — returned `429` quota limit on Free Tier.

---

## Technical Insights & Privacy Notes

1. **Tool-calling translation requires stateful reasoning preservation:**
   When translating Anthropic `tool_use` / `tool_result` blocks to Gemini `functionCall` / `functionResponse` parts, stateless converters break multi-step agent loops whenever Gemini attaches a `thoughtSignature`. Caching signatures by `tool_use.id` solves this cleanly with bounded memory (LRU).
2. **Free-tier trial privacy:**
   Free NVIDIA endpoints on OpenRouter (and other free trial gateways) may log prompts and outputs for service improvement and security. **Never send secrets, credentials, or confidential production code** through free-tier endpoints.
3. **Auto-mode classifier billing:**
   Claude Code's free auto-mode classifier update only applies to supported Anthropic/eligible endpoints; third-party gateways trigger an informational prompt (`enter to continue · esc to cancel`).

---

## Official Documentation & References

- **Claude Code Model & Gateway Configuration:** https://code.claude.com/docs/en/model-config
- **Claude Code Auto-Mode Classifier Billing:** https://code.claude.com/docs/en/auto-mode-classifier-billing
- **OpenRouter Anthropic API Compatibility & Models:** https://openrouter.ai/docs
- **OpenRouter Free-Tier Limits & Privacy:** https://openrouter.ai/models
- **Google Gemini API (`generateContent` & rate limits):** https://aistudio.google.com/docs/rate-limits
- **OpenCode Documentation & Config Schema:** https://opencode.ai/docs · https://opencode.ai/config.json
- **NaraRouter Dashboard & Keys:** https://router.bynara.id/keys

> **Note on "search papers":** This repository focuses on applied developer-tool engineering and protocol specifications rather than academic papers. For foundational background on the patterns used here, see the official API specs above alongside literature on *ReAct: Synergizing Reasoning and Acting in Language Models* (Yao et al., 2022 — [arXiv:2210.03629](https://arxiv.org/abs/2210.03629)) and *Toolformer* (Schick et al., 2023 — [arXiv:2302.04761](https://arxiv.org/abs/2302.04761)), which underpin agentic tool-use loops in modern coding CLIs.

---

<p align="center">
  <a href="gemini-proxy.md">&larr; Page 3: Gemini Proxy</a> &nbsp;|&nbsp;
  <a href="opencode.md">&#128187; Page 5: OpenCode &rarr;</a>
</p>
