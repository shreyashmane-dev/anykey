"""Lightweight Anthropic Messages API -> Google Gemini proxy for Claude Code.

Listens on http://127.0.0.1:8318 and translates /v1/messages (streaming & non-streaming,
including tool_use/tool_result and thoughtSignature preservation) to Gemini's
generateContent / streamGenerateContent endpoints.

Reads the Gemini API key per request from Claude Code's Authorization Bearer header
(or x-api-key header), so you configure the key solely in ~/.claude/settings.json
("ANTHROPIC_AUTH_TOKEN") — no Windows environment variables needed, and changing the
key takes effect immediately without restarting the proxy.

No API keys are stored in this file or logged.
"""

from __future__ import annotations

import json
import os
import sys
import uuid
from collections import OrderedDict
from typing import Any, AsyncIterator

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"
DEFAULT_MAIN_MODEL = os.environ.get("GEMINI_MAIN_MODEL", "gemini-3-flash-preview")
DEFAULT_PRO_MODEL = os.environ.get("GEMINI_PRO_MODEL", "gemini-3-flash-preview")
DEFAULT_FAST_MODEL = os.environ.get("GEMINI_FAST_MODEL", "gemini-3.1-flash-lite")

PORT = int(os.environ.get("GEMINI_PROXY_PORT", "8318"))
HOST = os.environ.get("GEMINI_PROXY_HOST", "127.0.0.1")

# LRU cache preserving Gemini thoughtSignature values keyed by Anthropic tool_use id
_THOUGHT_SIG_CACHE: OrderedDict[str, str] = OrderedDict()
_THOUGHT_SIG_MAX = 4096
_LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gemini_proxy.log")

app = FastAPI(title="Claude Code Gemini Proxy")
_client: httpx.AsyncClient | None = None


def _log(msg: str) -> None:
    """Safe logging that also works under pythonw.exe (where sys.stdout is None)."""
    try:
        with open(_LOG_FILE, "a", encoding="utf-8") as fh:
            fh.write(f"{msg}\n")
    except OSError:
        pass
    if sys.stdout is not None:
        try:
            print(msg, flush=True)
        except Exception:
            pass


def _extract_api_key(request: Request) -> str:
    auth = request.headers.get("authorization") or ""
    if auth.lower().startswith("bearer "):
        token = auth[7:].strip()
        if token:
            return token
    x_key = (request.headers.get("x-api-key") or "").strip()
    if x_key:
        return x_key
    return ""


def _remember_thought_sig(tool_id: str, sig: str | None) -> None:
    if not tool_id or not sig:
        return
    _THOUGHT_SIG_CACHE[tool_id] = sig
    _THOUGHT_SIG_CACHE.move_to_end(tool_id)
    while len(_THOUGHT_SIG_CACHE) > _THOUGHT_SIG_MAX:
        _THOUGHT_SIG_CACHE.popitem(last=False)


def _resolve_model(requested: str | None) -> str:
    if not requested:
        return DEFAULT_MAIN_MODEL
    low = requested.lower()
    if low.startswith("gemini-") or low.startswith("gemma-"):
        return requested
    if low.startswith("models/"):
        return requested.split("/", 1)[1]
    if "haiku" in low:
        return DEFAULT_FAST_MODEL
    if "opus" in low:
        return DEFAULT_PRO_MODEL
    if "sonnet" in low:
        return DEFAULT_MAIN_MODEL
    return DEFAULT_MAIN_MODEL


