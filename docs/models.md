<!-- Visual Navigation Tabs -->
<p align="center">
  <a href="../README.md"><img src="https://img.shields.io/badge/%F0%9F%93%98_Claude_Code-21262D?style=for-the-badge" alt="Claude Code" /></a>
  <a href="ccuse.md"><img src="https://img.shields.io/badge/%E2%9A%A1_ccuse-21262D?style=for-the-badge" alt="ccuse" /></a>
  <a href="models.md"><img src="https://img.shields.io/badge/%F0%9F%A7%A0_Free_Models-533AFD?style=for-the-badge" alt="Free Models (Active)" /></a>
  <a href="gemini-proxy.md"><img src="https://img.shields.io/badge/%F0%9F%94%8C_Gemini_Proxy-21262D?style=for-the-badge" alt="Gemini Proxy" /></a>
  <a href="providers-and-research.md"><img src="https://img.shields.io/badge/%F0%9F%94%AC_Research-21262D?style=for-the-badge" alt="Research" /></a>
  <a href="opencode.md"><img src="https://img.shields.io/badge/%F0%9F%92%BB_OpenCode-21262D?style=for-the-badge" alt="OpenCode" /></a>
</p>

---

# Free Models Catalog & Selection Guide

<p align="center">
  <img src="../assets/free-models-art.jpg" alt="Free AI models multi-provider crystal routing illustration" width="100%" />
</p>
<p align="center">
  <img src="../assets/free-models-matrix.svg" alt="Free-tier rate limits and context window comparison chart" width="100%" />
</p>

> Verified live on **December 20, 2026** from OpenRouter's public API (`https://openrouter.ai/api/v1/models`), Google Gemini's `/v1beta/models`, NaraRouter, and `opencode models` (`@opencode/cli` v2.6.6). Free-tier model IDs, daily caps, and upstream availability change regularly — always verify against your provider's dashboard.

---

## Recommended Setup Pairs (Main + Fast)

In Claude Code, always set **both** the main model slot **and** `ANTHROPIC_SMALL_FAST_MODEL` (background/title calls) to free models so background requests never fall back to paid `claude-haiku-*` (`402 Insufficient credits`).

| Profile | Main / Sonnet / Opus | Fast / Haiku / Small | When to use |
| :--- | :--- | :--- | :--- |
| **Balanced Free (OpenRouter)** | `nvidia/nemotron-3.5-super-vl:free` | `nvidia/nemotron-3.5-lightning:free` | Best everyday coding default with 1M context |
| **Tool-Call Focused (OpenRouter)** | `scaledown/toolcall:free` | `scaledown/toolcall-fast:free` | Alternative 1M-context free pair for tool-heavy loops |
| **Google Gemini Direct** | `gemini-3.1-flash-lite` | `gemini-3.1-flash-lite` | Higher free daily cap than `gemini-3-flash-preview` (requires local proxy) |
| **Zero-Key Fallback (OpenCode)** | `opencode/deepseek-v4.1-flash-free` | `opencode/deepseek-v4.1-flash-free` | Instant coding when OpenRouter/Gemini/NaraRouter hit daily limits |

---

## OpenRouter Live `:free` Catalog (14 Models — `$0` Prompt / `$0` Completion)

Every model below returned `pricing.prompt == "0"` and `pricing.completion == "0"` from OpenRouter's API.

| Model ID | Name | Context | Notes / Status |
| :--- | :--- | ---: | :--- |
| `nvidia/nemotron-3.5-super-vl:free` | NVIDIA: Nemotron 3.5 Super VL | 1,000,000 | **Tested Working** in Claude Code |
| `nvidia/nemotron-3.5-lightning:free` | NVIDIA: Nemotron 3.5 Lightning | 1,000,000 | **Tested Working** — fast slot |
| `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` | NVIDIA: Nemotron 3 Nano Omni | 256,000 | **Tested Working** — reasoning |
| `nvidia/nemotron-3-ultra-550b-a55b:free` | NVIDIA: Nemotron 3 Ultra | 1,000,000 | Listed `$0/$0`, returned `400 DEGRADED` upstream during test |
| `z-ai/glm-5.3:free` | Z.ai: GLM 5.3 | 1,048,576 | 1M+ context |
| `~z-ai/glm-latest:free` | Z.ai: GLM Latest | 1,048,576 | Rolling alias |
| `prime-intellect/intellect-4:free` | Prime Intellect: INTELLECT-4 | 1,048,576 | 1M+ context |
| `scaledown/toolcall:free` | ScaleDown: Toolcall | 1,000,000 | Built for tool calling |
| `scaledown/toolcall-fast:free` | ScaleDown: Toolcall Fast | 1,000,000 | Fast tool-calling variant |
| `google/gemma-4-31b-it:free` | Google: Gemma 4 31B | 262,144 | 256K context |
| `google/gemma-4-26b-a4b-it:free` | Google: Gemma 4 26B A4B | 262,144 | MoE 256K context |
| `recursive/flint-v1.1:free` | Recursive: Flint 1.1 | 262,144 | 256K context |
| `~recursive/flint-latest:free` | Recursive: Flint Latest | 262,144 | Rolling alias |
| `liquid/lfm-3-1.7b:free` | LiquidAI: LFM3-1.7B | 262,144 | Lightweight 1.7B model |

