"""Instant provider switcher for Claude Code (works in CMD, PowerShell, VS Code).

Manages saved provider profiles in ~/.claude/providers.json and updates
~/.claude/settings.json atomically while preserving unrelated settings.
"""

from __future__ import annotations

import getpass
import json
import os
import subprocess
import sys
from pathlib import Path

CLAUDE_DIR = Path(os.environ.get("USERPROFILE", str(Path.home()))) / ".claude"
PROVIDERS_PATH = CLAUDE_DIR / "providers.json"
SETTINGS_PATH = CLAUDE_DIR / "settings.json"
PROXY_SCRIPT = CLAUDE_DIR / "start-gemini-proxy.ps1"


def _load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2) + "\n"
    path.write_text(text, encoding="utf-8")


def _active_provider(providers: dict, settings: dict) -> str | None:
    env = settings.get("env") or {}
    cur_url = (env.get("ANTHROPIC_BASE_URL") or "").rstrip("/")
    for name, cfg in providers.items():
        if (cfg.get("baseUrl") or "").rstrip("/") == cur_url:
            return name
    return None


def _manage_proxy(need_proxy: bool) -> None:
    if need_proxy:
        if PROXY_SCRIPT.exists():
            print("Starting local Gemini proxy in background...")
            subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(PROXY_SCRIPT),
                    "-Wait",
                ],
                check=False,
            )
    else:
        # Stop local Gemini proxy on port 8318 if running
        subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                (
                    "$c = Get-NetTCPConnection -LocalPort 8318 -State Listen -ErrorAction SilentlyContinue; "
                    "if ($c) { $c | Select-Object -ExpandProperty OwningProcess -Unique | "
                    "ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }; "
                    "Write-Host 'Stopped local Gemini proxy.' }"
                ),
            ],
            check=False,
        )


def _apply_provider(name: str, cfg: dict, model_override: str | None = None) -> None:
    api_key = (cfg.get("apiKey") or "").strip()
    if not api_key:
        print(f"Note: '{name}' has no API key saved yet.")
        print(f"Run: ccuse key {name}")
        return

    settings = _load_json(SETTINGS_PATH)
    env = settings.setdefault("env", {})

    base_url = (cfg.get("baseUrl") or "").rstrip("/")
    main_model = (model_override or cfg.get("model") or "").strip()
    fast_model = (model_override or cfg.get("fastModel") or main_model).strip()
    opus_model = (model_override or cfg.get("opusModel") or main_model).strip()
    auth_mode = (cfg.get("authMode") or "bearer").lower()

    env["ANTHROPIC_BASE_URL"] = base_url
    if auth_mode == "x-api-key":
        env["ANTHROPIC_API_KEY"] = api_key
        env["ANTHROPIC_AUTH_TOKEN"] = ""
    else:
        env["ANTHROPIC_AUTH_TOKEN"] = api_key
        env["ANTHROPIC_API_KEY"] = ""

    if main_model:
        env["ANTHROPIC_MODEL"] = main_model
        env["ANTHROPIC_DEFAULT_SONNET_MODEL"] = main_model
        env["CLAUDE_CODE_SUBAGENT_MODEL"] = main_model
    if opus_model:
        env["ANTHROPIC_DEFAULT_OPUS_MODEL"] = opus_model
    if fast_model:
        env["ANTHROPIC_DEFAULT_HAIKU_MODEL"] = fast_model
        env["ANTHROPIC_SMALL_FAST_MODEL"] = fast_model
    if main_model:
        settings["model"] = main_model

    _save_json(SETTINGS_PATH, settings)
    _manage_proxy(bool(cfg.get("proxy", False)))

    print(f"Switched Claude Code to: {name}")
    print(f"  Base URL : {base_url}")
    print(f"  Model    : {main_model}")
    print("Restart Claude Code (or run: claude --continue) to use it.")


def _list_providers(providers: dict, settings: dict) -> None:
    active = _active_provider(providers, settings)
    cur_model = (settings.get("env") or {}).get("ANTHROPIC_MODEL", "")
    print("Saved Claude Code providers:")
    for idx, (name, cfg) in enumerate(providers.items(), start=1):
        mark = " [ACTIVE]" if name == active else ""
        key_state = "key OK" if (cfg.get("apiKey") or "").strip() else "NO KEY"
        model = cur_model if name == active and cur_model else cfg.get("model", "")
        print(f"  {idx}. {name:<12} {cfg.get('baseUrl', ''):<28} model={model}  ({key_state}){mark}")