def _sanitize_schema(schema: Any) -> dict[str, Any]:
    """Convert arbitrary JSON Schema into a Gemini-compatible schema object."""
    if not isinstance(schema, dict):
        return {"type": "STRING"}

    # Handle combinators (anyOf / oneOf / allOf)
    for comb in ("anyOf", "oneOf"):
        if comb in schema and isinstance(schema[comb], list):
            branches = schema[comb]
            nullable = any(
                isinstance(b, dict) and b.get("type") == "null" for b in branches
            )
            non_null = [
                b for b in branches if isinstance(b, dict) and b.get("type") != "null"
            ]
            chosen = _sanitize_schema(non_null[0]) if non_null else {"type": "STRING"}
            if nullable:
                chosen["nullable"] = True
            if "description" in schema and "description" not in chosen:
                chosen["description"] = str(schema["description"])
            return chosen

    if "allOf" in schema and isinstance(schema["allOf"], list):
        merged_props: dict[str, Any] = {}
        merged_req: list[str] = []
        desc = schema.get("description")
        for sub in schema["allOf"]:
            if isinstance(sub, dict):
                san = _sanitize_schema(sub)
                if "properties" in san:
                    merged_props.update(san["properties"])
                if "required" in san:
                    merged_req.extend(san["required"])
        out: dict[str, Any] = {"type": "OBJECT"}
        if merged_props:
            out["properties"] = merged_props
        if merged_req:
            out["required"] = list(dict.fromkeys(k for k in merged_req if k in merged_props))
        if desc:
            out["description"] = str(desc)
        return out

    raw_type = schema.get("type")
    nullable = bool(schema.get("nullable", False))
    if isinstance(raw_type, list):
        nullable = nullable or ("null" in raw_type)
        non_null_types = [t for t in raw_type if t != "null"]
        raw_type = non_null_types[0] if non_null_types else "string"

    type_map = {
        "object": "OBJECT",
        "array": "ARRAY",
        "string": "STRING",
        "integer": "INTEGER",
        "number": "NUMBER",
        "boolean": "BOOLEAN",
        "null": "STRING",
    }

    if raw_type is None:
        if "properties" in schema:
            g_type = "OBJECT"
        elif "items" in schema:
            g_type = "ARRAY"
        else:
            g_type = "STRING"
    else:
        g_type = type_map.get(str(raw_type).lower(), "STRING")

    out = {"type": g_type}
    if nullable:
        out["nullable"] = True
    if isinstance(schema.get("description"), str):
        out["description"] = schema["description"]

    if g_type == "STRING" and isinstance(schema.get("enum"), list):
        enum_vals = [str(v) for v in schema["enum"] if v is not None]
        if enum_vals:
            out["enum"] = enum_vals

    if g_type == "OBJECT":
        props = schema.get("properties")
        if isinstance(props, dict):
            clean_props = {str(k): _sanitize_schema(v) for k, v in props.items()}
            out["properties"] = clean_props
            req = schema.get("required")
            if isinstance(req, list):
                valid_req = [str(r) for r in req if str(r) in clean_props]
                if valid_req:
                    out["required"] = valid_req
    elif g_type == "ARRAY":
        items = schema.get("items")
        if isinstance(items, dict):
            out["items"] = _sanitize_schema(items)
        else:
            out["items"] = {"type": "STRING"}

    return out


def _extract_system_text(system: Any) -> str:
    if isinstance(system, str):
        return system
    if isinstance(system, list):
        parts: list[str] = []
        for block in system:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text", "")))
        return "\n\n".join(p for p in parts if p)
    return ""


def _image_block_to_part(block: dict[str, Any]) -> dict[str, Any] | None:
    source = block.get("source")
    if not isinstance(source, dict):
        return None
    if source.get("type") == "base64":
        return {
            "inlineData": {
                "mimeType": source.get("media_type", "image/png"),
                "data": source.get("data", ""),
            }
        }
    return None


def _tool_result_to_response(block: dict[str, Any], tool_names: dict[str, str]) -> dict[str, Any]:
    tool_use_id = str(block.get("tool_use_id", ""))
    name = tool_names.get(tool_use_id) or "tool"
    raw_content = block.get("content", "")
    is_error = bool(block.get("is_error", False))

    if isinstance(raw_content, str):
        text_val = raw_content
    elif isinstance(raw_content, list):
        chunks: list[str] = []
        for item in raw_content:
            if isinstance(item, str):
                chunks.append(item)
            elif isinstance(item, dict) and item.get("type") == "text":
                chunks.append(str(item.get("text", "")))
            elif isinstance(item, dict):
                chunks.append(json.dumps(item))
        text_val = "\n".join(chunks)
    elif isinstance(raw_content, dict):
        text_val = json.dumps(raw_content)
    else:
        text_val = str(raw_content)

    payload = {"error": text_val} if is_error else {"result": text_val}
    return {"functionResponse": {"name": name, "response": payload}}