**Quick switch:**
```cmd
ccuse openrouter nvidia/nemotron-3.5-super-vl:free
ccuse openrouter z-ai/glm-5.3:free
ccuse openrouter scaledown/toolcall:free
```

**OpenRouter `:free` limits (shared across all `:free` models per account):**
- **Standard free (< \$10 lifetime credits):** `20 RPM` / `50 RPD`
- **Supporter (\$10+ lifetime credits):** `20 RPM` / `1,000 RPD`
- Resets daily at **00:00 UTC**. Counts **requests**, not tokens.

---

## Google Gemini API (via `proxy/gemini_proxy.py`)

| Model ID | Observed Status | Notes |
| :--- | :---: | :--- |
| `gemini-3.1-flash-lite` | Working | Recommended default for Claude Code + Gemini proxy |
| `gemini-3.5-flash-lite` | Working | Verified lightweight alternate |
| `gemini-3-flash-preview` | 20 RPD Cap | Strong model, hits Free Tier `RESOURCE_EXHAUSTED` quickly |
| `gemini-3.1-pro-preview` | 429 Limited | Quota-limited on Free Tier |

```cmd
ccuse gemini gemini-3.1-flash-lite
```

---

## OpenCode v2 Built-In Free Models (No API Key Required)

Captured directly from `opencode models` on `@opencode/cli` v2.6.6:

| Model ID | Status |
| :--- | :--- |
| `opencode/deepseek-v4.1-flash-free` | **Tested Working** |
| `opencode/big-pickle` | Listed |
| `opencode/flint-v1.1-free` | Listed |
| `opencode/hy4-flash-free` | Listed |
| `opencode/iceman-free` | Listed |
| `opencode/mimo-v2.6-flash-free` | Listed |
| `opencode/muse-ember-1.1-free` | Listed |
| `opencode/nemotron-3.5-lightning-free` | Listed |
| `opencode/nemotron-3.5-super-vl-free` | Listed |
| `opencode/subq-savant-1.4-free` | Listed |

```cmd
opencode run -m opencode/deepseek-v4.1-flash-free "Your prompt"
```

---

## NaraRouter (`https://router.bynara.id`)

| Model ID | Observed Status | Notes |
| :--- | :---: | :--- |
| `glm-5.3-flash-free` | Credit-gated | Works when free window / account credits allow |
| `mistral-medium-free` | Credit-gated | Works when free window / account credits allow |
| `gpt-6-luna-free` | 403 | Requires higher usage tier |
| `claude-sonnet-5.5` | 402 | Paid credits required |

---

## Privacy & Safety Checklist

- Free trial endpoints (including NVIDIA free endpoints on OpenRouter) may log prompts and outputs for security and model improvement.
- **Never** send API keys, passwords, private `.env` files, or confidential company code to free-tier endpoints.
- Always refresh the live list yourself with PowerShell:
  ```powershell
  (Invoke-RestMethod "https://openrouter.ai/api/v1/models").data |
    Where-Object { $_.pricing.prompt -eq "0" -and $_.pricing.completion -eq "0" } |
    Select-Object id, context_length | Format-Table -AutoSize
  ```

---

<p align="center">
  <a href="ccuse.md">&larr; Page 2: ccuse</a> &nbsp;|&nbsp;
  <a href="https://shreyashmane-dev.github.io/anykey/#research">Open Interactive Model Filter &rarr;</a>
</p>