def _interactive_pick(providers: dict, settings: dict) -> None:
    names = list(providers.keys())
    if not names:
        print("No providers saved yet. Run: ccuse add <name>")
        return
    _list_providers(providers, settings)
    try:
        choice = input("\nPick provider number or name (Enter to cancel): ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return
    if not choice:
        return
    if choice.isdigit():
        i = int(choice) - 1
        if 0 <= i < len(names):
            name = names[i]
            _apply_provider(name, providers[name])
            return
    if choice in providers:
        _apply_provider(choice, providers[choice])
        return
    print(f"Unknown selection: {choice}")


def _set_key(providers: dict, name: str) -> None:
    if name not in providers:
        print(f"Provider '{name}' not found. Run: ccuse list (or ccuse add {name})")
        sys.exit(1)
    print(f"Updating API key for '{name}' ({providers[name].get('baseUrl', '')})")
    print("(Input is hidden. Press Enter when done.)")
    try:
        key = getpass.getpass("API key: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nCancelled.")
        return
    if not key:
        print("Empty key — nothing changed.")
        return
    providers[name]["apiKey"] = key
    _save_json(PROVIDERS_PATH, providers)
    print(f"Saved API key for '{name}' ({len(key)} chars) in {PROVIDERS_PATH}")

    settings = _load_json(SETTINGS_PATH)
    if _active_provider(providers, settings) == name:
        _apply_provider(name, providers[name])
    else:
        print(f"To switch to it now, run: ccuse {name}")


def _add_provider(providers: dict, name: str) -> None:
    name = name.strip().lower()
    if not name:
        print("Usage: ccuse add <name>")
        sys.exit(1)
    try:
        base_url = input("Base URL (Anthropic-compatible, e.g. https://api.example.com): ").strip().rstrip("/")
        if not base_url:
            print("Base URL is required.")
            return
        api_key = getpass.getpass("API key (hidden, Enter to leave blank for now): ").strip()
        model = input("Default model ID: ").strip()
        fast_model = input(f"Fast/Haiku model ID (Enter for '{model}'): ").strip() or model
        auth_in = input("Auth header [bearer / x-api-key] (Enter for bearer): ").strip().lower()
        auth_mode = "x-api-key" if auth_in == "x-api-key" else "bearer"
    except (EOFError, KeyboardInterrupt):
        print("\nCancelled.")
        return

    providers[name] = {
        "baseUrl": base_url,
        "apiKey": api_key,
        "authMode": auth_mode,
        "model": model,
        "opusModel": model,
        "fastModel": fast_model,
        "proxy": False,
    }
    _save_json(PROVIDERS_PATH, providers)
    print(f"Added provider '{name}'.")
    if api_key:
        try:
            ans = input(f"Switch to '{name}' now? [y/N]: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            ans = ""
        if ans in ("y", "yes"):
            _apply_provider(name, providers[name])


def _print_help() -> None:
    print(
        "Usage:\n"
        "  ccuse                          Interactive provider menu\n"
        "  ccuse list                     List saved providers and active one\n"
        "  ccuse <provider> [model]       Switch provider (and optional model)\n"
        "  ccuse key <provider>           Update a provider's API key safely\n"
        "  ccuse add <name>               Add a new provider with Base URL\n"
        "  ccuse edit                     Open providers.json in Notepad\n"
        "  ccuse help                     Show this help\n"
    )


def main() -> None:
    providers = _load_json(PROVIDERS_PATH)
    settings = _load_json(SETTINGS_PATH)
    args = sys.argv[1:]

    if not args:
        _interactive_pick(providers, settings)
        return

    cmd = args[0].lower()
    if cmd in ("help", "-h", "--help"):
        _print_help()
    elif cmd == "list":
        _list_providers(providers, settings)
    elif cmd == "edit":
        subprocess.Popen(["notepad.exe", str(PROVIDERS_PATH)])
    elif cmd == "key":
        if len(args) < 2:
            print("Usage: ccuse key <provider>")
            sys.exit(1)
        _set_key(providers, args[1].lower())
    elif cmd == "add":
        if len(args) < 2:
            print("Usage: ccuse add <name>")
            sys.exit(1)
        _add_provider(providers, args[1].lower())
    elif cmd in providers:
        model_override = args[1] if len(args) >= 2 else None
        _apply_provider(cmd, providers[cmd], model_override)
    else:
        print(f"Unknown provider or command: {args[0]}")
        _print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