def _translate_request(body: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    gemini_model = _resolve_model(body.get("model"))
    payload: dict[str, Any] = {}

    # System instruction
    sys_text = _extract_system_text(body.get("system"))
    if sys_text:
        payload["systemInstruction"] = {"parts": [{"text": sys_text}]}

    # Collect tool_use id -> name mapping across messages
    tool_names: dict[str, str] = {}
    for msg in body.get("messages", []):
        if isinstance(msg, dict) and isinstance(msg.get("content"), list):
            for block in msg["content"]:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    tid = str(block.get("id", ""))
                    tname = str(block.get("name", ""))
                    if tid and tname:
                        tool_names[tid] = tname

    # Translate messages & merge consecutive same-role turns
    contents: list[dict[str, Any]] = []
    for msg in body.get("messages", []):
        if not isinstance(msg, dict):
            continue
        role = "model" if msg.get("role") == "assistant" else "user"
        content = msg.get("content", "")
        parts: list[dict[str, Any]] = []

        if isinstance(content, str):
            if content:
                parts.append({"text": content})
        elif isinstance(content, list):
            for block in content:
                if not isinstance(block, dict):
                    continue
                btype = block.get("type")
                if btype == "text":
                    txt = str(block.get("text", ""))
                    if txt:
                        parts.append({"text": txt})
                elif btype == "image":
                    img = _image_block_to_part(block)
                    if img:
                        parts.append(img)
                elif btype == "tool_use":
                    tid = str(block.get("id", ""))
                    tname = str(block.get("name", ""))
                    args = block.get("input", {})
                    if not isinstance(args, dict):
                        args = {}
                    fc_part: dict[str, Any] = {
                        "functionCall": {"name": tname, "args": args}
                    }
                    sig = _THOUGHT_SIG_CACHE.get(tid)
                    if sig:
                        fc_part["thoughtSignature"] = sig
                    parts.append(fc_part)
                elif btype == "tool_result":
                    parts.append(_tool_result_to_response(block, tool_names))
                # Skip thinking / redacted_thinking blocks from Anthropic history

        if not parts:
            continue
        if contents and contents[-1]["role"] == role:
            contents[-1]["parts"].extend(parts)
        else:
            contents.append({"role": role, "parts": parts})

    if not contents:
        contents = [{"role": "user", "parts": [{"text": "Hello"}]}]
    elif contents[0]["role"] != "user":
        contents.insert(0, {"role": "user", "parts": [{"text": "Continue."}]})

    payload["contents"] = contents

    # Tools
    tools = body.get("tools")
    if isinstance(tools, list) and tools:
        decls = []
        for tool in tools:
            if not isinstance(tool, dict) or not tool.get("name"):
                continue
            decl: dict[str, Any] = {
                "name": str(tool["name"]),
                "description": str(tool.get("description", "")),
            }
            inp_schema = tool.get("input_schema")
            if isinstance(inp_schema, dict):
                san = _sanitize_schema(inp_schema)
                # Omit empty properties dict if invalid
                if san.get("type") == "OBJECT" and not san.get("properties"):
                    san = {"type": "OBJECT"}
                decl["parameters"] = san
            decls.append(decl)
        if decls:
            payload["tools"] = [{"functionDeclarations": decls}]

    # Tool choice
    tc = body.get("tool_choice")
    if isinstance(tc, dict) and payload.get("tools"):
        tctype = tc.get("type")
        if tctype == "auto":
            payload["toolConfig"] = {"functionCallingConfig": {"mode": "AUTO"}}
        elif tctype == "any":
            payload["toolConfig"] = {"functionCallingConfig": {"mode": "ANY"}}
        elif tctype == "none":
            payload["toolConfig"] = {"functionCallingConfig": {"mode": "NONE"}}
        elif tctype == "tool" and tc.get("name"):
            payload["toolConfig"] = {
                "functionCallingConfig": {
                    "mode": "ANY",
                    "allowedFunctionNames": [str(tc["name"])],
                }
            }

    # Generation config
    gen_cfg: dict[str, Any] = {}
    if isinstance(body.get("max_tokens"), int) and body["max_tokens"] > 0:
        gen_cfg["maxOutputTokens"] = min(body["max_tokens"], 65536)
    if isinstance(body.get("temperature"), (int, float)):
        gen_cfg["temperature"] = float(body["temperature"])
    if isinstance(body.get("top_p"), (int, float)):
        gen_cfg["topP"] = float(body["top_p"])
    if isinstance(body.get("top_k"), int):
        gen_cfg["topK"] = int(body["top_k"])
    stops = body.get("stop_sequences")
    if isinstance(stops, list) and stops:
        gen_cfg["stopSequences"] = [str(s) for s in stops[:5]]
    if gen_cfg:
        payload["generationConfig"] = gen_cfg

    return gemini_model, payload


def _map_finish_reason(reason: str | None, has_tool_use: bool) -> str:
    if has_tool_use:
        return "tool_use"
    if not reason:
        return "end_turn"
    r = reason.upper()
    if r == "MAX_TOKENS":
        return "max_tokens"
    if r in ("STOP", "FINISH_REASON_UNSPECIFIED"):
        return "end_turn"
    return "end_turn"


def _sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def _anthropic_error(status: int, message: str) -> JSONResponse:
    err_type = "authentication_error" if status in (401, 403) else "api_error"
    if status == 429:
        err_type = "rate_limit_error"
    elif status == 400:
        err_type = "invalid_request_error"
    return JSONResponse(
        status_code=status,
        content={"type": "error", "error": {"type": err_type, "message": message}},
    )


async def _get_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(timeout=httpx.Timeout(180.0, connect=20.0))
    return _client


@app.get("/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "auth_mode": "request-header",
        "models": {
            "main": DEFAULT_MAIN_MODEL,
            "pro": DEFAULT_PRO_MODEL,
            "fast": DEFAULT_FAST_MODEL,
        },
    }


@app.get("/v1/models")
async def list_models() -> dict[str, Any]:
    models = [
        "claude-sonnet-4-5",
        "claude-opus-4-5",
        "claude-haiku-4-5",
        DEFAULT_MAIN_MODEL,
        DEFAULT_FAST_MODEL,
    ]
    return {
        "data": [
            {"id": m, "type": "model", "display_name": m}
            for m in dict.fromkeys(models)
        ]
    }


@app.post("/v1/messages/count_tokens")
async def count_tokens(request: Request) -> JSONResponse:
    try:
        body = await request.json()
    except Exception:
        body = {}
    approx_chars = len(json.dumps(body))
    return JSONResponse({"input_tokens": max(1, approx_chars // 4)})


@app.post("/v1/messages")
async def messages(request: Request):
    key = _extract_api_key(request)
    if not key:
        return _anthropic_error(
            401,
            "Missing API key. Set ANTHROPIC_AUTH_TOKEN in ~/.claude/settings.json.",
        )

    try:
        body = await request.json()
    except Exception as exc:
        return _anthropic_error(400, f"Invalid JSON body: {exc}")

    requested_model = str(body.get("model") or DEFAULT_MAIN_MODEL)
    stream = bool(body.get("stream", False))
    gemini_model, payload = _translate_request(body)
    msg_id = f"msg_{uuid.uuid4().hex[:24]}"
    client = await _get_client()

    if not stream:
        url = f"{GEMINI_BASE}/models/{gemini_model}:generateContent"
        resp = await client.post(url, headers={"x-goog-api-key": key}, json=payload)
        if resp.status_code >= 400:
            _log(f"[proxy] {gemini_model} HTTP {resp.status_code}: {resp.text[:300]}")
            return _anthropic_error(resp.status_code, resp.text[:1000])

        data = resp.json()
        candidates = data.get("candidates") or []
        content_blocks: list[dict[str, Any]] = []
        finish_reason = None
        has_tool_use = False

        if candidates:
            cand = candidates[0]
            finish_reason = cand.get("finishReason")
            for part in (cand.get("content") or {}).get("parts") or []:
                if part.get("thought"):
                    continue
                if "text" in part and part["text"]:
                    content_blocks.append({"type": "text", "text": part["text"]})
                elif "functionCall" in part:
                    fc = part["functionCall"]
                    tid = f"toolu_{uuid.uuid4().hex[:24]}"
                    _remember_thought_sig(tid, part.get("thoughtSignature"))
                    has_tool_use = True
                    content_blocks.append(
                        {
                            "type": "tool_use",
                            "id": tid,
                            "name": fc.get("name", ""),
                            "input": fc.get("args") or {},
                        }
                    )

        if not content_blocks:
            content_blocks.append({"type": "text", "text": ""})

        usage = data.get("usageMetadata") or {}
        _log(f"[proxy] {requested_model} -> {gemini_model} (sync) OK")
        return JSONResponse(
            {
                "id": msg_id,
                "type": "message",
                "role": "assistant",
                "model": requested_model,
                "content": content_blocks,
                "stop_reason": _map_finish_reason(finish_reason, has_tool_use),
                "stop_sequence": None,
                "usage": {
                    "input_tokens": int(usage.get("promptTokenCount", 0)),
                    "output_tokens": int(usage.get("candidatesTokenCount", 0)),
                },
            }
        )

    # Streaming SSE translation
    url = f"{GEMINI_BASE}/models/{gemini_model}:streamGenerateContent?alt=sse"

    async def event_gen() -> AsyncIterator[str]:
        input_tokens = 0
        output_tokens = 0
        finish_reason = None
        has_tool_use = False
        block_index = -1
        open_text_block = False

        try:
            async with client.stream(
                "POST", url, headers={"x-goog-api-key": key}, json=payload
            ) as resp:
                if resp.status_code >= 400:
                    err_body = (await resp.aread()).decode("utf-8", errors="replace")
                    _log(f"[proxy] {gemini_model} stream HTTP {resp.status_code}: {err_body[:300]}")
                    yield _sse(
                        "error",
                        {
                            "type": "error",
                            "error": {
                                "type": "api_error",
                                "message": err_body[:1000],
                            },
                        },
                    )
                    return

                yield _sse(
                    "message_start",
                    {
                        "type": "message_start",
                        "message": {
                            "id": msg_id,
                            "type": "message",
                            "role": "assistant",
                            "model": requested_model,
                            "content": [],
                            "stop_reason": None,
                            "stop_sequence": None,
                            "usage": {"input_tokens": 0, "output_tokens": 0},
                        },
                    },
                )

                async for line in resp.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    raw = line[5:].strip()
                    if not raw or raw == "[DONE]":
                        continue
                    try:
                        chunk = json.loads(raw)
                    except json.JSONDecodeError:
                        continue

                    usage = chunk.get("usageMetadata")
                    if isinstance(usage, dict):
                        input_tokens = int(usage.get("promptTokenCount", input_tokens))
                        output_tokens = int(usage.get("candidatesTokenCount", output_tokens))

                    candidates = chunk.get("candidates") or []
                    if not candidates:
                        continue
                    cand = candidates[0]
                    if cand.get("finishReason"):
                        finish_reason = cand["finishReason"]

                    for part in (cand.get("content") or {}).get("parts") or []:
                        if part.get("thought"):
                            continue
                        if "text" in part and part["text"]:
                            if not open_text_block:
                                block_index += 1
                                open_text_block = True
                                yield _sse(
                                    "content_block_start",
                                    {
                                        "type": "content_block_start",
                                        "index": block_index,
                                        "content_block": {"type": "text", "text": ""},
                                    },
                                )
                            yield _sse(
                                "content_block_delta",
                                {
                                    "type": "content_block_delta",
                                    "index": block_index,
                                    "delta": {
                                        "type": "text_delta",
                                        "text": part["text"],
                                    },
                                },
                            )
                        elif "functionCall" in part:
                            if open_text_block:
                                yield _sse(
                                    "content_block_stop",
                                    {"type": "content_block_stop", "index": block_index},
                                )
                                open_text_block = False

                            fc = part["functionCall"]
                            tid = f"toolu_{uuid.uuid4().hex[:24]}"
                            _remember_thought_sig(tid, part.get("thoughtSignature"))
                            has_tool_use = True
                            block_index += 1
                            yield _sse(
                                "content_block_start",
                                {
                                    "type": "content_block_start",
                                    "index": block_index,
                                    "content_block": {
                                        "type": "tool_use",
                                        "id": tid,
                                        "name": fc.get("name", ""),
                                        "input": {},
                                    },
                                },
                            )
                            yield _sse(
                                "content_block_delta",
                                {
                                    "type": "content_block_delta",
                                    "index": block_index,
                                    "delta": {
                                        "type": "input_json_delta",
                                        "partial_json": json.dumps(fc.get("args") or {}),
                                    },
                                },
                            )
                            yield _sse(
                                "content_block_stop",
                                {"type": "content_block_stop", "index": block_index},
                            )

                if open_text_block:
                    yield _sse(
                        "content_block_stop",
                        {"type": "content_block_stop", "index": block_index},
                    )
                elif block_index == -1:
                    yield _sse(
                        "content_block_start",
                        {
                            "type": "content_block_start",
                            "index": 0,
                            "content_block": {"type": "text", "text": ""},
                        },
                    )
                    yield _sse(
                        "content_block_stop",
                        {"type": "content_block_stop", "index": 0},
                    )

                yield _sse(
                    "message_delta",
                    {
                        "type": "message_delta",
                        "delta": {
                            "stop_reason": _map_finish_reason(finish_reason, has_tool_use),
                            "stop_sequence": None,
                        },
                        "usage": {"output_tokens": output_tokens},
                    },
                )
                yield _sse("message_stop", {"type": "message_stop"})
                _log(
                    f"[proxy] {requested_model} -> {gemini_model} (stream) OK in={input_tokens} out={output_tokens}"
                )
        except Exception as exc:
            _log(f"[proxy] stream exception: {exc}")
            yield _sse(
                "error",
                {"type": "error", "error": {"type": "api_error", "message": str(exc)}},
            )

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


if __name__ == "__main__":
    import uvicorn

    _log(f"Starting Gemini Anthropic Proxy on http://{HOST}:{PORT} (header-auth)")
    _log(f"Models: main={DEFAULT_MAIN_MODEL}, pro={DEFAULT_PRO_MODEL}, fast={DEFAULT_FAST_MODEL}")
    uvicorn.run(app, host=HOST, port=PORT, log_config=None)
